---
title: "누적 고유 고객 수 구하기 — 일별 고객 수를 그냥 더하면 부풀려지는 이유"
date: 2026-12-03
categories: [Database]
subcategory: sql-basics
track: basics
tags: [sql, window-function, distinct, basics]
description: "날짜별 누적 고유 고객 수를 SQLite 3.49.1로 구했다. 날마다의 고유 수를 그냥 더하면 6명이 11명이 되고, COUNT(DISTINCT) OVER는 에러가 난다. 첫 방문 행에만 1을 붙여 누적하면 맞지만, 첫 방문일로 묶으면 신규가 없는 날이 사라지고 비회원 NULL이 한 명으로 세어진다."
difficulty: 입문
feature: running-distinct-count
environment: ["SQLite 3.49.1", "Python 3.13.5"]
verification: executed
verified: true
topic_id: db-141
---

## 들어가며

이번 글에서는 그날까지 한 번이라도 온 서로 다른 고객이 몇 명인지 날짜별로 구하는 방법을 다룬다.

다음 상황을 가정해 보자. 매장 방문 기록을 맡고 있는데 "오늘까지 한 번이라도 온 사람이 몇 명인가"를 날짜별로
그려 달라는 요청을 받는다. 날마다 몇 명이 왔는지는 `GROUP BY` 한 번이면 나오니, 흔히 그 숫자를 엑셀로
옮겨 위에서부터 더해 내려간다. 그런데 어제 온 사람이 오늘 또 오면 두 번 더해진다. 이 글의 예제에서는
실제 고객이 6명인데 그렇게 더한 값은 11이 된다. 그래서 날짜마다 "그날까지의 방문 전체"를 처음부터 다시
세는 질의를 날짜 수만큼 돌리게 되는데, 날짜가 480일이면 같은 표를 480번 훑는다.

## 개념

**누적 고유 수**(running distinct count)는 날짜를 하나씩 넘길 때마다 "그날까지 한 번이라도 나온 서로 다른
값의 개수"다. 날마다 세는 **일별 고유 수**와 다르다. 일별 고유 수는 날마다 처음부터 세므로, 다시 온 고객이
날마다 다시 1로 잡힌다. 그 값을 더하면 같은 고객이 여러 번 들어간다.

| 구하려는 값 | 12-01 | 12-02 | 12-03 | 뜻 |
|---|---|---|---|---|
| 일별 고유 수 | 2 | 2 | 2 | 그날 온 서로 다른 고객 |
| 일별 고유 수를 그냥 더한 값 | 2 | 4 | 6 | 다시 온 고객이 또 세어진다 |
| 누적 고유 수 | 2 | 3 | 3 | 그날까지 온 서로 다른 고객 |

**창 함수**(window function, 행을 묶어 없애지 않고 각 행 옆에 계산 값을 붙이는 함수)의 `SUM(...) OVER
(ORDER BY 날짜)`가 누적 합을 낸다. 그래서 `COUNT(DISTINCT 고객) OVER (ORDER BY 날짜)`라고 쓰고 싶어지지만
SQLite는 이것을 받지 않는다. 대신 **고객이 처음 나온 행에만 1을 붙이고, 그 1을 누적**한다. 처음 나온
행은 고객마다 딱 하나이므로 그 1의 누적 합이 곧 그날까지의 서로 다른 고객 수다.

## 구조

![고객 × 날짜 방문표에서 첫 방문 칸만 세어 누적하는 과정](fig/first-visit-grid.svg)

> **출처**: [SQLite — Window Functions: Aggregate Window Functions](https://www.sqlite.org/windowfunctions.html#aggregate_window_functions) (집계 함수를 `OVER`와 함께 쓰면 프레임 안 행으로 계산), 숫자는 이 글의 실습 [1]·[4]

표의 칸 하나가 고객 한 명의 그날 방문이다. 초록 칸이 그 고객의 첫 방문, 회색 칸이 다시 온 방문이다.
101번은 12-01에 두 번 왔지만 첫 방문은 하루에 한 칸으로 센다. 12-03에는 101·102번이 왔지만 둘 다 아는
고객이라 신규가 0이고, 누적 고유 수는 3에 머문다. 빨간 줄은 회색 칸까지 날마다 다시 센 값을 더한 것이라
12-06에 11이 된다. 초록 줄과의 차이 5는 회색 칸 수와 같다.

## 동작 원리

첫 방문을 표시하는 방법은 둘이다.

**① 고객별 첫 방문일을 먼저 구한다.** `MIN(visit_date)`를 고객별로 묶으면 고객 한 명이 한 줄이 된다.
그 줄을 첫 방문일로 다시 묶어 세면 날짜별 신규 수가 된다.

```sql
WITH first_visit AS (
    SELECT customer_id, MIN(visit_date) AS first_date
    FROM visit
    WHERE customer_id IS NOT NULL
    GROUP BY customer_id
),
visit_day AS (SELECT DISTINCT visit_date FROM visit)
SELECT d.visit_date,
       COUNT(f.customer_id) AS new_customers,
       SUM(COUNT(f.customer_id)) OVER (ORDER BY d.visit_date) AS running_distinct
FROM visit_day AS d
LEFT JOIN first_visit AS f ON f.first_date = d.visit_date
GROUP BY d.visit_date
ORDER BY d.visit_date;
```

`visit_day`는 방문이 있었던 날 목록이다. 여기에 `LEFT JOIN`(왼쪽 표의 행은 짝이 없어도 남기는 조인)을
걸어야 신규가 0인 날도 줄로 남는다. `SUM(COUNT(...)) OVER (...)`는 안쪽 `COUNT`가 날짜별 신규 수,
바깥 `SUM ... OVER`가 그 값을 날짜 순서로 누적한 것이다. 창 함수는 `GROUP BY`가 끝난 뒤에 계산되므로
집계 결과를 다시 누적할 수 있다.

**② 방문 행마다 고객별 순번을 매긴다.** `ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY visit_date)`는
고객별로 방문을 날짜순으로 줄 세워 1, 2, 3을 붙인다. 순번이 1인 행이 첫 방문이다. 표를 줄이지 않고 행마다
`is_first`(첫 방문이면 1, 아니면 0)를 붙인 뒤, 날짜별로 더하고 누적한다. 방문 행이 모든 날짜에 있으므로
빈 날을 채우는 조인이 필요 없다.

## 실습 예제

전체 소스: [`code/`](code/) · 실행 기록: [`code/output.txt`](code/output.txt)

`visit` 표는 `visit_id`(기본키), `visit_date`(방문일), `customer_id`(고객 번호, 비회원이면 NULL) 세
컬럼이고 12행이다. 6일 중 12-05는 방문이 없다. 컬럼 정의와 전체 행은 `output.txt` 앞부분에 있다.

```text
[1] 날짜별 고유 고객 수와, 그 값을 그냥 누적하면
>> SELECT visit_date,
>>        COUNT(DISTINCT customer_id) AS daily_distinct,
>>        SUM(COUNT(DISTINCT customer_id)) OVER (ORDER BY visit_date) AS naive_running
>> FROM visit
>> GROUP BY visit_date
>> ORDER BY visit_date
    ('visit_date', 'daily_distinct', 'naive_running')
    ('2026-12-01', 2, 2)
    ('2026-12-02', 2, 4)
    ('2026-12-03', 2, 6)
    ('2026-12-04', 3, 9)
    ('2026-12-06', 2, 11)

[2] COUNT(DISTINCT customer_id) OVER (ORDER BY visit_date)
>> SELECT visit_date,
>>        COUNT(DISTINCT customer_id) OVER (ORDER BY visit_date) AS running_distinct
>> FROM visit
    OperationalError: DISTINCT is not supported for window functions
```

[1]의 마지막 값 11은 실제 고객 6명의 두 배 가까이 된다. [2]는 질의를 준비하는 단계에서 에러가 났다.
SQLite 3.49.1은 창 함수 안의 `DISTINCT`를 받지 않는다.

```text
[4] 방문이 있었던 날 목록에 LEFT JOIN — 신규 0 인 날도 남긴다
>> WITH first_visit AS (
>>     SELECT customer_id, MIN(visit_date) AS first_date
>>     FROM visit
>>     WHERE customer_id IS NOT NULL
>>     GROUP BY customer_id
>> ),
>> visit_day AS (
>>     SELECT DISTINCT visit_date FROM visit
>> )
>> SELECT d.visit_date,
>>        COUNT(f.customer_id) AS new_customers,
>>        SUM(COUNT(f.customer_id)) OVER (ORDER BY d.visit_date) AS running_distinct
>> FROM visit_day AS d
>> LEFT JOIN first_visit AS f ON f.first_date = d.visit_date
>> GROUP BY d.visit_date
>> ORDER BY d.visit_date
    ('visit_date', 'new_customers', 'running_distinct')
    ('2026-12-01', 2, 2)
    ('2026-12-02', 1, 3)
    ('2026-12-03', 0, 3)
    ('2026-12-04', 2, 5)
    ('2026-12-06', 1, 6)

[6] 날짜마다 상관 부질의로 COUNT(DISTINCT)
    ...
```

```text
>> WITH first_visit AS (
>>     SELECT customer_id, MIN(visit_date) AS first_date
>>     FROM visit
>>     WHERE customer_id IS NOT NULL
>>     GROUP BY customer_id
>> ),
>> visit_day AS (
>>     SELECT DISTINCT visit_date FROM visit
>> )
>> SELECT d.visit_date,
>>        COUNT(f.customer_id) AS new_customers,
>>        SUM(COUNT(f.customer_id)) OVER (ORDER BY d.visit_date) AS running_distinct
>> FROM visit_day AS d
>> LEFT JOIN first_visit AS f ON f.first_date = d.visit_date
>> GROUP BY d.visit_date
>> ORDER BY d.visit_date
>> WITH flagged AS (
>>     SELECT visit_date, customer_id,
>>            CASE WHEN ROW_NUMBER() OVER (
>>                     PARTITION BY customer_id ORDER BY visit_date, visit_id) = 1
>>                 THEN 1 ELSE 0 END AS is_first
>>     FROM visit
>> )
>> SELECT visit_date,
>>        SUM(is_first) AS new_customers,
>>        SUM(SUM(is_first)) OVER (ORDER BY visit_date) AS running_distinct
>> FROM flagged
>> GROUP BY visit_date
>> ORDER BY visit_date
>> SELECT d.visit_date,
>>        (SELECT COUNT(DISTINCT v.customer_id)
>>         FROM visit AS v
>>         WHERE v.visit_date <= d.visit_date) AS running_distinct
>> FROM (SELECT DISTINCT visit_date FROM visit) AS d
>> ORDER BY d.visit_date
    [4]·[5]·[6] 결과 같음: True
```

①(첫 방문일), ②(`ROW_NUMBER`, 실습 [5]), 그리고 날짜마다 그날까지의 방문을 다시 세는 **상관 부질의**
(바깥 행의 값을 받아 행마다 다시 실행되는 부질의, 실습 [6])가 세 줄 모두 같은 값을 냈다.

## 실무에서 주의할 점

**① 첫 방문일로만 묶으면 신규가 없는 날이 사라진다.** `LEFT JOIN` 없이 `first_visit`를 `first_date`로
바로 묶으면 이렇게 나온다.

```text
[3] 첫 방문일로 줄이고 SUM OVER — 첫 방문일 기준으로 묶으면
>> WITH first_visit AS (
>>     SELECT customer_id, MIN(visit_date) AS first_date
>>     FROM visit
>>     WHERE customer_id IS NOT NULL
>>     GROUP BY customer_id
>> )
>> SELECT first_date AS visit_date,
>>        COUNT(*) AS new_customers,
>>        SUM(COUNT(*)) OVER (ORDER BY first_date) AS running_distinct
>> FROM first_visit
>> GROUP BY first_date
>> ORDER BY first_date
    ('visit_date', 'new_customers', 'running_distinct')
    ('2026-12-01', 2, 2)
    ('2026-12-02', 1, 3)
    ('2026-12-04', 2, 5)
    ('2026-12-06', 1, 6)
```

값은 맞는데 12-03 줄이 없다. 이 결과로 선 그래프를 그리면 12-02에서 12-04로 바로 건너뛰고, 다른 지표와
날짜로 붙이면 12-03 칸이 빈다. 이 쿼리의 날짜는 "방문일"이 아니라 "누군가의 첫 방문일"이기 때문이다.
날짜 축이 필요하면 날짜 목록을 따로 두고 거기에 붙인다. 방문이 아예 없던 12-05까지 넣으려면 날짜 목록을
`visit`가 아니라 달력 표나 재귀 CTE(`WITH RECURSIVE`, 앞에서 만든 행으로 다음 행을 이어 만드는 문법)로 만든다.

**② `ROW_NUMBER` 방법은 NULL을 한 고객으로 센다.** 비회원 방문 두 건(`customer_id` NULL)을 넣고 다시 돌렸다.

```text
[7-1] 상관 부질의 COUNT(DISTINCT)
>> INSERT INTO visit VALUES (14, '2026-12-04', NULL)
    ... ('2026-12-06', 6)
[7-2] ROW_NUMBER 첫 방문 표시 — NULL 을 거르지 않으면
>> WITH flagged AS (
>>     SELECT visit_date, customer_id,
>>            CASE WHEN ROW_NUMBER() OVER (
>>                     PARTITION BY customer_id ORDER BY visit_date, visit_id) = 1
>>                 THEN 1 ELSE 0 END AS is_first
>>     FROM visit
>> )
>> SELECT visit_date,
>>        SUM(is_first) AS new_customers,
>>        SUM(SUM(is_first)) OVER (ORDER BY visit_date) AS running_distinct
>> FROM flagged
>> GROUP BY visit_date
>> ORDER BY visit_date
    ('2026-12-01', 2, 2)
    ('2026-12-02', 2, 4)
    ('2026-12-03', 0, 4)
    ('2026-12-04', 2, 6)
    ('2026-12-06', 1, 7)
```

`COUNT(DISTINCT x)`는 NULL을 세지 않으므로 6 그대로다. 그런데 `PARTITION BY customer_id`는 NULL 행들을
한 묶음으로 모으고, 그 묶음의 첫 행에 순번 1을 준다. 비회원 전체가 "고객 한 명"으로 들어가 12-02부터
1씩 많다. 에러가 나지 않으므로 숫자만 보고는 알아채기 어렵다. `WHERE customer_id IS NOT NULL`을 넣은 [7-3]은
6으로 돌아왔다. ①의 `first_visit`에도 같은 조건을 넣어 두었다.

**③ 상관 부질의는 날짜가 늘면 제곱에 가깝게 비싸진다.** 하루 방문 50건, 고객 풀 2,000명으로 날짜 수만
늘려 VDBE 명령 수(SQLite 가상 머신이 수행한 명령 개수)를 셌다. `visit_date`에 인덱스를 걸었다.

```text
[8-4] VDBE 명령 수 — 하루 방문 50건, 고객 풀 2,000명, visit_date 인덱스 있음 (시드 고정)
      날짜 수     방문 행        첫 방문일   ROW_NUMBER         상관 부질의  같음
```

```text
>> INSERT INTO visit (visit_date, customer_id) VALUES ('D00000', 1942)
>> CREATE INDEX visit_date_idx ON visit (visit_date)
>> WITH first_visit AS (
>>     SELECT customer_id, MIN(visit_date) AS first_date
>>     FROM visit
>>     WHERE customer_id IS NOT NULL
>>     GROUP BY customer_id
>> ),
>> visit_day AS (
>>     SELECT DISTINCT visit_date FROM visit
>> )
>> SELECT d.visit_date,
>>        COUNT(f.customer_id) AS new_customers,
>>        SUM(COUNT(f.customer_id)) OVER (ORDER BY d.visit_date) AS running_distinct
>> FROM visit_day AS d
>> LEFT JOIN first_visit AS f ON f.first_date = d.visit_date
>> GROUP BY d.visit_date
>> ORDER BY d.visit_date
>> WITH flagged AS (
>>     SELECT visit_date, customer_id,
>>            CASE WHEN ROW_NUMBER() OVER (
>>                     PARTITION BY customer_id ORDER BY visit_date, visit_id) = 1
>>                 THEN 1 ELSE 0 END AS is_first
>>     FROM visit
>> )
>> SELECT visit_date,
>>        SUM(is_first) AS new_customers,
>>        SUM(SUM(is_first)) OVER (ORDER BY visit_date) AS running_distinct
>> FROM flagged
>> GROUP BY visit_date
>> ORDER BY visit_date
>> SELECT d.visit_date,
>>        (SELECT COUNT(DISTINCT v.customer_id)
>>         FROM visit AS v
>>         WHERE v.visit_date <= d.visit_date) AS running_distinct
>> FROM (SELECT DISTINCT visit_date FROM visit) AS d
>> ORDER BY d.visit_date
        30    1,500      186,120       96,848        176,165  True
       120    6,000    1,098,468      362,894      2,330,873  True
       480   24,000    4,412,820    1,389,579     31,586,789  True
```

날짜를 16배 늘렸을 때 상관 부질의는 약 179배, `ROW_NUMBER`는 약 14배 늘었다. 인덱스가 있어도
상관 부질의는 날짜마다 그날 이전 방문 전체를 다시 읽는다(`SEARCH v USING INDEX visit_date_idx (visit_date<?)`).
480일째 날은 약 2만 4천 행을 다시 읽는다.

**④ 첫 방문일 방법도 조인 모양에 따라 비싸진다.** 예상과 다르게 첫 방문일 방법이 480일에서 `ROW_NUMBER`보다
3배 넘게 비쌌고, 늘어나는 비율도 더 컸다(16배에 약 24배). 실행계획에 답이 있다.

```text
[8-5] 실행계획 — 480일 표(visit_date 인덱스 있음)에서 다시 뽑으면
    첫 방문일 + LEFT JOIN
>> EXPLAIN QUERY PLAN
>> WITH first_visit AS (
>>     SELECT customer_id, MIN(visit_date) AS first_date
>>     FROM visit
>>     WHERE customer_id IS NOT NULL
>>     GROUP BY customer_id
>> ),
>> visit_day AS (
>>     SELECT DISTINCT visit_date FROM visit
>> )
>> SELECT d.visit_date,
>>        COUNT(f.customer_id) AS new_customers,
>>        SUM(COUNT(f.customer_id)) OVER (ORDER BY d.visit_date) AS running_distinct
>> FROM visit_day AS d
>> LEFT JOIN first_visit AS f ON f.first_date = d.visit_date
>> GROUP BY d.visit_date
>> ORDER BY d.visit_date
    QUERY PLAN
    |--CO-ROUTINE (subquery-4)
    |  |--CO-ROUTINE visit_day
    |  |  `--SCAN visit USING COVERING INDEX visit_date_idx
    |  |--MATERIALIZE first_visit
    |  |  |--SCAN visit
    |  |  `--USE TEMP B-TREE FOR GROUP BY
    |  |--SCAN d
    |  |--SCAN f LEFT-JOIN
    |  `--USE TEMP B-TREE FOR GROUP BY
    `--SCAN (subquery-4)
```

`SCAN f LEFT-JOIN`은 날짜 한 줄마다 `first_visit`(고객 2,000줄)를 처음부터 훑는다는 뜻이다. 480일 × 2,000명을
비교한다. 날짜 수와 고객 수가 함께 크면 `first_visit`를 먼저 `first_date`로 묶어 날짜당 한 줄로 줄인 뒤
조인하거나, 처음부터 ②를 쓴다.

## 정리

- 일별 고유 수를 더하면 다시 온 고객이 또 세어진다. 이 예제에서 6명이 11명이 됐다.
- SQLite 3.49.1은 `COUNT(DISTINCT ...) OVER`를 받지 않는다. 첫 방문 행에 1을 붙여 `SUM ... OVER`로 누적한다.
- 첫 방문일로 묶으면 신규 0인 날이 빠진다. 날짜 목록에 `LEFT JOIN`으로 붙인다.
- `PARTITION BY`는 NULL을 한 묶음으로 본다. 첫 방문 표시 전에 NULL을 거른다.
- 날짜마다 다시 세는 상관 부질의는 날짜 수에 제곱으로 가깝게 늘었고, 같은 답을 `ROW_NUMBER`가 가장 적은 명령으로 냈다.

## 참고 자료

- [SQLite — Window Functions: Aggregate Window Functions](https://www.sqlite.org/windowfunctions.html#aggregate_window_functions) — 집계 함수를 창 함수로 쓰는 규칙
- [SQLite — Window Functions: Built-in Window Functions](https://www.sqlite.org/windowfunctions.html#built_in_window_functions) — `row_number()`의 정의
- [SQLite — Built-in Aggregate Functions](https://www.sqlite.org/lang_aggfunc.html) — `count(X)`가 NULL이 아닌 값만 센다는 정의와 `DISTINCT` 키워드
- [SQLite — EXPLAIN QUERY PLAN](https://www.sqlite.org/eqp.html) — 실행계획 출력 읽는 법
- 같은 저장소: [COUNT(*)와 COUNT(컬럼)](../2026-10-02-count-star-vs-column-null/index.md), [ROW_NUMBER로 그룹별 상위 N개 고르기](../2026-10-03-window-function-row-number-top-per-group/index.md), [누적합과 이동평균 — SUM OVER가 어느 행까지 더하는지 정하는 법](../2026-10-06-sum-over-frame-rows-range/index.md), [코호트 표](../2026-11-18-sql-cohort-retention-first-purchase-month/index.md)
