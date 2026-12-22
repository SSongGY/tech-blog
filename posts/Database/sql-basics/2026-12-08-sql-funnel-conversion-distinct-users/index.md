---
title: "퍼널 전환율 구하기 — 조회·장바구니·구매를 클릭 수가 아니라 사람 수로 세는 법"
date: 2026-12-08
categories: [Database]
subcategory: sql-basics
track: basics
tags: [sql, group-by, case, funnel]
description: "조회→장바구니→구매 이벤트 19행을 SQLite 3.49.1로 세 가지 방법으로 셌다. COUNT(*)는 9·5·5, COUNT(DISTINCT)는 7·5·4, 사용자당 한 줄로 접어 순서까지 따지면 7·4·2였다. 정수 나눗셈은 전환율을 0으로 만들었고, CASE에 ELSE 0을 붙이면 COUNT(DISTINCT)가 하나 더 셌다."
difficulty: 입문
environment: ["SQLite 3.49.1", "Python 3.13.5"]
verification: executed
verified: true
topic_id: db-146
---

## 들어가며

이번 글에서는 상품 조회에서 구매까지 단계마다 몇 명이 남는지, 그 비율을 SQL로 정확히 세는 방법을 다룬다.

다음 상황을 가정해 보자. 쇼핑몰의 지표를 맡은 첫 주에 기획자가 "상품을 본 사람 중 몇 %가 장바구니에 담고, 그중
몇 %가 샀나"를 물어 온다. 로그 표에는 클릭할 때마다 한 줄씩 쌓여 있으니 흔히 `step`별로 `COUNT(*)`를
걸고 두 숫자를 나눈다. 그런데 한 사람이 상품을 세 번 새로 고치면 조회가 3건이 되고, 다음 날 한 번 더 사면
구매가 2건이 된다. 이 글의 데이터에서는 그렇게 나눈 "구매 전환율"이 56%였고, 사람 기준으로 순서까지 따지면
29%였다. 두 배 가까이 부풀려진 숫자를 보고서에 올리지 않으려면 **무엇을 한 명으로 세는지**부터 정해야 한다.

## 개념

**퍼널**(funnel, 깔때기)은 사용자가 거쳐 가는 단계를 순서대로 늘어놓고, 각 단계에 도달한 사람이 앞 단계보다
얼마나 줄어드는지 보는 분석이다. 단계 사이의 비율을 **전환율**이라 한다. 이 글은 `조회(view) → 장바구니(cart)
→ 구매(purchase)` 세 단계를 쓴다.

이벤트 로그는 **한 행이 한 번의 행동**이다. 퍼널이 묻는 것은 **사람**이다. 그래서 행을 그대로 세면 질문과
답의 단위가 어긋난다. 이 단위를 맞추는 도구가 둘이다.

| 도구 | 하는 일 |
|---|---|
| `COUNT(DISTINCT user_id)` | 같은 값을 한 번만 센다. 한 사람이 여러 번 해도 1명 |
| `GROUP BY user_id` + `MIN(CASE WHEN step = '…' THEN occurred_at END)` | 사용자마다 한 줄로 접고, 단계별로 **처음 한 시각**을 칸에 담는다 |

`CASE WHEN 조건 THEN 값 END`는 조건이 맞으면 값을, 아니면 NULL을 돌려준다. `MIN`·`COUNT` 같은 집계 함수는
NULL을 건너뛰므로, "그 단계 행에서만 값을 꺼내 집계한다"는 뜻이 된다.

## 구조

![같은 이벤트 19행을 COUNT(*), COUNT(DISTINCT), 사용자당 1행 접기로 셌을 때 단계별 숫자](fig/funnel-three-counts.svg)

> **출처**: [SQLite — Built-in Aggregate Functions: count(X)](https://www.sqlite.org/lang_aggfunc.html#count) · [SQLite — SQL Language Expressions: The CASE expression](https://www.sqlite.org/lang_expr.html#the_case_expression), 숫자는 이 글의 실습 [1]·[2]·[4] 출력

①은 행을, ②는 사람을, ③은 순서를 지킨 사람을 센다. 단계마다 숫자가 줄어드는 폭이 셋 다 다르다. ①에서는
장바구니와 구매가 같아서 "담은 사람은 전부 샀다"처럼 보인다.

## 동작 원리

**① `COUNT(*)`는 행을 센다.** 2번 사용자가 조회를 세 번 했으니 조회 9건에 그 셋이 다 들어간다.
4번 사용자의 두 번째 구매도 구매 5건에 들어간다.

**② `COUNT(DISTINCT user_id)`는 같은 번호를 한 번만 센다.** SQLite 문서는 인자 하나짜리 집계 함수 앞에
`DISTINCT`를 붙이면 중복 값을 걸러 낸 뒤 집계한다고 적는다. 다만 **단계끼리의 순서는 전혀 보지 않는다.**
"구매한 사람 4명"에는 조회 기록이 아예 없는 5번 사용자도 들어 있다.

**③ 사용자당 한 줄로 접으면 순서를 따질 수 있다.** `GROUP BY user_id`로 묶고 `MIN(CASE …)`로 단계별 첫
시각을 칸 세 개에 담는다. 그 다음은 한 행 안의 비교다. `first_cart > first_view`면 조회 뒤에 장바구니에
담은 것이고, `first_purchase > first_cart`까지 맞으면 순서대로 구매한 것이다. SQLite에서 비교식의 결과는
참이면 1, 거짓이면 0이므로 `SUM`으로 바로 셀 수 있다. 한쪽이 NULL이면 비교 결과가 NULL이고, `SUM`은 그 행을
건너뛴다.

## 실습 예제

전체 소스: [`code/`](code/) · 실행 기록: [`code/output.txt`](code/output.txt)

`event` 표(19행, 사용자 8명)를 쓴다. 2번은 조회를 세 번, 4번은 구매를 두 번 했다. 5번은 구매만 있고,
6번은 장바구니가 조회보다 먼저, 7번은 구매가 장바구니보다 먼저 찍혔다. 표 정의와 앞 12행은 `output.txt`에 있다.

```text
[1] 단계별 COUNT(*) — 이벤트 수
>> SELECT step, COUNT(*) AS events FROM event GROUP BY step ORDER BY CASE step WHEN 'view' THEN 1 WHEN 'cart' THEN 2 ELSE 3 END
    ('step', 'events')
    ('view', 9)
    ('cart', 5)
    ('purchase', 5)

[2] 단계별 COUNT(DISTINCT user_id) — 그 단계를 한 번이라도 한 사람 수
>> SELECT step, COUNT(DISTINCT user_id) AS users,
>>        group_concat(DISTINCT user_id) AS who
>> FROM event GROUP BY step ORDER BY CASE step WHEN 'view' THEN 1 WHEN 'cart' THEN 2 ELSE 3 END
    ('step', 'users', 'who')
    ('view', 7, '1,2,3,4,6,7,8')
    ('cart', 5, '1,2,4,6,7')
    ('purchase', 4, '1,4,5,7')
```

사용자마다 한 줄로 접은 결과다. 없는 단계는 `None`(NULL)으로 남는다.

```text
[3] 사용자별 단계마다 첫 시각 (MIN(CASE ...))
>>     WITH user_first AS (
>>         SELECT user_id,
>>                MIN(CASE WHEN step = 'view'     THEN occurred_at END) AS first_view,
>>                MIN(CASE WHEN step = 'cart'     THEN occurred_at END) AS first_cart,
>>                MIN(CASE WHEN step = 'purchase' THEN occurred_at END) AS first_purchase
>>         FROM event
>>         GROUP BY user_id
>>     )
>> SELECT * FROM user_first ORDER BY user_id
    ('user_id', 'first_view', 'first_cart', 'first_purchase')
    (1, '2026-12-01 09:00', '2026-12-01 09:05', '2026-12-01 09:10')
    (2, '2026-12-01 10:00', '2026-12-01 10:03', None)
    (3, '2026-12-01 11:00', None, None)
    (4, '2026-12-01 12:00', '2026-12-01 12:01', '2026-12-01 12:02')
    (5, None, None, '2026-12-01 13:00')
    (6, '2026-12-01 14:05', '2026-12-01 14:00', None)
    (7, '2026-12-01 15:00', '2026-12-01 15:20', '2026-12-01 15:10')
    (8, '2026-12-01 16:00', None, None)
```

4번의 두 구매 중 첫 번째(`12:02`)만 남았다. 이 표에 순서 조건을 걸어 센 것이 [4]이고, [2]와 갈린 이유를 뽑은 것이 [4-1]이다.

```text
[4] 순서를 지킨 퍼널 — 앞 단계 첫 시각보다 뒤에 일어난 것만
>> WITH user_first AS (
>>     SELECT user_id,
>>            MIN(CASE WHEN step = 'view'     THEN occurred_at END) AS first_view,
>>            MIN(CASE WHEN step = 'cart'     THEN occurred_at END) AS first_cart,
>>            MIN(CASE WHEN step = 'purchase' THEN occurred_at END) AS first_purchase
>>     FROM event
>>     GROUP BY user_id
>> )
>>      , ordered AS (
>>          SELECT user_id,
>>                 first_view IS NOT NULL AS did_view,
>>                 first_view IS NOT NULL AND first_cart > first_view AS did_cart,
>>                 first_view IS NOT NULL AND first_cart > first_view
>>                     AND first_purchase > first_cart AS did_purchase
>>          FROM user_first
>>      )
>>      SELECT SUM(did_view) AS viewed, SUM(did_cart) AS carted,
>>             SUM(did_purchase) AS purchased,
>>             group_concat(CASE WHEN did_purchase THEN user_id END) AS purchased_who
>>      FROM ordered
    ('viewed', 'carted', 'purchased', 'purchased_who')
    (7, 4, 2, '1,4')
```

```text
[4-1] [2] 와 [4] 가 갈린 사람 — 무엇 때문에 빠졌나
>> WITH user_first AS (
>>     SELECT user_id,
>>            MIN(CASE WHEN step = 'view'     THEN occurred_at END) AS first_view,
>>            MIN(CASE WHEN step = 'cart'     THEN occurred_at END) AS first_cart,
>>            MIN(CASE WHEN step = 'purchase' THEN occurred_at END) AS first_purchase
>>     FROM event
>>     GROUP BY user_id
>> )
>>      SELECT user_id, first_view, first_cart, first_purchase,
>>             CASE
>>                 WHEN first_view IS NULL THEN '조회 기록 없음'
>>                 WHEN first_cart IS NOT NULL AND first_cart < first_view
>>                     THEN '장바구니가 조회보다 먼저'
>>                 WHEN first_purchase IS NOT NULL AND first_cart IS NOT NULL
>>                      AND first_purchase < first_cart THEN '구매가 장바구니보다 먼저'
>>             END AS reason
>>      FROM user_first
>>      WHERE first_view IS NULL
>>         OR (first_cart IS NOT NULL AND first_cart < first_view)
>>         OR (first_purchase IS NOT NULL AND first_cart IS NOT NULL
>>             AND first_purchase < first_cart)
>>      ORDER BY user_id
    ('user_id', 'first_view', 'first_cart', 'first_purchase', 'reason')
    (5, None, None, '2026-12-01 13:00', '조회 기록 없음')
    (6, '2026-12-01 14:05', '2026-12-01 14:00', None, '장바구니가 조회보다 먼저')
    (7, '2026-12-01 15:00', '2026-12-01 15:20', '2026-12-01 15:10', '구매가 장바구니보다 먼저')
```

구매자는 4명에서 2명으로 줄었다. 5번과 7번이 빠졌기 때문이다. 장바구니도 6번이 빠져 5명에서 4명이 됐다.

마지막은 비율이다.

```text
[5] 전환율 — 정수끼리 나누면 소수점이 버려진다
>> WITH user_first AS (
>>     SELECT user_id,
>>            MIN(CASE WHEN step = 'view'     THEN occurred_at END) AS first_view,
>>            MIN(CASE WHEN step = 'cart'     THEN occurred_at END) AS first_cart,
>>            MIN(CASE WHEN step = 'purchase' THEN occurred_at END) AS first_purchase
>>     FROM event
>>     GROUP BY user_id
>> )
>>      , counted AS (
>>          SELECT SUM(first_view IS NOT NULL) AS viewed,
>>                 SUM(first_view IS NOT NULL AND first_cart > first_view) AS carted,
>>                 SUM(first_view IS NOT NULL AND first_cart > first_view
>>                     AND first_purchase > first_cart) AS purchased
>>          FROM user_first
>>      )
>>      SELECT carted / viewed AS cart_rate_int,
>>             carted * 1.0 / viewed AS cart_rate_real,
>>             ROUND(100.0 * carted / viewed, 1) AS cart_pct,
>>             ROUND(100.0 * purchased / carted, 1) AS purchase_pct_of_cart,
>>             ROUND(100.0 * purchased / viewed, 1) AS purchase_pct_of_view
>>      FROM counted
    ('cart_rate_int', 'cart_rate_real', 'cart_pct', 'purchase_pct_of_cart', 'purchase_pct_of_view')
    (0, 0.5714285714285714, 57.1, 50.0, 28.6)
```

`carted / viewed`는 4 ÷ 7인데 0이 나왔다. 두 값이 모두 정수라 SQLite가 정수 나눗셈을 하고 소수 부분을 버렸다.
한쪽에 `1.0`이나 `100.0`을 곱하면 실수 나눗셈이 된다. 들어가며의 56%는 ①의 구매 5건 ÷ 조회 9건이고,
29%(28.6)는 순서를 지킨 구매자 2명 ÷ 조회한 사람 7명이다.

## 실무에서 주의할 점

**① 한 줄 피벗(pivot, 행에 있던 값을 열로 펼치는 것)에서 `ELSE 0`을 붙이지 않는다.** 단계별 사람 수를 한 줄에 펼칠 때
`COUNT(DISTINCT CASE WHEN step = 'cart' THEN user_id END)`처럼 쓴다. 습관대로 `ELSE 0`을 붙여 봤다.

```text
[6] 한 줄 피벗 — CASE 에 ELSE 0 을 붙이면 COUNT(DISTINCT) 가 0 도 값으로 센다
>> SELECT COUNT(DISTINCT CASE WHEN step = 'cart' THEN user_id END) AS cart_null,
>>        COUNT(DISTINCT CASE WHEN step = 'cart' THEN user_id ELSE 0 END) AS cart_else0,
>>        COUNT(CASE WHEN step = 'cart' THEN user_id END) AS cart_no_distinct
>> FROM event
    ('cart_null', 'cart_else0', 'cart_no_distinct')
    (5, 6, 5)
```

장바구니가 아닌 행이 전부 0이 되고, `COUNT(DISTINCT)`는 0을 하나의 값으로 세서 6이 됐다. `SUM(CASE … ELSE 0)`과
섞어 쓰다 생기는 실수다. 셋째 칸 `COUNT`(DISTINCT 없음)도 5가 나왔지만, 이 데이터에서 장바구니를 두 번 담은
사람이 없어서 우연히 맞은 것이다.

**② 순서를 어떻게 따질지는 규칙으로 정해 둔다.** 이 글은 "단계별 첫 시각"끼리 비교했다. 그래서 6번이 조회 뒤에
장바구니를 한 번 더 담았더라도, 첫 장바구니가 조회보다 앞서면 빠진다. 반대로 "조회 이후의 장바구니가 하나라도
있으면 인정"하려면 단계별 첫 시각이 아니라 조회 시각을 기준으로 다시 `MIN`을 구해야 한다. 어느 쪽이 맞는지는
업무가 정한다. 5번처럼 앞 단계 기록 없이 뒤 단계만 있는 사람은 로그가 빠졌을 수도 있으니 따로 세어 본다.

**③ 시각 비교는 문자열 비교다.** `occurred_at`을 `'2026-12-01 09:05'` 같은 고정 형식 문자열로 넣었기 때문에
`>`가 시간 순서와 맞았다. `'2026-12-1 9:05'`처럼 자릿수가 들쭉날쭉하면 글자 순서와 시간 순서가 어긋난다.
형식을 하나로 맞추거나 `unixepoch()`처럼 숫자로 바꿔 비교한다.

**④ 큰 로그에서는 인덱스가 집계 방식을 바꾼다.**

```text
[7-1] 실행계획 — 인덱스 없이 단계별 COUNT(DISTINCT)
>> EXPLAIN QUERY PLAN SELECT step, COUNT(DISTINCT user_id) FROM event GROUP BY step
    QUERY PLAN
    |--SCAN event
    |--USE TEMP B-TREE FOR GROUP BY
    `--USE TEMP B-TREE FOR count(DISTINCT)

[7-2] 실행계획 — (step, user_id) 인덱스를 만든 뒤
>> CREATE INDEX ix_event_step_user_id ON event (step, user_id)
    QUERY PLAN
    `--SCAN event USING COVERING INDEX ix_event_step_user_id
```

인덱스가 없으면 묶기와 중복 제거에 임시 B-Tree 두 개를 쓴다. `(step, user_id)` 인덱스가 있으면 이미 그 순서로
정렬돼 있으니 인덱스만 훑고 끝난다. 표를 읽지 않고 인덱스만으로 답하는 것을 **커버링 인덱스**라 한다.

## 정리

- 이벤트 로그의 `COUNT(*)`는 행동 수다. 퍼널은 사람 수를 물으므로 단위를 먼저 맞춘다.
- `COUNT(DISTINCT user_id)`는 사람 수를 주지만 단계 순서는 보지 않는다. 이 데이터에서 9·5·5가 7·5·4가 됐다.
- 순서까지 따지려면 `GROUP BY user_id` + `MIN(CASE …)`로 사용자당 한 줄로 접고 시각을 비교한다. 7·4·2가 됐다.
- 비율은 정수끼리 나누면 0이 될 수 있다. 피벗의 `COUNT(DISTINCT CASE …)`에는 `ELSE 0`을 쓰지 않는다.

## 참고 자료

- [SQLite — Built-in Aggregate Functions: count(X)](https://www.sqlite.org/lang_aggfunc.html#count) — `count(X)`가 NULL이 아닌 값만 세는 것, 인자 하나짜리 집계에 붙는 `DISTINCT`
- [SQLite — SQL Language Expressions: The CASE expression](https://www.sqlite.org/lang_expr.html#the_case_expression) — `ELSE`가 없으면 NULL을 돌려주는 규칙
- [SQLite — Datatypes In SQLite](https://www.sqlite.org/datatype3.html) — 정수·실수 저장 부류
- [SQLite — The SQLite Query Optimizer Overview: Covering Indexes](https://www.sqlite.org/optoverview.html#covering_indexes) — 표를 읽지 않고 인덱스만으로 답하는 경우
- 같은 저장소: [COUNT(*)와 COUNT(컬럼)](../2026-10-02-count-star-vs-column-null/index.md), [CASE WHEN으로 조건부 집계와 피벗](../2026-09-28-case-when-conditional-pivot/index.md), [FILTER 절](../2026-10-17-aggregate-filter-clause/index.md), [날짜·시간 저장과 계산](../2026-10-01-sql-date-time-storage-arithmetic/index.md), [커버링 인덱스](../2026-10-14-covering-index-no-table-lookup/index.md)
