---
title: "상태 변경 이력으로 상태별 머문 시간 구하기 — LEAD로 다음 변경 시각 잡기"
date: 2026-12-15
categories: [Database]
subcategory: sql-basics
track: basics
tags: [sql, window-function, lead, basics]
description: "SQLite 3.49.1로 상태 이력 표에서 LEAD로 구간을 만들어 상태별 머문 시간을 셌다. 마지막 상태는 끝이 NULL이라 sum()에서 조용히 빠지고, 같은 상태 재기록은 시간은 그대로 두고 진입 횟수만 부풀리며, 기간 밖에서 시작한 구간은 잘라야 open 90시간이 57시간이 된다."
difficulty: 중급
environment: ["SQLite 3.49.1", "Python 3.13.5"]
verification: executed
verified: true
topic_id: db-152
---

## 들어가며

이번 글에서는 상태가 바뀐 시각만 적힌 이력 표에서, 상태마다 몇 시간씩 머물렀는지 구하는 방법을 다룬다.

다음 상황을 가정해 보자. 장애 티켓의 상태가 바뀔 때마다 이력 표에 한 줄씩 쌓고 있는데, 운영 회의를 앞두고 "지난주에 티켓이 `in_progress`로 평균 몇 시간 머물렀나"라는 요청이 온다.
보통은 이력을 파이썬으로 전부 읽어 와서 티켓별로 정렬하고, 앞 행과 다음 행의 시각 차이를 반복문으로 더한다. 티켓이 10만 개면 이력 수십만 행을 네트워크로 옮긴 뒤 다시 정렬하는 셈이다.
SQL 한 번이면 되지만, 그렇게 짠 질의가 에러 없이 틀리는 자리가 세 군데 있다. 이 글의 예제에서는 그 셋 때문에 티켓 2의 `open` 시간이 57시간이 아니라 90시간으로 나왔다.

## 개념

**상태 이력 표**는 "언제 어떤 상태가 됐다"만 적는다. 끝난 시각은 따로 없다. 한 상태의 끝은 **같은 대상의 다음 변경 시각**이다.

**`LEAD(컬럼)`**은 윈도 함수(행을 줄이지 않고 옆 행의 값을 읽어 오는 함수)다. 정렬 기준으로 한 행 뒤의 값을 현재 행에 붙인다.
`PARTITION BY ticket_id`로 티켓마다 따로 줄을 세우고 `ORDER BY changed_at`으로 시각 순서를 정하면, 각 행의 다음 변경 시각이 그 상태의 끝이 된다.
반대로 `LAG(컬럼)`은 한 행 앞의 값을 붙인다. 이 글에서는 같은 상태가 연달아 기록된 행을 걸러 낼 때 쓴다.

예제 표는 티켓 3개, 이력 10행이다. 보고서 기준 시각(`AS_OF`)은 2026-12-08 00:00, 집계 기간은 12-01 00:00부터 12-08 00:00 전까지다.

## 구조

![티켓 1·2의 상태 구간과 접기·끝 막기·기간 자르기 세 단계](fig/state-intervals.svg)

> **출처**: [SQLite — Window Functions §3 Built-in Window Functions](https://www.sqlite.org/windowfunctions.html#built_in_window_functions) (`lead()`는 파티션의 다음 행이 없으면 NULL), [SQLite — Date And Time Functions](https://www.sqlite.org/lang_datefunc.html) (`unixepoch()`), 시간 값은 이 글의 실습 [5] 출력

티켓 하나의 이력이 시간 축에 이어 붙은 막대가 된다. 막대 하나가 구간 하나이고, 구간의 끝은 다음 막대의 시작이다.
맨 오른쪽 막대만 다음 막대가 없어서 끝을 따로 정해 줘야 한다.

## 동작 원리

질의는 세 단계를 차례로 거친다.

1. **접기** — 앞 행과 상태가 같은 행을 버린다. `status IS NOT LAG(status) OVER (...)`가 참인 행만 남긴다. 첫 행은 `LAG`가 NULL이므로 `IS NOT`이 참이 되어 남는다. `!=`를 쓰면 NULL과의 비교가 NULL이 되어 첫 행이 빠진다. 실습 [4-1]에서 `!=`로 거르자 남아야 할 8행이 5행으로 줄었고, 빠진 3행이 세 티켓의 첫 `open`이었다.
2. **구간 만들기** — 접은 행에 다시 `LEAD`를 돌려 끝 시각을 붙이고, 마지막 행의 NULL은 `coalesce`(NULL이면 대신 쓸 값을 주는 함수)로 `AS_OF`를 채운다.
3. **자르기** — 시작은 `max(시작, 기간 시작)`, 끝은 `min(끝, 기간 끝)`으로 기간 안으로 당긴다. 기간과 겹치지 않는 구간은 `WHERE`로 버린다.

순서가 중요하다. 접기 전에 `LEAD`를 돌리면 끝 시각은 맞지만 같은 상태가 두 구간으로 쪼개진다. 그래서 접은 **뒤에** `LEAD`를 한 번 더 돌린다.
시간 차이는 `unixepoch(끝) - unixepoch(시작)`으로 초를 구해 3600으로 나눴다. `'YYYY-MM-DD HH:MM'` 문자열은 사전 순서가 시각 순서와 같으므로 `max()`·`min()`에 그대로 넣을 수 있다.

## 실습 예제

전체 소스: [`code/`](code/) · 실행 기록: [`code/output.txt`](code/output.txt)

먼저 `LEAD`만 붙였다. 티켓마다 마지막 행의 끝이 NULL이다.

```text
[1] LEAD 로 다음 변경 시각을 끝으로 붙인다
>> SELECT ticket_id, status, changed_at AS started_at,
>>        LEAD(changed_at) OVER (PARTITION BY ticket_id ORDER BY changed_at) AS ended_at
>> FROM ticket_status_log
>> ORDER BY ticket_id, changed_at
      ticket_id | status      | started_at       | ended_at
      ----------+-------------+------------------+-----------------
              1 | open        | 2026-12-01 09:00 | 2026-12-01 13:00
              1 | in_progress | 2026-12-01 13:00 | 2026-12-02 10:00
              1 | in_progress | 2026-12-02 10:00 | 2026-12-03 09:00
              1 | resolved    | 2026-12-03 09:00 | NULL
              2 | open        | 2026-11-29 15:00 | 2026-12-02 09:00
              ...
              2 | in_progress | 2026-12-05 09:00 | NULL
              3 | open        | 2026-12-06 10:00 | 2026-12-06 18:00
              3 | open        | 2026-12-06 18:00 | NULL
```

이 상태로 상태별 합계를 냈다. 끝이 NULL인 행은 시간 차이가 NULL이고, `sum()`은 NULL을 빼고 더한다.

```text
[2] 상태별 합계 — 끝이 NULL 인 행은 sum() 에서 빠진다
>> WITH intervals AS (
>>     SELECT ticket_id, status, changed_at AS started_at,
>>            LEAD(changed_at) OVER (PARTITION BY ticket_id ORDER BY changed_at) AS ended_at
>>     FROM ticket_status_log
>> )
>> SELECT ticket_id, status, count(*) AS rows_in,
>>        count(ended_at) AS closed_rows,
>>        sum(unixepoch(ended_at) - unixepoch(started_at)) / 3600.0 AS hours
>> FROM intervals
>> GROUP BY ticket_id, status
>> ORDER BY ticket_id, status
      ticket_id | status      | rows_in | closed_rows | hours
      ----------+-------------+---------+-------------+------
              1 | in_progress |       2 |           2 |  44.0
              1 | open        |       1 |           1 |   4.0
              1 | resolved    |       1 |           0 |  NULL
              2 | in_progress |       2 |           1 |  48.0
              2 | open        |       2 |           2 |  90.0
              3 | open        |       2 |           1 |   8.0
```

티켓 2의 `in_progress`는 2구간 중 1구간만 더해져 48시간이다. 12-05 09:00부터 지금까지 진행 중인 63시간이 빠졌다. 에러도 경고도 없다.

세 단계를 모두 거친 결과와, 같은 규칙을 파이썬 반복문으로 따로 계산한 값을 나란히 놓았다.

```text
[6] SQL 결과와 파이썬 반복문 계산 대조
      ticket_id | status      | visits(SQL) | hours(SQL) | visits(파이썬) | hours(파이썬) | 일치
      ----------+-------------+-------------+------------+----------------+---------------+-----
              1 | in_progress |           1 |       44.0 |              1 |          44.0 | True
              1 | open        |           1 |        4.0 |              1 |           4.0 | True
              1 | resolved    |           1 |      111.0 |              1 |         111.0 | True
              2 | in_progress |           2 |      111.0 |              2 |         111.0 | True
              2 | open        |           2 |       57.0 |              2 |          57.0 | True
              3 | open        |           1 |       38.0 |              1 |          38.0 | True
```

티켓 2의 `open`은 [2]에서 90시간, 여기서 57시간이다. 11-29 15:00에 열린 구간 중 기간 시작 전 33시간이 잘려 나갔다.

## 실무에서 주의할 점

**① 마지막 상태의 끝을 정하지 않으면 지금 진행 중인 상태가 사라진다.** [2]에서 티켓 3의 `open`은 8시간이었지만 끝을 `AS_OF`로 막은 [3]에서는 38시간이었다.
가장 오래 걸리고 있는 건이 집계에서 빠지는 셈이라, 평균 처리 시간이 실제보다 짧게 나온다. 끝을 무엇으로 막을지(지금 시각, 보고서 기준 시각, 기간 끝)는 질의마다 명시한다.

**② 같은 상태가 연달아 기록되면 시간 합은 맞고 횟수만 틀린다.** 티켓 1의 `in_progress`는 접기 전 [3]에서 2회 44시간, 접은 뒤 [5]에서 1회 44시간이었다.
구간이 둘로 쪼개져도 이어 붙어 있으니 합은 같다. 그러나 "평균 체류 시간 = 합 ÷ 진입 횟수"는 22시간으로 반토막 난다. 담당자·우선순위만 바뀌어도 줄이 쌓이는 표라면 접기를 빼면 안 된다.

**③ `PARTITION BY`를 빠뜨리면 티켓 경계를 넘는다.** [1-1]에서 티켓 1의 `resolved` 끝이 티켓 2의 첫 시각 `2026-11-29 15:00`으로 붙었다. 시작보다 이른 끝이라 시간이 음수가 된다.
대상 키로 파티션을 나누지 않은 `LEAD`는 에러 없이 이런 값을 만든다.

**④ 순서 기준은 시각이어야 한다.** 검산용 파이썬 코드를 처음 짰을 때 `sorted(STATUS_LOG)`로 정렬했더니 튜플(tuple, 여러 값을 순서대로 묶은 파이썬 자료형)의 두 번째 칸인 상태 이름 순서가 되어 6개 중 4개가 틀렸다.
SQL에서도 `ORDER BY status`처럼 다른 컬럼을 기준으로 쓰면 같은 일이 생긴다. 시각이 같은 행이 둘 이상 생길 수 있다면 순번 같은 두 번째 기준을 더해 순서를 하나로 정한다. 예제 표는 `(ticket_id, changed_at)`을 기본 키로 둬서 겹치지 않게 했다.

**⑤ 끝난 상태를 셀지 정한다.** 티켓 1의 `resolved`는 `AS_OF`까지 111시간으로 잡혔다. "해결 상태로 머문 시간"은 대개 의미가 없으므로 종료 상태는 `WHERE status <> 'resolved'`로 빼는 편이 맞다.
실행계획([7])을 보면 첫 `LAG`는 기본 키 인덱스 순서를 그대로 써서 정렬이 없지만, 접은 뒤의 `LEAD`는 `USE TEMP B-TREE FOR ORDER BY`로 한 번 더 정렬했다.

## 정리

- 상태 이력 표에서 한 상태의 끝은 같은 대상의 다음 변경 시각이고, `LEAD(changed_at) OVER (PARTITION BY 대상 ORDER BY changed_at)`로 붙인다.
- 마지막 상태는 끝이 NULL이라 `sum()`에서 조용히 빠지므로 `coalesce`로 기준 시각을 채운다.
- 같은 상태 재기록은 `status IS NOT LAG(status)`로 먼저 접어야 진입 횟수와 평균이 맞는다.
- 집계 기간이 있으면 `max(시작, 기간 시작)`·`min(끝, 기간 끝)`으로 잘라 기간 밖 시간을 뺀다.

## 참고 자료

- [SQLite — Window Functions §3 Built-in Window Functions](https://www.sqlite.org/windowfunctions.html#built_in_window_functions) — `lag()`·`lead()` 정의, 다음 행이 없으면 기본값(생략 시 NULL)
- [SQLite — Window Functions](https://www.sqlite.org/windowfunctions.html) — PARTITION BY와 ORDER BY
- [SQLite — Date And Time Functions](https://www.sqlite.org/lang_datefunc.html) — `unixepoch()`
- [SQLite — sum() and total()](https://www.sqlite.org/lang_aggfunc.html#sumunc) — NULL이 아닌 값만 더한다
- 같은 저장소: [LAG와 LEAD — 앞뒤 행의 값을 같은 줄에 놓기](../2026-10-12-lag-lead-previous-next-row/index.md), [시간 간격으로 세션 나누기](../2026-11-19-sql-sessionize-by-time-gap/index.md), [IS DISTINCT FROM](../2026-11-12-sql-is-distinct-from-null-safe-compare/index.md), [겹치는 구간 합치기](../2026-11-29-sql-merge-overlapping-intervals/index.md)
