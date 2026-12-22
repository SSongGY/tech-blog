---
title: "그룹별 최신 N건만 남기고 지우기 — DELETE와 ROW_NUMBER"
date: 2026-12-01
categories: [Database]
subcategory: sql-basics
track: basics
tags: [sql, delete, window-function, basics]
description: "고객마다 최근 주문 3건만 남기는 정리를 ROW_NUMBER 부질의와 상관 COUNT 부질의로 각각 돌렸다. 같은 시각 주문이 경계에 걸리자 두 방법이 지운 건수가 4건과 3건으로 갈렸고, 정렬 키에 order_id를 붙이느냐에 따라 지워지는 행이 바뀌었다. 상관 COUNT는 인덱스가 있어도 고객당 주문이 늘면 ROW_NUMBER보다 비싸졌다. SQLite 3.49.1에서 확인했다."
difficulty: 중급
feature: delete-keep-latest-n
environment: ["SQLite 3.49.1", "Python 3.13.5"]
verification: executed
verified: true
topic_id: db-139
---

## 들어가며

이번 글에서는 사용자나 고객마다 최근 몇 건만 남기고 나머지를 한 문장으로 지우는 방법을 다룬다.

다음 상황을 가정해 보자. 앱의 알림 기록 표를 지우지 않고 쌓아만 두었더니 수백만 행이 됐다. 화면에는 최근 알림만
보이므로 "사용자별 최근 3건만 남기고 지워 달라"는 요청이 온다. 이때 흔히 하는 일은
사용자 목록을 애플리케이션으로 읽어 와 한 명씩 `SELECT ... ORDER BY ... LIMIT 3`로 남길 행을 찾고 나머지를
지우는 반복문이다. 사용자가 10만 명이면 질의가 20만 번 오간다. 같은 일을 `DELETE` 한 문장으로 할 수 있다.
다만 한 문장으로 바꾸는 방법이 둘 있고, **같은 시각에 들어온 행이 경계에 걸리면 둘이 다른 행을 지운다.**

## 개념

**그룹별 최신 N건 남기기**는 그룹(고객) 안에서 행을 최신순으로 줄 세워, 앞에서 N번째까지만 두고 나머지를
지우는 일이다. SQL로 옮기는 방법은 두 가지다.

| 방법 | 무엇을 묻는가 | 지우는 조건 |
|---|---|---|
| A. `ROW_NUMBER` 부질의 | 이 행은 그룹 안에서 몇 번째인가 | 순번 > N |
| B. 상관 `COUNT` 부질의 | 이 행보다 최근인 행이 몇 개인가 | 개수 ≥ N |

`ROW_NUMBER()`는 **창 함수**(window function, 행을 묶지 않고 각 행 옆에 그룹 안의 계산 값을 붙이는 함수)다.
`PARTITION BY`로 나눈 묶음 안에서 `ORDER BY` 순서대로 1, 2, 3을 매긴다. **상관 부질의**(correlated subquery)는
바깥 행의 값을 가져다 쓰는 부질의로, 바깥 행마다 한 번씩 다시 계산된다.

동점이 없으면 두 방법은 같은 행을 지운다. 순번이 4라는 것은 앞에 최근 행이 3개 있다는 뜻이기 때문이다.
갈리는 것은 **같은 시각의 행이 N번째 자리에 걸릴 때**다.

## 구조

![고객 2의 주문 5건을 세 방법으로 판정한 결과](fig/tie-at-boundary.svg)

> **출처**: [SQLite — Window Functions: Built-in Window Functions](https://www.sqlite.org/windowfunctions.html#built_in_window_functions) (`row_number()`는 파티션 안의 행 번호), 판정 결과는 이 글의 실습 [2]·[3]·[4]

고객 2의 7번·8번 주문은 둘 다 11-09 13:00이다. 칸 안의 숫자는 A·C에서는 순번, B에서는 "나보다 최근인 주문 수"다.

- **A**는 정렬 키에 `order_id DESC`를 붙였으므로 동점 중 8번이 3번째, 7번이 4번째가 되어 7번을 지운다
- **B**는 "나보다 **늦은**" 주문만 세므로 7번과 8번 모두 앞선 주문이 2개다. 둘 다 남아 고객 2에게 4건이 남는다
- **C**는 동점 순서를 정하지 않았다. 이 환경에서는 7번이 3번째를 받아 8번을 지웠다. A와 정반대 행이다

## 동작 원리

방법 A는 순번을 매기는 `SELECT`를 부질의로 감싸고, 그 결과에서 지울 `order_id`를 골라 `IN`으로 넘긴다.

```sql
DELETE FROM order_log
WHERE order_id IN (
    SELECT order_id FROM (
        SELECT order_id,
               ROW_NUMBER() OVER (PARTITION BY customer_id
                                  ORDER BY ordered_at DESC, order_id DESC) AS rn
        FROM order_log)
    WHERE rn > 3);
```

부질의를 두 겹으로 감싸는 데는 이유가 있다. 창 함수는 `SELECT`의 결과 열과 `ORDER BY`에만 쓸 수 있어서
`DELETE`의 `WHERE`에 `ROW_NUMBER() OVER (...) > 3`을 바로 쓰면 에러가 난다(실습 [5]).
순번을 먼저 결과 열로 만든 뒤, 바깥 `SELECT`가 그 열을 조건으로 거른다.

방법 B는 지울 행마다 "같은 고객의, 나보다 늦은 주문"을 센다.

```sql
DELETE FROM order_log AS o
WHERE (SELECT COUNT(*) FROM order_log AS newer
       WHERE newer.customer_id = o.customer_id
         AND newer.ordered_at > o.ordered_at) >= 3;
```

`>`를 쓰므로 같은 시각은 세지 않는다. 동점끼리는 서로를 "더 최근"으로 치지 않아서 둘 다 살아남는다.
`>=`로 바꾸면 반대로 동점끼리 서로를 세어 둘 다 지워질 수 있다. 어느 쪽이든 **동점을 하나로 가르지는 못한다.**
B로 정확히 N건을 남기려면 `OR (newer.ordered_at = o.ordered_at AND newer.order_id > o.order_id)`처럼
고유한 열로 동점을 가르는 조건을 더 붙여야 한다. 그러면 질의가 A와 같은 일을 더 길게 하는 셈이 된다.

## 실습 예제

전체 소스: [`code/`](code/) · 실행 기록: [`code/output.txt`](code/output.txt)

```text
[order_log]  12행
  order_id | customer_id | ordered_at       | amount
  ---------+-------------+------------------+-------
         1 |           1 | 2026-11-01 09:00 |  12000
         2 |           1 | 2026-11-05 10:30 |   8000
         3 |           1 | 2026-11-12 14:00 |  23000
         4 |           1 | 2026-11-20 11:15 |   5000
         5 |           1 | 2026-11-28 19:40 |  17000
         6 |           2 | 2026-11-02 08:10 |   9000
         7 |           2 | 2026-11-09 13:00 |   4000
         8 |           2 | 2026-11-09 13:00 |   6000
         9 |           2 | 2026-11-18 16:20 |  15000
        10 |           2 | 2026-11-27 21:05 |  11000
        11 |           3 | 2026-11-03 12:00 |   7000
        12 |           3 | 2026-11-25 18:30 |   3000
```

컬럼 정의는 `output.txt` 앞부분에 있다. 고객 1은 평범한 경우, 고객 2는 동점이 경계에 걸린 경우,
고객 3은 3건이 안 돼 지울 것이 없는 경우다.

**지우기 전에 같은 조건으로 `SELECT`부터 한다.** `DELETE`의 조건 부분을 그대로 떼어 `SELECT`로 돌리면
지워질 행이 미리 보인다.

```text
[1] 지우기 전 확인 — 순번이 3보다 큰 행 (최신이 1)
>>     SELECT order_id, customer_id, ordered_at, rn
>>     FROM (
>>     SELECT order_id, customer_id, ordered_at,
>>            ROW_NUMBER() OVER (PARTITION BY customer_id
>>                               ORDER BY ordered_at DESC, order_id DESC) AS rn
>>     FROM order_log
>> )
>>     WHERE rn > 3
>>     ORDER BY customer_id, ordered_at
    ('order_id', 'customer_id', 'ordered_at', 'rn')
    (1, 1, '2026-11-01 09:00', 5)
    (2, 1, '2026-11-05 10:30', 4)
    (6, 2, '2026-11-02 08:10', 5)
    (7, 2, '2026-11-09 13:00', 4)
```

4건이다. 이제 두 방법으로 지우고 고객별로 남은 행을 센다. 예제는 매번 트랜잭션 안에서 지우고 되돌리므로
두 방법이 같은 데이터에서 출발한다.

```text
[2] 방법 A — ROW_NUMBER 부질의로 지운다
>> SELECT customer_id, COUNT(*) AS kept, GROUP_CONCAT(order_id) AS kept_ids
>> FROM (SELECT * FROM order_log ORDER BY customer_id, order_id)
>> GROUP BY customer_id
    지운 행 4건
    (1, 3, '3,4,5')
    (2, 3, '8,9,10')
    (3, 2, '11,12')

[3] 방법 B — 상관 COUNT 부질의로 지운다
    지운 행 3건
    (1, 3, '3,4,5')
    (2, 4, '7,8,9,10')
    (3, 2, '11,12')
```

A는 미리 본 4건을 그대로 지웠다. B는 3건만 지웠고 고객 2에게 7·8·9·10 네 건이 남았다.
에러도 경고도 없다. 남은 건수를 세어 보지 않으면 모른다.

동점 순서를 정하지 않은 C를 넣는 순서와 인덱스를 바꿔 가며 돌렸다.

```text
[4] 동점 순서를 정하지 않으면 — 넣는 순서와 인덱스만 바꿔 본다
>> SELECT customer_id, COUNT(*) AS kept, GROUP_CONCAT(order_id) AS kept_ids
>> FROM (SELECT * FROM order_log ORDER BY customer_id, order_id)
>> GROUP BY customer_id
    오름차순으로 넣음 · 인덱스 없음                          고객 2 남은 주문: 7,9,10
>> CREATE INDEX ix ON order_log (customer_id, ordered_at)
    오름차순으로 넣음 · (customer_id, ordered_at)       고객 2 남은 주문: 7,9,10
>> CREATE INDEX ix ON order_log (customer_id, ordered_at DESC)
    오름차순으로 넣음 · (customer_id, ordered_at DESC)  고객 2 남은 주문: 7,9,10
    내림차순으로 넣음 · 인덱스 없음                          고객 2 남은 주문: 7,9,10
    내림차순으로 넣음 · (customer_id, ordered_at)       고객 2 남은 주문: 7,9,10
    내림차순으로 넣음 · (customer_id, ordered_at DESC)  고객 2 남은 주문: 7,9,10
```

예상과 달리 여섯 경우 모두 결과가 같았다. 이 표는 `order_id`가 `INTEGER PRIMARY KEY`라 곧 rowid(SQLite가 행마다
붙이는 정수 키)이므로, 넣는 순서를 바꿔도 저장 순서가 rowid 순으로 같아진다. 이 환경에서는 동점 중 rowid가
작은 7번이 앞 순번을 받았다. 그러나 창 정의의 `ORDER BY`가 동점 사이 순서를 정하지 않은 이상 이것은 관찰일 뿐,
기대도 되는 규칙이 아니다. 더 중요한 것은 **C가 A와 정반대 행(8번)을 지웠다는 점**이다. 두 질의 모두 "최신 3건을
남긴다"를 옮긴 것인데, 정렬 키 한 칸 차이로 지워지는 주문이 바뀐다.

## 실무에서 주의할 점

**① `DELETE ... ORDER BY ... LIMIT`은 기본 빌드에서 문법 에러다.**

```text
ENABLE_UPDATE_DELETE_LIMIT 컴파일 옵션: False
[6-1] DELETE ... ORDER BY ... LIMIT
>> DELETE FROM order_log ORDER BY ordered_at LIMIT 2
    OperationalError: near "ORDER": syntax error
[6-2] 같은 일을 부질의로 — rowid IN (SELECT ... ORDER BY ... LIMIT)
    성공
```

SQLite 문서는 `SQLITE_ENABLE_UPDATE_DELETE_LIMIT` 옵션으로 컴파일했을 때만 이 문법을 받는다고 적는다.
파이썬에 들어 있는 SQLite는 이 옵션 없이 빌드되어 있었다. 옵션이 있어도 이 문법은 **표 전체에서** N건을 고르므로
그룹별로 남기는 일에는 맞지 않는다. 지울 키를 부질의로 고르는 [6-2]의 형태가 어디서나 돈다.

**② 상관 `COUNT`는 인덱스가 있어도 그룹이 커지면 비싸진다.** 두 방법의 실행계획이다.

```text
[7-1] 실행계획 — 방법 A (ROW_NUMBER)
    QUERY PLAN
    |--SEARCH order_log USING INTEGER PRIMARY KEY (rowid=?)
    `--LIST SUBQUERY 2
       |--CO-ROUTINE (subquery-1)
       |  |--CO-ROUTINE (subquery-3)
       |  |  |--SCAN order_log
       |  |  `--USE TEMP B-TREE FOR ORDER BY
       |  `--SCAN (subquery-3)
       |--SCAN (subquery-1)
       `--CREATE BLOOM FILTER
[7-2] 실행계획 — 방법 B (상관 COUNT), (customer_id, ordered_at) 인덱스 있음
    QUERY PLAN
    |--SCAN o
    `--CORRELATED SCALAR SUBQUERY 1
       `--SEARCH newer USING COVERING INDEX order_log_customer_time (customer_id=? AND ordered_at>?)
```

A는 표를 한 번 훑어 정렬하고(`USE TEMP B-TREE FOR ORDER BY`), 지울 키 목록을 만든 뒤 기본키로 찾아 지운다.
B는 행마다 인덱스로 "같은 고객의 나보다 늦은 주문"을 찾아 센다. 찾는 것은 빠르지만 **세는 건수가 행마다 다르다.**
가장 오래된 주문은 그 고객의 나머지 주문을 전부 센다. 고객 50명으로 고객당 주문을 늘리며 VDBE 명령 수(SQLite
가상 머신이 수행한 명령 개수)를 셌다.

```text
[7-3] VDBE 명령 수 — 고객 50명, 최근 3건만 남긴다 (시드 고정)
        고객당 주문     전체 행     지운 행  A: ROW_NUMBER    B: COUNT(인덱스)     B: COUNT(인덱스 없음)
>> CREATE INDEX order_log_customer_time ON order_log (customer_id, ordered_at)
            10      500      350         33,147           18,260               41,360  지운 건수 같음=True
            40    2,000    1,850        138,147          167,478              498,079  지운 건수 같음=True
           160    8,000    7,850        558,147        2,114,355          260,619,114  지운 건수 같음=True
```

고객당 10건일 때는 B가 A보다 쌌다. 고객당 주문이 4배씩 늘 때 A는 약 4배씩 늘었지만, 인덱스를 탄 B는 약 9배,
12.6배로 늘어 160건에서 A의 약 3.8배가 됐다. 인덱스가 없으면 B는 행마다 표 전체를 훑으므로 8,000행에서 A의
약 467배였다. 이 데이터에는 동점이 없어 지운 건수는 세 경우 모두 같았다. 오래 쌓인 표를 처음 정리할 때가 바로
그룹이 큰 경우이므로, 첫 정리는 A로 한다.

**③ 한 번에 다 지우면 쓰기 잠금이 그만큼 길어진다.** SQLite는 쓰기 트랜잭션이 하나만 돌 수 있으므로, 수백만 행을
한 문장으로 지우는 동안 다른 쓰기는 기다린다. 실무에서는 [6-2]의 형태에 `LIMIT`을 걸어 몇천 건씩 나눠 지우고
그때마다 커밋한다. 이때도 지울 키는 A의 순번 질의로 고른다. 나눠 지우는 동안 새 주문이 들어오면 순번이
바뀌지만, 순번은 매번 새로 매기므로 남는 것은 그 시점의 최신 3건이다.

**④ 지운 건수를 미리 본 건수와 맞춰 본다.** 파이썬에서는 `cursor.rowcount`, SQL에서는 `changes()`가 마지막
`DELETE`가 지운 행 수를 준다. [1]에서 본 4건과 [3]의 3건처럼 어긋나면 커밋하지 말고 되돌린다. 미리 보기와 실제
지우기에 **같은 순번 질의를 쓰는** 것이 이 확인을 의미 있게 만든다. 미리 보기는 A로 하고 지우기는 B로 하면
어긋남이 생겨도 어느 쪽이 맞는지 알 수 없다.

## 정리

- 그룹별 최신 N건 남기기는 `ROW_NUMBER()`로 순번을 매긴 부질의에서 순번 > N인 키를 골라 `IN`으로 지운다.
- 창 함수는 `DELETE`의 `WHERE`에 바로 쓸 수 없어(`misuse of window function`) 부질의로 감싼다.
- 상관 `COUNT`(나보다 늦은 행 ≥ N) 방식은 동점이 경계에 걸리면 N건보다 많이 남겼다. `ROW_NUMBER`도 정렬 키에 고유한 열이 없으면 동점 중 무엇을 지울지 질의가 정하지 않는다.
- `DELETE ... ORDER BY ... LIMIT`은 파이썬 내장 SQLite에서 문법 에러였고, 그룹별 정리에는 어차피 맞지 않는다.
- 상관 `COUNT`는 인덱스가 있어도 그룹이 커지면 `ROW_NUMBER`보다 비쌌다(고객당 160건에서 약 3.8배).

## 참고 자료

- [SQLite — Window Functions: Introduction](https://www.sqlite.org/windowfunctions.html#introduction_to_window_functions) — 창 함수는 `SELECT`의 결과 열과 `ORDER BY`에만 쓸 수 있다
- [SQLite — Window Functions: Built-in Window Functions](https://www.sqlite.org/windowfunctions.html#built_in_window_functions) — `row_number()`의 정의
- [SQLite — DELETE: Optional LIMIT and ORDER BY clauses](https://www.sqlite.org/lang_delete.html#optional_limit_and_order_by_clauses) — `SQLITE_ENABLE_UPDATE_DELETE_LIMIT`로 컴파일했을 때만 쓸 수 있는 문법
- [SQLite — Core Functions: changes()](https://www.sqlite.org/lang_corefunc.html#changes) — 마지막 `INSERT`·`UPDATE`·`DELETE`가 바꾼 행 수
- 같은 저장소: [중복 행 찾기와 지우기](../2026-10-13-sql-find-delete-duplicate-rows/index.md)(묶음마다 한 행만 남기는 경우), [DELETE JOIN이 없는 SQLite에서 다른 표를 기준으로 행을 지우는 방법 — IN과 EXISTS](../2026-11-11-delete-using-other-table/index.md), [ROW_NUMBER로 그룹별 상위 N개 고르기](../2026-10-03-window-function-row-number-top-per-group/index.md)
