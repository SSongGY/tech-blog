---
title: "Oracle 19c 옵티마이저 힌트 — 문법과 적용 확인"
date: 2026-12-29
categories: [Database]
subcategory: oracle
track: product
tags: [oracle, optimizer-hint, dbms-xplan, execution-plan, sql]
description: "Oracle 19c에서 힌트를 바르게 쓴 경우와 잘못 쓴 경우를 직접 돌려, DBMS_XPLAN의 힌트 보고서가 각각을 어떻게 적는지 확인했다. 힌트 앞에 설명 글이나 쉼표가 있으면 뒤의 힌트는 오류 표시도 없이 보고서에서 빠졌다."
difficulty: 심화
product: Oracle
product_version: "19c"
feature: optimizer-hint
environment: ["Oracle Database 19c Enterprise Edition 19.3.0.0.0"]
verification: executed
verified: true
topic_id: or-007
---

<!-- related:start -->
> **같은 기능을 다른 환경에서 다룬 글** (`optimizer-hint`)
> - [옵티마이저 힌트를 쓰기 전에 확인할 3가지 — 통계·데이터·스키마](../../sql-basics/2026-10-07-optimizer-hint-three-checks/index.md) — SQLite 3.49.1, Python 3.13.5, Windows 11
> - [Tibero 7 옵티마이저 힌트 — 쓰는 문법과 적용됐는지 확인하는 방법](../../tibero/2026-09-29-tibero7-optimizer-hints/index.md) — Tibero 7
<!-- related:end -->

## 들어가며

이번 글에서는 Oracle 19c에서 옵티마이저 힌트를 쓰는 문법과, 힌트가 실제로 적용됐는지 확인하는 방법을 다룬다.

다음 상황을 가정해 보자. 배치 쿼리가 엉뚱한 인덱스를 타서 `FULL` 힌트를 붙이기로 한다. 나중에 볼 사람을 위해 힌트 주석 안에 `batch tuning`이라는 설명도 같이 적어 배포한다. 다음 날에도 쿼리는 똑같이 느리다. 오류가 없으니 힌트는 들어갔다고 보고, 다른 힌트를 더 붙여 가며 배포를 반복한다. 한 번 고칠 때마다 배치가 도는 하룻밤을 기다려야 한다. 아래 실습에서 이 힌트는 적용되지 않았다. 원인은 힌트 앞에 적은 설명 두 단어였고, 실행계획을 한 번 출력하면 배포 전에 알 수 있었다.

## 개념

힌트는 옵티마이저(실행계획을 고르는 엔진 구성요소)에 특정 계획을 고르라고 적어 두는 주석이다. SQL Language Reference가 적은 쓰는 규칙은 다섯 가지다.

| 규칙 | 내용 |
|---|---|
| 자리 | `SELECT`·`INSERT`·`UPDATE`·`DELETE`·`MERGE` 바로 뒤 |
| `+`의 위치 | `/*` 또는 `--` 바로 뒤에 공백 없이 붙인다 |
| 개수 | 질의 블록 하나에 힌트 주석 하나. 그 안에 힌트를 공백으로 나눠 여럿 적는다 |
| 테이블 이름 | 문장에 별칭이 있으면 별칭으로 적는다 |
| 스키마 이름 | 문장에 있어도 힌트에는 적지 않는다 |

질의 블록은 `SELECT` 하나가 만드는 단위다. 인라인 뷰나 서브쿼리는 바깥 `SELECT`와 다른 블록이다.

이 규칙을 어겨도 대부분의 힌트는 오류를 내지 않는다. 그래서 19c의 `DBMS_XPLAN`은 계획 아래에 **힌트 보고서(Hint Report)** 를 붙여 어떤 힌트가 쓰였는지 적는다.

## 구조

![힌트 보고서에서 적은 힌트를 찾아 읽는 방법](fig/hint-report-reading.svg)

> **출처**: [Oracle Database 19c SQL Tuning Guide — Influencing the Optimizer with Hints](https://docs.oracle.com/en/database/oracle/oracle-database/19/tgsql/influencing-the-optimizer.html#GUID-C558F7CF-446E-4078-B045-0B3BB026CB3C)의 힌트 보고서 설명. 각 갈래의 원인은 아래 실습에서 확인한 것이고, 묶은 방식은 글쓴이의 분류다.

보고서에 힌트가 아예 없는 왼쪽 갈래가 가장 놓치기 쉽다. 틀렸다는 표시가 없기 때문이다.

## 동작 원리

힌트가 계획에 반영되려면 세 단계를 지나야 한다. 먼저 주석이 힌트로 **읽혀야** 한다. 다음으로 힌트에 적은 이름이 그 질의 블록의 테이블을 **가리켜야** 한다. 마지막으로 옵티마이저가 그 방법을 **쓸 수 있어야** 한다. 보고서의 글자는 어디서 멈췄는지를 알려 준다. `E`는 첫 단계, `N`은 둘째 단계, `U`는 셋째 단계다.

첫 단계에서 틀린 힌트가 나왔을 때 나머지 힌트가 어떻게 되는지는 공식 문서끼리 설명이 다르다. SQL Tuning Guide는 틀린 힌트보다 앞에 적은 것은 반영되고 뒤에 적은 것은 모두 무시된다고 적는다. SQL Language Reference는 같은 주석의 다른 올바른 힌트는 여전히 반영된다고 적는다. 실습 3번에서 이 차이를 직접 돌려 본다.

## 실습 예제

전체 소스: [`code/optimizer_hints.sql`](code/optimizer_hints.sql), 수행 기록: [`code/output.txt`](code/output.txt)

고객 1,000행과 구매 50,000행을 만든다. 고객마다 구매가 50건이고, `status`는 열에 하나가 `CANCEL`이다.

```sql
SET LINESIZE 100
SET PAGESIZE 100
COLUMN plan_line FORMAT A96

CREATE TABLE customer (
  customer_id NUMBER       NOT NULL,
  region      VARCHAR2(10) NOT NULL,
  CONSTRAINT pk_customer PRIMARY KEY (customer_id)
);
CREATE TABLE purchase (
  purchase_id NUMBER       NOT NULL,
  customer_id NUMBER       NOT NULL,
  status      VARCHAR2(10) NOT NULL,
  memo        VARCHAR2(10),
  CONSTRAINT pk_purchase PRIMARY KEY (purchase_id)
);
INSERT INTO customer
SELECT LEVEL, DECODE(MOD(LEVEL, 4), 0, 'SEOUL', 1, 'BUSAN', 2, 'DAEGU', 'JEJU')
  FROM dual CONNECT BY LEVEL <= 1000;
INSERT INTO purchase
SELECT LEVEL, MOD(LEVEL, 1000) + 1, DECODE(MOD(LEVEL, 10), 0, 'CANCEL', 'DONE'), 'M' || LEVEL
  FROM dual CONNECT BY LEVEL <= 50000;
COMMIT;
CREATE INDEX ix_purchase_customer ON purchase (customer_id);
CREATE INDEX ix_purchase_status ON purchase (status);
CREATE INDEX ix_purchase_memo ON purchase (memo);
EXEC DBMS_STATS.GATHER_TABLE_STATS(USER, 'CUSTOMER')
EXEC DBMS_STATS.GATHER_TABLE_STATS(USER, 'PURCHASE')
```

### 1. 적용된 힌트 — 보고서를 켜는 방법

힌트가 없으면 이 조회는 인덱스를 쓴다.

```sql
EXPLAIN PLAN FOR
SELECT memo FROM purchase p WHERE customer_id = 77;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));
```

**실행 결과**

```text
PLAN_LINE
------------------------------------------------------------------------------------------------
Plan hash value: 662393774

--------------------------------------------------------------------
| Id  | Operation                           | Name                 |
--------------------------------------------------------------------
|   0 | SELECT STATEMENT                    |                      |
|   1 |  TABLE ACCESS BY INDEX ROWID BATCHED| PURCHASE             |
|   2 |   INDEX RANGE SCAN                  | IX_PURCHASE_CUSTOMER |
--------------------------------------------------------------------
```

`FULL(p)`를 붙이면 테이블을 전부 읽는 계획으로 바뀌고, 그 아래에 보고서가 붙는다.

```sql
EXPLAIN PLAN FOR
SELECT /*+ FULL(p) */ memo FROM purchase p WHERE customer_id = 77;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));
```

**실행 결과**

```text
PLAN_LINE
------------------------------------------------------------------------------------------------
Plan hash value: 2913724801

--------------------------------------
| Id  | Operation         | Name     |
--------------------------------------
|   0 | SELECT STATEMENT  |          |
|   1 |  TABLE ACCESS FULL| PURCHASE |
--------------------------------------

Hint Report (identified by operation id / Query Block Name / Object Alias):
Total hints for statement: 1
---------------------------------------------------------------------------

   1 -  SEL$1 / P@SEL$1
           -  FULL(p)
```

`-` 앞에 글자가 없으면 쓰였다는 뜻이다. 형식에 `+HINT_REPORT`를 적은 이유가 있다. 기본 형식인 `TYPICAL`은 쓰이지 않은 힌트만 적는다. 같은 문장을 `TYPICAL`로 출력하면 보고서 자체가 나오지 않았다. 그러면 힌트가 적용된 경우와, 힌트로 읽히지도 않은 경우를 보고서로는 구분할 수 없다.

### 2. 이름과 자리가 틀린 힌트

별칭 `p`가 있는데 테이블 이름을 적는다.

```sql
EXPLAIN PLAN FOR
SELECT /*+ FULL(purchase) */ memo FROM purchase p WHERE customer_id = 77;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));
```

**실행 결과**

```text
PLAN_LINE
------------------------------------------------------------------------------------------------
Plan hash value: 662393774

--------------------------------------------------------------------
| Id  | Operation                           | Name                 |
--------------------------------------------------------------------
|   0 | SELECT STATEMENT                    |                      |
|   1 |  TABLE ACCESS BY INDEX ROWID BATCHED| PURCHASE             |
|   2 |   INDEX RANGE SCAN                  | IX_PURCHASE_CUSTOMER |
--------------------------------------------------------------------

Hint Report (identified by operation id / Query Block Name / Object Alias):
Total hints for statement: 1 (N - Unresolved (1))
---------------------------------------------------------------------------

   1 -  SEL$1
         N -  FULL(purchase)
```

계획은 힌트가 없을 때와 같고, `N`이 붙었다. 아래 네 가지도 모두 인덱스를 쓰는 원래 계획이 나왔다. 그런데 이쪽은 **`FULL`이 보고서에 한 줄도 나오지 않았다.**

| 적은 모양 | 틀린 점 | 보고서 |
|---|---|---|
| `SELECT /* +FULL(p) */ memo …` | `+` 앞에 공백 | 없음 |
| `SELECT memo /*+ FULL(p) */ FROM …` | `SELECT` 바로 뒤가 아님 | 없음 |
| `SELECT /*+ FULL(blogdemo.purchase) */ …` | 스키마 이름을 붙임 | 없음 |
| `SELECT /*+ NO_PARALLEL(p) */ /*+ FULL(p) */ …` | 힌트 주석이 둘 | 첫 주석의 `NO_PARALLEL(p)`만 나옴 |

### 3. 틀린 힌트가 같은 주석의 다른 힌트에 주는 영향

`FULL`의 철자를 틀린 `FUL(p)`를 올바른 `FULL(p)` 앞에 둔다.

```sql
EXPLAIN PLAN FOR
SELECT /*+ FUL(p) FULL(p) */ memo FROM purchase p WHERE customer_id = 77;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));
```

**실행 결과**

```text
PLAN_LINE
------------------------------------------------------------------------------------------------
Plan hash value: 662393774

--------------------------------------------------------------------
| Id  | Operation                           | Name                 |
--------------------------------------------------------------------
|   0 | SELECT STATEMENT                    |                      |
|   1 |  TABLE ACCESS BY INDEX ROWID BATCHED| PURCHASE             |
|   2 |   INDEX RANGE SCAN                  | IX_PURCHASE_CUSTOMER |
--------------------------------------------------------------------

Hint Report (identified by operation id / Query Block Name / Object Alias):
Total hints for statement: 1 (E - Syntax error (1))
---------------------------------------------------------------------------

   1 -  SEL$1
         E -  FUL
```

힌트를 둘 적었는데 보고서는 `Total hints`를 1로 세었다. 뒤의 `FULL(p)`는 올바른데도 적용되지 않았고, 집계에도 빠졌다. 순서를 바꿔 `FULL(p) FUL(p)`로 쓰면 합계가 2가 되고 `FULL(p)`는 적용됐다. 여기까지는 SQL Tuning Guide의 설명과 같다.

앞에 놓는 글자를 바꿔 가며 같은 조회를 반복하면 결과가 한 가지로 모이지 않는다.

| 힌트 주석 | `FULL(p)` | 보고서에 나온 것 |
|---|---|---|
| `FUL(p) FULL(p)` | 무시 | `E - FUL` |
| `NO_PARALLEL(p FULL(p)` | 무시 | `E - NO_PARALLEL(p` |
| `INDEX() FULL(p)` | 무시 | `E - INDEX(` |
| `FUL FULL(p)` | **적용** | `E - FUL`, `FULL(p)` |
| `batch FULL(p)` | 무시 | **없음** |
| `tuning FULL(p)` | 무시 | **없음** |
| `for FULL(p)` | 무시 | **없음** |
| `NO_PARALLEL(p), FULL(p)` | 무시 | `U - NO_PARALLEL(p)` |
| `FULL(p) batch tuning` | 적용 | `FULL(p)` |

같은 오타라도 괄호가 없는 `FUL`은 뒤의 힌트를 막지 않았다. 반면 `batch`와 `tuning`은 `E`로도 적히지 않은 채 뒤의 힌트를 막았다. 힌트 사이의 쉼표도 마찬가지다. 어떤 단어가 `E`로 적히고 어떤 단어가 그냥 해석을 멈추게 하는지는 두 문서에서 찾지 못했다. 여기 적은 것은 19.3에서 관찰한 결과다. 다만 막힌 경우는 모두 `FULL(p)`보다 **앞**에 다른 글자가 있었다.

설명은 별도 주석으로 빼면 된다. 다음 문장에서는 `FULL(p)`가 적용됐다.

```sql
EXPLAIN PLAN FOR
SELECT /*+ FULL(p) */ /* batch tuning */ memo FROM purchase p WHERE customer_id = 77;
```

### 4. 문법은 맞지만 쓰이지 않은 힌트

같은 테이블에 전체 읽기와 인덱스를 함께 지시한다.

```sql
EXPLAIN PLAN FOR
SELECT /*+ FULL(p) INDEX(p ix_purchase_status) */ memo FROM purchase p WHERE customer_id = 77;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));
```

**실행 결과**

```text
PLAN_LINE
------------------------------------------------------------------------------------------------
Plan hash value: 662393774

--------------------------------------------------------------------
| Id  | Operation                           | Name                 |
--------------------------------------------------------------------
|   0 | SELECT STATEMENT                    |                      |
|   1 |  TABLE ACCESS BY INDEX ROWID BATCHED| PURCHASE             |
|   2 |   INDEX RANGE SCAN                  | IX_PURCHASE_CUSTOMER |
--------------------------------------------------------------------

Hint Report (identified by operation id / Query Block Name / Object Alias):
Total hints for statement: 2 (U - Unused (2))
---------------------------------------------------------------------------

   1 -  SEL$1 / P@SEL$1
         U -  FULL(p) / hint conflicts with another in sibling query block
         U -  INDEX(p ix_purchase_status) / hint conflicts with another in sibling query block
```

둘 중 하나를 고르지 않고 **둘 다 버렸다.** 계획은 어느 힌트에도 없던 `IX_PURCHASE_CUSTOMER`를 쓴다.

인덱스 힌트 세 가지를 `status = 'DONE'` 조건에 붙여 보면 결과가 갈린다. 힌트가 없으면 옵티마이저는 전체 읽기를 고른다.

| 힌트 | 계획 | 보고서 |
|---|---|---|
| `INDEX(p ix_purchase_cust)` — 없는 이름 | `TABLE ACCESS FULL` | `U`, `index specified in the hint doesn't exist` |
| `INDEX(p ix_purchase_memo)` — `NULL`을 허용하는 컬럼 | `TABLE ACCESS FULL` | `U`, 이유 없음 |
| `INDEX(p ix_purchase_customer)` — `NOT NULL` 컬럼 | `INDEX FULL SCAN` | 적용 |

둘째 줄이 막힌 것은 `NULL` 때문이다. Oracle은 키가 모두 `NULL`인 행을 B-Tree 인덱스에 넣지 않으므로, `memo` 인덱스만 읽으면 행이 빠질 수 있다. `ALTER TABLE purchase MODIFY memo NOT NULL`로 바꾸고 다시 돌리자 같은 힌트가 적용되어 `INDEX FULL SCAN`이 나왔다. 셋째 줄은 반대로 **적용돼서 문제인 경우**다. `status`와 상관없는 인덱스를 처음부터 끝까지 읽은 뒤 테이블까지 찾아가는데, 보고서에는 정상으로 나온다.

### 5. 조인 힌트 — 어느 테이블에 붙이는가

힌트가 없으면 아래 조인은 `CUSTOMER`를 먼저 읽는 해시 조인이다. 중첩 루프로 바꾸려고 먼저 읽는 쪽인 `c`에 `USE_NL`을 붙인다.

```sql
EXPLAIN PLAN FOR
SELECT /*+ LEADING(c) USE_NL(c) */ c.region, p.memo
  FROM customer c JOIN purchase p ON p.customer_id = c.customer_id
 WHERE p.status = 'CANCEL';
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));
```

**실행 결과**

```text
PLAN_LINE
------------------------------------------------------------------------------------------------
Plan hash value: 767791944

---------------------------------------
| Id  | Operation          | Name     |
---------------------------------------
|   0 | SELECT STATEMENT   |          |
|   1 |  HASH JOIN         |          |
|   2 |   TABLE ACCESS FULL| CUSTOMER |
|   3 |   TABLE ACCESS FULL| PURCHASE |
---------------------------------------

Hint Report (identified by operation id / Query Block Name / Object Alias):
Total hints for statement: 2 (U - Unused (1))
---------------------------------------------------------------------------

   1 -  SEL$58A6D7F6
           -  LEADING(c)

   2 -  SEL$58A6D7F6 / C@SEL$1
         U -  USE_NL(c)
```

순서는 지켜졌지만 조인 방법은 바뀌지 않았다. `USE_NL`에는 나중에 읽는 안쪽 테이블을 적어야 한다.

```sql
EXPLAIN PLAN FOR
SELECT /*+ LEADING(c) USE_NL(p) */ c.region, p.memo
  FROM customer c JOIN purchase p ON p.customer_id = c.customer_id
 WHERE p.status = 'CANCEL';
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));
```

**실행 결과**

```text
PLAN_LINE
------------------------------------------------------------------------------------------------
Plan hash value: 1233616219

-------------------------------------------------------------
| Id  | Operation                    | Name                 |
-------------------------------------------------------------
|   0 | SELECT STATEMENT             |                      |
|   1 |  NESTED LOOPS                |                      |
|   2 |   NESTED LOOPS               |                      |
|   3 |    TABLE ACCESS FULL         | CUSTOMER             |
|   4 |    INDEX RANGE SCAN          | IX_PURCHASE_CUSTOMER |
|   5 |   TABLE ACCESS BY INDEX ROWID| PURCHASE             |
-------------------------------------------------------------

Hint Report (identified by operation id / Query Block Name / Object Alias):
Total hints for statement: 2
---------------------------------------------------------------------------

   1 -  SEL$58A6D7F6
           -  LEADING(c)

   4 -  SEL$58A6D7F6 / P@SEL$1
           -  USE_NL(p)
```

순서 힌트끼리 부딪히는 경우도 돌려 봤다. `LEADING(c) LEADING(p)`는 둘 다 `U`가 됐다. `ORDERED LEADING(p)`는 `ORDERED`만 쓰이고 `LEADING(p)`에는 `hint overridden by another in parent query block`이 붙었다.

### 6. 인라인 뷰 안쪽 테이블을 가리키기

바깥 `SELECT`에 적은 `FULL(p)`는 뷰 안의 `p`를 찾지 못해 `N`이 됐다. 안쪽 블록에 `QB_NAME`으로 이름을 주고 `@이름`으로 가리키면 적용된다.

```sql
EXPLAIN PLAN FOR
SELECT /*+ FULL(@target p) */ v.memo
  FROM (SELECT /*+ QB_NAME(target) */ p.memo FROM purchase p WHERE p.customer_id = 77) v;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +ALIAS +HINT_REPORT'));
```

**실행 결과**

```text
PLAN_LINE
------------------------------------------------------------------------------------------------
Plan hash value: 2913724801

--------------------------------------
| Id  | Operation         | Name     |
--------------------------------------
|   0 | SELECT STATEMENT  |          |
|   1 |  TABLE ACCESS FULL| PURCHASE |
--------------------------------------

Query Block Name / Object Alias (identified by operation id):
-------------------------------------------------------------

   1 - SEL$E8333E8B / P@TARGET

Hint Report (identified by operation id / Query Block Name / Object Alias):
Total hints for statement: 2
---------------------------------------------------------------------------

   1 -  SEL$E8333E8B
           -  QB_NAME(target)

   1 -  SEL$E8333E8B / P@TARGET
           -  FULL(@target p)
```

뷰 별칭을 앞에 붙인 `FULL(v.p)`도 적용됐다. 형식에 `+ALIAS`를 넣으면 힌트에 쓸 블록 이름과 별칭이 계획에 같이 나온다.

### 7. 힌트를 통째로 끄는 파라미터

문법과 이름이 다 맞아도 세션이나 인스턴스 설정에 막힐 수 있다.

```sql
ALTER SESSION SET optimizer_ignore_hints = TRUE;
EXPLAIN PLAN FOR
SELECT /*+ FULL(p) */ memo FROM purchase p WHERE customer_id = 77;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));
ALTER SESSION SET optimizer_ignore_hints = FALSE;
```

**실행 결과**

```text
Hint Report (identified by operation id / Query Block Name / Object Alias):
Total hints for statement: 1 (U - Unused (1))
---------------------------------------------------------------------------

   1 -  SEL$1 / P@SEL$1
         U -  FULL(p) / rejected by IGNORE_OPTIM_EMBEDDED_HINTS
```

계획은 인덱스를 쓰는 원래 모양이었다(위에서는 보고서 부분만 실었다). 기본값은 `FALSE`다. 이 파라미터는 붙어 있는 힌트가 아직 필요한지 볼 때 쓸모가 있다. SQL을 고치지 않고 힌트 없는 계획을 얻는다.

### 8. 오류를 내는 힌트

`IGNORE_ROW_ON_DUPKEY_INDEX`는 계획이 아니라 결과를 바꾼다. 중복 키인 행을 오류 없이 건너뛴다. 이미 있는 고객 1번을 다시 넣는다.

```sql
INSERT /*+ IGNORE_ROW_ON_DUPKEY_INDEX(customer, pk_customer) */ INTO customer
VALUES (1, 'SEOUL');
INSERT /*+ IGNORE_ROW_ON_DUPKEY_INDEX(customer, pk_customr) */ INTO customer
VALUES (1, 'SEOUL');
```

**실행 결과**

```text
0 rows created.

INSERT /*+ IGNORE_ROW_ON_DUPKEY_INDEX(customer, pk_customr) */ INTO customer
                                                                    *
ERROR at line 1:
ORA-38913: Index specified in the index hint is invalid
```

힌트가 없으면 `ORA-00001`이 나는 문장이다. 인덱스 이름을 틀리면 다른 힌트와 달리 문장이 실패한다.

## 다른 환경에서는

같은 주제를 [Tibero 7에서 다룬 글](../../tibero/2026-09-29-tibero7-optimizer-hints/index.md)과 나란히 둔다. **Oracle 쪽은 이 글에서 19.3으로 돌린 결과이고, Tibero 쪽은 7.2.6 매뉴얼에 적힌 내용이다.** Tibero 쪽은 실행으로 확인한 값이 아니다.

| 항목 | Oracle 19c (19.3, 실행) | Tibero 7 (7.2.6 매뉴얼) |
|---|---|---|
| 문법이 틀린 힌트 | 오류 없음. 보고서에 `E`로 나오거나 아예 빠진다 | 주석으로 처리되고 오류가 없다 |
| 충돌하는 `LEADING` 둘 | 둘 다 `U` | `LEADING`과 `ORDERED`가 모두 무시된다 |
| `ORDERED`와 `LEADING`을 함께 | `ORDERED`만 쓰인다 | `LEADING`이 모두 무시된다 |
| 바깥 테이블에 붙인 조인 방법 힌트 | `USE_NL(c)`가 `U` | 무시될 수 있다 |
| 쓰이지 않은 힌트를 알려 주는 출력 | `DBMS_XPLAN`의 힌트 보고서 | 매뉴얼에서 찾지 못했다. 계획과 `OUTLINE`을 비교한다 |

무시되는 조건은 비슷하고, 무시됐다는 사실을 확인하는 수단이 다르다. 보고서가 없는 환경에서는 힌트를 뺀 계획과 붙인 계획을 나란히 출력해 비교한다.

## 실무에서 주의할 점

- **힌트 주석 안에는 힌트만 적는다.** 설명, 티켓 번호, 쉼표를 앞에 두면 뒤의 힌트가 표시 없이 사라질 수 있다. 설명은 `/* … */`로 따로 적는다.
- **보고서의 `Total hints` 수를 적은 힌트 수와 맞춰 본다.** `E`·`N`·`U`가 없어도 수가 모자라면 읽히지 않은 힌트가 있다. 확인할 때는 `+HINT_REPORT`를 붙인다. `TYPICAL`만으로는 이 경우를 놓친다.
- **힌트를 덧붙이기 전에 있던 힌트를 먼저 확인한다.** `FULL`과 `INDEX`처럼 충돌하면 둘 다 버려져, 고치기 전보다 나쁜 계획이 나올 수 있다.
- **적용됐다는 것과 빨라졌다는 것은 다르다.** 4번의 `INDEX FULL SCAN`은 보고서에 정상으로 나온다. 적용 여부를 본 뒤 실제 수행 시간과 읽은 블록 수를 따로 잰다.
- **인덱스 이름을 바꾸거나 별칭을 고칠 때 힌트도 함께 찾는다.** 둘 다 오류 없이 `U`나 `N`이 된다. 힌트로 이름을 지정한 SQL은 인덱스 변경 작업의 점검 목록에 넣는다.
- **`EXPLAIN PLAN`은 실제 실행이 아니다.** 이미 실행된 SQL의 계획은 `DBMS_XPLAN.DISPLAY_CURSOR`로 본다. 이 함수에는 `V$SQL_PLAN` 같은 뷰의 조회 권한이 필요해서 이 글의 예제 계정으로는 돌리지 않았다.

## 정리

- 힌트는 `SELECT` 등의 키워드 바로 뒤, 주석 하나 안에, 별칭으로 적는다.
- 보고서의 글자는 `E`(문법 오류), `N`(대상을 못 찾음), `U`(쓰이지 않음)이고, 글자가 없으면 쓰인 것이다.
- 틀린 글자가 앞에 있으면 뒤의 올바른 힌트도 대부분 무시됐다. 일반 단어와 쉼표는 `E` 표시조차 남기지 않았다.
- 충돌하는 힌트는 둘 다 버려진다. `USE_NL`은 안쪽 테이블에 적는다.
- 적용 여부는 `DBMS_XPLAN`에 `+HINT_REPORT`를 붙여 확인하고, 적은 힌트 수와 `Total hints`를 맞춰 본다.

## 참고 자료

- [Oracle Database 19c SQL Tuning Guide — Influencing the Optimizer](https://docs.oracle.com/en/database/oracle/oracle-database/19/tgsql/influencing-the-optimizer.html#GUID-C558F7CF-446E-4078-B045-0B3BB026CB3C) — 힌트의 종류와 범위, 힌트 보고서, 무시되는 이유, `TYPICAL`과 `ALL`의 차이
- [Oracle Database 19c SQL Language Reference — Comments](https://docs.oracle.com/en/database/oracle/oracle-database/19/sqlrf/Comments.html#GUID-D316D545-89E2-4D54-977F-FC97815CD62E) — 힌트를 쓰는 규칙, 질의 블록 지정, 힌트별 설명
- [Oracle Database 19c Reference — OPTIMIZER_IGNORE_HINTS](https://docs.oracle.com/en/database/oracle/oracle-database/19/refrn/OPTIMIZER_IGNORE_HINTS.html) — 기본값과 바꿀 수 있는 범위
- [Oracle Database 19c PL/SQL Packages and Types Reference — DBMS_XPLAN](https://docs.oracle.com/en/database/oracle/oracle-database/19/arpls/DBMS_XPLAN.html) — 형식 지정, `DISPLAY_CURSOR`에 필요한 권한
