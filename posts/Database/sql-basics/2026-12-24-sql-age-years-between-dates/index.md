---
title: "SQL로 만 나이와 근속 연수 구하기 — 연도만 빼면 틀리는 날"
date: 2026-12-24
categories: [Database]
subcategory: sql-basics
track: basics
tags: [sql, datetime, age, basics]
description: "생년월일에서 만 나이를 구하는 식 네 가지(연도 빼기, 일수를 365.25로 나누기, 월일 비교, timediff)를 SQLite 3.55.0에서 11년 치 날짜에 하루씩 돌려 답이 갈리는 날을 센다. 연도만 빼는 식은 12월 25일생에게 4,018일 중 3,941일을 틀리고, 365.25로 나누는 식은 생일 당일에만 틀린다."
difficulty: 입문
feature: age-calculation
environment: ["SQLite 3.55.0"]
verification: executed
verified: true
topic_id: db-159
---

## 들어가며

이번 글에서는 생년월일이나 입사일에서 만 나이와 근속 연수를 구하는 SQL 식을 다룬다.

다음 상황을 가정해 보자. 인사 담당자가 12월 24일에 "만 36세가 된 직원 명단"을 뽑아 달라고 한다. 직원 표에는 생년월일만 있고 나이 컬럼은 없다. 이때 흔히 올해 연도에서 태어난 연도를 뺀 값을 나이로 쓴다. 2026에서 1990을 빼면 36이니 맞아 보인다. 그런데 12월 25일생은 기준일에 아직 생일이 지나지 않아 만 35세다. 아래 예제에서 이 식은 12월 25일생 한 명에게 11년 치 4,018일 가운데 3,941일 동안 한 살 많은 답을 냈다. 그래서 일수를 365.25로 나누는 식으로 바꾸기도 하는데, 이 식은 거의 맞지만 생일 당일에만 틀린다.

## 개념

**만 나이**는 태어난 날을 0세로 두고 생일이 돌아올 때마다 한 살씩 더한 값이다. 근속 연수도 같은 계산이다. 태어난 날 자리에 입사일을 넣으면 된다.

SQL에는 두 날짜 사이의 "연 수"를 바로 주는 표준 함수가 없어 식을 직접 짠다. 이 글에서 비교하는 식은 네 가지다.

| 이름 | 식의 뜻 |
|---|---|
| `year_only` | 기준일의 연도 − 태어난 연도 |
| `by_days` | 두 날짜 사이의 일수 ÷ 365.25 의 정수 부분 |
| `by_month_day` | 연도를 빼고, 기준일의 월·일이 생일의 월·일보다 앞이면 1을 더 뺀다 |
| `by_timediff` | SQLite의 `timediff()`가 돌려주는 문자열에서 연도 칸을 꺼낸다 |

`timediff(A, B)`는 SQLite 3.43.0부터 있는 함수다. 매뉴얼은 이 함수가 B에 얼마를 더해야 A가 되는지를 `(+|-)YYYY-MM-DD HH:MM:SS.SSS` 모양의 문자열로 돌려준다고 적는다.

## 구조

![1990-12-25생의 만 나이를 기준일 네 개에서 세 식으로 구한 값](fig/age-by-three-formulas.svg)

> **출처**: [SQLite Date And Time Functions §1 Overview](https://www.sqlite.org/lang_datefunc.html#overview) (`strftime`의 `%Y`·`%m`·`%d`, `julianday()`, `timediff()`의 정의). 칸의 값은 아래 실습의 2-F 출력과 같다.

## 동작 원리

`year_only`는 연도 숫자만 보므로 1월 1일에 모든 사람의 나이를 한꺼번에 올린다. 그해 생일이 오기 전까지의 날은 전부 한 살 많다. 생일이 1월 1일인 사람만 예외로 항상 맞는다.

`by_days`는 1년을 365.25일로 본다. 실제 1년은 365일이거나 366일이므로, 생일 당일까지 지난 일수가 `나이 × 365.25`에 못 미치는 해가 생긴다. 1990-12-25생의 37번째 생일까지 지난 일수는 13,514일인데 37 × 365.25는 13,514.25다. 나눈 값이 36.99…가 되어 정수 부분이 36으로 남는다. 다음 날에는 13,515일이 되어 37로 올라간다. 그래서 틀리는 날이 생일 당일 하루뿐이다.

`by_month_day`는 일수를 세지 않는다. `strftime('%m-%d', …)`로 뽑은 `'12-24'`와 `'12-25'`를 문자열로 비교해 생일이 지났는지만 본다. 비교 결과가 참이면 1, 거짓이면 0이므로 그 값을 그대로 뺀다. 윤년이 몇 번 끼었는지와 무관하게 생일 당일에 정확히 한 살이 오른다.

## 실습 예제

`sqlite3 -table -nullvalue NULL`로 도구를 열고 아래 블록을 차례로 붙여 넣는다. 전체 소스: [`code/`](code/) · 수행 기록: [`code/output.txt`](code/output.txt)

```sql
CREATE TABLE employee (
    id         INTEGER PRIMARY KEY,
    emp_name   TEXT NOT NULL,
    birth_date TEXT NOT NULL,
    hire_date  TEXT NOT NULL
);
INSERT INTO employee VALUES
    (1, '김도윤', '1990-12-24', '2016-12-24'),
    (2, '이서준', '1990-12-25', '2016-12-25'),
    (3, '박하은', '2000-02-29', '2024-01-31'),
    (4, '최지우', '1990-01-01', '2020-03-02'),
    (5, '정민재', '2025-12-24', '2026-11-30');
SELECT * FROM employee;
```

**실행 결과**

```text
+----+----------+------------+------------+
| id | emp_name | birth_date | hire_date  |
+----+----------+------------+------------+
|  1 | 김도윤   | 1990-12-24 | 2016-12-24 |
|  2 | 이서준   | 1990-12-25 | 2016-12-25 |
|  3 | 박하은   | 2000-02-29 | 2024-01-31 |
|  4 | 최지우   | 1990-01-01 | 2020-03-02 |
|  5 | 정민재   | 2025-12-24 | 2026-11-30 |
+----+----------+------------+------------+
```

결과가 돌릴 때마다 달라지지 않도록 기준일은 `'2026-12-24'`로 고정한다. 실제로 쓸 때는 이 자리에 `date('now', 'localtime')`을 넣는다. 먼저 연도만 뺀다.

```sql
-- 1-A 연도만 뺀다
SELECT emp_name, birth_date,
       CAST(strftime('%Y', '2026-12-24') AS INTEGER)
     - CAST(strftime('%Y', birth_date) AS INTEGER) AS year_only
  FROM employee;
```

**실행 결과**

```text
+----------+------------+-----------+
| emp_name | birth_date | year_only |
+----------+------------+-----------+
| 김도윤   | 1990-12-24 |        36 |
| 이서준   | 1990-12-25 |        36 |
| 박하은   | 2000-02-29 |        26 |
| 최지우   | 1990-01-01 |        36 |
| 정민재   | 2025-12-24 |         1 |
+----------+------------+-----------+
```

이서준은 생일이 내일인데 36이 나왔다. 다음은 일수를 365.25로 나누는 식이다. `julianday()`는 날짜를 하루 단위의 실수로 바꾸는 함수라서 두 값을 빼면 지난 일수가 된다.

```sql
-- 1-B 지난 일수를 365.25 로 나눈다
SELECT emp_name, birth_date,
       julianday('2026-12-24') - julianday(birth_date) AS days,
       CAST((julianday('2026-12-24') - julianday(birth_date)) / 365.25
            AS INTEGER) AS by_days
  FROM employee;
```

**실행 결과**

```text
+----------+------------+---------+---------+
| emp_name | birth_date |  days   | by_days |
+----------+------------+---------+---------+
| 김도윤   | 1990-12-24 | 13149.0 |      36 |
| 이서준   | 1990-12-25 | 13148.0 |      35 |
| 박하은   | 2000-02-29 |  9795.0 |      26 |
| 최지우   | 1990-01-01 | 13506.0 |      36 |
| 정민재   | 2025-12-24 |   365.0 |       0 |
+----------+------------+---------+---------+
```

이서준은 35로 맞게 나왔지만 이번에는 정민재가 틀렸다. 오늘이 첫 생일인데 365 ÷ 365.25가 1에 못 미쳐 0이 됐다. 월일 비교와 `timediff`는 다음과 같다.

```sql
-- 1-C 연도를 빼고, 올해 생일이 아직 안 왔으면 1 을 더 뺀다
SELECT emp_name, birth_date,
       strftime('%m-%d', '2026-12-24') < strftime('%m-%d', birth_date)
           AS not_yet,
       CAST(strftime('%Y', '2026-12-24') AS INTEGER)
     - CAST(strftime('%Y', birth_date) AS INTEGER)
     - (strftime('%m-%d', '2026-12-24') < strftime('%m-%d', birth_date))
           AS by_month_day
  FROM employee;
```

**실행 결과**

```text
+----------+------------+---------+--------------+
| emp_name | birth_date | not_yet | by_month_day |
+----------+------------+---------+--------------+
| 김도윤   | 1990-12-24 |       0 |           36 |
| 이서준   | 1990-12-25 |       1 |           35 |
| 박하은   | 2000-02-29 |       0 |           26 |
| 최지우   | 1990-01-01 |       0 |           36 |
| 정민재   | 2025-12-24 |       0 |            1 |
+----------+------------+---------+--------------+
```

```sql
-- 1-D timediff 가 돌려주는 문자열에서 연도 칸을 꺼낸다
SELECT emp_name, birth_date,
       timediff('2026-12-24', birth_date) AS diff,
       CAST(substr(timediff('2026-12-24', birth_date), 2, 4) AS INTEGER)
           AS by_timediff
  FROM employee;
```

**실행 결과**

```text
+----------+------------+--------------------------+-------------+
| emp_name | birth_date |           diff           | by_timediff |
+----------+------------+--------------------------+-------------+
| 김도윤   | 1990-12-24 | +0036-00-00 00:00:00.000 |          36 |
| 이서준   | 1990-12-25 | +0035-11-29 00:00:00.000 |          35 |
| 박하은   | 2000-02-29 | +0026-09-25 00:00:00.000 |          26 |
| 최지우   | 1990-01-01 | +0036-11-23 00:00:00.000 |          36 |
| 정민재   | 2025-12-24 | +0001-00-00 00:00:00.000 |           1 |
+----------+------------+--------------------------+-------------+
```

다섯 명만으로는 어느 식이 언제 틀리는지 알 수 없다. 네 식을 뷰(질의에 이름을 붙여 둔 것)로 묶고, 기준일을 2020-01-01부터 2030-12-31까지 하루씩 바꿔 가며 `by_month_day`와 답이 다른 날을 센다. `generate_series`는 `sqlite3` 명령줄 도구에서 쓸 수 있는, 연속한 정수를 행으로 내주는 함수다.

```sql
-- 2-A 네 식을 뷰로 묶는다. 기준일은 day_list 가 준다
CREATE TABLE day_list (as_of TEXT PRIMARY KEY);
CREATE VIEW age_compare AS
SELECT e.id, e.emp_name, e.birth_date, d.as_of,
       CAST(strftime('%Y', d.as_of) AS INTEGER)
     - CAST(strftime('%Y', e.birth_date) AS INTEGER) AS year_only,
       CAST((julianday(d.as_of) - julianday(e.birth_date)) / 365.25
            AS INTEGER) AS by_days,
       CAST(strftime('%Y', d.as_of) AS INTEGER)
     - CAST(strftime('%Y', e.birth_date) AS INTEGER)
     - (strftime('%m-%d', d.as_of) < strftime('%m-%d', e.birth_date))
           AS by_month_day,
       CAST(substr(timediff(d.as_of, e.birth_date), 2, 4) AS INTEGER)
           AS by_timediff
  FROM employee AS e
  JOIN day_list AS d ON d.as_of >= e.birth_date;

-- 2-B 2020-01-01 부터 2030-12-31 까지 하루씩 기준일을 넣는다
INSERT INTO day_list
SELECT date('2020-01-01', '+' || value || ' days')
  FROM generate_series(0, 4017);

-- 2-C 월일 비교(1-C)와 답이 다른 날이 며칠인가
SELECT emp_name, birth_date,
       COUNT(*) AS day_count,
       SUM(year_only   <> by_month_day) AS year_only_diff,
       SUM(by_days     <> by_month_day) AS by_days_diff,
       SUM(by_timediff <> by_month_day) AS timediff_diff
  FROM age_compare
 GROUP BY id;
```

**실행 결과**

```text
+----------+------------+-----------+----------------+--------------+---------------+
| emp_name | birth_date | day_count | year_only_diff | by_days_diff | timediff_diff |
+----------+------------+-----------+----------------+--------------+---------------+
| 김도윤   | 1990-12-24 |      4018 |           3930 |            2 |             0 |
| 이서준   | 1990-12-25 |      4018 |           3941 |            2 |             0 |
| 박하은   | 2000-02-29 |      4018 |            649 |            0 |             0 |
| 최지우   | 1990-01-01 |      4018 |              0 |            5 |             0 |
| 정민재   | 2025-12-24 |      1834 |           1786 |            3 |             0 |
+----------+------------+-----------+----------------+--------------+---------------+
```

세 가지가 보인다. `year_only`는 생일이 연말에 가까울수록 많이 틀리고 1월 1일생만 한 번도 틀리지 않는다. `by_days`는 틀린 날이 사람마다 0~5일로 적지만 0이 아니다. `by_timediff`는 4,018일 내내 `by_month_day`와 같은 답을 냈다. `by_days`가 틀린 날이 어디인지 이서준의 생일 전날과 당일을 보면 드러난다.

```sql
-- 2-F 생일 전날과 생일 당일에 네 식이 내는 값 (이서준, 1990-12-25 생)
SELECT as_of, year_only, by_days, by_month_day, by_timediff
  FROM age_compare
 WHERE id = 2
   AND as_of IN ('2026-12-24', '2026-12-25', '2027-12-24', '2027-12-25');
```

**실행 결과**

```text
+------------+-----------+---------+--------------+-------------+
|   as_of    | year_only | by_days | by_month_day | by_timediff |
+------------+-----------+---------+--------------+-------------+
| 2026-12-24 |        36 |      35 |           35 |          35 |
| 2026-12-25 |        36 |      36 |           36 |          36 |
| 2027-12-24 |        37 |      36 |           36 |          36 |
| 2027-12-25 |        37 |      36 |           37 |          37 |
+------------+-----------+---------+--------------+-------------+
```

`by_days`는 36번째 생일에는 맞고 37번째 생일에는 하루 늦다. 틀리는 날이 드물어서 시험 데이터로는 잘 잡히지 않는데, 그날이 하필 나이 조건이 처음 충족되는 날이다. 2월 29일생은 평년에 생일이 없으므로 따로 본다.

```sql
-- 3-A 2월 29일생: 평년 2월 28일과 3월 1일, 윤년 2월 29일
SELECT as_of, year_only, by_days, by_month_day, by_timediff
  FROM age_compare
 WHERE id = 3
   AND as_of IN ('2025-02-28', '2025-03-01', '2028-02-28', '2028-02-29');

-- 3-B 2월 29일에 25년을 더하면 어느 날이 되는가
SELECT date('2000-02-29', '+25 years')          AS plus_25_years,
       date('2000-02-29', '+25 years', 'floor') AS with_floor,
       date('2000-02-29', '+28 years')          AS plus_28_years;
```

**실행 결과**

```text
+------------+-----------+---------+--------------+-------------+
|   as_of    | year_only | by_days | by_month_day | by_timediff |
+------------+-----------+---------+--------------+-------------+
| 2025-02-28 |        25 |      24 |           24 |          24 |
| 2025-03-01 |        25 |      25 |           25 |          25 |
| 2028-02-28 |        28 |      27 |           27 |          27 |
| 2028-02-29 |        28 |      28 |           28 |          28 |
+------------+-----------+---------+--------------+-------------+
+---------------+------------+---------------+
| plus_25_years | with_floor | plus_28_years |
+---------------+------------+---------------+
| 2025-03-01    | 2025-02-28 | 2028-02-29    |
+---------------+------------+---------------+
```

`by_month_day`와 `by_timediff`는 평년에 3월 1일부터 한 살을 올린다. SQLite가 `'+25 years'`를 3월 1일로 계산하는 기본 동작과 같은 쪽이다. 2월 28일에 올려야 하는 업무라면 3.46.0부터 있는 `floor` 수정자로 기준 날짜를 따로 구해 비교한다.

근속 연수는 같은 식에 `hire_date`를 넣는다. `timediff` 문자열의 7번째 글자부터 두 글자가 개월 칸이라 "몇 년 몇 개월"을 한 번에 얻는다.

```sql
-- 4-A 근속 연수와 개월 수. 같은 식에 hire_date 를 넣는다
SELECT emp_name, hire_date,
       timediff('2026-12-24', hire_date) AS diff,
       CAST(substr(timediff('2026-12-24', hire_date), 2, 4) AS INTEGER)
           AS years,
       CAST(substr(timediff('2026-12-24', hire_date), 7, 2) AS INTEGER)
           AS months
  FROM employee;
```

**실행 결과**

```text
+----------+------------+--------------------------+-------+--------+
| emp_name | hire_date  |           diff           | years | months |
+----------+------------+--------------------------+-------+--------+
| 김도윤   | 2016-12-24 | +0010-00-00 00:00:00.000 |    10 |      0 |
| 이서준   | 2016-12-25 | +0009-11-29 00:00:00.000 |     9 |     11 |
| 박하은   | 2024-01-31 | +0002-10-23 00:00:00.000 |     2 |     10 |
| 최지우   | 2020-03-02 | +0006-09-22 00:00:00.000 |     6 |      9 |
| 정민재   | 2026-11-30 | +0000-00-24 00:00:00.000 |     0 |      0 |
+----------+------------+--------------------------+-------+--------+
```

마지막으로 "만 19세 이상"을 찾는 조건이다. 나이 식을 `WHERE`에 그대로 쓰면 `birth_date`에 인덱스(값을 정렬해 두어 빨리 찾게 하는 구조)가 있어도 쓰이지 않는다.

```sql
-- 5-A 만 19세 이상 찾기: 컬럼에 식을 씌운 조건
CREATE INDEX idx_employee_birth ON employee (birth_date);
.eqp on
SELECT emp_name, birth_date
  FROM employee
 WHERE CAST(strftime('%Y', '2026-12-24') AS INTEGER)
     - CAST(strftime('%Y', birth_date) AS INTEGER)
     - (strftime('%m-%d', '2026-12-24') < strftime('%m-%d', birth_date))
       >= 19;

-- 5-B 같은 조건을 기준일 쪽으로 옮긴다
SELECT emp_name, birth_date
  FROM employee
 WHERE birth_date <= date('2026-12-24', '-19 years');
```

**실행 결과**

```text
QUERY PLAN
`--SCAN employee
+----------+------------+
| emp_name | birth_date |
+----------+------------+
| 김도윤   | 1990-12-24 |
| 이서준   | 1990-12-25 |
| 박하은   | 2000-02-29 |
| 최지우   | 1990-01-01 |
+----------+------------+
QUERY PLAN
`--SEARCH employee USING INDEX idx_employee_birth (birth_date<?)
+----------+------------+
| emp_name | birth_date |
+----------+------------+
| 최지우   | 1990-01-01 |
| 김도윤   | 1990-12-24 |
| 이서준   | 1990-12-25 |
| 박하은   | 2000-02-29 |
+----------+------------+
```

5-A는 표 전체를 읽고(`SCAN`), 5-B는 인덱스로 범위만 읽는다(`SEARCH`). "만 19세 이상"은 "19년 전 오늘이나 그 이전에 태어났다"와 같은 말이므로, 계산을 기준일 쪽에서 한 번만 하고 컬럼은 그대로 비교한다. 두 질의는 같은 네 명을 돌려준다.

## 실무에서 주의할 점

- **연도만 빼는 식은 "연 나이"다.** 만 나이가 필요한 자리에 쓰면 생일 전 기간 내내 한 살 많다. 예제의 12월 25일생은 4,018일 중 3,941일이 틀렸다.
- **365.25로 나누는 식은 생일 당일에 틀린다.** 틀리는 날이 11년에 0~5일뿐이라 눈에 띄지 않지만, 그날은 나이 조건이 처음 충족되는 날이다.
- **2월 29일생의 평년 생일을 정해 둔다.** 월일 비교와 `timediff`는 3월 1일에 올린다. 어느 날이 맞는지는 그 나이를 쓰는 규정이 정하므로, 식이 어느 쪽을 택하는지 알고 써야 한다.
- **기준일을 `date('now')`로 두면 UTC 날짜다.** 한국 시각 오전 9시 전에는 어제 날짜가 나온다. `date('now', 'localtime')`을 쓴다.
- **개월 수는 말일 입사자에서 갈린다.** 2024-01-31 입사자를 2024-02-29에 보면 `timediff`는 `+0000-00-29`로 한 달이 안 됐다고 답한다(기록의 4-B 구간). 말일을 한 달로 치는 규정이면 따로 처리한다.
- **`timediff`는 버전을 확인한다.** 3.43.0 미만에서는 함수가 없다. 파이썬 내장 `sqlite3`처럼 묶여 배포되는 SQLite는 명령줄 도구와 버전이 다를 수 있다.

## 정리

- 만 나이는 `연도 차 − (기준일 월일 < 생일 월일)`로 구한다. 일수를 세지 않으므로 윤년의 영향을 받지 않는다.
- 연도만 빼면 생일 전 기간이 전부 틀리고, 365.25로 나누면 생일 당일이 틀린다.
- SQLite 3.43.0 이상에서는 `timediff()`의 연도 칸이 월일 비교와 같은 답을 낸다. 예제의 11년 치 날짜에서 한 번도 갈리지 않았다.
- 나이로 행을 거를 때는 `birth_date <= date(기준일, '-N years')`처럼 기준일 쪽을 계산해 인덱스를 쓴다.

## 참고 자료

- [SQLite Date And Time Functions §1 Overview](https://www.sqlite.org/lang_datefunc.html#overview) — `strftime`·`julianday`·`timediff`의 정의와 `timediff` 출력 형식
- [SQLite Date And Time Functions §3 Modifiers](https://www.sqlite.org/lang_datefunc.html#modifiers) — `+N years`·`+N months`와 `floor`·`ceiling` 수정자, 기본 동작이 `ceiling`이라는 설명
- [SQLite Release History](https://www.sqlite.org/changes.html) — `timediff()` 3.43.0, `floor`·`ceiling` 3.46.0
- [The generate_series Table-Valued Function](https://www.sqlite.org/series.html) — 연속한 정수를 행으로 내주는 함수
