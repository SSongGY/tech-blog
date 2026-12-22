---
title: "Oracle 19c MERGE 문 — UPDATE의 WHERE에 걸러진 행은 DELETE 판정도 받지 않는다"
date: 2026-12-22
categories: [Database]
subcategory: oracle
track: product
tags: [oracle, merge, upsert, sql]
description: "MERGE의 DELETE는 갱신된 뒤의 값을 본다. 그런데 UPDATE의 WHERE에 걸러진 행은 DELETE 조건을 만족해도 지워지지 않는다. 재고 표로 그 순서를 Oracle 19c에서 확인했다."
difficulty: 중급
product: Oracle
product_version: "19c"
feature: merge
environment: ["Oracle Database 19c Enterprise Edition 19.3.0.0.0"]
verification: executed
verified: true
topic_id: or-004
---

<!-- related:start -->
> **같은 기능을 다른 환경에서 다룬 글** (`merge`)
> - [Tibero 7 MERGE 문 — 넣기·갱신·삭제를 한 문장에서 처리하는 순서](../../tibero/2026-09-22-tibero7-merge-upsert/index.md) — Tibero 7
<!-- related:end -->

## 들어가며

이번 글에서는 `MERGE` 문의 각 절이 **어느 행을 어떤 순서로 다루는지**를 다룬다.

다음 상황을 가정해 보자. 매일 밤 공급사 파일을 받아 재고 표에 반영하는 배치가 있다. "수량이 늘어난 것만 갱신하고, 수량이 0이 된 품목은 지워 달라"는 요구에 맞춰 `UPDATE ... WHERE s.qty > t.qty`와 `DELETE WHERE t.qty = 0`을 한 `MERGE`에 넣었다. 그런데 운영에서 **단종 품목이 지워지지 않고 계속 남는다.** 로그를 봐도 오류가 없다.

이때 대부분은 `DELETE` 조건을 의심해 `t.qty = 0`을 `t.qty <= 0`으로 바꿔 본다. 그런데 원인은 조건이 아니라 **판정 순서**다. 수량이 줄어드는 행은 `UPDATE`의 `WHERE`에서 먼저 걸러지고, **걸러진 행은 `DELETE` 판정 자체를 받지 않는다.** 아래에서 같은 질의를 조건만 바꿔 돌려 이 순서를 눈으로 확인한다.

## 개념

`MERGE`는 **타깃 표**와 **들어오는 자료**를 `ON` 조건으로 맞춰 보고, 맞은 행과 안 맞은 행을 각각 다른 절로 보낸다.

| 절 | 받는 행 | 할 수 있는 일 |
|---|---|---|
| `WHEN MATCHED` | `ON` 에 맞은 타깃 행 | `UPDATE`, 그리고 그 뒤에 `DELETE` |
| `WHEN NOT MATCHED` | `ON` 에 안 맞은 **자료 쪽** 행 | `INSERT` |

여기서 셋을 미리 못 박아 둔다. 뒤의 측정이 전부 이 셋을 확인하는 것이다.

1. `DELETE`는 `WHEN MATCHED` **안에** 붙는다. 독립된 절이 아니다.
2. `DELETE WHERE`는 **갱신이 끝난 뒤의 값**을 본다.
3. **타깃에만 있는 행**은 어느 절도 보지 않는다. `ON`에 안 맞은 쪽은 자료 행이지 타깃 행이 아니다.

## 구조

![MERGE 가 행을 나누어 보내는 순서](fig/merge-flow.svg)

> **출처**: [Oracle Database SQL Language Reference 19c — MERGE](https://docs.oracle.com/en/database/oracle/oracle-database/19/sqlrf/MERGE.html)
> — `ON` 조건으로 맞은 행과 안 맞은 행이 각각 `WHEN MATCHED`·`WHEN NOT MATCHED` 로
> 간다는 점, `DELETE` 가 `WHEN MATCHED` 절 안에서만 쓰이며 **갱신된 값**을 대상으로
> 판정한다는 점, `ON` 조건에 쓴 컬럼은 갱신할 수 없다는 제약을 이 문서에 근거해 그렸다.

## 동작 원리

타깃에 1·2·3번이 있고, 들어오는 자료에 2·3·4번이 있다. 3번의 수량은 **0**이고, 이는 타깃의 30에서 **줄어드는** 값이다.

```text
-- 타깃                          -- 들어오는 자료
   ITEM_ID ITEM_NM	 QTY        ITEM_ID ITEM_NM	 QTY
---------- ---------- ------   ---------- ---------- ------
         1 볼트           10             2 너트           25
         2 너트           20             3 와셔            0
         3 와셔           30             4 핀             40
```

### 기본형

```sql
MERGE INTO stock_item t
USING stock_feed s ON (t.item_id = s.item_id)
WHEN MATCHED THEN UPDATE SET t.qty = s.qty
WHEN NOT MATCHED THEN INSERT (item_id, item_nm, qty) VALUES (s.item_id, s.item_nm, s.qty);
```

```text
3 rows merged.
>> SELECT * FROM stock_item ORDER BY item_id;
   ITEM_ID ITEM_NM	     QTY STATE
---------- ---------- ---------- --------
         1 볼트               10 정상
         2 너트               25 정상
         3 와셔                0 정상
         4 핀                 40 정상
```

2·3번이 갱신되고 4번이 들어왔다. **1번은 건드려지지 않았다.** `3 rows merged`는 갱신 2건과 넣기 1건을 합한 수다.

### UPDATE 에 WHERE 를 달면

수량이 늘어나는 행만 갱신한다.

```sql
WHEN MATCHED THEN UPDATE SET t.qty = s.qty WHERE s.qty > t.qty
```

```text
2 rows merged.
         3 와셔               30 정상
```

3번(30 → 0)이 걸러져 **30 그대로** 남았다. 처리 건수도 3에서 2로 줄었다.

### DELETE 는 갱신된 뒤의 값을 본다

`DELETE WHERE`를 붙여 수량이 0이 된 품목을 지운다.

```sql
WHEN MATCHED THEN UPDATE SET t.qty = s.qty DELETE WHERE t.qty = 0
```

```text
>> MERGE INTO stock_item t
>> USING stock_feed s ON (t.item_id = s.item_id)
>> WHEN MATCHED THEN UPDATE SET t.qty = s.qty DELETE WHERE t.qty = 0
>> WHEN NOT MATCHED THEN INSERT (item_id, item_nm, qty) VALUES (s.item_id, s.item_nm, s.qty);
3 rows merged.
>> SELECT * FROM stock_item ORDER BY item_id;
   ITEM_ID ITEM_NM	     QTY STATE
---------- ---------- ---------- --------
         1 볼트               10 정상
         2 너트               25 정상
         4 핀                 40 정상
```

3번이 사라졌다. **갱신 전의 값은 30이었으므로 `t.qty = 0`은 갱신 뒤의 값을 본 것이다.** `DELETE`가 `WHEN MATCHED` 안에 붙는 이유가 여기 있다. 갱신과 삭제가 한 행에 이어서 적용된다.

### 그런데 둘을 같이 쓰면

앞의 두 조건을 한 질의에 넣는다. 들어가며에서 본 그 배치다.

```sql
WHEN MATCHED THEN UPDATE SET t.qty = s.qty WHERE s.qty > t.qty DELETE WHERE t.qty = 0
```

```text
2 rows merged.
   ITEM_ID ITEM_NM	     QTY STATE
---------- ---------- ---------- --------
         1 볼트               10 정상
         2 너트               25 정상
         3 와셔               30 정상
         4 핀                 40 정상
```

**3번이 지워지지 않았다.** `DELETE WHERE t.qty = 0`을 분명히 적었는데도 그렇다.

순서를 따라가면 이유가 보인다. 3번은 `UPDATE`의 `WHERE s.qty > t.qty`(0 > 30)에 걸려 **갱신 대상에서 빠진다.** 빠진 행은 그 뒤의 `DELETE` 판정으로 넘어가지 않는다. 그래서 수량은 30 그대로이고, `t.qty = 0`도 당연히 거짓이다.

`DELETE`는 **갱신된 행만** 본다. 갱신되지 않은 행은 조건을 만족하든 말든 대상이 아니다.

## 실습 예제

전체 소스: [`code/merge_probe.sql`](code/merge_probe.sql), 수행 기록: [`code/output.txt`](code/output.txt)

### 한쪽 절만 써도 된다

둘 다 쓸 필요는 없다. `WHEN MATCHED`만 쓰면 새 행이 안 들어오고, `WHEN NOT MATCHED`만 쓰면 기존 행이 안 바뀐다.

| 쓴 절 | 처리 건수 | 결과 |
|---|---|---|
| 둘 다 | 3 | 2·3번 갱신, 4번 넣기 |
| `WHEN MATCHED` 만 | 2 | 2·3번 갱신, 4번은 안 들어옴 |
| `WHEN NOT MATCHED` 만 | 1 | 4번만 들어옴, 2·3번은 그대로 |

### 타깃에만 있는 행은 다루지 못한다

1번은 들어오는 자료에 없다. `state`를 전부 `확인됨`으로 바꿔 봐도 1번만 `정상`으로 남는다.

```text
>> SELECT * FROM stock_item ORDER BY item_id;
   ITEM_ID ITEM_NM	     QTY STATE
---------- ---------- ---------- --------
         1 볼트               10 정상
         2 너트               20 확인됨
         3 와셔               30 확인됨
```

`ON`에 안 맞은 쪽으로 `WHEN NOT MATCHED`가 받는 것은 **자료 행**이다. 타깃에만 있는 행을 받는 절은 없다. "자료에 없어진 품목을 비활성으로 바꾼다" 같은 요구는 `MERGE` 하나로 못 하고 별도 `UPDATE`가 필요하다.

### 막히는 두 가지

**같은 대상 행을 두 번 맞히면** 어느 값을 쓸지 정할 수 없어 막힌다. 자료에 `item_id = 2`가 두 행 있는 경우다.

```text
>> MERGE INTO stock_item t
>> USING stock_feed s ON (t.item_id = s.item_id)
>> WHEN MATCHED THEN UPDATE SET t.qty = s.qty;
ORA-30926: unable to get a stable set of rows in the source tables
```

운영에서 자주 보는 오류다. 원인은 대개 `USING` 쪽 질의가 조인 때문에 행을 불린 것이다. `USING`에 표를 바로 쓰지 말고 **키로 집계한 인라인 뷰**를 넣으면 막힌다.

**`ON` 절에 쓴 컬럼은 갱신할 수 없다.** 어느 행이 맞았는지 판정한 기준을 그 자리에서 바꾸는 셈이기 때문이다.

```text
>> MERGE INTO stock_item t
>> USING stock_feed s ON (t.item_id = s.item_id)
>> WHEN MATCHED THEN UPDATE SET t.item_id = s.item_id + 100;
ORA-38104: Columns referenced in the ON Clause cannot be updated: "T"."ITEM_ID"
```

### 실행계획

```text
>> EXPLAIN PLAN FOR
>> MERGE INTO stock_item t
>> USING stock_feed s ON (t.item_id = s.item_id)
>> WHEN MATCHED THEN UPDATE SET t.qty = s.qty
>> WHEN NOT MATCHED THEN INSERT (item_id, item_nm, qty) VALUES (s.item_id, s.item_nm, s.qty);
>> SELECT plan_table_output AS plan_line FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC'));
--------------------------------------------------------
| Id  | Operation		       | Name	       |
--------------------------------------------------------
|   0 | MERGE STATEMENT 	       |	       |
|   1 |  MERGE			       | STOCK_ITEM    |
|   2 |   VIEW			       |	       |
|   3 |    NESTED LOOPS OUTER	       |	       |
|   4 |     TABLE ACCESS FULL	       | STOCK_FEED    |
|   5 |     TABLE ACCESS BY INDEX ROWID| STOCK_ITEM    |
|   6 |      INDEX UNIQUE SCAN	       | PK_STOCK_ITEM |
--------------------------------------------------------
```

**`OUTER` 조인이라는 점이 핵심이다.** 자료(`STOCK_FEED`)를 바깥에 두고 타깃을 안쪽에서 찾으므로, `ON`에 맞은 행은 짝이 있고 안 맞은 행은 짝이 비어 있다. `MERGE`는 그 하나의 조인 결과를 보고 갱신·넣기·삭제를 나눈다. **타깃에만 있는 행이 어느 절에도 안 오는 이유가 계획에 그대로 보인다** — 조인을 자료 쪽에서 몰고 가므로 타깃에만 있는 행은 애초에 결과에 들어오지 않는다.

조인 방식 자체(`NESTED LOOPS` / `HASH JOIN`)는 양쪽 크기에 따라 달라진다. 여기서는 자료가 세 행뿐이고 타깃을 기본 키로 한 건씩 찾을 수 있어 중첩 루프가 선택됐다. 자료가 커지면 해시 조인으로 바뀐다. **바뀌지 않는 것은 `OUTER`다.**

## 다른 환경에서는

같은 주제를 Tibero 7에서 다룬 글이 [Tibero 7 MERGE 문 — 넣기·갱신·삭제를 한 문장에서 처리하는 순서](../../tibero/2026-09-22-tibero7-merge-upsert/index.md)에 있다.

| 확인한 것 | Oracle 19c |
|---|---|
| `DELETE WHERE` 가 보는 값 | 갱신된 뒤의 값 |
| `UPDATE` 의 `WHERE` 에 걸러진 행의 `DELETE` 판정 | 받지 않는다 |
| 한쪽 절만 쓰기 | 된다 |
| 타깃에만 있는 행 | 어느 절도 받지 않는다 |
| 같은 대상 행을 두 번 맞힘 | `ORA-30926` |
| `ON` 절 컬럼 갱신 | `ORA-38104` |

두 엔진의 **동작과 제약이 같다.** Tibero가 Oracle 문법을 따르는 영역이라 예상된 결과지만, 예상을 확인한 것과 확인하지 않은 것은 다르다. 특히 `UPDATE`의 `WHERE`와 `DELETE WHERE`가 겹칠 때의 판정 순서는 매뉴얼 문장만으로는 어느 쪽인지 읽어 내기 어렵다.

## 실무에서 주의할 점

**`UPDATE`의 `WHERE`와 `DELETE WHERE`를 함께 쓸 때 순서를 확인한다.** 갱신에서 걸러진 행은 삭제 대상이 아니다. "줄어든 것은 갱신하지 않지만 0이면 지운다"는 요구는 한 `MERGE`로 표현되지 않는다. `DELETE`를 따로 내거나, `UPDATE`의 조건을 `s.qty > t.qty OR s.qty = 0`처럼 넓혀 갱신 대상에 포함시킨 뒤 지워야 한다.

**`USING`에는 키로 집계한 결과를 넣는다.** 원본 표를 그대로 쓰면 중복이나 조인으로 불어난 행 때문에 `ORA-30926`이 난다. 이 오류는 데이터가 특정 조합일 때만 나므로 테스트를 통과하고 운영에서 처음 터지기 쉽다.

**타깃에만 있는 행을 다뤄야 하면 `MERGE` 하나로 끝낼 수 없다.** "자료에서 사라진 품목을 비활성으로" 같은 요구는 별도 `UPDATE`가 필요하고, 그 둘을 한 트랜잭션에 묶어야 중간 상태가 보이지 않는다.

**처리 건수를 합계로만 보지 않는다.** `3 rows merged`는 갱신·넣기·삭제를 합한 수다. 어느 쪽이 몇 건인지는 이 숫자로 알 수 없으므로, 건수별 검증이 필요하면 `MERGE` 전후의 행 수를 따로 세거나 절을 나눠야 한다.

## 정리

- `MERGE`는 `ON` 조건으로 행을 나누어 `WHEN MATCHED`와 `WHEN NOT MATCHED`로 보낸다. 실행계획이 자료 쪽을 바깥에 둔 외부 조인으로 찍히는 것이 그 구조다.
- `DELETE`는 독립된 절이 아니라 `WHEN MATCHED` 안에 붙고, **갱신된 뒤의 값**을 본다.
- `UPDATE`의 `WHERE`에 걸러진 행은 **`DELETE` 판정을 받지 않는다.** 두 조건을 함께 쓸 때 가장 틀리기 쉬운 자리다.
- 한쪽 절만 써도 되며, 그때 처리 건수가 3·2·1로 갈린다.
- 타깃에만 있는 행은 어느 절도 받지 않는다. `MERGE`로는 손댈 수 없다.
- 같은 대상 행을 두 번 맞히면 `ORA-30926`, `ON` 절 컬럼을 갱신하면 `ORA-38104`다.

## 참고 자료

- [Oracle Database SQL Language Reference 19c — MERGE](https://docs.oracle.com/en/database/oracle/oracle-database/19/sqlrf/MERGE.html)
- [Oracle Database SQL Language Reference 19c — UPDATE](https://docs.oracle.com/en/database/oracle/oracle-database/19/sqlrf/UPDATE.html)
- [Oracle Database Data Warehousing Guide 19c — Basic Materialized Views and Refresh](https://docs.oracle.com/en/database/oracle/oracle-database/19/dwhsg/basic-materialized-views.html)
