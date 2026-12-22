---
title: "오전 9시 전 주문이 전날 매출로 잡히는 이유 — CURRENT_TIMESTAMP가 찍는 UTC 시각"
date: 2026-12-16
categories: [Database]
subcategory: sql-basics
track: basics
tags: [sql, datetime, timezone, basics]
description: "SQLite 3.49.1에서 DEFAULT CURRENT_TIMESTAMP가 UTC 문자열을 찍는 것을 이 컴퓨터의 시계로 확인하고, date()로 묶으면 한국 시각 0~9시 주문이 전날로 넘어가는 것을 재현했다. 건수는 5건으로 같은데 합계가 56,000원과 60,000원으로 갈린다. 보정을 컬럼에 걸면 SCAN, 경계값에 걸면 SEARCH다."
difficulty: 입문
feature: datetime-timezone
environment: ["SQLite 3.49.1", "Python 3.13.5"]
verification: executed
verified: true
topic_id: db-153
---

## 들어가며

이번 글에서는 DB가 자동으로 찍은 시각을 날짜별로 묶을 때 한국 날짜와 어긋나는 이유와 바로잡는 방법을 다룬다.

다음 상황을 가정해 보자. 주문 표를 만들면서 앱이 시각을 따로 넣지 않아도 되도록 `created_at TEXT DEFAULT CURRENT_TIMESTAMP`를 붙여 두었다. 몇 주 뒤 "12월 1일 매출"을 뽑아 달라는 요청이 와서 `GROUP BY date(created_at)`을 돌린다.
숫자가 나오고 건수도 그럴듯하다. 그런데 결제 대행사 정산서와 맞춰 보면 금액이 안 맞는다. 보통은 여기서 주문을 한 건씩 정산서와 대조하기 시작하는데, 주문이 하루 수천 건이면 그 대조에 반나절이 간다.
원인은 한 줄이다. `CURRENT_TIMESTAMP`는 한국 시각이 아니라 UTC(세계 협정시)를 찍는다. 이 글의 예제에서는 12월 1일 건수가 5건으로 같은데 합계는 56,000원과 60,000원으로 갈렸다.

## 개념

**`CURRENT_TIMESTAMP`**는 표를 만들 때 `DEFAULT` 절에 쓰는 특별한 키워드다. 행을 넣을 때 그 컬럼 값을 주지 않으면 지금 시각이 들어간다.
SQLite 문서의 `DEFAULT` 절 설명은 이 값이 현재 **UTC** 날짜·시각의 글자 표현이고, 모양은 `YYYY-MM-DD HH:MM:SS`라고 적는다. 시간대 표시(`+09:00` 같은 꼬리)는 붙지 않는다.

**UTC**는 시간대의 기준이 되는 시각이고, 한국 표준시(KST)는 UTC보다 9시간 빠르다. 한국에서 12월 1일 오전 8시 40분은 UTC로 11월 30일 23시 40분이다.
그래서 UTC 문자열의 앞 10글자(`date()`가 돌려주는 날짜)는 한국 시각 0시부터 8시 59분까지 기록에 대해 **전날**을 가리킨다.

날짜 함수에는 **수정자**(modifier, 시각을 바꾸는 추가 인자)를 붙일 수 있다. `'+9 hours'`는 9시간을 더하고, `'localtime'`은 왼쪽 값을 UTC로 보고 운영체제 시간대로 바꾼다. `'utc'`는 그 반대다.

## 구조

![같은 주문 8건을 UTC 날짜 띠와 한국 날짜 띠에 나눠 놓은 시간 축. 1·2번과 6·7번이 두 띠에서 다른 날짜에 들어간다](fig/utc-vs-kst-day.svg)

> **출처**: [SQLite — CREATE TABLE §3.2 The DEFAULT clause](https://www.sqlite.org/lang_createtable.html#the_default_clause) (`CURRENT_TIMESTAMP`는 UTC, `YYYY-MM-DD HH:MM:SS`), [SQLite — Date And Time Functions §3 Modifiers](https://www.sqlite.org/lang_datefunc.html#modifiers) (`NNN hours`·`localtime`·`utc`). 주문 시각과 건수는 이 글의 실습 [2-A]·[2-B] 출력

한국 자정은 UTC 15:00이다. 그래서 하루를 가르는 선이 두 띠에서 9시간 어긋나 있고, 그 사이에 찍힌 주문이 띠마다 다른 날로 들어간다.
1·2번은 UTC로 11-30이지만 한국으로 12-01이고, 6·7번은 UTC로 12-01이지만 한국으로 12-02다. 12-01 칸에 빠지는 2건과 들어오는 2건이 같아서 건수만 보면 차이가 안 보인다.

## 동작 원리

`date(created_at)`은 저장된 글자를 시각으로 읽어 날짜 부분만 돌려준다. 시간대 정보가 없으니 어느 시간대 날짜인지 따지지 않는다. 저장된 값이 UTC면 결과도 UTC 날짜다.

`date(created_at, '+9 hours')`는 먼저 9시간을 더한 뒤 날짜를 자른다. 그러면 한국 날짜가 된다. 하지만 이 식을 `WHERE`에 쓰면 인덱스가 정렬해 둔 것은 `created_at` 원래 값인데 비교 대상은 바뀐 값이라, 인덱스에서 시작점을 찾을 수 없다. 처음부터 끝까지 훑으며 식을 계산한다.

반대로 경계값 쪽을 바꾸면 인덱스를 그대로 쓴다. "한국 12-01"은 UTC로 `11-30 15:00:00` 이상 `12-01 15:00:00` 미만이다. 이 두 값은 상수라서 질의 시작 때 한 번만 계산하고, 인덱스에서 그 범위만 읽는다.
문자열 비교로 시각 순서를 맞출 수 있는 이유는 `YYYY-MM-DD HH:MM:SS`가 큰 단위부터 자릿수를 고정해 적기 때문이다.

## 실습 예제

전체 소스: [`code/`](code/) · 실행 기록: [`code/output.txt`](code/output.txt)

표는 `purchase` 하나, 주문 8행이다. `created_at`에는 `DEFAULT CURRENT_TIMESTAMP`로 찍혔다면 들어갔을 UTC 값을 넣었다. 먼저 이 컴퓨터에서 기본값이 정말 UTC인지 봤다.

```text
[1] DEFAULT CURRENT_TIMESTAMP 가 찍은 값
>> INSERT INTO clock_check DEFAULT VALUES
>> SELECT created_at FROM clock_check
>> SELECT round((julianday(created_at, 'localtime') - julianday(created_at)) * 24, 2) FROM clock_check
    저장된 문자열              : 2026-12-16 10:10:01  (길이 19)
    파이썬 UTC 현재 시각과 차이 : 0초 이내 → True
    운영체제 시간대 이름        : 대한민국 표준시
    'localtime' 로 바꾸면 더해지는 시간 : 9.0시간
```

실행한 시각은 한국 19:10이었는데 저장된 값은 10:10이다. 파이썬이 따로 구한 UTC 시각과 같다. 날짜별로 묶어 봤다.

```text
[2-A] date(created_at) 로 묶는다 — UTC 날짜
>> SELECT date(created_at) AS day, count(*) AS orders, sum(amount) AS total
>> FROM purchase GROUP BY day ORDER BY day
      day        | orders | total
      -----------+--------+------
      2026-11-30 |      2 | 20000
      2026-12-01 |      5 | 56000
      2026-12-02 |      1 | 13000

[2-B] date(created_at, '+9 hours') 로 묶는다 — 한국 날짜
>> SELECT date(created_at, '+9 hours') AS day, count(*) AS orders, sum(amount) AS total
>> FROM purchase GROUP BY day ORDER BY day
      day        | orders | total
      -----------+--------+------
      2026-12-01 |      5 | 60000
      2026-12-02 |      3 | 29000
```

12-01은 두 결과 모두 5건이다. 그런데 [2-A]의 5건은 3~7번이고 [2-B]의 5건은 1~5번이라 합계가 4,000원 다르다. 건수만 맞춰 보고 넘어가면 놓친다.

한국 12-01 하루치를 고르는 두 방법을 돌리고 실행계획을 찍었다.

```text
[3-A] 한국 12-01 주문 — 컬럼 쪽에 '+9 hours'
>> SELECT purchase_id, created_at FROM purchase WHERE date(created_at, '+9 hours') = '2026-12-01'
>> EXPLAIN QUERY PLAN SELECT purchase_id, created_at FROM purchase WHERE date(created_at, ?) = ?
>> -- 바인딩: ('+9 hours', '2026-12-01')
    QUERY PLAN
    `--SCAN purchase USING COVERING INDEX ix_purchase_created_at

[3-B] 한국 12-01 주문 — 경계값을 UTC 로 바꿔 둔다
>> SELECT purchase_id, created_at FROM purchase WHERE created_at >= datetime('2026-12-01', '-9 hours') AND created_at < datetime('2026-12-02', '-9 hours')
>> EXPLAIN QUERY PLAN SELECT purchase_id, created_at FROM purchase WHERE created_at >= datetime(?, ?) AND created_at < datetime(?, ?)
>> -- 바인딩: ('2026-12-01', '-9 hours', '2026-12-02', '-9 hours')
    QUERY PLAN
    `--SEARCH purchase USING COVERING INDEX ix_purchase_created_at (created_at>? AND created_at<?)
```

결과는 둘 다 1~5번 5행이다. [3-A]는 `SCAN`, 즉 인덱스 항목을 처음부터 끝까지 읽었다. 고른 컬럼이 `created_at`과 행 번호뿐이라 표 대신 인덱스를 훑었을 뿐, 범위를 좁히지는 못했다. [3-B]는 `SEARCH`로 범위만 읽었다.

[3-B] 계획에는 `>=`가 `>`로 찍혀 있다. 경계값과 똑같은 시각이 빠지는지 따로 확인했다.

```text
[3-D] 경계에 걸친 값 — 두 조건이 같은 답을 내는가
>> WITH probe(created_at) AS (VALUES
>>     ('2026-11-30 14:59:59'), ('2026-11-30 15:00:00'),
>>     ('2026-12-01 14:59:59'), ('2026-12-01 15:00:00'))
>> SELECT created_at,
>>        date(created_at, '+9 hours') = '2026-12-01' AS on_column,
>>        (created_at >= datetime('2026-12-01', '-9 hours')
>>         AND created_at < datetime('2026-12-02', '-9 hours')) AS on_bounds
>> FROM probe
      created_at          | on_column | on_bounds
      --------------------+-----------+----------
      2026-11-30 14:59:59 |         0 |         0
      2026-11-30 15:00:00 |         1 |         1
      2026-12-01 14:59:59 |         1 |         1
      2026-12-01 15:00:00 |         0 |         0
```

`11-30 15:00:00`은 두 조건 모두 참이다. 계획의 `>` 표시는 범위의 방향을 보여 줄 뿐이고, 경계값은 포함된다.

## 실무에서 주의할 점

**① `'localtime'`은 서버의 시간대 설정을 따른다.** 실습 [4]에서 `'localtime'`과 `'+9 hours'`는 같은 값을 냈지만, 그것은 이 컴퓨터가 한국 표준시로 설정돼 있어서다.
문서는 `'localtime'`이 C 라이브러리의 `localtime_r()`로 계산한다고 적는다. 같은 질의를 UTC로 설정된 서버나 컨테이너에서 돌리면 결과가 바뀐다. 보고서가 늘 한국 날짜를 원한다면 `'+9 hours'`처럼 차이를 질의에 적어 두는 편이 어디서 돌려도 같다. 다만 서머타임이 있는 시간대는 고정 시차로 처리할 수 없다.

**② 한 컬럼에 두 시간대가 섞이면 되돌릴 수 없다.** 실습 [5]에서 9번 행은 앱이 한국 시각 `16:30`을 그대로 넣었다. 기본값으로 들어온 행과 모양이 똑같아서 구별할 방법이 없다.
`'+9 hours'`를 더하면 `2026-12-02 01:30`이 되어 다음 날로 넘어갔다([5-B]의 12-02에 9번이 끼어 있다). 시각을 넣는 길이 여럿이면(기본값, 앱, 배치) 전부 UTC로 맞춘다는 규칙을 먼저 정한다.

**③ 보정은 컬럼이 아니라 경계값에 건다.** `WHERE date(created_at, '+9 hours') = ?`는 읽기 쉽지만 [3-A]처럼 인덱스로 범위를 좁히지 못한다. 표가 커지면 하루치를 볼 때마다 전체를 훑는다.
경계를 UTC로 바꾸는 식(`datetime('2026-12-01', '-9 hours')`)을 바인딩 값 쪽에 두면 [3-B]처럼 `SEARCH`가 된다. 끝 경계는 `<`(미만)로 써서 다음 날 0시가 두 날에 겹치지 않게 한다.

**④ `GROUP BY`의 보정은 피할 수 없다.** 날짜별 집계는 행마다 날짜를 계산해야 하므로 `date(created_at, '+9 hours')`를 그대로 쓴다. 대신 `WHERE`로 기간을 먼저 경계값 방식으로 좁혀 두면 계산하는 행 수가 줄어든다.

## 정리

- `DEFAULT CURRENT_TIMESTAMP`는 UTC를 `YYYY-MM-DD HH:MM:SS` 모양으로, 시간대 표시 없이 찍는다.
- `date(created_at)`으로 묶으면 한국 시각 0~9시 기록이 전날에 들어간다. 건수가 같아도 내용이 다를 수 있다.
- 한국 날짜가 필요하면 `date(created_at, '+9 hours')`로 묶고, 하루치를 고를 때는 경계값을 UTC로 바꿔 인덱스 범위 탐색을 살린다.
- `'localtime'`은 서버 설정에 따라 결과가 바뀌고, 한 컬럼에 UTC와 지역 시각이 섞이면 사후에 가려낼 수 없다.

## 참고 자료

- [SQLite — CREATE TABLE §3.2 The DEFAULT clause](https://www.sqlite.org/lang_createtable.html#the_default_clause) — `CURRENT_TIME`·`CURRENT_DATE`·`CURRENT_TIMESTAMP`는 현재 UTC의 글자 표현
- [SQLite — Date And Time Functions §3 Modifiers](https://www.sqlite.org/lang_datefunc.html#modifiers) — `NNN hours`, `localtime`(왼쪽 값을 UTC로 가정), `utc`
- [SQLite — Date And Time Functions §5 Caveats And Bugs](https://www.sqlite.org/lang_datefunc.html#caveats_and_bugs) — 지역 시각 계산에 `localtime_r()`을 쓴다
- [SQLite — EXPLAIN QUERY PLAN](https://www.sqlite.org/eqp.html) — `SCAN`과 `SEARCH`
- 같은 저장소: [날짜와 시간 다루기 — 저장과 연산](../2026-10-01-sql-date-time-storage-arithmetic/index.md), [표현식 인덱스 — lower(email)처럼 함수를 씌운 조건도 인덱스로 찾는 방법](../2026-10-15-expression-index-function-on-column/index.md), [EXPLAIN QUERY PLAN 읽는 법](../2026-10-08-explain-query-plan-reading/index.md)
