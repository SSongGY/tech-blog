---
title: "두 날짜 사이 영업일 세기 — 주말과 공휴일 표를 빼는 두 가지 방법"
date: 2026-12-10
categories: [Database]
subcategory: sql-basics
track: basics
tags: [sql, date, calendar, basics]
description: "SQLite 3.49.1로 문의 6건의 처리 영업일을 셌다. 날짜를 하루씩 펼쳐 세는 방법과 평일 수 식에서 휴무일을 빼는 방법은 1,830쌍 전부에서 같았다. 토요일 휴무일까지 빼면 하루가 모자랐고, strftime('%w')를 숫자 0·6과 비교하면 주말이 한 번도 걸리지 않았다."
difficulty: 입문
environment: ["SQLite 3.49.1", "Python 3.13.5"]
verification: executed
verified: true
topic_id: db-148
---

## 들어가며

이번 글에서는 두 날짜 사이에서 주말과 휴무일을 빼고 실제 일한 날이 며칠인지 세는 방법을 다룬다.

다음 상황을 가정해 보자. 고객 문의 처리 기한 보고서를 맡아 문의마다 "접수부터 완료까지 며칠 걸렸나"를
뽑아야 한다. 처음에는 완료일에서 접수일을 빼면 끝이라 생각한다. 그런데 금요일에 접수해 월요일에 끝낸 문의는
3일이 걸린 것으로 찍히고, 실제로 일한 날은 이틀이다. 그래서 많은 사람이 결과를 엑셀로 내려받아 달력을 옆에 두고
한 줄씩 주말과 휴무일을 빼 나간다. 문의가 한 달에 수백 건이면 매달 수백 번 달력을 보는 일이 된다.
SQL 안에서 영업일을 세는 방법을 알면 이 작업이 질의 한 번으로 끝난다.

## 개념

**영업일**은 주말(토·일)도 아니고 회사가 정한 휴무일도 아닌 날이다. 주말은 날짜만 보면 계산되지만 휴무일은
회사마다 다르므로 **휴무일 표**를 따로 두어야 한다. 이 글은 두 가지 방법으로 센다.

| 방법 | 하는 일 | 장점 | 약점 |
|---|---|---|---|
| A. 날짜를 펼쳐 세기 | 재귀 CTE로 시작일부터 끝날까지 하루씩 행을 만들고 조건에 맞는 날을 센다 | 규칙이 그대로 보인다 | 구간이 길면 만드는 행이 많다 |
| B. 식으로 세기 | 평일 수를 산술식으로 구하고, 평일에 낀 휴무일 수만 뺀다 | 행을 만들지 않는다 | 식이 맞는지 따로 확인해야 한다 |

**재귀 CTE**(Common Table Expression, 자기 자신을 다시 부르는 `WITH` 절)는 한 행에서 출발해 조건이 맞는 동안
행을 하나씩 덧붙인다. **요일 번호**는 SQLite의 `strftime('%w', 날짜)`가 돌려준다. 0이 일요일, 6이 토요일이다.

## 구조

![문의 6의 날짜 8칸과 방법 A·B, 틀린 B가 센 영업일](fig/business-days-ticket6.svg)

> **출처**: [SQLite — Date And Time Functions](https://www.sqlite.org/lang_datefunc.html) (strftime 치환 기호 표의 %w), 숫자는 이 글의 실습 [1]·[2]·[3]·[3-1] 출력

문의 6은 금요일에 접수해 다음 주 금요일에 끝났다. 8일 중 주말이 이틀, 수요일 휴무일이 하루라 영업일은 5일이다.
그런데 토요일인 3월 28일도 휴무일 표에 들어 있다. 이날은 주말이기도 해서, 평일 수에서 휴무일을 빼는 방법 B가
요일을 확인하지 않으면 이날을 한 번 더 빼 4일이 된다.

## 동작 원리

**① 방법 A는 날짜를 행으로 만든다.** 재귀 CTE의 첫 `SELECT`가 접수일 행을 만들고, 두 번째 `SELECT`가
`date(d, '+1 day')`로 다음 날 행을 덧붙인다. `d < closed_on`이 거짓이 되면 멈춘다. 그 결과에서 주말과 휴무일을
`WHERE`로 거른 뒤 `COUNT(*)` 한다.

**② 방법 B는 기준일부터 센 평일 수의 차를 쓴다.** 월요일인 날을 기준일로 잡으면, 기준일부터 n일 동안의 평일 수는
`(n / 7) * 5 + min(n % 7, 5)`다. 한 주 7일 중 앞 5일이 평일이고, 남는 날 중 처음 5일까지만 평일이기 때문이다.
시작일 이전까지의 평일 수를 끝날 다음 날 이전까지의 평일 수에서 빼면 양 끝을 포함한 구간의 평일 수가 된다.
이 글은 기준일로 2001-01-01을 썼고, 실습 [1]에서 이날의 `%w`가 1(월요일)인 것을 확인했다.

**③ 휴무일은 평일에 낀 것만 뺀다.** 휴무일 표는 요일과 상관없이 날짜를 적는다. 토요일 체육대회의 대체 휴무처럼
주말에 겹친 휴무일이 있으면, 그날은 이미 평일 수에 들어 있지 않다. 그러니 휴무일을 셀 때도 `%w`가 0·6이 아닌 것만
센다.

## 실습 예제

전체 소스: [`code/`](code/) · 실행 기록: [`code/output.txt`](code/output.txt)

`ticket` 표(문의 6건)와 `holiday` 표(휴무일 3일)를 쓴다. 날짜는 `'YYYY-MM-DD'` 문자열이다. 표 정의와 전체 행은
`output.txt` 앞부분에 있다.

```text
[1] strftime('%w') 요일 번호
>> SELECT d, strftime('%w', d) AS dow, typeof(strftime('%w', d)) AS dow_type
>> FROM (SELECT '2001-01-01' AS d UNION ALL SELECT '2026-03-01'
>>       UNION ALL SELECT '2026-03-07' UNION ALL SELECT '2026-03-28')
    ('d', 'dow', 'dow_type')
    ('2001-01-01', '1', 'text')
    ('2026-03-01', '0', 'text')
    ('2026-03-07', '6', 'text')
    ('2026-03-28', '6', 'text')

[1-1] 주말 판정 — 문자열과 비교 vs 숫자와 비교
>> SELECT d,
>>        strftime('%w', d) IN ('0', '6') AS weekend_text,
>>        strftime('%w', d) IN (0, 6)     AS weekend_number,
>>        CAST(strftime('%w', d) AS INTEGER) IN (0, 6) AS weekend_cast
>> FROM (SELECT '2026-03-07' AS d UNION ALL SELECT '2026-03-08'
>>       UNION ALL SELECT '2026-03-09')
    ('d', 'weekend_text', 'weekend_number', 'weekend_cast')
    ('2026-03-07', 1, 0, 1)
    ('2026-03-08', 1, 0, 1)
    ('2026-03-09', 0, 0, 0)
```

`strftime('%w')`의 결과는 숫자가 아니라 `text`다. 그래서 `IN (0, 6)`처럼 숫자와 비교하면 토요일(3/7)과
일요일(3/8)도 0(거짓)이 나왔다. SQLite는 함수 결과처럼 **친화도**(affinity, 비교 전에 값을 어느 타입으로 바꿀지
정하는 성질)가 없는 식을 비교할 때 타입을 바꾸지 않고, 정수는 어떤 문자열보다도 작다고 본다. 문자열 `'0'`, `'6'`과
비교하거나 `CAST(... AS INTEGER)`로 바꾸면 제대로 걸린다. 에러 없이 틀린 결과를 내므로 가장 찾기 어려운 실수다.

```text
[2] 방법 A — 날짜를 펼쳐 센 영업일 (양 끝 포함)
>> WITH RECURSIVE day(ticket_id, d, closed_on) AS (
>>     SELECT ticket_id, received_on, closed_on FROM ticket
>>     UNION ALL
>>     SELECT ticket_id, date(d, '+1 day'), closed_on FROM day
>>     WHERE d < closed_on
>> )
>> SELECT ticket_id, COUNT(*) AS business_days
>> FROM day
>> WHERE strftime('%w', d) NOT IN ('0', '6')
>>   AND d NOT IN (SELECT holiday_on FROM holiday)
>> GROUP BY ticket_id ORDER BY ticket_id
    ('ticket_id', 'business_days')
    (1, 5)
    (2, 2)
    (3, 2)
    (4, 1)
    (5, 6)
    (6, 5)
```

```text
[3] 방법 B — 평일 수 식에서 평일 휴무일만 뺀 영업일
>> SELECT t.ticket_id, t.received_on, t.closed_on,
>>                     (
>>     ((CAST(julianday(date(t.closed_on, '+1 day')) - julianday('2001-01-01') AS INTEGER) / 7) * 5
>>      + min(CAST(julianday(date(t.closed_on, '+1 day')) - julianday('2001-01-01') AS INTEGER) % 7, 5))
>>  -
>>     ((CAST(julianday(t.received_on) - julianday('2001-01-01') AS INTEGER) / 7) * 5
>>      + min(CAST(julianday(t.received_on) - julianday('2001-01-01') AS INTEGER) % 7, 5))
>> ) AS weekdays,
>>                     (SELECT COUNT(*) FROM holiday h
>>                      WHERE h.holiday_on BETWEEN t.received_on AND t.closed_on
>>                        AND strftime('%w', h.holiday_on) NOT IN ('0', '6'))
>>                         AS weekday_holidays,
>>                     (
>>     ((CAST(julianday(date(t.closed_on, '+1 day')) - julianday('2001-01-01') AS INTEGER) / 7) * 5
>>      + min(CAST(julianday(date(t.closed_on, '+1 day')) - julianday('2001-01-01') AS INTEGER) % 7, 5))
>>  -
>>     ((CAST(julianday(t.received_on) - julianday('2001-01-01') AS INTEGER) / 7) * 5
>>      + min(CAST(julianday(t.received_on) - julianday('2001-01-01') AS INTEGER) % 7, 5))
>> )
>>                     - (SELECT COUNT(*) FROM holiday h
>>                        WHERE h.holiday_on BETWEEN t.received_on AND t.closed_on
>>                          AND strftime('%w', h.holiday_on) NOT IN ('0', '6'))
>>                         AS business_days
>>              FROM ticket t ORDER BY t.ticket_id
    ('ticket_id', 'received_on', 'closed_on', 'weekdays', 'weekday_holidays', 'business_days')
    (1, '2026-03-02', '2026-03-06', 5, 0, 5)
    (2, '2026-03-06', '2026-03-09', 2, 0, 2)
    (3, '2026-03-07', '2026-03-10', 2, 0, 2)
    (4, '2026-03-10', '2026-03-10', 1, 0, 1)
    (5, '2026-03-13', '2026-03-23', 7, 1, 6)
    (6, '2026-03-27', '2026-04-03', 6, 1, 5)
```

```text
[3-1] 휴무일을 요일 확인 없이 빼면
>> SELECT t.ticket_id,
>>                     (
>>     ((CAST(julianday(date(t.closed_on, '+1 day')) - julianday('2001-01-01') AS INTEGER) / 7) * 5
>>      + min(CAST(julianday(date(t.closed_on, '+1 day')) - julianday('2001-01-01') AS INTEGER) % 7, 5))
>>  -
>>     ((CAST(julianday(t.received_on) - julianday('2001-01-01') AS INTEGER) / 7) * 5
>>      + min(CAST(julianday(t.received_on) - julianday('2001-01-01') AS INTEGER) % 7, 5))
>> )
>>                     - (SELECT COUNT(*) FROM holiday h
>>                        WHERE h.holiday_on BETWEEN t.received_on AND t.closed_on)
>>                         AS business_days_wrong
>>              FROM ticket t ORDER BY t.ticket_id
    ('ticket_id', 'business_days_wrong')
    (1, 5)
    (2, 2)
    (3, 2)
    (4, 1)
    (5, 6)
    (6, 4)
```

두 방법이 여섯 건 모두 같은 값을 냈다. [3-1]에서 문의 6만 4로 줄었는데, 구간 안의 휴무일 두 날 중 하나가 토요일이기
때문이다.

식이 우연히 맞았을 수도 있으니 더 넓게 맞춰 봤다. 2026-03-01부터 60일 동안 시작일과 끝날을 고를 수 있는 모든
쌍(1,830개)에 두 방법을 돌렸다(휴무일은 빼고 평일 수만 비교).

```text
[5] 두 방법을 모든 (시작, 끝) 쌍에 맞춰 보기
>> WITH by_calendar AS (
>>                  SELECT p.start_on, p.end_on,
>>                         (SELECT COUNT(*) FROM span_day c
>>                          WHERE c.d BETWEEN p.start_on AND p.end_on
>>                            AND strftime('%w', c.d) NOT IN ('0', '6')) AS a_count,
>>                         (
>>     ((CAST(julianday(date(p.end_on, '+1 day')) - julianday('2001-01-01') AS INTEGER) / 7) * 5
>>      + min(CAST(julianday(date(p.end_on, '+1 day')) - julianday('2001-01-01') AS INTEGER) % 7, 5))
>>  -
>>     ((CAST(julianday(p.start_on) - julianday('2001-01-01') AS INTEGER) / 7) * 5
>>      + min(CAST(julianday(p.start_on) - julianday('2001-01-01') AS INTEGER) % 7, 5))
>> ) AS b_count
>>                  FROM span_pair p
>>              )
>>              SELECT COUNT(*) AS pairs,
>>                     SUM(a_count = b_count) AS matched,
>>                     SUM(a_count <> b_count) AS mismatched
>>              FROM by_calendar
    ('pairs', 'matched', 'mismatched')
    (1830, 1830, 0)
```

다음은 "며칠 걸렸나"의 정의 문제다. 같은 문의에서 세 가지 숫자가 나온다.

```text
[4] 끝날을 넣느냐에 따라 갈리는 일수
>> SELECT t.ticket_id, t.received_on, t.closed_on,
>>                     CAST(julianday(t.closed_on) - julianday(t.received_on) AS INTEGER)
>>                         AS julian_diff,
>>                     (
>>     ((CAST(julianday(date(t.closed_on, '+1 day')) - julianday('2001-01-01') AS INTEGER) / 7) * 5
>>      + min(CAST(julianday(date(t.closed_on, '+1 day')) - julianday('2001-01-01') AS INTEGER) % 7, 5))
>>  -
>>     ((CAST(julianday(t.received_on) - julianday('2001-01-01') AS INTEGER) / 7) * 5
>>      + min(CAST(julianday(t.received_on) - julianday('2001-01-01') AS INTEGER) % 7, 5))
>> ) AS weekdays_inclusive,
>>                     (
>>     ((CAST(julianday(date(t.closed_on, '+1 day')) - julianday('2001-01-01') AS INTEGER) / 7) * 5
>>      + min(CAST(julianday(date(t.closed_on, '+1 day')) - julianday('2001-01-01') AS INTEGER) % 7, 5))
>>  -
>>     ((CAST(julianday(date(t.received_on, '+1 day')) - julianday('2001-01-01') AS INTEGER) / 7) * 5
>>      + min(CAST(julianday(date(t.received_on, '+1 day')) - julianday('2001-01-01') AS INTEGER) % 7, 5))
>> )
>>                         AS weekdays_after_receipt
>>              FROM ticket t ORDER BY t.ticket_id
    ('ticket_id', 'received_on', 'closed_on', 'julian_diff', 'weekdays_inclusive', 'weekdays_after_receipt')
    (1, '2026-03-02', '2026-03-06', 4, 5, 4)
    (2, '2026-03-06', '2026-03-09', 3, 2, 1)
    (3, '2026-03-07', '2026-03-10', 3, 2, 2)
    (4, '2026-03-10', '2026-03-10', 0, 1, 0)
    (5, '2026-03-13', '2026-03-23', 10, 7, 6)
    (6, '2026-03-27', '2026-04-03', 7, 6, 5)
```

월요일 접수·금요일 완료인 문의 1은 날짜 차로 4, 양 끝 포함 평일로 5, 접수 다음 날부터 세면 4다. 같은 날 끝낸
문의 4는 1과 0으로 갈린다. 금요일 접수·월요일 완료인 문의 2는 날짜 차 3이 평일 수 2보다 크다.

마지막은 달력 표다. 영업일 여부를 날짜마다 미리 저장해 두면 "접수 후 3영업일째"처럼 기한을 구하는 질의가 쉬워진다.

```text
[6] 접수 후 3영업일째 기한 (접수일은 세지 않는다)
>> INSERT INTO work_calendar
>> SELECT d,
>>        strftime('%w', d) NOT IN ('0', '6')
>>        AND d NOT IN (SELECT holiday_on FROM holiday)
>> FROM span_day;
>> SELECT t.ticket_id, t.received_on,
>>        (SELECT c.cal_on FROM work_calendar c
>>         WHERE c.cal_on > t.received_on AND c.is_business_day = 1
>>         ORDER BY c.cal_on LIMIT 1 OFFSET 2) AS due_on,
>>        t.closed_on,
>>        t.closed_on <= (SELECT c.cal_on FROM work_calendar c
>>                        WHERE c.cal_on > t.received_on
>>                          AND c.is_business_day = 1
>>                        ORDER BY c.cal_on LIMIT 1 OFFSET 2) AS on_time
>> FROM ticket t ORDER BY t.ticket_id
    ('ticket_id', 'received_on', 'due_on', 'closed_on', 'on_time')
    (1, '2026-03-02', '2026-03-05', '2026-03-06', 0)
    (2, '2026-03-06', '2026-03-11', '2026-03-09', 1)
    (3, '2026-03-07', '2026-03-11', '2026-03-10', 1)
    (4, '2026-03-10', '2026-03-13', '2026-03-10', 1)
    (5, '2026-03-13', '2026-03-19', '2026-03-23', 0)
    (6, '2026-03-27', '2026-04-02', '2026-04-03', 0)
```

`is_business_day = 1`인 날을 접수일 다음부터 차례로 세워 `LIMIT 1 OFFSET 2`로 세 번째 날을 골랐다. 문의 5는
3월 18일 휴무일을 건너뛰어 기한이 19일이 됐고, 토요일에 접수된 문의 3은 월요일부터 세어 수요일이 기한이다.

## 실무에서 주의할 점

**① 요일 번호는 문자열이다.** `strftime('%w')`는 `text`를 돌려준다. 숫자와 비교하면 [1-1]처럼 에러 없이 모든
날이 평일로 판정된다. `IN ('0', '6')`으로 쓰거나 `CAST`로 바꾼다. 다른 DB는 요일 함수와 번호 체계가 다르다
(일요일을 0으로 보는지 7로 보는지 등). 옮길 때 다시 확인한다.

**② "며칠 걸렸나"의 정의를 먼저 정한다.** 날짜 차, 양 끝 포함, 접수 다음 날부터 중 무엇을 쓰느냐에 따라 같은
문의가 0일도 되고 1일도 된다. 처리 기한 규정이 있으면 그 문구("접수일 다음 날부터 기산")를 질의 주석에 함께 적는다.

**③ 주말에 겹친 휴무일을 두 번 빼지 않는다.** 휴무일 표에는 요일과 상관없이 날짜가 들어간다. 평일 수에서 빼는
방식이면 휴무일도 평일인 것만 센다([3-1]).

**④ 기준일이 월요일이 아니면 식이 틀린다.** 방법 B의 식은 기준일이 월요일이라는 가정 위에 있다. 기준일을 바꿨다면
[5]처럼 모든 쌍을 방법 A와 맞춰 보는 확인을 다시 돌린다.

**⑤ 자주 쓰면 달력 표를 만든다.** 재귀 CTE는 질의할 때마다 날짜 행을 새로 만든다. 날짜별 영업일 여부를 저장한
표를 두면 휴무일 규칙이 한곳에 모이고, [6]의 기한 계산처럼 "n번째 영업일"을 고르는 질의도 단순해진다. 휴무일이
새로 정해지면 그 표만 고친다.

## 정리

- 영업일은 주말이 아니고 휴무일 표에도 없는 날이다. 휴무일은 회사마다 다르므로 표로 둔다.
- 날짜를 펼쳐 세는 방법과 평일 수 식에서 평일 휴무일을 빼는 방법은 60일 구간 1,830쌍 전부에서 같은 값을 냈다.
- `strftime('%w')`는 문자열이다. 숫자 0·6과 비교하면 주말이 하나도 걸리지 않는다.
- 토요일에 겹친 휴무일을 요일 확인 없이 빼면 하루가 모자란다.
- 끝날 포함 여부를 먼저 정하고, 자주 쓰면 달력 표를 만든다.

## 참고 자료

- [SQLite — Date And Time Functions](https://www.sqlite.org/lang_datefunc.html) — `strftime()`의 `%w`(0~6, 일요일 0), `date()`의 `+N days` 수정자, `julianday()`
- [SQLite — Datatypes In SQLite Version 3: Comparison Expressions](https://www.sqlite.org/datatype3.html#comparison_expressions) — 친화도가 없는 식의 비교, 정수와 문자열의 크기 순서
- [SQLite — The WITH Clause: Recursive Common Table Expressions](https://www.sqlite.org/lang_with.html#recursive_common_table_expressions) — 재귀 CTE의 동작
- 같은 저장소: [날짜·시간 저장과 계산](../2026-10-01-sql-date-time-storage-arithmetic/index.md), [strftime으로 주·분기 묶기](../2026-10-30-strftime-week-quarter/index.md), [재귀 CTE로 계층 펼치기](../2026-10-07-recursive-cte-hierarchy/index.md), [연속 일수 찾기](../2026-11-07-sql-gaps-and-islands-consecutive-days/index.md)
