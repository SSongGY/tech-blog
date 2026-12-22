---
title: "어제 표와 오늘 표 비교하기 — 추가·삭제·변경된 행을 한 질의로 찾는 방법"
date: 2026-12-04
categories: [Database]
subcategory: sql-basics
track: basics
tags: [sql, full-outer-join, except, basics]
description: "어제와 오늘 상품 표를 SQLite 3.49.1로 비교해 추가·삭제·변경·그대로를 한 질의로 갈랐다. <>로 비교하면 NULL이 낀 변경 2건을 놓치고, 타입 없는 표와는 조인과 EXCEPT가 정반대 답을 냈다. 10만 행에서 EXCEPT 결과끼리 조인하면 명령 수가 약 120배로 뛰었다."
difficulty: 중급
feature: snapshot-diff
environment: ["SQLite 3.49.1", "Python 3.13.5"]
verification: executed
verified: true
topic_id: db-142
---

## 들어가며

이번 글에서는 같은 표의 어제 내용과 오늘 내용을 비교해 새로 생긴 행, 없어진 행, 값이 바뀐 행을 찾는 SQL을 다룬다.

다음 상황을 가정해 보자. 쇼핑몰 상품표를 매일 밤 통째로 복사해 두고 있는데, 가격 담당자가 "어제와 비교해 무엇이
새로 생겼고, 무엇이 없어졌고, 무엇의 값이 바뀌었는지" 알려 달라고 한다. 보통은 두 파일을 엑셀에
나란히 붙여 놓고 VLOOKUP을 걸거나, 상품 번호마다 두 표를 따로 조회해 눈으로 맞춘다. 상품이 5천 개면 5천 번
조회하고, 값이 NULL인 칸은 수식이 에러를 내서 따로 걸러야 한다. 두 표가 이미 DB에 있다면 질의 하나로 끝난다.

## 개념

**스냅샷**(snapshot)은 어느 시점의 표 내용을 그대로 복사해 둔 것이다. 두 스냅샷을 **기본키**(행 하나를
가리키는 열)로 맞대면 행마다 네 상태 중 하나가 된다.

| 상태 | 조건 |
|---|---|
| `added` | 오늘 스냅샷에만 키가 있다 |
| `deleted` | 어제 스냅샷에만 키가 있다 |
| `changed` | 양쪽에 키가 있고 다른 열 값이 하나라도 다르다 |
| `same` | 양쪽에 키가 있고 모든 열 값이 같다 |

양쪽 표의 행을 짝이 없어도 모두 남기는 조인이 **FULL OUTER JOIN**이다. SQLite는 3.39.0부터 이 문법을 받는다.
값을 비교할 때는 `<>` 대신 `IS NOT`을 쓴다. `IS NOT`은 `!=`와 같지만 피연산자에 NULL이 있을 때가 다르다.
NULL과 NULL은 같다고, NULL과 값은 다르다고 판정한다.

## 구조

![기본키로 맞대 네 가지 상태로 가르는 과정](fig/snapshot-diff-states.svg)

> **출처**: [SQLite — SELECT: Compound Select Statements](https://www.sqlite.org/lang_select.html#compound) (EXCEPT와 NULL의 같음 판정), [SQLite — SQL Language Expressions](https://www.sqlite.org/lang_expr.html) (IS·IS NOT 연산자), 행 값은 이 글의 실습 데이터

주황 칸이 어제와 오늘 값이 다른 칸이다. 3번은 재고가 NULL에서 30으로, 5번은 8에서 NULL로 바뀌었다.
빨간 4번은 오늘 없고, 초록 6번은 어제 없다.

## 동작 원리

**① FULL OUTER JOIN 한 번.** 조인 결과에서 어느 쪽 키가 NULL인지로 추가·삭제를 가리고, 양쪽 키가 다 있으면
열마다 `IS NOT`으로 비교한다.

```sql
SELECT COALESCE(c.product_id, p.product_id) AS product_id,
       CASE
           WHEN p.product_id IS NULL THEN 'added'
           WHEN c.product_id IS NULL THEN 'deleted'
           WHEN p.name  IS NOT c.name
             OR p.price IS NOT c.price
             OR p.stock IS NOT c.stock THEN 'changed'
           ELSE 'same'
       END AS diff_state
FROM product_prev AS p
FULL OUTER JOIN product_curr AS c ON c.product_id = p.product_id
ORDER BY 1;
```

**② EXCEPT 두 방향.** `오늘 EXCEPT 어제`는 오늘에만 있는 내용의 행(추가 + 변경 후 값)을, `어제 EXCEPT 오늘`은
어제에만 있는 내용의 행(삭제 + 변경 전 값)을 남긴다. 두 결과에 같은 키가 있으면 변경, 한쪽에만 있으면 추가나
삭제다. SQLite 문서는 집합 연산이 중복 행을 가릴 때 NULL을 다른 NULL과 같은 값으로 친다고 적는다. 그래서
`IS NOT`을 따로 쓰지 않아도 NULL이 낀 변경을 잡는다. 대신 그대로인 행은 결과에 나오지 않는다.

FULL OUTER JOIN이 없는 3.39 미만에서는 `LEFT JOIN`으로 삭제·변경·그대로를 내고, 오늘에만 있는 키를
`NOT EXISTS`로 찾아 `UNION ALL`로 붙인다(실습 [4]).

## 실습 예제

전체 소스: [`code/`](code/) · 실행 기록: [`code/output.txt`](code/output.txt)

두 표는 `product_id`(기본키), `name`, `price`, `stock`(재고, NULL 허용) 네 열이고 각각 5행이다. 컬럼 정의와 행은
`output.txt` 앞부분에 있다.

```text
[1] FULL OUTER JOIN + IS NOT
    ('product_id', 'diff_state')
    (1, 'same')
    (2, 'changed')
    (3, 'changed')
    (4, 'deleted')
    (5, 'changed')
    (6, 'added')

[2] 같은 질의를 <> 로 쓰면
>> SELECT COALESCE(c.product_id, p.product_id) AS product_id,
>>        CASE
>>            WHEN p.product_id IS NULL THEN 'added'
>>            WHEN c.product_id IS NULL THEN 'deleted'
>>            WHEN p.name  <> c.name
>>              OR p.price <> c.price
>>              OR p.stock <> c.stock THEN 'changed'
>>            ELSE 'same'
>>        END AS diff_state
>> FROM product_prev AS p
>> FULL OUTER JOIN product_curr AS c ON c.product_id = p.product_id
>> ORDER BY 1
    ('product_id', 'diff_state')
    (1, 'same')
    (2, 'changed')
    (3, 'same')
    (4, 'deleted')
    (5, 'same')
    (6, 'added')
```

[2]에서 3번과 5번이 `same`이 됐다. `NULL <> 30`의 결과는 참도 거짓도 아닌
NULL이고, `CASE`는 NULL을 참으로 보지 않으므로 `ELSE 'same'`으로 떨어진다. 에러가 나지 않으니 결과만 보고는
알아채기 어렵다.

```text
[5] 세 방법 비교 (EXCEPT 는 same 을 내지 않으므로 same 을 빼고 비교)
    [1] == [4] : True
    [1] - same == [3] : True
```

## 실무에서 주의할 점

**① 타입이 다른 표끼리는 조인과 EXCEPT가 정반대로 답한다.** CSV를 타입 없이 받아 모든 값이 TEXT로 들어간
`product_csv`를 만들고, 내용이 같은 `product_prev`와 비교했다.

```text
[6-1] product_prev 와 product_csv 를 조인 + IS NOT 으로 비교
    ('1', 'same') ... ('5', 'same')
[6-2] 같은 두 표를 EXCEPT 로 비교
    (1, 'deleted') ... (5, 'deleted')
    ('1', 'added') ... ('5', 'added')
```

조인은 5행 전부 `same`, EXCEPT는 5행 삭제와 5행 추가라고 답했다. 비교 연산자는 한쪽이 INTEGER 친화도
(열이 선호하는 저장 타입)이고 다른 쪽이 친화도가 없으면 그쪽에 NUMERIC 친화도를 입혀 `'1200'`을 1200으로
바꿔 비교한다. 집합 연산은 행을 비교할 때 친화도를 적용하지 않으므로 `1200`과 `'1200'`이 다른 값이다.
적재 단계에서 타입을 맞추고, 두 방법 중 하나만 쓰기보다 `typeof()`로 먼저 확인한다.

**② `SELECT *`로 EXCEPT 하면 매번 바뀌는 열까지 비교한다.** 두 표에 적재 시각 `loaded_at` 열을 붙이고
돌리자 [7-1]에서 1번까지 `changed`가 됐다. 비교할 열을 이름으로 적은 [7-2]는 원래 결과로 돌아왔다.
적재 시각·수정자처럼 내용과 무관한 열은 비교 목록에서 뺀다. 조인 방식도 같은 이유로 열을 직접 적는다.

**③ EXCEPT 결과끼리 조인하면 행 수 제곱으로 비싸진다.** 어제 N행 중 5%를 고치고, 5%를 지우고, 5%를 새로
넣은 표로 VDBE 명령 수(SQLite 가상 머신이 수행한 명령 개수)를 셌다.

```text
[8-4] VDBE 명령 수 — 어제 N 행, 5% 변경·5% 삭제·5% 추가 (시드 고정)
           N     FULL JOIN        EXCEPT      EXCEPT+키    LEFT+UNION  같음
```

```text
>> SELECT COALESCE(c.product_id, p.product_id) AS product_id,
>>        CASE
>>            WHEN p.product_id IS NULL THEN 'added'
>>            WHEN c.product_id IS NULL THEN 'deleted'
>>            WHEN p.name  IS NOT c.name
>>              OR p.price IS NOT c.price
>>              OR p.stock IS NOT c.stock THEN 'changed'
>>            ELSE 'same'
>>        END AS diff_state
>> FROM product_prev AS p
>> FULL OUTER JOIN product_curr AS c ON c.product_id = p.product_id
>> ORDER BY 1
>> WITH new_side AS (
>>     SELECT * FROM product_curr EXCEPT SELECT * FROM product_prev
>> ),
>> old_side AS (
>>     SELECT * FROM product_prev EXCEPT SELECT * FROM product_curr
>> )
>> SELECT COALESCE(n.product_id, o.product_id) AS product_id,
>>        CASE
>>            WHEN o.product_id IS NULL THEN 'added'
>>            WHEN n.product_id IS NULL THEN 'deleted'
>>            ELSE 'changed'
>>        END AS diff_state
>> FROM new_side AS n
>> FULL OUTER JOIN old_side AS o ON o.product_id = n.product_id
>> ORDER BY 1
>> WITH diff_key AS (
>>     SELECT product_id FROM (
>>         SELECT * FROM product_curr EXCEPT SELECT * FROM product_prev
>>     )
>>     UNION
>>     SELECT product_id FROM (
>>         SELECT * FROM product_prev EXCEPT SELECT * FROM product_curr
>>     )
>> )
>> SELECT k.product_id,
>>        CASE
>>            WHEN NOT EXISTS (SELECT 1 FROM product_prev AS p
>>                             WHERE p.product_id = k.product_id) THEN 'added'
>>            WHEN NOT EXISTS (SELECT 1 FROM product_curr AS c
>>                             WHERE c.product_id = k.product_id) THEN 'deleted'
>>            ELSE 'changed'
>>        END AS diff_state
>> FROM diff_key AS k
>> ORDER BY 1
>> SELECT p.product_id,
>>        CASE
>>            WHEN c.product_id IS NULL THEN 'deleted'
>>            WHEN p.name  IS NOT c.name
>>              OR p.price IS NOT c.price
>>              OR p.stock IS NOT c.stock THEN 'changed'
>>            ELSE 'same'
>>        END AS diff_state
>> FROM product_prev AS p
>> LEFT JOIN product_curr AS c ON c.product_id = p.product_id
>> UNION ALL
>> SELECT c.product_id, 'added'
>> FROM product_curr AS c
>> WHERE NOT EXISTS (
>>     SELECT 1 FROM product_prev AS p WHERE p.product_id = c.product_id
>> )
>> ORDER BY 1
       1,000        41,169        77,921        32,555        38,899  True
      10,000       411,939     5,210,432       326,475       389,403  True
     100,000     4,121,715   496,350,827     3,265,802     3,897,283  True
```

EXCEPT 방식만 행이 10배 늘 때 명령 수가 약 95배 늘었다. 실행계획에 이유가 있다.

```text
[8-2] 실행계획 — EXCEPT 두 방향 (끝부분)
>> EXPLAIN QUERY PLAN
>> WITH new_side AS (
>>     SELECT * FROM product_curr EXCEPT SELECT * FROM product_prev
>> ),
>> old_side AS (
>>     SELECT * FROM product_prev EXCEPT SELECT * FROM product_curr
>> )
>> SELECT COALESCE(n.product_id, o.product_id) AS product_id,
>>        CASE
>>            WHEN o.product_id IS NULL THEN 'added'
>>            WHEN n.product_id IS NULL THEN 'deleted'
>>            ELSE 'changed'
>>        END AS diff_state
>> FROM new_side AS n
>> FULL OUTER JOIN old_side AS o ON o.product_id = n.product_id
>> ORDER BY 1
    |--SCAN n
    |--SCAN o LEFT-JOIN
    |--RIGHT-JOIN old_side
    |  `--SCAN o
```

EXCEPT 자체는 임시 B-Tree(질의 동안만 값을 정렬해 담아 두는 트리 구조)로 처리되지만, 그 결과를 담은 `new_side`·`old_side`에는 인덱스가 없다. `SCAN o
LEFT-JOIN`은 `new_side` 한 행마다 `old_side`를 처음부터 훑는다는 뜻이다. 바뀐 행이 1만 개씩이면 1억 번
비교한다. 바뀐 키만 `UNION`으로 모은 뒤 원래 표의 기본키로 `NOT EXISTS`를 확인하면(EXCEPT+키, 전체 질의는
[`code/snapshot_diff.py`](code/snapshot_diff.py)의 `EXCEPT_KEYED_SQL`) 네 방법 중 가장 적은 명령으로 같은 답을 냈다.

## 정리

- 기본키로 맞댄 뒤 키의 유무로 추가·삭제를, 열 값 비교로 변경·그대로를 가른다.
- 값 비교는 `IS NOT`으로 한다. `<>`는 NULL이 낀 변경을 `same`으로 떨어뜨렸다.
- EXCEPT는 NULL을 같은 값으로 치지만 친화도를 적용하지 않는다. TEXT로 받은 표와는 전부 다르다고 답했다.
- 비교 열은 이름으로 적는다. 적재 시각 하나가 모든 행을 `changed`로 만들었다.
- EXCEPT 결과끼리 조인하면 제곱으로 늘었다. 바뀐 키만 모아 기본키로 확인하는 모양이 가장 쌌다.

## 참고 자료

- [SQLite — SELECT: Compound Select Statements](https://www.sqlite.org/lang_select.html#compound) — EXCEPT의 정의, NULL을 같은 값으로 치는 규칙, 친화도를 적용하지 않는다는 문장
- [SQLite — SQL Language Expressions](https://www.sqlite.org/lang_expr.html) — `IS`·`IS NOT` 연산자의 NULL 처리
- [SQLite — Datatypes: Type Conversions Prior To Comparison](https://www.sqlite.org/datatype3.html#type_conversions_prior_to_comparison) — 비교 전에 친화도를 입히는 규칙
- [SQLite — Datatypes: Sorting, Grouping and Compound SELECTs](https://www.sqlite.org/datatype3.html#sorting_grouping_and_compound_selects) — 집합 연산의 비교에는 친화도가 붙지 않는다는 규칙
- [SQLite — EXPLAIN QUERY PLAN](https://www.sqlite.org/eqp.html) — 실행계획 출력 읽는 법
- 같은 저장소: [RIGHT JOIN과 FULL OUTER JOIN](../2026-11-05-right-full-outer-join/index.md), [두 표에서 바뀐 행을 찾을 때 NULL이 든 행이 빠지는 이유 — IS NOT과 IS DISTINCT FROM](../2026-11-12-sql-is-distinct-from-null-safe-compare/index.md), [INTERSECT와 EXCEPT](../2026-10-12-intersect-except-set-operators/index.md), [동적 타입과 친화도](../2026-10-06-sqlite-dynamic-typing-affinity/index.md)
