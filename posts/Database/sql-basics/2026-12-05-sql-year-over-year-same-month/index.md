---
title: "전년 동기 대비 매출 구하기 — 빠진 달과 2월 29일에서 숫자가 틀어지는 이유"
date: 2026-12-05
categories: [Database]
subcategory: sql-basics
track: basics
tags: [sql, date, self-join, basics]
description: "월별 매출을 전년 같은 달과 나란히 놓는 두 방법을 SQLite 3.49.1로 비교했다. 빠진 달이 하나 있으면 LAG(12)는 2026년 3월을 2025년 2월과 비교하고, 2024-02-29를 1년 빼면 기본은 3월 1일, floor는 2월 28일이 되어 어느 쪽이든 전년 하루가 두 번 세어졌다."
difficulty: 입문
feature: year-over-year
environment: ["SQLite 3.49.1", "Python 3.13.5"]
verification: executed
verified: true
topic_id: db-143
---

## 들어가며

이번 글에서는 이번 달 매출을 작년 같은 달과 나란히 놓고 비교하는 SQL을 다룬다.

다음 상황을 가정해 보자. 월별 매출을 정리해 보고했더니 "작년 같은 달보다 얼마나 늘었나"라는 질문이 돌아온다.
보통은 월별 합계를 엑셀로 내려받아 올해 열 옆에 작년 열을 붙이고, 행을 손으로 맞춘 뒤 증감률 수식을 끌어내린다.
12개월이면 12번 맞추고, 중간에 휴점해서 행이 없는 달이 하나라도 있으면 그 아래가 전부 한 칸씩 밀린다.
SQL 안에서 하면 맞추는 일은 사라지지만, 날짜를 1년 미는 방법에 따라 같은 종류의 실수가 숨어 들어온다.

## 개념

**전년 동기 대비**(YoY, year over year)는 이번 기간의 값을 1년 전 같은 기간의 값과 비교한 것이다.
증감률은 `(올해 − 전년) / 전년 × 100`으로 구한다. SQL에서 "1년 전 같은 행"을 찾는 방법은 두 가지다.

| 방법 | 쓰는 것 | 무엇을 기준으로 찾나 |
|---|---|---|
| 앞 행 집기 | `LAG(amount, 12) OVER (ORDER BY 월)` | 정렬했을 때 **12행 앞** |
| 자기 조인 | `LEFT JOIN 같은표 ON 전년.월 = date(올해.월, '-1 year')` | **날짜 값**이 1년 앞인 행 |

`LAG`는 윈도우 함수(행을 줄이지 않고 다른 행의 값을 옆에 가져오는 함수)이고, 자기 조인은 같은 표를 두 번
불러 서로 붙이는 조인이다. `date()`의 두 번째 인자 `'-1 year'`는 **수정자**(날짜를 바꾸는 지시)다.

## 구조

![2024년 날짜를 1년 빼서 2023년에 붙일 때 2월 29일이 가는 곳](fig/leap-day-mapping.svg)

> **출처**: [SQLite — Date And Time Functions §3 Modifiers](https://www.sqlite.org/lang_datefunc.html#modifiers) (ceiling·floor 수정자와 기본값), [SQLite 3.46.0 Release Notes](https://www.sqlite.org/releaselog/3_46_0.html) (ceiling·floor 추가), 날짜와 금액은 이 글의 실습 데이터

괄호 안 숫자는 그날 매출이다. 2024년은 윤년이라 2월 29일이 있고 2023년에는 없다. 그래서 2024-02-29에서
1년을 빼면 존재하지 않는 2023-02-29가 나오고, SQLite가 그것을 다른 날로 정해야 한다.

## 동작 원리

**① LAG는 날짜를 보지 않는다.** 정렬된 행을 12개 거슬러 올라갈 뿐이다. 모든 달에 행이 있으면 12행 앞이 곧
작년 같은 달이지만, 한 달이 비면 그 뒤 몇 달 동안 12행 앞이 작년 **전월**이 된다.

**② 자기 조인은 날짜 값으로 짝을 찾는다.** 이 글의 표는 달을 그 달 1일(`'2026-03-01'`)로 저장한다.
1일에서 1년을 빼면 항상 실제로 있는 날이 나오므로 어느 달이든 정확히 전년 같은 달의 키가 된다.
짝이 없으면 `LEFT JOIN`이 NULL을 남기고, NULL이 낀 산술은 NULL이 되어 증감률도 NULL로 나온다.

**③ 없는 날짜는 수정자가 정한다.** SQLite 문서는 2024-02-29의 1년 뒤가 2월 28일인지 3월 1일인지 합의된 답이
없다고 적고, 3.46.0부터 `ceiling`과 `floor` 수정자로 고르게 했다. 기본은 `ceiling`이다. `floor`는 전월 말일로
정한다고 문서에 적혀 있다. 실습 [3]에서 2025-03-31에서 한 달을 빼자 기본값은 `2025-03-03`을 냈다.
없는 2월 31일을 사흘 넘친 날로 계산한 결과다. 3월 1일이 아니라는 점은 문서 문장만으로는 알기 어렵다.

## 실습 예제

전체 소스: [`code/`](code/) · 실행 기록: [`code/output.txt`](code/output.txt)

월 합계 표 `month_total`(2025-01~2026-06, **2025-03 행 없음**)과 일별 표 `daily_sale`(2023·2024년 2월 말~3월 초)을
쓴다. 컬럼 정의와 행은 `output.txt` 앞부분에 있다.

```text
[1] LAG(amount, 12) — 2026 년 행만 보면
>> SELECT * FROM (
>>     SELECT sale_month,
>>            amount,
>>            LAG(sale_month, 12) OVER (ORDER BY sale_month) AS lag_month,
>>            LAG(amount, 12)     OVER (ORDER BY sale_month) AS lag_amount
>>     FROM month_total
>>     ORDER BY sale_month
>> ) WHERE sale_month >= '2026-01-01'
    ('sale_month', 'amount', 'lag_month', 'lag_amount')
    ('2026-01-01', 130, None, None)
    ('2026-02-01', 125, '2025-01-01', 120)
    ('2026-03-01', 140, '2025-02-01', 110)
    ('2026-04-01', 155, '2025-04-01', 150)

[2] date(월, '-1 year') 로 LEFT JOIN
>> SELECT c.sale_month,
>>        c.amount,
>>        p.sale_month AS prev_month,
>>        p.amount     AS prev_amount,
>>        ROUND(100.0 * (c.amount - p.amount) / p.amount, 1) AS growth_pct
>> FROM month_total AS c
>> LEFT JOIN month_total AS p
>>        ON p.sale_month = date(c.sale_month, '-1 year')
>> WHERE c.sale_month >= '2026-01-01'
>> ORDER BY c.sale_month
    ('sale_month', 'amount', 'prev_month', 'prev_amount', 'growth_pct')
    ('2026-01-01', 130, '2025-01-01', 120, 8.3)
    ('2026-02-01', 125, '2025-02-01', 110, 13.6)
    ('2026-03-01', 140, None, None, None)
    ('2026-04-01', 155, '2025-04-01', 150, 3.3)
```

[1]에서 2026년 2월은 2025년 **1월**, 3월은 2025년 **2월**과 비교됐다. 2025-03 하나가 빠져 2025년 행이 11개뿐이라
12행 앞이 한 달씩 당겨진 것이다. 2026년 1월은 12행 앞이 없어 NULL이다. 4월부터는 다시 맞는다.
[2]는 2026년 3월만 NULL로 비우고 나머지는 같은 달끼리 붙였다.

```text
[3] date 수정자 결과
>> SELECT '2024-02-29 -1 year'        , date('2024-02-29', '-1 year')
>> UNION ALL SELECT '2024-02-29 -1 year floor'  , date('2024-02-29', '-1 year', 'floor')
>> UNION ALL SELECT '2024-02-29 +1 year'        , date('2024-02-29', '+1 year')
>> UNION ALL SELECT '2025-03-31 -1 month'       , date('2025-03-31', '-1 month')
>> UNION ALL SELECT '2025-03-31 -1 month floor' , date('2025-03-31', '-1 month', 'floor')
>> UNION ALL SELECT '2025-03-31 start of month -1 month',
>>                  date('2025-03-31', 'start of month', '-1 month')
>> UNION ALL SELECT '2024-03-01 -365 days'      , date('2024-03-01', '-365 days')
    ('2024-02-29 -1 year', '2023-03-01')
    ('2024-02-29 -1 year floor', '2023-02-28')
    ('2025-03-31 -1 month', '2025-03-03')
    ('2025-03-31 -1 month floor', '2025-02-28')
    ('2025-03-31 start of month -1 month', '2025-02-01')
    ('2024-03-01 -365 days', '2023-03-02')
```

## 실무에서 주의할 점

**① 일 단위로 조인해 기간을 더하면 전년 하루가 두 번 세어진다.** 2024-02-27~03-02의 날마다 1년을 빼서
붙이고 합계를 냈다.

```text
[5] 2024-02-27 ~ 03-02 와 전년 같은 기간의 합계
>> SELECT SUM(c.amount), SUM(p.amount)
>> FROM daily_sale AS c
>> LEFT JOIN daily_sale AS p
>>        ON p.sale_date = date(c.sale_date, '-1 year' )
>> WHERE c.sale_date BETWEEN '2024-02-27' AND '2024-03-02'
>> SELECT SUM(c.amount), SUM(p.amount)
>> FROM daily_sale AS c
>> LEFT JOIN daily_sale AS p
>>        ON p.sale_date = date(c.sale_date, '-1 year' , 'floor')
>> WHERE c.sale_date BETWEEN '2024-02-27' AND '2024-03-02'
>> SELECT (SELECT SUM(amount) FROM daily_sale
>>          WHERE sale_date BETWEEN '2024-02-27' AND '2024-03-02'),
>>        (SELECT SUM(amount) FROM daily_sale
>>          WHERE sale_date BETWEEN date('2024-02-27', '-1 year')
>>                              AND date('2024-03-02', '-1 year'))
    조인 합계(ceiling) : 올해 75, 전년 93
    조인 합계(floor)   : 올해 75, 전년 74
    범위 합계          : 올해 75, 전년 63
```

전년 같은 기간(2023-02-27~03-02)의 실제 합은 10+11+30+12 = 63이다. 기본값은 2월 29일과 3월 1일이 둘 다
2023-03-01(30)에 붙어 30을 한 번 더 셌고(93), floor는 2월 28일(11)을 한 번 더 셌다(74).
`floor`로 바꾸는 것은 해결책이 아니다. 기간을 비교할 때는 **양 끝 날짜만 1년 밀고 그 범위의 행을 더한다**.

**② `'-365 days'`는 1년 빼기가 아니다.** 윤년을 지나면 하루가 어긋난다. [3]에서 2024-03-01에서 365일을
빼자 2023-03-02가 나왔다. 달력상 같은 날을 원하면 `'-1 year'`를 쓴다.

**③ 월말 날짜로 달을 저장하지 않는다.** 3월 31일에서 한 달을 빼면 기본값은 3월 3일이 되어 2월 키와 영영
만나지 않는다. 달은 1일로 저장하거나, 계산할 때 `'start of month'`를 먼저 붙인다([3]의 마지막에서 두 번째 줄).

**④ `date()`는 올해 쪽에 씌운다.** 같은 조건을 어느 쪽 컬럼에 함수를 씌우느냐로 실행계획이 갈렸다.

```text
[6-1] 실행계획 — 전년 쪽 키를 그대로 두고 올해 쪽에 date()
>> EXPLAIN QUERY PLAN
>> SELECT c.sale_month, p.amount
>> FROM month_total AS c
>> LEFT JOIN month_total AS p ON p.sale_month = date(c.sale_month, '-1 year')
    |--SCAN c USING COVERING INDEX sqlite_autoindex_month_total_1
    `--SEARCH p USING INDEX sqlite_autoindex_month_total_1 (sale_month=?) LEFT-JOIN
[6-2] 실행계획 — 전년 쪽 컬럼에 date() 를 씌우면
>> EXPLAIN QUERY PLAN
>> SELECT c.sale_month, p.amount
>> FROM month_total AS c
>> LEFT JOIN month_total AS p ON date(p.sale_month, '+1 year') = c.sale_month
    |--SCAN c USING COVERING INDEX sqlite_autoindex_month_total_1
    `--SCAN p LEFT-JOIN
```

[6-1]은 올해 행마다 전년 키를 계산해 기본키 인덱스로 한 번에 찾는다(`SEARCH`). [6-2]는 `p.sale_month`에
함수가 씌워져 인덱스를 못 쓰고, 올해 행마다 전년 표를 처음부터 훑는다(`SCAN p`).

## 정리

- `LAG(…, 12)`는 날짜가 아니라 행 수로 센다. 빠진 달이 하나 있으면 엉뚱한 달과 비교하고 에러는 나지 않는다.
- 자기 조인은 `date(올해, '-1 year')`로 키를 만들어 붙인다. 빠진 달은 NULL로 드러난다.
- 2024-02-29에서 1년을 빼면 기본은 2023-03-01, `floor`는 2023-02-28이다. 어느 쪽이든 전년 하루가 두 번 붙는다.
- 기간 합계는 양 끝만 밀어 범위로 더한다. 달은 1일로 저장하고, 함수는 올해 쪽 컬럼에 씌운다.

## 참고 자료

- [SQLite — Date And Time Functions §3 Modifiers](https://www.sqlite.org/lang_datefunc.html#modifiers) — `±NNN years`·`start of month` 수정자, 모호한 날짜와 `ceiling`·`floor`, 기본값이 `ceiling`이라는 문장
- [SQLite 3.46.0 Release Notes](https://www.sqlite.org/releaselog/3_46_0.html) — `ceiling`·`floor` 수정자 추가
- [SQLite — Window Functions](https://www.sqlite.org/windowfunctions.html) — `LAG(expr, offset)`가 파티션 안에서 offset 행 앞을 돌려준다는 정의
- [SQLite — EXPLAIN QUERY PLAN](https://www.sqlite.org/eqp.html) — `SCAN`과 `SEARCH`를 읽는 법
- 같은 저장소: [LAG와 LEAD](../2026-10-12-lag-lead-previous-next-row/index.md), [날짜·시간 저장과 계산](../2026-10-01-sql-date-time-storage-arithmetic/index.md), [표현식 인덱스 — lower(email)처럼 함수를 씌운 조건도 인덱스로 찾는 방법](../2026-10-15-expression-index-function-on-column/index.md), [generate_series로 빈 날짜 채우기](../2026-10-27-generate-series-virtual-table/index.md)
