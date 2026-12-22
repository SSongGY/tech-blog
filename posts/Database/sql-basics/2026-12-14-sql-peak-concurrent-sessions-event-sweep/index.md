---
title: "가장 붐빌 때 동시에 열린 세션 수 구하기 — 시작 +1, 종료 -1의 누적 합"
date: 2026-12-14
categories: [Database]
subcategory: sql-basics
track: basics
tags: [sql, window-function, interval, basics]
description: "SQLite 3.49.1에서 세션 구간 7행을 시작 +1·종료 -1 사건 14행으로 풀어 누적 합으로 최대 동시 수를 구했다. 같은 시각의 종료와 시작 중 무엇을 먼저 세느냐에 따라 최대치가 3과 4로 갈렸고, 종료가 NULL인 세션은 누적 합을 -1에서 시작하게 만들었다."
difficulty: 입문
environment: ["SQLite 3.49.1", "Python 3.13.5"]
verification: executed
verified: true
topic_id: db-151
---

## 들어가며

이번 글에서는 시작 시각과 종료 시각이 적힌 세션 기록에서, 동시에 열려 있던 세션이 가장 많을 때 몇 개였는지 구하는 방법을 다룬다.

다음 상황을 가정해 보자. 동시 접속 수로 값을 매기는 도구의 라이선스를 갱신하려는데, 몇 개를 사야 하는지 정하려면 "가장 붐빌 때 몇 개가 동시에 열려 있었나"를 알아야 한다.
표에는 세션마다 시작 시각과 종료 시각이 한 행씩 있을 뿐이다. 이때 흔히 1분 단위 시각표를 만들어 놓고 분마다 열려 있는 세션을 세는데,
하루면 1,440번, 일주일이면 10,080번을 세어야 하고 초 단위로 바꾸면 60배가 된다. 동시 수가 바뀌는 순간은 세션이 시작하거나 끝날 때뿐이므로
그 순간만 보면 된다.

## 개념

세션 한 행은 `[시작, 종료)` 구간이다. 이 구간을 **사건**(event) 두 개로 푼다. 시작 시각에는 `+1`, 종료 시각에는 `-1`을 단다.
세션이 7개면 사건은 14개가 된다.

사건을 시각 순으로 늘어놓고 `+1`·`-1`을 처음부터 더해 가면, 각 사건 직후의 합이 **그 순간 열려 있는 세션 수**다.
처음부터 현재 행까지 더한 값을 **누적 합**이라 하고, SQL에서는 윈도우 함수(행을 묶지 않고 주변 행을 참조해 계산하는 함수) `sum() OVER (ORDER BY ...)`로 구한다.
누적 합의 최댓값이 찾는 답이다.

## 구조

![세션 7개의 구간과 시각별 동시 수, 같은 시각의 종료와 시작을 세는 순서에 따른 차이](fig/event-sweep.svg)

> **출처**: [SQLite Window Functions §2.2 Frame Specifications](https://www.sqlite.org/windowfunctions.html#frame_specifications) (누적 합의 프레임 정의), 막대와 동시 수는 이 글의 실습 [2]·[3-2]·[4] 출력

주황 점선은 한 세션이 끝나는 시각과 다른 세션이 시작하는 시각이 같은 자리다. 이 예제에는 09:30, 10:00, 10:20 세 곳이 있다.

## 동작 원리

구간을 사건으로 푸는 데는 `UNION ALL`(두 질의의 결과를 중복 제거 없이 이어 붙이는 연산)을 쓴다.

```sql
WITH event AS (
    SELECT started_at AS event_at, 1 AS delta FROM session_log
    UNION ALL
    SELECT ended_at, -1 FROM session_log
)
SELECT event_at, delta,
       sum(delta) OVER (ORDER BY event_at, delta
                        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS open_count
FROM event
ORDER BY event_at, delta;
```

정렬 기준의 두 번째가 `delta`다. 같은 시각이면 `-1`이 `+1`보다 앞에 오므로 **종료를 먼저 센다.**
구간을 `[시작, 종료)`로 정했으니 09:30에 끝난 세션은 09:30에 이미 없는 것이고, 그 정의와 맞는 순서다.

`ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`는 "첫 행부터 지금 행까지"를 뜻한다. 이 부분을 **프레임**이라 한다.

## 실습 예제

전체 소스: [`code/`](code/) · 실행 기록: [`code/output.txt`](code/output.txt)

표는 `session_log(session_id, started_at, ended_at)` 7행이고 시각은 같은 날의 `'HH:MM'` 문자열이다.
위 질의의 결과에서 09:20부터 10:05까지를 잘랐다.

```text
[2] 누적 합 — 같은 시각이면 종료(-1)를 먼저 센다
      event_at | delta | open_count
      ---------+-------+-----------
      09:20    |     1 |          3
      09:30    |    -1 |          2
      09:30    |     1 |          3
      10:00    |    -1 |          2
      10:00    |    -1 |          1
      10:00    |     1 |          2
      10:05    |     1 |          3
```

같은 시각의 순서만 바꿔 세 가지로 돌렸다.

```text
[3-1] 같은 시각의 순서에 따른 최대치
      정렬과 프레임                                    | 최대 동시 수
      -------------------------------------------------+-------------
      ORDER BY event_at, delta (종료 먼저) + ROWS      |            3
      ORDER BY event_at, delta DESC (시작 먼저) + ROWS |            4
      ORDER BY event_at (프레임 생략)                  |            3
```

시작을 먼저 세면 09:30·10:00·10:20의 `+1` 행에서 4가 찍혔다([3-2]). 실제로 네 세션이 함께 열려 있던 순간은 없다.
1분마다 직접 세어 본 값도 3이었다([5]).

세 번째 줄은 프레임을 적지 않은 경우다. SQLite의 기본 프레임은 `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`이고,
`RANGE`는 정렬 값이 같은 행을 한 묶음으로 본다. 그래서 09:30의 두 행이 `-1`과 `+1`을 모두 더한 3을 똑같이 받았다([3]).
같은 시각의 증감을 한꺼번에 반영하므로 중간값 4가 나올 자리가 없다.

시각마다 한 줄로 묶고 `lead()`로 다음 시각을 붙이면 그 동시 수가 언제까지 이어졌는지도 나온다.

```text
[4] 시각마다 한 줄 — 순증감, 동시 수, 그 수가 이어진 끝 시각
>> WITH event AS (
>>     SELECT started_at AS event_at, 1 AS delta FROM session_log
>>     UNION ALL
>>     SELECT ended_at, -1 FROM session_log
>> )
>> , net AS (
>>     SELECT event_at, sum(delta) AS net_delta
>>     FROM event
>>     GROUP BY event_at
>> )
>> SELECT event_at,
>>        net_delta,
>>        sum(net_delta) OVER (ORDER BY event_at) AS open_count,
>>        lead(event_at) OVER (ORDER BY event_at) AS until_at
>> FROM net
>> ORDER BY event_at
      event_at | net_delta | open_count | until_at
      ---------+-----------+------------+---------
      09:20    |         1 |          3 | 09:30
      09:30    |         0 |          3 | 10:00
      10:00    |        -1 |          2 | 10:05
      10:05    |         1 |          3 | 10:20
      10:20    |         0 |          3 | 10:30
```

## 실무에서 주의할 점

**① 같은 시각의 종료와 시작을 어느 쪽부터 셀지 먼저 정한다.** 끝난 자리를 같은 시각에 다음 세션이 쓸 수 있으면 종료를 먼저,
인계 시간처럼 둘이 겹쳐 있어야 하면 시작을 먼저 센다. 이 예제에서는 그 선택 하나로 답이 3과 4로 갈렸다.
`ORDER BY event_at`만 쓰고 `ROWS`를 붙이면 같은 시각 행의 순서가 정해지지 않으므로 둘째 정렬 기준을 반드시 적는다.

**② 아직 안 끝난 세션의 `NULL` 종료 시각을 그대로 풀지 않는다.** 종료가 `NULL`인 세션 8을 넣고 같은 질의를 돌리자
`NULL` 시각의 `-1` 사건이 맨 앞에 정렬됐고 누적 합이 `-1`에서 시작했다. 최대치는 3이 아니라 2로 나왔다([6]·[6-1]).
SQLite는 정렬할 때 `NULL`을 가장 작은 값으로 다룬다. 종료 사건 쪽에 `WHERE ended_at IS NOT NULL`을 붙이자 최대치가 3으로 돌아왔다.

**③ 자기 조인으로 세는 방식은 인덱스가 없으면 세션 수의 제곱으로 느려진다.** 세션이 시작한 순간마다 겹치는 세션을 조인으로 세어도
답은 같다([5-1]). 일주일 안에 세션을 무작위로 흩뿌린 표에서 두 방식이 실행한 VDBE 명령(SQLite가 질의를 번역해 실행하는 내부 명령) 수를 셌다.

| 세션 수 | 겹친 쌍 | 사건 누적 합 | 자기 조인 | 자기 조인 + `start_min` 인덱스 |
|---|---|---|---|---|
| 1,000 | 6,945 | 145,600 | 5,555,300 | 107,400 |
| 2,000 | 25,842 | 270,900 | 22,170,800 | 358,100 |
| 4,000 | 100,248 | 478,000 | 88,585,600 | 1,299,000 |

인덱스 없는 자기 조인은 세션이 2배가 될 때 명령 수가 4배가 됐다. 예상과 달랐던 것은 인덱스를 준 쪽이다.
1,000개에서는 사건 누적 합보다 명령 수가 **적었다.** 실행계획이 `SEARCH a USING COVERING INDEX ... (start_min>? AND start_min<?)`로,
실제로 겹치는 쌍만 찾아갔기 때문이다([8-1]). 이 방식의 비용은 겹친 쌍의 수를 따라가므로, 같은 기간에 세션이 몰릴수록 불리해져
4,000개에서는 사건 누적 합의 2.72배가 됐다.

**④ 시각 문자열은 자릿수를 맞춘다.** 이 예제는 `'09:00'`처럼 두 자리로 맞춘 문자열이라 문자 순서와 시간 순서가 같다.
`'9:00'`이 섞이면 `'10:00'`보다 뒤에 정렬된다.

## 정리

- 구간 한 행을 시작 `+1`, 종료 `-1` 사건 두 행으로 풀고 시각 순으로 누적 합을 내면 그 값이 동시 수다.
- 같은 시각에서는 둘째 정렬 기준이 답을 바꾼다. `[시작, 종료)` 구간이면 종료를 먼저 센다.
- 프레임을 생략하면 기본이 `RANGE`라서 같은 시각의 행이 모두 같은 값을 받는다.
- 종료가 `NULL`인 행은 종료 사건에서 뺀다. 빼지 않으면 누적 합이 음수에서 시작한다.

## 참고 자료

- [SQLite Window Functions §2.2 Frame Specifications](https://www.sqlite.org/windowfunctions.html#frame_specifications) — 기본 프레임과 `ROWS`·`RANGE`의 차이
- [SQLite SELECT — Compound Select Statements](https://www.sqlite.org/lang_select.html#compound_select_statements) — `UNION ALL`
- [SQLite SELECT — The ORDER BY clause](https://www.sqlite.org/lang_select.html#the_order_by_clause) — 정렬할 때 `NULL`을 가장 작은 값으로 다룬다
- [SQLite — Progress Handler Callbacks](https://www.sqlite.org/c3ref/progress_handler.html) — 명령 수를 세는 데 쓴 콜백
- 같은 저장소: [누적합과 이동평균 — SUM OVER가 어느 행까지 더하는지 정하는 법](../2026-10-06-sum-over-frame-rows-range/index.md), [겹치는 구간 합치기](../2026-11-29-sql-merge-overlapping-intervals/index.md), [UNION과 UNION ALL](../2026-09-28-union-vs-union-all/index.md)
