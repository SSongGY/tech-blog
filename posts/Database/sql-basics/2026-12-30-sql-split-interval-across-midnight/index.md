---
title: "자정을 넘긴 근무 시간을 SQL로 날짜별로 나눠 합산하기"
date: 2026-12-30
categories: [Database]
subcategory: sql-basics
track: basics
tags: [sql, datetime, interval, basics]
description: "자정을 넘긴 근무를 시작 날짜로만 묶으면 하루에 36시간이 찍힌다. 달력 표와 겹침 조인한 뒤 MAX·MIN으로 자정에서 잘라 날짜별로 합산하고, 나눈 합이 원래 합과 같은지 검산하는 방법을 SQLite 3.55.0에서 돌려 정리한다."
difficulty: 중급
feature: interval-split-by-day
environment: ["SQLite 3.55.0"]
verification: executed
verified: true
topic_id: db-160
---

## 들어가며

이번 글에서는 자정을 넘긴 시간 구간을 SQL로 날짜별로 나눠 합산하는 방법을 다룬다.

다음 상황을 가정해 보자. 연말 근무 기록에서 날짜별 근무 시간을 뽑아 달라는 요청이 온다. 표에는 근무 시작 시각과 종료 시각이 한 행에 들어 있다. 이때 흔히 시작 시각에서 날짜만 떼어 `GROUP BY`로 묶는다. 질의는 에러 없이 돌지만 12월 30일의 합계가 36시간으로 나온다. 그날 근무한 사람은 한 명뿐인데 하루 24시간을 넘었다. 1월 1일은 근무한 사람이 둘 있었는데도 결과에 아예 없다. 이런 행을 눈으로 찾아 손으로 나누면, 근무가 늘어날 때마다 같은 일을 되풀이해야 한다.

## 개념

근무 기록의 한 행은 시작과 끝이 있는 **구간**이다. 날짜별 합계를 내려면 구간 하나가 날짜 하나에만 속해야 하는데, 자정을 넘긴 구간은 두 날 이상에 걸친다. 그래서 묶기 전에 구간을 자정에서 자르는 단계가 필요하다.

자르는 데 쓰는 재료는 두 가지다.

- **달력 표**: 날짜마다 한 행을 두고 그날 00:00과 다음 날 00:00을 적어 둔 표다.
- **겹침 조인**: 근무 구간과 하루 구간이 겹치는 쌍만 남기는 조인이다. 두 값이 같은지가 아니라 앞뒤 관계를 조건으로 쓴다.

근무 한 건이 사흘에 걸치면 조인 결과는 세 행이 된다. 행마다 그날에 해당하는 부분만 남기면 날짜로 묶을 수 있다.

## 구조

![36시간 근무 한 건을 자정 두 곳에서 잘라 4시간, 24시간, 8시간으로 나눈 모습](fig/split-at-midnight.svg)

> **출처**: [SQLite Built-In Scalar SQL Functions — max(X,Y,...)](https://www.sqlite.org/lang_corefunc.html#max_scalar), [min(X,Y,...)](https://www.sqlite.org/lang_corefunc.html#min_scalar) (인자 여러 개 중 큰 값·작은 값을 고르는 함수). 시각과 시간은 아래 실습의 2-B 출력과 같다.

## 동작 원리

두 구간이 겹치는지는 비교 두 번으로 안다. 근무가 **다음 날 00:00보다 먼저 시작**하고, **그날 00:00보다 나중에 끝나면** 그 근무는 그날과 겹친다. 둘 중 하나라도 거짓이면 근무가 그날보다 완전히 뒤에 있거나 앞에 있다.

겹친 부분의 시작은 근무 시작과 그날 00:00 중 늦은 쪽이고, 끝은 근무 종료와 다음 날 00:00 중 이른 쪽이다. SQLite에서는 인자를 두 개 준 `MAX(a, b)`와 `MIN(a, b)`가 이 일을 한다. 인자가 하나일 때는 여러 행에서 최댓값·최솟값을 찾는 집계 함수이고, 둘 이상일 때는 한 행 안에서 값을 고르는 함수다. 다른 DB에서는 이 자리에 `GREATEST`·`LEAST`를 쓰는 경우가 많다.

시각을 `YYYY-MM-DD HH:MM:SS` 모양의 문자열로 저장했다면 비교도 문자열 그대로 할 수 있다. 큰 단위가 앞에 오고 자릿수가 고정돼 있어, 글자 순서가 시간 순서와 같기 때문이다. 길이를 잴 때만 `unixepoch()`로 바꾼다. 1970-01-01 00:00:00부터 지난 초를 정수로 돌려주는 함수라서 두 값을 빼면 초 단위 길이가 된다.

## 실습 예제

`sqlite3 -table -nullvalue NULL`로 도구를 열고 아래 블록을 차례로 붙여 넣는다. 전체 소스: [`code/`](code/) · 수행 기록: [`code/output.txt`](code/output.txt)

```sql
CREATE TABLE shift (
    id       INTEGER PRIMARY KEY,
    emp_name TEXT NOT NULL,
    start_at TEXT NOT NULL,
    end_at   TEXT
);
INSERT INTO shift VALUES
    (1, '김도윤', '2026-12-28 09:00:00', '2026-12-28 18:00:00'),
    (2, '이서준', '2026-12-28 22:00:00', '2026-12-29 06:00:00'),
    (3, '박하은', '2026-12-29 16:00:00', '2026-12-30 00:00:00'),
    (4, '최지우', '2026-12-30 20:00:00', '2027-01-01 08:00:00'),
    (5, '정민재', '2026-12-31 23:30:00', '2027-01-01 00:30:00');
SELECT * FROM shift;
```

**실행 결과**

```text
+----+----------+---------------------+---------------------+
| id | emp_name |      start_at       |       end_at        |
+----+----------+---------------------+---------------------+
|  1 | 김도윤   | 2026-12-28 09:00:00 | 2026-12-28 18:00:00 |
|  2 | 이서준   | 2026-12-28 22:00:00 | 2026-12-29 06:00:00 |
|  3 | 박하은   | 2026-12-29 16:00:00 | 2026-12-30 00:00:00 |
|  4 | 최지우   | 2026-12-30 20:00:00 | 2027-01-01 08:00:00 |
|  5 | 정민재   | 2026-12-31 23:30:00 | 2027-01-01 00:30:00 |
+----+----------+---------------------+---------------------+
```

박하은의 근무는 정확히 자정에 끝나고, 최지우의 근무는 사흘에 걸친다. 먼저 시작 날짜로만 묶는다.

```sql
-- 1-A 시작 날짜로만 묶는다
SELECT date(start_at) AS work_date,
       SUM(unixepoch(end_at) - unixepoch(start_at)) / 3600.0 AS hours
  FROM shift
 GROUP BY work_date;
```

**실행 결과**

```text
+------------+-------+
| work_date  | hours |
+------------+-------+
| 2026-12-28 |  17.0 |
| 2026-12-29 |   8.0 |
| 2026-12-30 |  36.0 |
| 2026-12-31 |   1.0 |
+------------+-------+
```

최지우의 36시간이 전부 12월 30일에 붙었고 1월 1일은 행이 없다. 이제 달력 표를 만든다. 재귀 CTE(자기 결과를 다시 읽어 행을 늘려 가는 질의)로 첫 근무가 시작된 날부터 마지막 근무가 끝난 날까지 하루씩 더한다.

```sql
-- 2-A 날짜마다 한 행, 그날 00:00 과 다음 날 00:00 을 둔다
CREATE TABLE calendar AS
WITH RECURSIVE day_range (day) AS (
    SELECT date(MIN(start_at)) FROM shift
    UNION ALL
    SELECT date(day, '+1 day')
      FROM day_range
     WHERE day < (SELECT date(MAX(end_at)) FROM shift)
)
SELECT day,
       datetime(day)           AS day_start,
       datetime(day, '+1 day') AS day_end
  FROM day_range;
SELECT * FROM calendar;
```

**실행 결과**

```text
+------------+---------------------+---------------------+
|    day     |      day_start      |       day_end       |
+------------+---------------------+---------------------+
| 2026-12-28 | 2026-12-28 00:00:00 | 2026-12-29 00:00:00 |
| 2026-12-29 | 2026-12-29 00:00:00 | 2026-12-30 00:00:00 |
| 2026-12-30 | 2026-12-30 00:00:00 | 2026-12-31 00:00:00 |
| 2026-12-31 | 2026-12-31 00:00:00 | 2027-01-01 00:00:00 |
| 2027-01-01 | 2027-01-01 00:00:00 | 2027-01-02 00:00:00 |
+------------+---------------------+---------------------+
```

근무와 달력을 겹침 조건으로 잇고 겹친 부분만 잘라 낸다. 뒤에서 여러 번 쓰므로 뷰(질의에 이름을 붙여 둔 것)로 만든다.

```sql
-- 2-B 근무와 겹치는 날을 붙이고, 겹친 부분만 잘라 낸다
CREATE VIEW shift_by_day AS
SELECT s.id, s.emp_name, c.day,
       MAX(s.start_at, c.day_start) AS part_start,
       MIN(s.end_at, c.day_end)     AS part_end
  FROM shift AS s
  JOIN calendar AS c
    ON s.start_at < c.day_end
   AND s.end_at   > c.day_start;
SELECT * FROM shift_by_day ORDER BY id, day;
```

**실행 결과**

```text
+----+----------+------------+---------------------+---------------------+
| id | emp_name |    day     |     part_start      |      part_end       |
+----+----------+------------+---------------------+---------------------+
|  1 | 김도윤   | 2026-12-28 | 2026-12-28 09:00:00 | 2026-12-28 18:00:00 |
|  2 | 이서준   | 2026-12-28 | 2026-12-28 22:00:00 | 2026-12-29 00:00:00 |
|  2 | 이서준   | 2026-12-29 | 2026-12-29 00:00:00 | 2026-12-29 06:00:00 |
|  3 | 박하은   | 2026-12-29 | 2026-12-29 16:00:00 | 2026-12-30 00:00:00 |
|  4 | 최지우   | 2026-12-30 | 2026-12-30 20:00:00 | 2026-12-31 00:00:00 |
|  4 | 최지우   | 2026-12-31 | 2026-12-31 00:00:00 | 2027-01-01 00:00:00 |
|  4 | 최지우   | 2027-01-01 | 2027-01-01 00:00:00 | 2027-01-01 08:00:00 |
|  5 | 정민재   | 2026-12-31 | 2026-12-31 23:30:00 | 2027-01-01 00:00:00 |
|  5 | 정민재   | 2027-01-01 | 2027-01-01 00:00:00 | 2027-01-01 00:30:00 |
+----+----------+------------+---------------------+---------------------+
```

근무 5건이 9조각이 됐다. 자정을 넘지 않은 김도윤의 근무는 그대로 한 행이다. 이 결과를 날짜로 묶고, 조각의 합이 원래 합과 같은지 바로 확인한다.

```sql
-- 2-C 날짜별 합계
SELECT day,
       SUM(unixepoch(part_end) - unixepoch(part_start)) / 3600.0 AS hours,
       COUNT(*) AS shift_count
  FROM shift_by_day
 GROUP BY day;

-- 2-D 검산: 나눈 조각의 합이 원래 근무 시간과 같은가
SELECT (SELECT SUM(unixepoch(end_at) - unixepoch(start_at))
          FROM shift) AS original_seconds,
       (SELECT SUM(unixepoch(part_end) - unixepoch(part_start))
          FROM shift_by_day) AS split_seconds;
```

**실행 결과**

```text
+------------+-------+-------------+
|    day     | hours | shift_count |
+------------+-------+-------------+
| 2026-12-28 |  11.0 |           2 |
| 2026-12-29 |  14.0 |           2 |
| 2026-12-30 |   4.0 |           1 |
| 2026-12-31 |  24.5 |           2 |
| 2027-01-01 |   8.5 |           2 |
+------------+-------+-------------+
+------------------+---------------+
| original_seconds | split_seconds |
+------------------+---------------+
|           223200 |        223200 |
+------------------+---------------+
```

12월 30일은 36시간에서 4시간이 됐고 1월 1일이 나타났다. 12월 31일의 24.5시간은 두 사람의 합이라 24를 넘어도 맞는 값이다.

### 등호 하나가 근무 건수를 바꾼다

겹침 조건의 `<`와 `>`를 `<=`와 `>=`로 바꾸면 어떻게 되는지 본다.

```sql
-- 3-B 등호를 넣은 채로 센 날짜별 합계와 근무 건수
SELECT c.day,
       SUM(unixepoch(MIN(s.end_at, c.day_end))
         - unixepoch(MAX(s.start_at, c.day_start))) / 3600.0 AS hours,
       COUNT(*) AS shift_count
  FROM shift AS s
  JOIN calendar AS c
    ON s.start_at <= c.day_end
   AND s.end_at   >= c.day_start
 GROUP BY c.day;
```

**실행 결과**

```text
+------------+-------+-------------+
|    day     | hours | shift_count |
+------------+-------+-------------+
| 2026-12-28 |  11.0 |           2 |
| 2026-12-29 |  14.0 |           2 |
| 2026-12-30 |   4.0 |           2 |
| 2026-12-31 |  24.5 |           2 |
| 2027-01-01 |   8.5 |           2 |
+------------+-------+-------------+
```

시간 합계는 2-C와 똑같은데 12월 30일의 근무 건수만 1에서 2로 늘었다. 12월 30일 00:00에 끝난 박하은의 근무가 그날에도 걸려, 시작과 끝이 모두 00:00인 0초짜리 조각이 생겼기 때문이다. 시간만 검산하면 이 오류는 보이지 않는다.

### 합계가 조용히 줄어드는 두 경우

달력에 하루가 모자랄 때와 종료 시각이 아직 없을 때다. 둘 다 `ROLLBACK`으로 되돌린다.

```sql
-- 4-A 달력이 하루 모자라면 합계가 줄어든다. 에러는 나지 않는다
BEGIN;
DELETE FROM calendar WHERE day = '2027-01-01';
SELECT (SELECT SUM(unixepoch(end_at) - unixepoch(start_at))
          FROM shift) AS original_seconds,
       (SELECT SUM(unixepoch(part_end) - unixepoch(part_start))
          FROM shift_by_day) AS split_seconds;
ROLLBACK;

-- 4-B 아직 끝나지 않은 근무(end_at 이 NULL)는 조인에서 빠진다
BEGIN;
INSERT INTO shift VALUES (6, '한유진', '2027-01-01 06:00:00', NULL);
SELECT COUNT(*) AS part_count FROM shift_by_day WHERE id = 6;
```

**실행 결과**

```text
+------------------+---------------+
| original_seconds | split_seconds |
+------------------+---------------+
|           223200 |        192600 |
+------------------+---------------+
+------------+
| part_count |
+------------+
|          0 |
+------------+
```

4-A에서 사라진 30,600초는 1월 1일 몫인 8.5시간이다. 4-B는 `NULL > day_start`가 참이 되지 않아 행이 통째로 빠진 것이다. 진행 중인 근무도 세려면 기준 시각을 정해 NULL 자리에 넣는다.

```sql
-- 4-C 기준 시각을 정해 NULL 자리에 넣는다
SELECT s.id, c.day,
       MAX(s.start_at, c.day_start) AS part_start,
       MIN(COALESCE(s.end_at, '2027-01-01 10:00:00'), c.day_end) AS part_end
  FROM shift AS s
  JOIN calendar AS c
    ON s.start_at < c.day_end
   AND COALESCE(s.end_at, '2027-01-01 10:00:00') > c.day_start
 WHERE s.id = 6;
ROLLBACK;
```

**실행 결과**

```text
+----+------------+---------------------+---------------------+
| id |    day     |     part_start      |      part_end       |
+----+------------+---------------------+---------------------+
|  6 | 2027-01-01 | 2027-01-01 06:00:00 | 2027-01-01 10:00:00 |
+----+------------+---------------------+---------------------+
```

### 길이를 julianday로 재면 1분이 0분이 된다

길이를 잴 때 `julianday()`의 차에 1,440(하루의 분)을 곱하는 식도 자주 보인다. 하루를 1분짜리 구간 1,440개로 나눠 두 방법을 비교한다.

```sql
-- 5-A 1분 차이를 julianday 로 구하면 1 이 되지 않는다
SELECT printf('%.9f', (julianday('2026-12-28 09:01:00')
                     - julianday('2026-12-28 09:00:00')) * 1440)
           AS by_julianday,
       (unixepoch('2026-12-28 09:01:00')
      - unixepoch('2026-12-28 09:00:00')) / 60 AS by_unixepoch;

-- 5-B 하루를 1분짜리 구간 1,440개로 두고, 답이 1 이 아닌 횟수를 센다
WITH minute_pair AS (
    SELECT datetime('2026-12-28', '+' || value || ' minutes')       AS from_at,
           datetime('2026-12-28', '+' || (value + 1) || ' minutes') AS to_at
      FROM generate_series(0, 1439)
)
SELECT COUNT(*) AS pair_count,
       SUM(CAST((julianday(to_at) - julianday(from_at)) * 1440
                AS INTEGER) <> 1) AS julianday_wrong,
       SUM(ROUND((julianday(to_at) - julianday(from_at)) * 1440) <> 1)
           AS rounded_wrong,
       SUM((unixepoch(to_at) - unixepoch(from_at)) / 60 <> 1)
           AS unixepoch_wrong
  FROM minute_pair;
```

**실행 결과**

```text
+--------------+--------------+
| by_julianday | by_unixepoch |
+--------------+--------------+
| 0.999999940  |            1 |
+--------------+--------------+
+------------+-----------------+---------------+-----------------+
| pair_count | julianday_wrong | rounded_wrong | unixepoch_wrong |
+------------+-----------------+---------------+-----------------+
|       1440 |            1312 |             0 |               0 |
+------------+-----------------+---------------+-----------------+
```

가끔 틀리는 정도가 아니라 1,440번 중 1,312번 틀렸다. `julianday()`는 날짜를 소수로 돌려주므로 1분이 0.99999994분처럼 나오고, `CAST(… AS INTEGER)`가 소수점 아래를 버려 0분이 된다. `ROUND`로 반올림하면 전부 맞지만, 처음부터 정수 초를 빼는 `unixepoch()`가 단순하다.

## 실무에서 주의할 점

- **나눈 뒤에는 합계와 건수를 둘 다 확인한다.** 모자란 달력은 초 합계를 비교하면 드러난다. 등호가 만든 0초짜리 조각은 합계가 같아서 건수를 봐야 드러난다.
- **달력은 마지막 종료 시각까지 덮어야 한다.** 시작 시각의 최댓값으로 달력을 만들면 마지막 근무가 자정을 넘긴 몫이 빠진다.
- **진행 중인 구간의 처리를 정해 둔다.** 종료 시각이 NULL인 행은 에러 없이 사라진다. 빼는 것이 맞는지, 기준 시각까지 세는 것이 맞는지는 보고서의 용도가 정한다.
- **시각 문자열의 모양을 통일한다.** 날짜와 시각 사이에 공백 대신 `T`가 든 값이 섞이면 문자열 비교가 어긋난다. 5-C에서 `'2026-12-29T00:00:00'`은 같은 날 `'2026-12-29 23:59:59'`보다 나중으로 판정됐다. `datetime()`을 거치면 공백 모양으로 맞춰진다.
- **하루의 경계가 자정이 아닐 수 있다.** 오전 6시에 하루를 시작하는 사업장이라면 달력의 `day_start`와 `day_end`만 옮기면 된다. 자르는 식은 그대로다.

## 정리

- 자정을 넘긴 구간을 시작 날짜로 묶으면 다음 날 몫까지 첫날에 붙는다. 예제에서는 하루 36시간이 나왔다.
- 달력 표와 `시작 < 다음 날 00:00 AND 종료 > 그날 00:00`으로 잇고, `MAX`와 `MIN`으로 겹친 부분만 남긴다.
- 겹침 조건에 등호를 넣으면 자정에 끝난 근무가 다음 날 건수에 섞인다.
- 길이는 `unixepoch()`의 차로 잰다. `julianday()`의 차를 정수로 자르면 1분이 0분이 된다.

## 참고 자료

- [SQLite Date And Time Functions §1 Overview](https://www.sqlite.org/lang_datefunc.html#overview) — `unixepoch()`·`julianday()`·`datetime()`이 돌려주는 값
- [SQLite Date And Time Functions §2 Time Values](https://www.sqlite.org/lang_datefunc.html#time_values) — 구분자 `T`를 쓰는 입력 형식
- [SQLite Built-In Scalar SQL Functions — max(X,Y,...)](https://www.sqlite.org/lang_corefunc.html#max_scalar) — 인자가 여럿인 `max`·`min`과 집계 함수의 구분
- [SQLite The WITH Clause §3 Recursive Common Table Expressions](https://www.sqlite.org/lang_with.html#recursive_common_table_expressions) — 달력을 만든 재귀 CTE
- [The generate_series Table-Valued Function](https://www.sqlite.org/series.html) — 연속한 정수를 행으로 내주는 함수
