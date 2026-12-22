---
title: "겹치는 예약 시간을 하나로 합치기 — 바로 앞 행의 끝과 비교하면 틀리는 이유"
date: 2026-11-29
categories: [Database]
subcategory: sql-basics
track: basics
tags: [sql, window-function, interval, basics]
description: "시작·끝이 있는 예약 중 겹치거나 맞닿는 것을 한 구간으로 합친다. 바로 앞 행의 끝(LAG)과 비교하면 긴 예약 안에 짧은 예약이 둘 이상 들어 있을 때 잘못 끊겼고, 앞선 모든 행의 끝 중 최댓값과 비교하면 바로잡혔다. 첫 행의 NULL과 프레임에 자기 행을 넣는 실수도 SQLite 3.49.1에서 재현했다."
difficulty: 중급
feature: interval-merge
environment: ["SQLite 3.49.1", "Python 3.13.5"]
verification: executed
verified: true
topic_id: db-137
---

## 들어가며

이번 글에서는 시작과 끝이 있는 예약 가운데 서로 겹치는 것을 한 구간으로 합치는 SQL을 다룬다.

다음 상황을 가정해 보자. 회의실 예약 표를 보고 "방마다 실제로 사용 중이던 시간대"를 뽑아 달라는 요청을 받는다.
예약은 서로 겹치기도 하고 한 예약이 끝나는 시각에 다음 예약이 시작하기도 한다. 흔히
시작 시각 순으로 줄을 세운 뒤 **바로 앞 예약의 끝**과 비교해 겹치면 잇고, 안 겹치면 끊는
질의를 쓴다. 테스트 데이터에서는 잘 맞는다. 그런데 오전 전체를 잡은 긴 예약 안에 짧은 예약이
둘만 들어가도, 두 번째 짧은 예약이 따로 떨어져 나와 **이미 사용 중인 시간대 안에 또 하나의
구간**이 생긴다. 예약 길이를 그냥 더하면 이 방의 점유 시간은 330분으로 나오는데, 실제는 270분이다.

## 개념

**구간**은 시작과 끝이 있는 값의 범위다. 여기서는 끝 시각을 구간에 넣지 않는 **반열린 구간**
(10:00–11:00이면 10:00부터 11:00 직전까지)으로 둔다. 두 구간 `[s1, e1)`, `[s2, e2)`가
`s1 < e2`이고 `s2 < e1`이면 **겹친다**고 하고, `e1 = s2`이면 **맞닿는다**고 한다.

**구간 병합**은 겹치는 구간들을 하나로 합쳐, 결과 구간끼리는 서로 겹치지 않게 만드는 일이다.
시작 순으로 정렬해 두면 판단은 행마다 한 번이다. "이 행의 시작이 **지금까지 열려 있는 구간의 끝**보다
뒤인가?" 뒤면 새 묶음을 시작하고, 아니면 앞 묶음에 붙인다.

문제는 "지금까지 열려 있는 구간의 끝"이 무엇이냐다.

| 비교 대상 | 구하는 법 | 맞는가 |
|---|---|---|
| 바로 앞 행의 끝 | `LAG(end_ts)` | 앞 행이 묶음 안에서 가장 늦게 끝나는 예약일 때만 |
| 앞선 모든 행의 끝 중 최댓값 | `MAX(end_ts) OVER (... ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING)` | 항상 |

`LAG`는 정렬된 순서에서 바로 앞 행의 값을 가져오는 창 함수(window function, 여러 행을 보고
행마다 값을 하나 돌려주는 함수)다. **누적 MAX**는 같은 정렬에서 처음부터 바로 앞 행까지의
최댓값이다. 시작 순으로 정렬해도 **끝은 정렬돼 있지 않으므로**, 묶음에서 가장 늦게 끝나는 예약이
바로 앞 행이라는 보장이 없다.

## 구조

![회의실 A 예약을 LAG와 누적 MAX로 병합한 결과](fig/lag-vs-running-max.svg)

> **출처**: [SQLite — Window Functions: Frame Specifications](https://www.sqlite.org/windowfunctions.html#frame_specifications) (`ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING`가 파티션 첫 행부터 현재 행 바로 앞까지를 프레임으로 잡는다), 예약 데이터와 결과는 이 글의 실습 [1]·[2]

3번 예약(10:30–11:00)의 바로 앞은 2번(09:30–10:00)이다. `LAG`는 10:00과 비교해 끊지만,
그 시각에 회의실은 1번 예약(09:00–12:00)으로 여전히 사용 중이다. 누적 MAX는 1번의 12:00을
기억하고 있어 3번을 앞 묶음에 붙인다.

## 동작 원리

질의는 세 단계다. 행마다 비교 대상을 붙이고(`flagged`), 새 묶음이면 1·아니면 0을 누적으로 더해
묶음 번호를 만들고(`grouped`), 묶음마다 가장 이른 시작과 가장 늦은 끝을 낸다.

```sql
WITH flagged AS (
    SELECT room_id, booking_id, start_ts, end_ts,
           MAX(end_ts) OVER (PARTITION BY room_id ORDER BY start_ts, booking_id
                             ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS prev_end
    FROM booking
), grouped AS (
    SELECT *,
           SUM(CASE WHEN prev_end IS NULL OR start_ts > prev_end THEN 1 ELSE 0 END)
               OVER (PARTITION BY room_id ORDER BY start_ts, booking_id
                     ROWS UNBOUNDED PRECEDING) AS grp
    FROM flagged
)
SELECT room_id, grp, MIN(start_ts) AS merged_start, MAX(end_ts) AS merged_end
FROM grouped
GROUP BY room_id, grp;
```

짚을 곳이 셋이다.

- **프레임(frame, 계산에 넣을 행의 범위) 끝이 `1 PRECEDING`이다.** 자기 행의 끝을 넣으면 `start_ts > prev_end`가 언제나 거짓이 된다
  (시작은 자기 끝보다 앞이므로). 그러면 방 하나가 통째로 한 묶음이 된다(실습 [5])
- **방마다 첫 행의 `prev_end`는 NULL이다.** 프레임에 행이 없으면 `MAX`는 NULL을 돌려준다.
  `start_ts > NULL`은 참도 거짓도 아닌 NULL이라 `IS NULL` 조건을 따로 둔다(실습 [4])
- **정렬 키에 `booking_id`를 붙인다.** 시작이 같은 예약이 둘이면 순서가 하나로 정해지지 않는다.
  병합 결과 자체는 같지만, 묶음 번호와 중간 값이 실행마다 달라질 수 있다

맞닿은 구간을 합칠지는 부등호가 정한다. `start_ts > prev_end`면 같을 때 이어지므로 합치고,
`start_ts >= prev_end`면 같을 때 끊으므로 따로 둔다.

## 실습 예제

전체 소스: [`code/`](code/) · 실행 기록: [`code/output.txt`](code/output.txt)

```text
[booking]  8행
  booking_id | room_id | start_ts | end_ts
  -----------+---------+----------+-------
           1 | A       | 09:00    | 12:00
           2 | A       | 09:30    | 10:00
           3 | A       | 10:30    | 11:00
           4 | A       | 12:00    | 12:30
           5 | A       | 13:00    | 14:00
           6 | B       | 09:00    | 10:00
           7 | B       | 09:50    | 10:20
           8 | B       | 11:00    | 11:30
```

A방은 긴 예약 1번 안에 2·3번이 들어 있고 4번이 1번 끝에 맞닿는다. B방은 6·7번이 10분 겹친다.
`(room_id, start_ts, booking_id)` 인덱스가 있다. 먼저 행마다 두 비교 대상을 나란히 찍었다.

```text
[0] 행마다 비교 대상 — 바로 앞 끝(LAG) vs 앞선 행들의 끝 최댓값
>> SELECT room_id, booking_id, start_ts, end_ts,
>>        LAG(end_ts) OVER w AS lag_end,
>>        MAX(end_ts) OVER (w ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS max_end
>> FROM booking
>> WINDOW w AS (PARTITION BY room_id ORDER BY start_ts, booking_id)
>> ORDER BY room_id, start_ts, booking_id
    ('room_id', 'booking_id', 'start_ts', 'end_ts', 'lag_end', 'max_end')
    ('A', 1, '09:00', '12:00', None, None)
    ('A', 2, '09:30', '10:00', '12:00', '12:00')
    ('A', 3, '10:30', '11:00', '10:00', '12:00')
    ('A', 4, '12:00', '12:30', '11:00', '12:00')
    ('A', 5, '13:00', '14:00', '12:30', '12:30')
```

3번과 4번에서 두 칸이 갈렸다. 2번의 `lag_end`는 12:00으로 맞았다. 바로 앞이 1번이었기 때문이다.
`LAG`가 틀리는 것은 **긴 구간 안에 짧은 구간이 둘 이상** 들어 있을 때다.

```text
[1] 흔한 시도 — LAG(end_ts) 와 비교해 끊는다
>> WITH flagged AS (
>>     SELECT room_id, booking_id, start_ts, end_ts,
>>            LAG(end_ts) OVER (PARTITION BY room_id ORDER BY start_ts, booking_id) AS prev_end
>>     FROM booking
>> ), grouped AS (
>>     SELECT *,
>>            SUM(CASE WHEN prev_end IS NULL OR start_ts > prev_end THEN 1 ELSE 0 END) OVER (PARTITION BY room_id ORDER BY start_ts, booking_id
>>                                   ROWS UNBOUNDED PRECEDING) AS grp
>>     FROM flagged
>> )
>> SELECT room_id, grp, MIN(start_ts) AS merged_start, MAX(end_ts) AS merged_end,
>>        GROUP_CONCAT(booking_id) AS bookings
>> FROM grouped
>> GROUP BY room_id, grp
>> ORDER BY room_id, merged_start
    ('A', 1, '09:00', '12:00', '1,2')
    ('A', 2, '10:30', '11:00', '3')
    ('A', 3, '12:00', '12:30', '4')
    ('A', 4, '13:00', '14:00', '5')
    ('B', 1, '09:00', '10:20', '6,7')
```

```text
[2] 고친 방법 — 앞선 행들의 MAX(end_ts) 와 비교해 끊는다 (맞닿으면 합친다)
>> WITH flagged AS (
>>     SELECT room_id, booking_id, start_ts, end_ts,
>>            MAX(end_ts) OVER (PARTITION BY room_id ORDER BY start_ts, booking_id
>>                               ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS prev_end
>>     FROM booking
>> ), grouped AS (
>>     SELECT *,
>>            SUM(CASE WHEN prev_end IS NULL OR start_ts > prev_end THEN 1 ELSE 0 END) OVER (PARTITION BY room_id ORDER BY start_ts, booking_id
>>                                   ROWS UNBOUNDED PRECEDING) AS grp
>>     FROM flagged
>> )
>> SELECT room_id, grp, MIN(start_ts) AS merged_start, MAX(end_ts) AS merged_end,
>>        GROUP_CONCAT(booking_id) AS bookings
>> FROM grouped
>> GROUP BY room_id, grp
>> ORDER BY room_id, merged_start
    ('A', 1, '09:00', '12:30', '1,2,3,4')
    ('A', 2, '13:00', '14:00', '5')
    ('B', 1, '09:00', '10:20', '6,7')
    ('B', 2, '11:00', '11:30', '8')
```

```text
[3] 같은 방법, 맞닿은 구간은 따로 둔다 (start_ts >= prev_end 면 끊는다)
>> WITH flagged AS (
>>     SELECT room_id, booking_id, start_ts, end_ts,
>>            MAX(end_ts) OVER (PARTITION BY room_id ORDER BY start_ts, booking_id
>>                               ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS prev_end
>>     FROM booking
>> ), grouped AS (
>>     SELECT *,
>>            SUM(CASE WHEN prev_end IS NULL OR start_ts >= prev_end THEN 1 ELSE 0 END) OVER (PARTITION BY room_id ORDER BY start_ts, booking_id
>>                                   ROWS UNBOUNDED PRECEDING) AS grp
>>     FROM flagged
>> )
>> SELECT room_id, grp, MIN(start_ts) AS merged_start, MAX(end_ts) AS merged_end,
>>        GROUP_CONCAT(booking_id) AS bookings
>> FROM grouped
>> GROUP BY room_id, grp
>> ORDER BY room_id, merged_start
    ('A', 1, '09:00', '12:00', '1,2,3')
    ('A', 2, '12:00', '12:30', '4')
    ('A', 3, '13:00', '14:00', '5')
```

칸은 (방, 묶음 번호, 시작, 끝, 묶인 예약)이다. [1]의 A방 결과에서 10:30–11:00 구간이 09:00–12:00 안에
들어가 있다. **병합 결과끼리 겹치는데도 질의는 아무 경고를 내지 않는다.** B방은 두 방법이 같았다.
B방에는 긴 구간 안의 짧은 구간이 없기 때문이다.

이 차이는 점유 시간에서 숫자로 드러난다.

```text
[6-1] 예약 길이를 그냥 더한 분
>> SELECT room_id, SUM(((CAST(substr(end_ts, 1, 2) AS INTEGER) * 60) + CAST(substr(end_ts, 4, 2) AS INTEGER)) - ((CAST(substr(start_ts, 1, 2) AS INTEGER) * 60) + CAST(substr(start_ts, 4, 2) AS INTEGER))) AS booked_min
>> FROM booking GROUP BY room_id ORDER BY room_id
    ('A', 330)
    ('B', 120)
[6-2] 합친 구간의 길이를 더한 분 (실제 점유 시간)
>>         SELECT room_id, SUM(((CAST(substr(merged_end, 1, 2) AS INTEGER) * 60) + CAST(substr(merged_end, 4, 2) AS INTEGER)) - ((CAST(substr(merged_start, 1, 2) AS INTEGER) * 60) + CAST(substr(merged_start, 4, 2) AS INTEGER))) AS occupied_min
>>         FROM (
>>     WITH flagged AS (
>>         SELECT room_id, booking_id, start_ts, end_ts,
>>                MAX(end_ts) OVER (PARTITION BY room_id ORDER BY start_ts, booking_id
>>                                   ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS prev_end
>>         FROM booking
>>     ), grouped AS (
>>         SELECT *,
>>                SUM(CASE WHEN prev_end IS NULL OR start_ts > prev_end THEN 1 ELSE 0 END) OVER (PARTITION BY room_id ORDER BY start_ts, booking_id
>>                                       ROWS UNBOUNDED PRECEDING) AS grp
>>         FROM flagged
>>     )
>>     SELECT room_id, grp, MIN(start_ts) AS merged_start, MAX(end_ts) AS merged_end,
>>            GROUP_CONCAT(booking_id) AS bookings
>>     FROM grouped
>>     GROUP BY room_id, grp
>>     ORDER BY room_id, merged_start
>> ) GROUP BY room_id ORDER BY room_id
    ('A', 270)
    ('B', 110)
```

A방은 2·3번 예약 60분이 1번과 겹쳐 두 번 세였고, B방은 6·7번이 겹친 10분이 두 번 세였다.

## 실무에서 주의할 점

**① 첫 행의 NULL을 처리하지 않으면 첫 묶음만 쪼개진다.** `SUM(start_ts > prev_end)`처럼
조건식을 그대로 더하면 이렇게 나왔다.

```text
[4] 첫 행의 NULL 을 처리하지 않으면 — SUM(start_ts > prev_end)
>> WITH flagged AS (
>>     SELECT room_id, booking_id, start_ts, end_ts,
>>            MAX(end_ts) OVER (PARTITION BY room_id ORDER BY start_ts, booking_id
>>                               ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS prev_end
>>     FROM booking
>> ), grouped AS (
>>     SELECT *,
>>            SUM(start_ts > prev_end) OVER (PARTITION BY room_id ORDER BY start_ts, booking_id
>>                                   ROWS UNBOUNDED PRECEDING) AS grp
>>     FROM flagged
>> )
>> SELECT room_id, grp, MIN(start_ts) AS merged_start, MAX(end_ts) AS merged_end,
>>        GROUP_CONCAT(booking_id) AS bookings
>> FROM grouped
>> GROUP BY room_id, grp
>> ORDER BY room_id, merged_start
    ('A', None, '09:00', '12:00', '1')
    ('A', 0, '09:30', '12:30', '2,3,4')
    ('A', 1, '13:00', '14:00', '5')
```

첫 행의 플래그가 NULL이라 누적 합도 NULL이 됐고, 둘째 행부터는 `SUM`이 NULL을 건너뛰어
0이 됐다. 묶음 번호 NULL과 0이 갈라지면서 1번만 따로 떨어졌다. 둘째 묶음 이후는 맞으므로
결과를 대충 훑어서는 놓치기 쉽다.

**② 프레임에 자기 행을 넣으면 방이 통째로 한 덩어리가 된다.** `MAX(end_ts) OVER (PARTITION BY
room_id ORDER BY start_ts, booking_id)`처럼 프레임을 안 적으면 기본 프레임이 현재 행까지 들어간다.

```text
[5] 프레임에 자기 행을 넣으면 — MAX(end_ts) OVER (... ORDER BY ...) 기본 프레임
>> WITH flagged AS (
>>     SELECT room_id, booking_id, start_ts, end_ts,
>>            MAX(end_ts) OVER (PARTITION BY room_id ORDER BY start_ts, booking_id) AS prev_end
>>     FROM booking
>> ), grouped AS (
>>     SELECT *,
>>            SUM(CASE WHEN prev_end IS NULL OR start_ts > prev_end THEN 1 ELSE 0 END) OVER (PARTITION BY room_id ORDER BY start_ts, booking_id
>>                                   ROWS UNBOUNDED PRECEDING) AS grp
>>     FROM flagged
>> )
>> SELECT room_id, grp, MIN(start_ts) AS merged_start, MAX(end_ts) AS merged_end,
>>        GROUP_CONCAT(booking_id) AS bookings
>> FROM grouped
>> GROUP BY room_id, grp
>> ORDER BY room_id, merged_start
    ('A', 0, '09:00', '14:00', '1,2,3,4,5')
    ('B', 0, '09:00', '11:30', '6,7,8')
```

12:30부터 13:00까지 빈 시간이 있는데도 13:00 예약까지 하나로 붙었다.

**③ 같은 값을 상관 부질의로 구하면 행 수의 제곱으로 늘고, 여러 번 돈다.** 누적 MAX를 창 함수 없이
"나보다 앞선 예약의 `MAX(end_ts)`"를 구하는 상관 부질의(바깥 행마다 다시 실행되는 부질의)로 바꿔
보았다. 실행계획에 부질의가 **세 번** 나왔다.

```text
[7-2] 실행계획 — 상관 부질의
>> EXPLAIN QUERY PLAN
>> WITH flagged AS (
>>     SELECT room_id, booking_id, start_ts, end_ts,
>>            (SELECT MAX(p.end_ts) FROM booking p
>>                 WHERE p.room_id = booking.room_id
>>                   AND (p.start_ts, p.booking_id) < (booking.start_ts, booking.booking_id)) AS prev_end
>>     FROM booking
>> ), grouped AS (
>>     SELECT *,
>>            SUM(CASE WHEN prev_end IS NULL OR start_ts > prev_end THEN 1 ELSE 0 END) OVER (PARTITION BY room_id ORDER BY start_ts, booking_id
>>                                   ROWS UNBOUNDED PRECEDING) AS grp
>>     FROM flagged
>> )
>> SELECT room_id, grp, MIN(start_ts) AS merged_start, MAX(end_ts) AS merged_end,
>>        GROUP_CONCAT(booking_id) AS bookings
>> FROM grouped
>> GROUP BY room_id, grp
>> ORDER BY room_id, merged_start
    QUERY PLAN
    |--CO-ROUTINE grouped
    |  |--CO-ROUTINE (subquery-5)
    |  |  |--SCAN booking USING INDEX idx_booking_room_start
    |  |  |--CORRELATED SCALAR SUBQUERY 1
    |  |  |  `--SEARCH p USING INDEX idx_booking_room_start (room_id=? AND start_ts<?)
    |  |  |--CORRELATED SCALAR SUBQUERY 1
    |  |  |  `--SEARCH p USING INDEX idx_booking_room_start (room_id=? AND start_ts<?)
    |  |  `--CORRELATED SCALAR SUBQUERY 1
    |  |     `--SEARCH p USING INDEX idx_booking_room_start (room_id=? AND start_ts<?)
    |  `--SCAN (subquery-5)
    ...
```

`flagged` CTE(`WITH`로 이름을 붙인 중간 결과)에는 부질의를 한 번만 적었지만, 계획에 `CO-ROUTINE flagged`가 없다. 창 함수
계획([7-1], 전체는 `output.txt`)에는 있던 단계다. `flagged`가 바깥 질의에 펼쳐지면서 `prev_end`를
쓰는 자리(CASE의 두 곳과 `SELECT *`)마다 부질의가 들어간 것으로 보인다. 인덱스로 방은 바로 찾아가지만,
앞선 예약 **전부**의 끝을 읽어야 최댓값이 나오므로 한 번에 드는 일도 행 수에 비례한다.
질의 하나가 실행한 VDBE 명령 수(SQLite 가상 머신이 수행한 명령 개수)를 셌다.

```text
[8] 방 10개 x 방당 예약 수 — VDBE 명령 수
        예약 수           창 함수           상관 부질의  결과 일치  합친 구간 수
>> INSERT INTO booking (room_id, start_ts, end_ts) VALUES ('R000', '000005', '000007')
>> WITH flagged AS (
>>     SELECT room_id, booking_id, start_ts, end_ts,
>>            MAX(end_ts) OVER (PARTITION BY room_id ORDER BY start_ts, booking_id
>>                               ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS prev_end
>>     FROM booking
>> ), grouped AS (
>>     SELECT *,
>>            SUM(CASE WHEN prev_end IS NULL OR start_ts > prev_end THEN 1 ELSE 0 END) OVER (PARTITION BY room_id ORDER BY start_ts, booking_id
>>                                   ROWS UNBOUNDED PRECEDING) AS grp
>>     FROM flagged
>> )
>> SELECT room_id, grp, MIN(start_ts) AS merged_start, MAX(end_ts) AS merged_end,
>>        GROUP_CONCAT(booking_id) AS bookings
>> FROM grouped
>> GROUP BY room_id, grp
>> ORDER BY room_id, merged_start
>> WITH flagged AS (
>>     SELECT room_id, booking_id, start_ts, end_ts,
>>            (SELECT MAX(p.end_ts) FROM booking p
>>                 WHERE p.room_id = booking.room_id
>>                   AND (p.start_ts, p.booking_id) < (booking.start_ts, booking.booking_id)) AS prev_end
>>     FROM booking
>> ), grouped AS (
>>     SELECT *,
>>            SUM(CASE WHEN prev_end IS NULL OR start_ts > prev_end THEN 1 ELSE 0 END) OVER (PARTITION BY room_id ORDER BY start_ts, booking_id
>>                                   ROWS UNBOUNDED PRECEDING) AS grp
>>     FROM flagged
>> )
>> SELECT room_id, grp, MIN(start_ts) AS merged_start, MAX(end_ts) AS merged_end,
>>        GROUP_CONCAT(booking_id) AS bookings
>> FROM grouped
>> GROUP BY room_id, grp
>> ORDER BY room_id, merged_start
       2,000        263,126        6,901,005      True          36
       8,000      1,050,204      106,803,011      True          92
      32,000      4,199,767    1,694,406,460      True         349
```

예약이 4배가 될 때 창 함수는 약 4배, 상관 부질의는 약 16배가 됐다. 결과는 세 크기 모두 같았다.

**④ 문자열로 저장한 시각은 자릿수가 같아야 비교가 맞다.** 이 예제의 `'09:00'` 비교는 문자열 비교다.
`'9:00'`처럼 0을 빼고 저장한 값이 섞이면 `'9:00' > '10:00'`이 참이 되어 순서가 뒤집힌다.
시각은 고정 자릿수 문자열이나 숫자로 저장한다.

## 정리

- 구간을 병합할 때 비교 대상은 바로 앞 행의 끝이 아니라 앞선 모든 행의 끝 중 최댓값이다.
- `LAG`는 긴 구간 안에 짧은 구간이 둘 이상 있으면 잘못 끊고, 결과 구간끼리 겹쳐도 경고가 없다.
- 프레임은 `ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING`으로 자기 행을 빼고, 첫 행의 NULL은 `IS NULL`로 따로 처리한다.
- 맞닿은 구간을 합칠지는 `>`와 `>=` 중 무엇을 쓰느냐로 정한다.
- 같은 값을 상관 부질의로 구하면 행 수의 제곱으로 일이 늘었고, CTE가 펼쳐지며 부질의가 여러 번 들어갔다.

## 참고 자료

- [SQLite — Window Functions: Frame Specifications](https://www.sqlite.org/windowfunctions.html#frame_specifications) — `ROWS` 프레임의 시작·끝 지정, 프레임을 생략했을 때의 기본값
- [SQLite — Window Functions: Built-in Window Functions](https://www.sqlite.org/windowfunctions.html#built_in_window_functions) — `lag(expr)`가 파티션의 앞 행 값을, 앞 행이 없으면 NULL을 돌려준다
- [SQLite — Built-in Aggregate Functions](https://www.sqlite.org/lang_aggfunc.html) — `max(X)`·`sum(X)`가 NULL 입력을 건너뛰고, 입력이 모두 NULL이면 NULL을 돌려주는 규칙
- [SQLite — The Query Optimizer Overview: Query Flattening](https://www.sqlite.org/optoverview.html#flattening) — FROM 절 부질의를 바깥 질의에 펼치는 최적화
- 같은 저장소: [클릭 기록을 30분 간격으로 끊어 세션 번호를 붙이는 방법 — LAG와 누적 SUM](../2026-11-19-sql-sessionize-by-time-gap/index.md)(끝 시각이 없는 이벤트를 간격으로 자르는 글), [로그인·로그아웃 행을 한 줄 구간으로](../2026-11-28-sql-pair-start-end-events/index.md)
