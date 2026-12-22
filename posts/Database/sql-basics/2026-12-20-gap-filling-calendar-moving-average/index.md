---
title: "매출이 없는 날도 0으로 채우기 — 빈 날짜가 빠지면 이동 평균이 틀리는 이유"
date: 2026-12-20
categories: [Database]
subcategory: sql-basics
track: basics
tags: [sql, date, recursive-cte, window-function, basics]
description: "GROUP BY로 일별 합계를 내면 판매가 없는 날은 행이 아예 없다. SQLite 3.49.1에서 재귀 CTE로 달력을 펼쳐 LEFT JOIN으로 0을 채우고, 빈 날이 빠진 채 낸 7일 이동 평균이 13일 치를 더해 77.1을 내던 것이 21.4로 바로잡히는 것을 확인한다."
difficulty: 입문
feature: gap-filling
environment: ["SQLite 3.49.1", "Python 3.13.5"]
verification: executed
verified: true
topic_id: db-157
---

## 들어가며

이번 글에서는 판매가 없어 결과에서 빠진 날짜를 0으로 채우고, 그 위에서 이동 평균을 바르게 내는 방법을 다룬다.

다음 상황을 가정해 보자. 12월 상반기 매출을 일별 차트로 만들어 보고해야 한다. `GROUP BY sale_date`로 합계를 내서 엑셀에 붙였더니 12월 1일 다음 칸이 2일, 그다음이 5일이다. 3일과 4일에 판매가 없었기 때문이다. 차트 도구는 빈 날을 모르니 2일과 5일을 선으로 바로 잇고, 보는 사람은 이틀 동안 매출이 0이었다는 것을 알 수 없다. 이때 흔히 결과를 엑셀로 옮겨 빈 날짜를 손으로 끼워 넣는데, 2주짜리 보고서에서도 빈 날이 6개였다. 더 큰 문제는 이 결과로 7일 이동 평균(그날을 포함한 최근 7일의 평균)을 내는 경우다. 아래 예제에서 12월 13일의 7일 평균은 실제로 21.4인데 빈 날이 빠진 결과로 계산하면 77.1이 나왔다.

## 개념

**일별 집계**는 날짜마다 합계를 한 행씩 내는 질의다. `GROUP BY`는 표에 **있는 값만** 묶을 수 있다. 판매가 없는 날은 `sale` 표에 그 날짜를 가진 행이 하나도 없으므로 결과에도 나오지 않는다. 0이 아니라 **행 자체가 없다**는 점이 중요하다.

이 문제를 푸는 방법은 "있어야 할 날짜 목록"을 따로 만들고 거기에 판매 데이터를 붙이는 것이다. 날짜 목록을 **달력 표**라고 부른다. 달력 표를 기준으로 `LEFT JOIN`(왼쪽 표의 행은 짝이 없어도 남기는 조인)을 하면 판매가 없는 날도 행으로 남고, 합계 자리에 NULL이 들어간다. 이 NULL을 `COALESCE(값, 0)`으로 0으로 바꾸면 된다.

달력 표는 실제 표로 만들어 둘 수도 있지만, SQLite에서는 **재귀 CTE**로 질의 안에서 바로 만들 수 있다. CTE(Common Table Expression)는 `WITH 이름 AS (...)`로 질의 앞에 붙이는 임시 결과이고, 재귀 CTE는 자기 자신을 다시 읽어 행을 하나씩 늘려 가는 CTE다.

## 구조

![12-13 기준 ROWS 6 PRECEDING 프레임이 빈 날을 채우기 전과 후에 덮는 범위](fig/rows-frame-sparse-vs-filled.svg)

> **출처**: [SQLite Window Functions §2.2 Frame Specifications](https://www.sqlite.org/windowfunctions.html#frame_specifications) (ROWS 프레임은 행 수로, RANGE 프레임은 ORDER BY 값의 차이로 경계를 정한다). 도식의 값은 아래 실습 [3]·[5] 출력과 같다.

7일 이동 평균은 보통 창 함수(window function)로 `AVG(total) OVER (ORDER BY day ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)`처럼 쓴다. "현재 행과 그 앞 6행의 평균"이라는 뜻이다. 여기서 6은 **행 수**이지 날짜 수가 아니다. 빈 날이 빠진 ①에서 12-13의 앞 6행은 12-01까지 거슬러 올라가 13일 치를 덮는다. 빈 날을 0으로 채운 ②에서는 앞 6행이 정확히 앞 6일이다.

## 동작 원리

달력 CTE는 두 부분으로 되어 있다.

```sql
WITH RECURSIVE calendar(day) AS (
    SELECT :start_day                          -- 첫 행: 시작일
    UNION ALL
    SELECT date(day, '+1 day') FROM calendar  -- 앞 행에 하루를 더한다
    WHERE day < :end_day                       -- 끝일에 닿으면 멈춘다
)
```

`UNION ALL` 앞의 `SELECT`가 첫 행을 만들고, 뒤의 `SELECT`가 방금 만든 행을 읽어 다음 행을 만든다. 새 행이 더 나오지 않으면 끝난다. `WHERE` 조건이 없으면 끝없이 행을 만들므로 반드시 멈출 조건을 둔다. `date(day, '+1 day')`는 SQLite 날짜 함수로, 월말을 넘으면 다음 달 1일을 돌려준다.

이 달력 행마다 `sale`에서 같은 날짜의 행을 찾아 붙인다. 실행계획을 보면 SQLite는 `sale`에 인덱스가 없어도 조인 순간에 임시 인덱스를 스스로 만들어 쓴다.

```text
>> EXPLAIN QUERY PLAN
>> WITH RECURSIVE calendar(day) AS (
>>     SELECT :start_day
>>     UNION ALL
>>     SELECT date(day, '+1 day') FROM calendar WHERE day < :end_day
>> )
>> SELECT c.day, COALESCE(SUM(s.amount), 0) AS total
>> FROM calendar AS c
>> LEFT JOIN sale AS s ON s.sale_date = c.day
>> GROUP BY c.day
>> -- 바인딩: {'start_day': '2026-12-01', 'end_day': '2026-12-14'}
QUERY PLAN
|--CO-ROUTINE calendar
|  |--SETUP
|  |  `--SCAN CONSTANT ROW
|  `--RECURSIVE STEP
|     `--SCAN calendar
|--SCAN c
|--SEARCH s USING AUTOMATIC COVERING INDEX (sale_date=?) LEFT-JOIN
`--USE TEMP B-TREE FOR GROUP BY
```

`SETUP`이 첫 행, `RECURSIVE STEP`이 하루씩 더하는 부분이다. `sale_date`에 인덱스를 만들면 `AUTOMATIC COVERING INDEX` 자리가 `USING INDEX idx_sale_date`로 바뀐다. 데이터가 많으면 질의마다 임시 인덱스를 만드는 비용이 들므로 인덱스를 미리 두는 편이 낫다.

## 실습 예제

판매 10건이 14일 중 8일에만 흩어져 있는 표로 시작한다. 전체 소스: [`code/`](code/)

```text
[sale]  10행
  sale_id | sale_date  | channel | amount
  --------+------------+---------+-------
        1 | 2026-12-01 | store   |    100
        2 | 2026-12-01 | online  |     20
        3 | 2026-12-02 | store   |     80
        4 | 2026-12-05 | online  |     60
        5 | 2026-12-05 | store   |     40
        6 | 2026-12-06 | store   |     90
        7 | 2026-12-07 | online  |     30
        8 | 2026-12-11 | store   |     70
        9 | 2026-12-13 | online  |     50
       10 | 2026-12-14 | store   |    110
```

`GROUP BY`만 하면 8행, 달력 CTE를 붙이면 14행이 나온다(`code/output.txt`에서 가져옴, 일부 줄임).

```text
== [1] 일별 합계 — GROUP BY 만 ==  (8행)
>> SELECT sale_date AS day, SUM(amount) AS total
>> FROM sale
>> GROUP BY sale_date
>>  ORDER BY day
    2026-12-01 |   120
    2026-12-02 |    80
    2026-12-05 |   100
    ...
== [2] 달력 CTE + LEFT JOIN ==  (14행)
>> WITH RECURSIVE calendar(day) AS (
>>     SELECT '2026-12-01'
>>     UNION ALL
>>     SELECT date(day, '+1 day') FROM calendar WHERE day < '2026-12-14'
>> )
>> SELECT c.day, COALESCE(SUM(s.amount), 0) AS total
>> FROM calendar AS c
>> LEFT JOIN sale AS s ON s.sale_date = c.day
>> GROUP BY c.day
>>  ORDER BY c.day
    2026-12-01 |   120
    2026-12-02 |    80
    2026-12-03 |     0
    2026-12-04 |     0
    2026-12-05 |   100
    ...
```

이제 7일 이동 평균이다. `frame_start`는 프레임(frame, 평균에 넣을 행의 범위) 안에서 가장 이른 날짜(`MIN(day) OVER w`), `rows_in_frame`은 프레임에 든 행 수다.

```text
== [3] 빈 날이 빠진 채 ROWS 6 PRECEDING ==  (8행)
>>         SELECT day, total,
>>                MIN(day) OVER w AS frame_start,
>>                COUNT(*) OVER w AS rows_in_frame,
>>                ROUND(AVG(total) OVER w, 1) AS avg_7
>>         FROM (
>> SELECT sale_date AS day, SUM(amount) AS total
>> FROM sale
>> GROUP BY sale_date
>> )
>>         WINDOW w AS (ORDER BY day ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)
>>         ORDER BY day
    day        | total | frame_start | rows_in_frame | avg_7
    2026-12-11 |    70 | 2026-12-01  |             6 |  81.7
    2026-12-13 |    50 | 2026-12-01  |             7 |  77.1
    2026-12-14 |   110 | 2026-12-02  |             7 |  75.7

== [5] 달력으로 채운 뒤 ROWS 6 PRECEDING ==  (14행)
>> WITH RECURSIVE calendar(day) AS (
>>     SELECT '2026-12-01'
>>     UNION ALL
>>     SELECT date(day, '+1 day') FROM calendar WHERE day < '2026-12-14'
>> )
>>         , daily AS (
>>             SELECT c.day, COALESCE(SUM(s.amount), 0) AS total
>>             FROM calendar AS c
>>             LEFT JOIN sale AS s ON s.sale_date = c.day
>>             GROUP BY c.day
>>         )
>>         SELECT day, total,
>>                MIN(day) OVER w AS frame_start,
>>                COUNT(*) OVER w AS rows_in_frame,
>>                ROUND(AVG(total) OVER w, 1) AS avg_7
>>         FROM daily
>>         WINDOW w AS (ORDER BY day ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)
>>         ORDER BY day
    2026-12-11 |    70 | 2026-12-05  |             7 |  41.4
    2026-12-13 |    50 | 2026-12-07  |             7 |  21.4
    2026-12-14 |   110 | 2026-12-08  |             7 |  32.9
```

[3]은 12-13에서 프레임이 12-01부터 시작한다. 판매가 없던 날이 빠진 만큼 더 먼 과거의 큰 매출이 섞여 들어가 평균이 세 배 넘게 부풀었다.

그러면 날짜 차이로 경계를 정하는 `RANGE` 프레임을 쓰면 채우지 않아도 될까. 날짜를 `julianday()`로 숫자로 바꿔 `RANGE BETWEEN 6 PRECEDING`을 걸어 봤다.

```text
== [4] 빈 날이 빠진 채 RANGE 6 PRECEDING (julianday) ==  (8행)
>>         SELECT day, total,
>>                MIN(day) OVER w AS frame_start,
>>                COUNT(*) OVER w AS rows_in_frame,
>>                ROUND(AVG(total) OVER w, 1) AS avg_7,
>>                ROUND(SUM(total) OVER w / 7.0, 1) AS sum_div_7
>>         FROM (
>> SELECT sale_date AS day, SUM(amount) AS total
>> FROM sale
>> GROUP BY sale_date
>> )
>>         WINDOW w AS (ORDER BY julianday(day) RANGE BETWEEN 6 PRECEDING AND CURRENT ROW)
>>         ORDER BY day
    day        | total | frame_start | rows_in_frame | avg_7 | sum_div_7
    2026-12-01 |   120 | 2026-12-01  |             1 | 120.0 |      17.1
    2026-12-11 |    70 | 2026-12-05  |             4 |  72.5 |      41.4
    2026-12-13 |    50 | 2026-12-07  |             3 |  50.0 |      21.4
    2026-12-14 |   110 | 2026-12-11  |             3 |  76.7 |      32.9
```

프레임의 날짜 범위는 맞게 잡혔다(12-13이면 12-07부터). 그런데 `AVG`는 여전히 50.0으로 틀렸다. `AVG`는 프레임에 **있는 행 수**로 나누는데 12-13의 프레임에는 판매가 있던 3일만 들어 있기 때문이다. 합계를 7로 직접 나눈 `sum_div_7`은 12-11 이후로 [5]와 같아졌다. 대신 12-01처럼 앞에 날이 7일이 안 되는 구간에서는 17.1이 나와, 있는 날만큼 나눈 [5]의 120.0과 다르다. `RANGE`로 피해 가려면 분모를 어떻게 잡을지까지 정해야 하므로 빈 날을 0으로 채우는 쪽이 읽기 쉽다.

## 실무에서 주의할 점

- **필터 조건은 `ON`에 둔다.** 온라인 매출만 보려고 `WHERE s.channel = 'online'`을 붙이면 14행이 4행으로 줄었다. 빈 날에는 `s.channel`이 NULL이라 `WHERE`에서 걸러지기 때문이다. `ON s.sale_date = c.day AND s.channel = 'online'`처럼 조인 조건에 넣어야 14행이 남는다.

  ```text
  == [6] 온라인만 — 조건을 WHERE 에 ==  (4행)
  == [7] 온라인만 — 조건을 ON 에 ==  (14행)
  ```

- **기간은 데이터가 아니라 보고서에서 정한다.** 달력의 시작과 끝을 `MIN(sale_date)`·`MAX(sale_date)`로 잡으면 12-01~12-14의 14일만 나왔다. 보고 기간이 11-29~12-16이라면 앞뒤의 빈 이틀씩은 데이터에 없으니 영영 나오지 않는다. 시작일과 끝일은 매개변수로 받는다.
- **날짜 표기를 `YYYY-MM-DD` 하나로 맞춘다.** `'2026-12-3'`으로 저장된 999원짜리 행을 넣어 봤더니 12-03 합계는 그대로 0이었다. 달력이 만든 `'2026-12-03'`과 글자가 달라 조인되지 않는다. `date('2026-12-3')`도 형식이 맞지 않아 NULL을 돌려줬다. SQLite는 날짜를 문자열로 저장하므로 넣을 때 형식을 지키지 않으면 에러 없이 빠진다.
- **재귀 CTE에는 반드시 멈출 조건을 둔다.** `WHERE day < :end_day`가 없으면 재귀 단계가 매번 새 행을 내므로 질의가 끝나지 않는다. 시작일과 끝일을 매개변수로 받을 때는 끝일이 비어 있는 경우도 막아 둔다.

## 정리

- `GROUP BY`는 있는 값만 묶으므로 판매가 없는 날은 0이 아니라 행이 없다.
- 재귀 CTE로 보고 기간의 달력을 만들고 `LEFT JOIN` + `COALESCE(SUM(...), 0)`으로 붙이면 빈 날이 0으로 남는다.
- `ROWS 6 PRECEDING`은 앞 6행이다. 빈 날이 빠진 결과에서는 13일 치를 더해 12-13의 평균이 21.4가 아니라 77.1이 됐다.
- `RANGE` 프레임은 날짜 범위는 맞추지만 `AVG`의 분모가 있는 행 수라 여전히 틀린다.

## 참고 자료

- [SQLite Window Functions §2.2 Frame Specifications](https://www.sqlite.org/windowfunctions.html#frame_specifications) — ROWS·RANGE 프레임의 경계 규칙
- [SQLite The WITH Clause §3 Recursive Common Table Expressions](https://www.sqlite.org/lang_with.html#recursive_common_table_expressions) — 첫 SELECT와 재귀 SELECT, UNION ALL
- [SQLite Date And Time Functions](https://www.sqlite.org/lang_datefunc.html) — `date()`의 수정자 `+N days`와 시간 값 형식
- [SQLite Query Planning §Automatic Indexes](https://www.sqlite.org/optoverview.html#autoindex) — 조인 중에 임시 인덱스를 만드는 동작
