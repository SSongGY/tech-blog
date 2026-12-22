---
title: "Oracle 19c 분석 함수의 윈도우 절 — ROWS와 RANGE는 어디서 갈리는가"
date: 2026-12-22
categories: [Database]
subcategory: oracle
track: product
tags: [oracle, window-function, analytic-function, sql]
description: "같은 2 PRECEDING인데 ROWS는 1,700을 주고 RANGE는 800을 준다. 일자에 구멍이 있는 표로 둘이 갈리는 지점을 Oracle 19c에서 직접 확인했다."
difficulty: 중급
product: Oracle
product_version: "19c"
feature: window-function
environment: ["Oracle Database 19c Enterprise Edition 19.3.0.0.0"]
verification: executed
verified: true
topic_id: or-003
---

<!-- related:start -->
> **같은 기능을 다른 환경에서 다룬 글** (`window-function`)
> - [윈도우 함수 입문 — ROW_NUMBER로 그룹별 1등 뽑기](../../sql-basics/2026-10-03-window-function-row-number-top-per-group/index.md) — SQLite 3.49.1, Python 3.13.5, Windows 11
> - [RANK와 DENSE_RANK — 동점 다음 등수를 매기는 방식의 차이](../../sql-basics/2026-10-06-rank-dense-rank-ties/index.md) — SQLite 3.49.1, Python 3.13.5, Windows 11
> - [누적합과 이동평균 — SUM OVER가 어느 행까지 더하는지 정하는 법](../../sql-basics/2026-10-06-sum-over-frame-rows-range/index.md) — SQLite 3.49.1, Python 3.13.5, Windows 11
> - [LAG와 LEAD — 앞뒤 행의 값을 같은 줄에 놓기](../../sql-basics/2026-10-12-lag-lead-previous-next-row/index.md) — SQLite 3.49.1, Python 3.13.5, Windows 11
> - [FIRST_VALUE와 LAST_VALUE — LAST_VALUE가 그룹의 마지막 값을 주지 않는 이유](../../sql-basics/2026-10-16-first-value-last-value-window-frame/index.md) — SQLite 3.49.1, Python 3.13.5
> - [NTILE — 상위 25%를 뽑을 때 나누고 남는 행이 가는 묶음](../../sql-basics/2026-10-16-ntile-quartile-remainder/index.md) — SQLite 3.49.1, Python 3.13.5
> - [PERCENT_RANK와 CUME_DIST — 내 점수가 상위 몇 퍼센트인가](../../sql-basics/2026-11-06-percent-rank-cume-dist/index.md) — SQLite 3.49.1, Python 3.13.5
> - [윈도우 함수 EXCLUDE 절 — 나를 뺀 평균과 동점을 뺀 합계를 구하는 방법](../../sql-basics/2026-11-09-window-frame-exclude-clause/index.md) — SQLite 3.49.1, Python 3.13.5
> - [Tibero 7 분석 함수의 윈도우 절 — ROWS와 RANGE의 결과가 달라지는 경우](../../tibero/2026-09-23-tibero7-window-clause/index.md) — Tibero 7
<!-- related:end -->

## 들어가며

이번 글에서는 분석 함수의 윈도우 절에서 `ROWS`와 `RANGE`가 어디서 갈리는지를 다룬다.

다음 상황을 가정해 보자. 일별 매출 화면에 "최근 3일 합계" 열을 붙이라는 요청이 들어온다. `SUM(amount) OVER (ORDER BY sale_day ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)`로 만들어 넘겼는데, 검수에서 "휴무일이 낀 날의 값이 이상하다"는 지적이 돌아온다. 매출이 없는 날은 행 자체가 없으므로 `ROWS`는 **며칠 전이든 상관없이 앞의 두 행**을 집어 온다. 8일 행이 4일·5일과 더해지는 것이다.

이때 대부분은 날짜를 채우는 보조 표를 만들거나 애플리케이션에서 다시 계산한다. 그런데 `ROWS`를 `RANGE`로 한 글자만 바꾸면 **값의 범위**로 묶이므로 구멍이 있어도 "최근 3일"이 그대로 성립한다. 아래에서 같은 데이터로 두 결과를 나란히 놓고, 왜 1,700과 800으로 갈리는지 본다.

## 개념

분석 함수는 행마다 **계산에 쓸 이웃 행의 묶음**을 정하고 그 위에서 집계한다. 그 묶음을 정하는 것이 윈도우 절이고, 단위가 둘이다.

| 단위 | 경계가 뜻하는 것 | 2 PRECEDING 이면 |
|---|---|---|
| `ROWS` | **행의 개수** | 현재 행의 **앞 두 행** |
| `RANGE` | **정렬 키의 값** | 정렬 키가 `현재값 - 2` 이상인 행 전부 |

정렬 키가 1씩 빠짐없이 올라가면 둘은 같은 답을 준다. 갈리는 경우는 둘이다. **값에 구멍이 있을 때**와 **같은 값이 여럿일 때**다. 이 글의 예제는 두 경우를 각각 만들어 둔다.

## 구조

![ROWS 와 RANGE 가 같은 2 PRECEDING 에서 다른 범위를 잡는다](fig/rows-vs-range.svg)

> **출처**: [Oracle Database SQL Language Reference 19c — Analytic Functions](https://docs.oracle.com/en/database/oracle/oracle-database/19/sqlrf/Analytic-Functions.html)
> — `ROWS` 가 물리적인 행 수로, `RANGE` 가 논리적인 값의 구간으로 경계를 정한다는 점,
> `RANGE` 에 숫자 경계를 쓰면 `ORDER BY` 식이 하나여야 한다는 제약, 그리고 `ORDER BY` 가
> 있고 윈도우 절이 없으면 기본값이
> `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW` 라는 점을 이 문서에 근거해 그렸다.

## 동작 원리

### 윈도우 절을 생략하면 무엇이 되는가

`ORDER BY`가 있는데 윈도우 절을 안 쓰면 기본값이 **적용된다.** 아무 묶음도 없는 것이 아니다.

```text
>> SELECT sale_day, amount,
>> 	    SUM(amount) OVER (ORDER BY sale_day)			 AS 생략,
>> 	    SUM(amount) OVER (ORDER BY sale_day
>> 		 RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)	 AS 명시,
>> 	    SUM(amount) OVER () 					 AS 정렬없음
>>   FROM daily_sale ORDER BY sale_day;
  SALE_DAY     AMOUNT       생략       명시   정렬없음
---------- ---------- ---------- ---------- ----------
	 1	  100	     100	100	  2900
	 2	  200	     300	300	  2900
	 4	  400	     700	700	  2900
	 5	  500	    1200       1200	  2900
	 8	  800	    2000       2000	  2900
	 9	  900	    2900       2900	  2900
```

`생략`과 `명시`가 같은 값이다. 즉 `OVER (ORDER BY sale_day)`는 `OVER (ORDER BY sale_day RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)`와 같다. 누적 합이 되는 이유가 여기 있다.

`ORDER BY`마저 없으면 묶음이 **전체**가 되어 모든 행에 같은 값(2,900)이 찍힌다. 그래서 `OVER ()`는 총합을 각 행에 붙일 때 쓴다.

### 구멍이 있으면 같은 2 PRECEDING 이 갈린다

3·6·7일이 비어 있는 표다.

```text
>> SELECT sale_day, amount,
>> 	    SUM(amount) OVER (ORDER BY sale_day
>> 		 ROWS  BETWEEN 2 PRECEDING AND CURRENT ROW)  AS rows_2,
>> 	    COUNT(*)	OVER (ORDER BY sale_day
>> 		 ROWS  BETWEEN 2 PRECEDING AND CURRENT ROW)  AS rows_cnt,
>> 	    SUM(amount) OVER (ORDER BY sale_day
>> 		 RANGE BETWEEN 2 PRECEDING AND CURRENT ROW)  AS range_2,
>> 	    COUNT(*)	OVER (ORDER BY sale_day
>> 		 RANGE BETWEEN 2 PRECEDING AND CURRENT ROW)  AS range_cnt
>>   FROM daily_sale ORDER BY sale_day;
  SALE_DAY     AMOUNT	  ROWS_2   ROWS_CNT    RANGE_2	RANGE_CNT
---------- ---------- ---------- ---------- ---------- ----------
	 1	  100	     100	  1	   100		1
	 2	  200	     300	  2	   300		2
	 4	  400	     700	  3	   600		2
	 5	  500	    1100	  3	   900		2
	 8	  800	    1700	  3	   800		1
	 9	  900	    2200	  3	  1700		2
```

8일 행을 보면 차이가 뚜렷하다. `ROWS`는 앞의 두 행인 4일·5일을 끌어와 **1,700**이고, `RANGE`는 `sale_day`가 6 이상인 행만 보므로 자기 자신뿐이라 **800**이다. 센 행 수도 3과 1로 다르다.

4일 행도 마찬가지다. `ROWS`는 1·2·4일을 더해 700, `RANGE`는 `sale_day`가 2 이상인 2·4일만 더해 600이다.

**"최근 n일"이라는 요구를 `ROWS`로 옮기면 틀린다.** `ROWS`가 세는 것은 날짜가 아니라 행이기 때문이다. 날짜 단위로 묶고 싶으면 `RANGE`를 쓰거나, 빠진 날짜를 채운 표를 먼저 만들어야 한다.

### 같은 값이 여럿일 때 RANGE 가 묶는 범위

등급 2가 세 행인 표다.

```text
>> INSERT INTO tie_sale VALUES (1, 10);
>> INSERT INTO tie_sale VALUES (2, 20);
>> INSERT INTO tie_sale VALUES (2, 30);
>> INSERT INTO tie_sale VALUES (2, 40);
>> INSERT INTO tie_sale VALUES (3, 50);
>> SELECT grade, amount,
>> 	    SUM(amount) OVER (ORDER BY grade)				  AS range_기본,
>> 	    SUM(amount) OVER (ORDER BY grade
>> 		 ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)	  AS rows_명시,
>> 	    ROW_NUMBER() OVER (ORDER BY grade)				  AS rn,
>> 	    RANK()	 OVER (ORDER BY grade)				  AS rnk,
>> 	    DENSE_RANK() OVER (ORDER BY grade)				  AS dns
>>   FROM tie_sale ORDER BY grade, amount;
     GRADE     AMOUNT RANGE_기본  ROWS_명시         RN        RNK        DNS
---------- ---------- ---------- ---------- ---------- ---------- ----------
	 1	   10	      10	 10	     1		1	   1
	 2	   20	     100	 30	     2		2	   2
	 2	   30	     100	 60	     3		2	   2
	 2	   40	     100	100	     4		2	   2
	 3	   50	     150	150	     5		5	   3
```

`RANGE`는 등급 2인 세 행을 **한 덩어리로** 보므로 셋 모두 100이다. `ROWS`는 행 단위라 30·60·100으로 하나씩 쌓인다.

이 때문에 "누적 합"을 `RANGE`(즉 기본값)로 쓰면 **같은 키를 가진 행들이 전부 같은 값**을 받는다. 행마다 다른 누적을 원하면 `ROWS`를 명시하거나 정렬 키에 고유한 값을 덧붙여야 한다.

`RANK`가 2·2·2 다음에 5로 뛰고 `DENSE_RANK`가 2·2·2 다음에 3인 것도 같은 묶음을 바라보는 방식 차이다.

### LAST_VALUE 가 마지막 값을 안 주는 이유

```text
>> SELECT sale_day, amount,
>> 	    FIRST_VALUE(amount) OVER (ORDER BY sale_day)		  AS first_기본,
>> 	    LAST_VALUE(amount)	OVER (ORDER BY sale_day)		  AS last_기본,
>> 	    LAST_VALUE(amount)	OVER (ORDER BY sale_day
>> 		 ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING) AS last_전체
>>   FROM daily_sale ORDER BY sale_day;
  SALE_DAY     AMOUNT FIRST_기본  LAST_기본  LAST_전체
---------- ---------- ---------- ---------- ----------
	 1	  100	     100	100	   900
	 2	  200	     100	200	   900
	 4	  400	     100	400	   900
	 5	  500	     100	500	   900
	 8	  800	     100	800	   900
	 9	  900	     100	900	   900
```

`LAST_기본`이 **자기 자신의 값**과 같다. 기본 윈도우가 `UNBOUNDED PRECEDING AND CURRENT ROW`이므로 묶음의 마지막 행이 곧 현재 행이기 때문이다. 버그가 아니라 정의대로 동작한 것이다.

`FIRST_VALUE`는 같은 기본값에서도 묶음의 첫 행이 늘 전체의 첫 행이라 기대한 값(100)이 나온다. **그래서 `FIRST_VALUE`만 써 보고 `LAST_VALUE`도 되겠거니 하면 틀린다.** 마지막 값을 원하면 묶음을 끝까지 열어야 한다.

```sql
LAST_VALUE(amount) OVER (ORDER BY sale_day
    ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING)
```

## 실습 예제

전체 소스: [`code/window_probe.sql`](code/window_probe.sql), 수행 기록: [`code/output.txt`](code/output.txt)

`RANGE`에 숫자 경계를 쓰면 **정렬 키가 하나여야 한다.** 값에서 2를 빼는 계산이 성립해야 하는데, 키가 둘이면 무엇에서 빼야 할지 정해지지 않기 때문이다.

```sql
-- (5-1) 막힌다
SUM(amount) OVER (ORDER BY grade, amount RANGE BETWEEN 1 PRECEDING AND CURRENT ROW)
```

```text
>> SELECT grade, amount,
>> 	    SUM(amount) OVER (ORDER BY grade, amount
>> 		 RANGE BETWEEN 1 PRECEDING AND CURRENT ROW) AS bad
>>   FROM tie_sale;
ORA-30486: invalid window aggregation group in the window specification
```

같은 질의를 `ROWS`로 바꾸면 그대로 돈다. `ROWS`는 행을 세기만 하므로 정렬 키가 몇 개든 상관없다.

```text
>> SELECT grade, amount,
>> 	    SUM(amount) OVER (ORDER BY grade, amount
>> 		 ROWS BETWEEN 1 PRECEDING AND CURRENT ROW)  AS ok
>>   FROM tie_sale ORDER BY grade, amount;
     GRADE     AMOUNT	      OK
---------- ---------- ----------
	 1	   10	      10
	 2	   20	      30
	 2	   30	      50
	 2	   40	      70
	 3	   50	      90
```

실행계획에는 둘 다 `WINDOW SORT`로 찍힌다.

```text
-----------------------------------------
| Id  | Operation	   | Name	|
-----------------------------------------
|   0 | SELECT STATEMENT   |		|
|   1 |  WINDOW SORT	   |		|
|   2 |   TABLE ACCESS FULL| DAILY_SALE |
-----------------------------------------
```

`RANGE`와 `ROWS`의 계획 해시 값까지 같았다(`4027525179`). **계획만 보고는 둘을 구분할 수 없다.** 윈도우 절이 맞는지는 계획이 아니라 결과로 확인해야 한다.

## 다른 환경에서는

같은 주제를 Tibero 7에서 다룬 글이 [Tibero 7 분석 함수의 윈도우 절 — ROWS와 RANGE의 결과가 달라지는 경우](../../tibero/2026-09-23-tibero7-window-clause/index.md)에 있다. 두 엔진 모두 같은 표준(SQL:2003 분석 함수)을 따르므로 문법과 기본값이 같다.

| 확인한 것 | Oracle 19c |
|---|---|
| `ORDER BY` 만 있을 때 기본 윈도우 | `RANGE UNBOUNDED PRECEDING ~ CURRENT ROW` |
| 구멍이 있을 때 8일의 `ROWS 2 PRECEDING` | 1,700 (앞 두 행을 끌어온다) |
| 같은 자리의 `RANGE 2 PRECEDING` | 800 (자기 자신뿐) |
| 같은 키가 셋일 때 `RANGE` 누적 | 셋 모두 100 |
| `LAST_VALUE` 기본 윈도우 | 현재 행의 값 |
| `RANGE` + 정렬 키 둘 | `ORA-30486` |

**옮길 때 고칠 것은 문법이 아니라 오류 코드를 보고 분기하는 자리다.** 계층 질의 글에서 본 것과 같은 성격의 차이다.

## 실무에서 주의할 점

**"최근 n일"과 "최근 n행"을 구분해 쓴다.** 날짜·금액처럼 **값**으로 묶어야 하는 요구는 `RANGE`, 순위표의 앞뒤처럼 **행**으로 묶어야 하는 요구는 `ROWS`다. 요구사항 문장에 단위가 들어 있으니 그대로 옮기면 된다.

**데이터에 구멍이 없다고 전제하지 않는다.** 개발 환경의 표본에는 모든 날짜가 들어 있어 `ROWS`와 `RANGE`가 같은 값을 주는 일이 흔하다. 휴무일·장애일이 생기는 운영에서 처음 갈린다. 검증 데이터에 일부러 구멍을 넣어 두면 그때 잡힌다.

**누적 합에 기본값을 그냥 쓰지 않는다.** 정렬 키에 같은 값이 있으면 그 행들이 전부 같은 누적값을 받는다. 행마다 다른 값을 원하면 `ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`를 명시한다.

**`LAST_VALUE`는 윈도우를 끝까지 열고 쓴다.** 기본값으로 쓰면 현재 행의 값이 그대로 나온다. 오류가 아니라 정상 동작이라 테스트를 통과해 버린다. 전체의 마지막 값을 원한다면 `UNBOUNDED FOLLOWING`까지 적는다.

## 정리

- 윈도우 절을 생략하면 `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`가 적용된다. `ORDER BY`도 없으면 묶음이 전체가 된다.
- `ROWS`는 행을 세고 `RANGE`는 정렬 키의 값을 센다. 값에 구멍이 있으면 같은 `2 PRECEDING`이 1,700과 800으로 갈린다.
- 정렬 키에 같은 값이 여럿이면 `RANGE`는 그 행들을 한 덩어리로 묶어 같은 누적값을 준다.
- `LAST_VALUE`가 현재 행의 값을 돌려주는 것은 기본 윈도우가 현재 행에서 끝나기 때문이다. `UNBOUNDED FOLLOWING`까지 열어야 한다.
- `RANGE`에 숫자 경계를 쓰면 정렬 키가 하나여야 한다. 둘이면 `ORA-30486`이다.
- 실행계획은 `ROWS`든 `RANGE`든 `WINDOW SORT`로 같다. 계획으로는 확인할 수 없다.

## 참고 자료

- [Oracle Database SQL Language Reference 19c — Analytic Functions](https://docs.oracle.com/en/database/oracle/oracle-database/19/sqlrf/Analytic-Functions.html)
- [Oracle Database SQL Language Reference 19c — LAST_VALUE](https://docs.oracle.com/en/database/oracle/oracle-database/19/sqlrf/LAST_VALUE.html)
- [Oracle Database SQL Language Reference 19c — FIRST_VALUE](https://docs.oracle.com/en/database/oracle/oracle-database/19/sqlrf/FIRST_VALUE.html)
- [Oracle Database Data Warehousing Guide 19c — SQL for Analysis and Reporting](https://docs.oracle.com/en/database/oracle/oracle-database/19/dwhsg/sql-analysis-reporting-data-warehouses.html)
