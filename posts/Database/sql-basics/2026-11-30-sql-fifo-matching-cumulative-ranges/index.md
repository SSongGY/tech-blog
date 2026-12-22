---
title: "선입선출로 출고 원가 계산하기 — 입고와 출고를 반복문 없이 짝짓는 SQL"
date: 2026-11-30
categories: [Database]
subcategory: sql-basics
track: basics
tags: [sql, window-function, fifo, basics]
description: "입고와 출고를 각각 누적 합 구간으로 바꾸면, 두 구간이 겹치는 길이가 그 출고가 그 입고에서 가져간 수량이 된다. 반복문 없이 조인 한 번으로 FIFO 짝을 냈고, 같은 날 입고 둘에서 기본 프레임이 구간을 겹치게 만드는 것과 품목당 행이 늘면 비교 횟수가 제곱으로 느는 것을 SQLite 3.49.1에서 확인했다."
difficulty: 중급
feature: fifo-matching
environment: ["SQLite 3.49.1", "Python 3.13.5"]
verification: executed
verified: true
topic_id: db-138
---

## 들어가며

이번 글에서는 먼저 들어온 재고부터 나간다고 보고, 출고마다 어느 입고에서 몇 개를 가져갔는지 구하는 SQL을 다룬다.

다음 상황을 가정해 보자. 작은 쇼핑몰의 재고 표를 맡았는데 "이번 달 판매분의 원가를 선입선출로 계산해 달라"는 요청이 온다.
입고는 묶음(lot)마다 단가가 다르고, 출고 한 건이 두 묶음에 걸치기도 한다. 이때 대부분은 표를 파이썬으로
읽어 와 입고를 큐(queue, 넣은 순서대로 꺼내는 목록)에 넣고, 출고마다 큐 앞에서 하나씩 덜어 내는 반복문을 짠다. 출고가 2만 건이면
데이터베이스와 애플리케이션 사이를 오가는 행이 수만 개이고, 그 결과를 다시 표에 넣으려면 또 한 번 왕복한다.
같은 일을 SQL 한 문장으로 끝낼 수 있다. 수량을 **줄 위의 길이**로 바꾸면 된다.

## 개념

**선입선출**(FIFO, First In First Out)은 먼저 들어온 재고를 먼저 내보낸다고 보는 규칙이다.
출고 한 건은 가장 오래된 입고 묶음부터 덜어 가고, 그 묶음이 바닥나면 다음 묶음으로 넘어간다.

반복문 없이 이것을 푸는 열쇠는 **누적 합**(running total, 처음부터 지금 행까지 더한 값)이다.
입고를 날짜 순으로 줄 세워 수량을 차례로 더하면, 각 입고 묶음은 수량 줄 위의 한 **구간**을 차지한다.

| 입고 | 수량 | 누적 합 | 구간 `[시작, 끝)` |
|---|---|---|---|
| 1 | 10 | 10 | `[0, 10)` |
| 2 | 5 | 15 | `[10, 15)` |
| 3 | 8 | 23 | `[15, 23)` |

시작은 `누적 합 − 자기 수량`이고, 끝은 누적 합이다. `[0, 10)`은 0번째부터 9번째 개까지를 뜻하는
**반열린 구간**(끝 값은 들지 않는 구간)이다. 출고도 같은 방법으로 구간이 된다. 출고 2(9개)는
앞서 4개가 나갔으므로 `[4, 13)`이다. 선입선출이라면 출고 2가 가져가는 것은 4번째부터 12번째 개이고,
그 개들이 속한 입고 묶음이 곧 짝이다. 그러므로 **입고 구간과 출고 구간이 겹치는 길이**가 그 출고가
그 입고에서 가져간 수량이다.

## 구조

![품목 A의 입고·출고 누적 합 구간과 겹침](fig/fifo-cumulative-ranges.svg)

> **출처**: [SQLite — Window Functions: Frame Specifications](https://www.sqlite.org/windowfunctions.html#frame_specifications) (`ROWS UNBOUNDED PRECEDING`이 파티션 첫 행부터 현재 행까지를 프레임으로 잡는다), 입고·출고 데이터와 짝은 이 글의 실습 [0]·[1]

위가 입고, 아래가 출고, 가운데가 둘이 겹친 조각이다. 출고 2는 입고 1의 남은 6개와 입고 2의 3개에
걸친다. 출고 3은 입고 2의 끝(15)에 정확히 맞닿아 끝난다. 입고 3의 마지막 2개는 아직 아무 출고와도
겹치지 않으므로 남은 재고다.

## 동작 원리

질의는 두 단계다. 입고와 출고를 각각 누적 합 구간으로 바꾸고(`r`, `s`), 같은 품목에서 겹치는
구간끼리 조인해 겹친 길이를 낸다.

```sql
WITH r AS (
    SELECT lot_id, item, qty, unit_cost,
           SUM(qty) OVER (PARTITION BY item ORDER BY recv_date, lot_id
                          ROWS UNBOUNDED PRECEDING) - qty AS r_start,
           SUM(qty) OVER (PARTITION BY item ORDER BY recv_date, lot_id
                          ROWS UNBOUNDED PRECEDING)       AS r_end
    FROM receipt
), s AS (
    SELECT ship_id, item, qty,
           SUM(qty) OVER (PARTITION BY item ORDER BY ship_date, ship_id
                          ROWS UNBOUNDED PRECEDING) - qty AS s_start,
           SUM(qty) OVER (PARTITION BY item ORDER BY ship_date, ship_id
                          ROWS UNBOUNDED PRECEDING)       AS s_end
    FROM shipment
)
SELECT s.item, s.ship_id, r.lot_id,
       MIN(r.r_end, s.s_end) - MAX(r.r_start, s.s_start) AS take_qty,
       r.unit_cost
FROM s JOIN r ON r.item = s.item
             AND r.r_start < s.s_end AND s.s_start < r.r_end;
```

짚을 곳이 셋이다.

- **겹침 조건은 `r_start < s_end AND s_start < r_end`다.** 두 반열린 구간이 한 점이라도 공유하려면
  각자의 시작이 상대의 끝보다 앞이어야 한다. 끝끼리 맞닿기만 한 구간은 이 조건에서 빠진다
- **겹친 길이는 `MIN(두 끝) − MAX(두 시작)`이다.** SQLite의 `MIN(a, b)`·`MAX(a, b)`는 인자가 둘 이상이면
  집계 함수가 아니라 행 안에서 값을 고르는 스칼라 함수로 동작한다
- **정렬 키에 `lot_id`를 붙이고 프레임(frame, 더할 행의 범위)을 `ROWS`로 적는다.** 같은 날 들어온 입고가 둘이면 날짜만으로는
  순서가 정해지지 않는다. 이걸 빼면 어떻게 되는지는 아래 주의할 점 ①에서 본다

## 실습 예제

전체 소스: [`code/`](code/) · 실행 기록: [`code/output.txt`](code/output.txt)

```text
[receipt]  7행
  lot_id | item | recv_date | qty | unit_cost
  -------+------+-----------+-----+----------
       1 | A    | 11-01     |  10 |       100
       2 | A    | 11-03     |   5 |       120
       3 | A    | 11-05     |   8 |       110
       4 | B    | 11-01     |   3 |       200
       5 | B    | 11-04     |   2 |       210
       6 | C    | 11-01     |   4 |        50
       7 | C    | 11-01     |   6 |        60

[shipment]  7행
  ship_id | item | ship_date | qty
  --------+------+-----------+----
        1 | A    | 11-02     |   4
        2 | A    | 11-04     |   9
        3 | A    | 11-06     |   2
        4 | A    | 11-07     |   6
        5 | B    | 11-02     |   5
        6 | B    | 11-05     |   2
        7 | C    | 11-02     |   5
```

컬럼 정의는 `output.txt` 앞부분에 있다. 품목 A는 평범한 경우, B는 재고보다 많이
나가는 경우, C는 같은 날 입고가 둘인 경우다. 위 질의로 짝을 지은 결과다.

```text
[1] 겹치는 길이 = 가져간 수량 (r_start < s_end AND s_start < r_end)
>>    WITH r AS (
>>        SELECT lot_id, item, recv_date, qty, unit_cost,
>>               SUM(qty) OVER (PARTITION BY item ORDER BY recv_date, lot_id ROWS UNBOUNDED PRECEDING) - qty AS r_start,
>>               SUM(qty) OVER (PARTITION BY item ORDER BY recv_date, lot_id ROWS UNBOUNDED PRECEDING)       AS r_end
>>        FROM receipt
>>    ), s AS (
>>        SELECT ship_id, item, ship_date, qty,
>>               SUM(qty) OVER (PARTITION BY item ORDER BY ship_date, ship_id ROWS UNBOUNDED PRECEDING) - qty AS s_start,
>>               SUM(qty) OVER (PARTITION BY item ORDER BY ship_date, ship_id ROWS UNBOUNDED PRECEDING)       AS s_end
>>        FROM shipment
>>    )
>>    SELECT s.item, s.ship_id, r.lot_id,
>>           MIN(r.r_end, s.s_end) - MAX(r.r_start, s.s_start) AS take_qty,
>>           r.unit_cost
>>    FROM s JOIN r ON r.item = s.item AND r.r_start < s.s_end AND s.s_start < r.r_end
>> ORDER BY s.item, s.ship_id, r.lot_id
    ('item', 'ship_id', 'lot_id', 'take_qty', 'unit_cost')
    ('A', 1, 1, 4, 100)
    ('A', 2, 1, 6, 100)
    ('A', 2, 2, 3, 120)
    ('A', 3, 2, 2, 120)
    ('A', 4, 3, 6, 110)
    ('B', 5, 4, 3, 200)
    ('B', 5, 5, 2, 210)
    ('C', 7, 6, 4, 50)
    ('C', 7, 7, 1, 60)
```

출고 2가 입고 1에서 6개, 입고 2에서 3개를 가져가 도식과 같다. 이 짝을 출고별로 묶으면 매출원가가,
입고별로 묶으면 남은 재고가 나온다. 출고 쪽에서 `LEFT JOIN`(짝이 없어도 왼쪽 행을 남기는 조인)으로
묶어야 짝을 하나도 못 찾은 출고가 사라지지 않는다.

```text
[2-1] 출고별 매출원가와 모자란 수량
>>     WITH r AS (
>>         SELECT lot_id, item, recv_date, qty, unit_cost,
>>                SUM(qty) OVER (PARTITION BY item ORDER BY recv_date, lot_id ROWS UNBOUNDED PRECEDING) - qty AS r_start,
>>                SUM(qty) OVER (PARTITION BY item ORDER BY recv_date, lot_id ROWS UNBOUNDED PRECEDING)       AS r_end
>>         FROM receipt
>>     ), s AS (
>>         SELECT ship_id, item, ship_date, qty,
>>                SUM(qty) OVER (PARTITION BY item ORDER BY ship_date, ship_id ROWS UNBOUNDED PRECEDING) - qty AS s_start,
>>                SUM(qty) OVER (PARTITION BY item ORDER BY ship_date, ship_id ROWS UNBOUNDED PRECEDING)       AS s_end
>>         FROM shipment
>>     )
>>     , m AS (
>>     SELECT s.item, s.ship_id, r.lot_id,
>>            MIN(r.r_end, s.s_end) - MAX(r.r_start, s.s_start) AS take_qty,
>>            r.unit_cost
>>     FROM s JOIN r ON r.item = s.item AND r.r_start < s.s_end AND s.s_start < r.r_end
>> )
>>     SELECT s.item, s.ship_id, s.qty AS ship_qty,
>>            COALESCE(SUM(m.take_qty), 0)               AS matched_qty,
>>            s.qty - COALESCE(SUM(m.take_qty), 0)        AS short_qty,
>>            COALESCE(SUM(m.take_qty * m.unit_cost), 0)  AS cogs
>>     FROM s LEFT JOIN m ON m.ship_id = s.ship_id
>>     GROUP BY s.item, s.ship_id
>>     ORDER BY s.item, s.ship_id
    ('item', 'ship_id', 'ship_qty', 'matched_qty', 'short_qty', 'cogs')
    ('A', 2, 9, 9, 0, 960)
    ('B', 5, 5, 5, 0, 1020)
    ('B', 6, 2, 0, 2, 0)
```

```text
[2-2] 입고별 남은 재고
>>     WITH r AS (
>>         SELECT lot_id, item, recv_date, qty, unit_cost,
>>                SUM(qty) OVER (PARTITION BY item ORDER BY recv_date, lot_id ROWS UNBOUNDED PRECEDING) - qty AS r_start,
>>                SUM(qty) OVER (PARTITION BY item ORDER BY recv_date, lot_id ROWS UNBOUNDED PRECEDING)       AS r_end
>>         FROM receipt
>>     ), s AS (
>>         SELECT ship_id, item, ship_date, qty,
>>                SUM(qty) OVER (PARTITION BY item ORDER BY ship_date, ship_id ROWS UNBOUNDED PRECEDING) - qty AS s_start,
>>                SUM(qty) OVER (PARTITION BY item ORDER BY ship_date, ship_id ROWS UNBOUNDED PRECEDING)       AS s_end
>>         FROM shipment
>>     )
>>     , m AS (
>>     SELECT s.item, s.ship_id, r.lot_id,
>>            MIN(r.r_end, s.s_end) - MAX(r.r_start, s.s_start) AS take_qty,
>>            r.unit_cost
>>     FROM s JOIN r ON r.item = s.item AND r.r_start < s.s_end AND s.s_start < r.r_end
>> )
>>     SELECT r.item, r.lot_id, r.qty, COALESCE(SUM(m.take_qty), 0) AS taken,
>>            r.qty - COALESCE(SUM(m.take_qty), 0) AS remaining
>>     FROM r LEFT JOIN m ON m.lot_id = r.lot_id
>>     GROUP BY r.item, r.lot_id
>>     ORDER BY r.item, r.lot_id
    ('item', 'lot_id', 'qty', 'taken', 'remaining')
    ('A', 3, 8, 6, 2)
    ('C', 7, 6, 1, 5)
```

(일부 행만 옮겼다. 전체는 `output.txt`의 [2-1]·[2-2]다.) 출고 2의 원가 960은 `6×100 + 3×120`이다.
품목 B는 입고가 5개뿐인데 7개가 나가서, 출고 6의 2개가 짝을 못 찾고 `short_qty`로 남았다.

이 결과가 반복문 FIFO와 같은지 시드(seed, 같은 난수를 다시 만들어 내는 시작값)를 고정한 무작위 데이터로 대조했다. 입고 큐에서 앞부터 덜어 내는
파이썬 함수(`fifo_by_loop`)의 짝과 SQL의 짝을 정렬해 비교했고, 세 크기 모두 일치했다.

```text
[7] 반복문 FIFO 와 대조 (품목 20개, 시드 고정)
        품목당 입고     입고 행     출고 행      짝 수      VDBE 명령 수  반복문과 일치
>> INSERT INTO receipt VALUES (2, 'I000', '00001', 38, 102)
>> INSERT INTO shipment VALUES (1, 'I000', '00000', 15)
>> INSERT INTO shipment VALUES (2, 'I000', '00000', 17)
            50    1,000    1,533    2,332        728,083  True
           200    4,000    5,982    9,297      8,551,759  True
           800   16,000   23,976   37,512    125,763,426  True
```

## 실무에서 주의할 점

**① 같은 날 입고가 둘이면 기본 프레임이 두 구간을 겹치게 만든다.** 정렬 키를 `recv_date` 하나로 두고
프레임을 적지 않으면, 기본 프레임은 `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`다. `RANGE`는
정렬 키가 같은 행(동점)을 전부 현재 행과 같이 묶으므로, 같은 날 들어온 두 입고가 똑같은 누적 합 10을 받는다.

```text
[4-1] 같은 날 입고 둘 — ORDER BY recv_date 만, 프레임 생략(기본 RANGE)
>> WITH r AS (
>>     SELECT lot_id, item, recv_date, qty, unit_cost,
>>            SUM(qty) OVER (PARTITION BY item ORDER BY recv_date ) - qty AS r_start,
>>            SUM(qty) OVER (PARTITION BY item ORDER BY recv_date )       AS r_end
>>     FROM receipt
>> ), s AS (
>>     SELECT ship_id, item, ship_date, qty,
>>            SUM(qty) OVER (PARTITION BY item ORDER BY ship_date, ship_id ) - qty AS s_start,
>>            SUM(qty) OVER (PARTITION BY item ORDER BY ship_date, ship_id )       AS s_end
>>     FROM shipment
>> )
>> SELECT lot_id, item, recv_date, qty, r_start, r_end FROM r WHERE item = 'C' ORDER BY lot_id
    (6, 'C', '11-01', 4, 6, 10)
    (7, 'C', '11-01', 6, 4, 10)
[4-2] 그 구간으로 짝지으면
>> WITH r AS (
>>     SELECT lot_id, item, recv_date, qty, unit_cost,
>>            SUM(qty) OVER (PARTITION BY item ORDER BY recv_date ) - qty AS r_start,
>>            SUM(qty) OVER (PARTITION BY item ORDER BY recv_date )       AS r_end
>>     FROM receipt
>> ), s AS (
>>     SELECT ship_id, item, ship_date, qty,
>>            SUM(qty) OVER (PARTITION BY item ORDER BY ship_date, ship_id ) - qty AS s_start,
>>            SUM(qty) OVER (PARTITION BY item ORDER BY ship_date, ship_id )       AS s_end
>>     FROM shipment
>> )
>> SELECT s.item, s.ship_id, r.lot_id,
>>        MIN(r.r_end, s.s_end) - MAX(r.r_start, s.s_start) AS take_qty,
>>        r.unit_cost
>> FROM s JOIN r ON r.item = s.item AND r.r_start < s.s_end AND s.s_start < r.r_end
>> WHERE s.item = 'C' ORDER BY s.ship_id, r.lot_id
    ('C', 7, 7, 1, 60)
```

입고 6은 `[6, 10)`, 입고 7은 `[4, 10)`이 되어 서로 겹치고, 0~3번째 개는 어느 입고에도 속하지 않는다.
그래서 5개 출고 중 1개만 짝을 찾았다. 에러는 나지 않는다. `lot_id`를 정렬 키에 붙이고 `ROWS`로 적으면
[4-3]처럼 입고 6에서 4개, 입고 7에서 1개로 바로잡힌다.

**② 겹침을 닫힌 조건(`<=`)으로 판정하면 수량 0인 짝이 생긴다.** 맞닿은 구간까지 겹친다고 보기 때문이다.

```text
[3] 닫힌 조건 (<=) 으로 겹침을 판정하면
>>    WITH r AS (
>>        SELECT lot_id, item, recv_date, qty, unit_cost,
>>               SUM(qty) OVER (PARTITION BY item ORDER BY recv_date, lot_id ROWS UNBOUNDED PRECEDING) - qty AS r_start,
>>               SUM(qty) OVER (PARTITION BY item ORDER BY recv_date, lot_id ROWS UNBOUNDED PRECEDING)       AS r_end
>>        FROM receipt
>>    ), s AS (
>>        SELECT ship_id, item, ship_date, qty,
>>               SUM(qty) OVER (PARTITION BY item ORDER BY ship_date, ship_id ROWS UNBOUNDED PRECEDING) - qty AS s_start,
>>               SUM(qty) OVER (PARTITION BY item ORDER BY ship_date, ship_id ROWS UNBOUNDED PRECEDING)       AS s_end
>>        FROM shipment
>>    )
>>    SELECT s.item, s.ship_id, r.lot_id,
>>           MIN(r.r_end, s.s_end) - MAX(r.r_start, s.s_start) AS take_qty,
>>           r.unit_cost
>>    FROM s JOIN r ON r.item = s.item AND r.r_start <= s.s_end AND s.s_start <= r.r_end
>> ORDER BY s.item, s.ship_id, r.lot_id
    ('A', 3, 3, 0, 110)
    ('A', 4, 2, 0, 120)
    ('B', 6, 5, 0, 210)
>>    WITH r AS (
>>        SELECT lot_id, item, recv_date, qty, unit_cost,
>>               SUM(qty) OVER (PARTITION BY item ORDER BY recv_date, lot_id ROWS UNBOUNDED PRECEDING) - qty AS r_start,
>>               SUM(qty) OVER (PARTITION BY item ORDER BY recv_date, lot_id ROWS UNBOUNDED PRECEDING)       AS r_end
>>        FROM receipt
>>    ), s AS (
>>        SELECT ship_id, item, ship_date, qty,
>>               SUM(qty) OVER (PARTITION BY item ORDER BY ship_date, ship_id ROWS UNBOUNDED PRECEDING) - qty AS s_start,
>>               SUM(qty) OVER (PARTITION BY item ORDER BY ship_date, ship_id ROWS UNBOUNDED PRECEDING)       AS s_end
>>        FROM shipment
>>    )
>>    SELECT s.item, s.ship_id, r.lot_id,
>>           MIN(r.r_end, s.s_end) - MAX(r.r_start, s.s_start) AS take_qty,
>>           r.unit_cost
>>    FROM s JOIN r ON r.item = s.item AND r.r_start < s.s_end AND s.s_start < r.r_end
>> ORDER BY s.item, s.ship_id, r.lot_id
    짝 12개 중 수량 0 인 짝 3개 (열린 조건은 9개)
```

출고 3과 입고 3은 15에서 맞닿기만 했는데 짝으로 잡혔다. 원가 합계는 0을 더하는 것이라 그대로지만,
"출고 3이 몇 개 입고에 걸쳤나"를 세면 틀린다. 구간을 반열린으로 정했으면 비교도 `<`로 맞춘다.

**③ 누적 합은 날짜를 보지 않는다.** 품목 B의 출고 5는 11-02에 나갔는데, 11-04에 들어온 입고 5에서
2개를 가져간 것으로 짝지어졌다.

```text
[5] 품목 B — 누적 합은 날짜를 보지 않는다
>> WITH r AS (
>>     SELECT lot_id, item, recv_date, qty, unit_cost,
>>            SUM(qty) OVER (PARTITION BY item ORDER BY recv_date, lot_id ROWS UNBOUNDED PRECEDING) - qty AS r_start,
>>            SUM(qty) OVER (PARTITION BY item ORDER BY recv_date, lot_id ROWS UNBOUNDED PRECEDING)       AS r_end
>>     FROM receipt
>> ), s AS (
>>     SELECT ship_id, item, ship_date, qty,
>>            SUM(qty) OVER (PARTITION BY item ORDER BY ship_date, ship_id ROWS UNBOUNDED PRECEDING) - qty AS s_start,
>>            SUM(qty) OVER (PARTITION BY item ORDER BY ship_date, ship_id ROWS UNBOUNDED PRECEDING)       AS s_end
>>     FROM shipment
>> )
>> SELECT s.ship_id, s.ship_date, r.lot_id, r.recv_date,
>>        MIN(r.r_end, s.s_end) - MAX(r.r_start, s.s_start) AS take_qty,
>>        CASE WHEN r.recv_date > s.ship_date THEN '입고 전 출고' ELSE '' END AS note
>> FROM s JOIN r ON r.item = s.item AND r.r_start < s.s_end AND s.s_start < r.r_end
>> WHERE s.item = 'B' ORDER BY s.ship_id, r.lot_id
    (5, '11-02', 4, '11-01', 3, '')
    (5, '11-02', 5, '11-04', 2, '입고 전 출고')
```

이 방법은 "들어온 순서대로 나간다"만 지키고 "출고 시점에 재고가 있었다"는 확인하지 않는다.
재고가 음수가 될 수 있는 업무(선판매, 입고 등록 지연)라면 짝을 지은 뒤 `recv_date > ship_date`인 짝을
따로 골라 확인해야 한다. 반복문 FIFO도 같은 방식으로 짰기 때문에 [7]의 대조에서는 이 차이가 드러나지 않는다.

**④ 품목 하나에 행이 쌓이면 비교 횟수가 제곱으로 늘었다.** 짝짓기 질의의 실행계획이다.

```text
[6] 실행계획 — 짝짓기 질의
    QUERY PLAN
    |--CO-ROUTINE s
    |  ...
    |--MATERIALIZE r
    |  ...
    |--SCAN s
    |--SEARCH r USING AUTOMATIC COVERING INDEX (item=?)
    `--USE TEMP B-TREE FOR ORDER BY
```

SQLite가 질의 중에 임시 인덱스(`AUTOMATIC COVERING INDEX`)를 만들었지만 열쇠는 `item=?` 하나다.
구간 조건 두 개는 인덱스로 좁히지 못하고, 같은 품목의 입고를 전부 읽으며 걸러 낸다. 그래서 출고 한 건마다
그 품목의 입고 수만큼 비교한다. [7]에서 품목당 입고가 4배가 될 때 VDBE 명령 수(SQLite 가상 머신이 수행한
명령 개수)는 약 11.7배, 다시 4배가 될 때 약 14.7배로 늘어 16배에 다가갔다. 몇 년 치 이력을 매번 처음부터
맞추기보다, 마감한 기간의 짝은 표에 저장해 두고 남은 재고가 있는 입고와 새 출고만으로 다시 계산하는 편이
비교할 행 자체를 줄인다.

## 정리

- 입고와 출고를 각각 누적 합 구간 `[누적 합 − 수량, 누적 합)`으로 바꾸면, 두 구간이 겹치는 길이가 FIFO로 가져간 수량이다.
- 겹침 조건은 `r_start < s_end AND s_start < r_end`, 겹친 길이는 `MIN(두 끝) − MAX(두 시작)`이다.
- 누적 합은 정렬 키에 고유한 열을 붙이고 `ROWS` 프레임으로 구한다. 날짜만 두고 프레임을 생략하면 같은 날 입고의 구간이 겹쳤다.
- 출고 쪽 `LEFT JOIN`으로 재고 부족분을, 입고 쪽 `LEFT JOIN`으로 남은 재고를 낸다. 출고 시점의 재고 유무는 따로 확인해야 한다.
- 구간 조건은 인덱스로 좁혀지지 않아, 품목당 행이 늘면 비교 횟수가 제곱에 가깝게 늘었다.

## 참고 자료

- [SQLite — Window Functions: Frame Specifications](https://www.sqlite.org/windowfunctions.html#frame_specifications) — `ROWS`와 `RANGE` 프레임의 차이, 프레임을 생략했을 때의 기본값(`RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`)과 동점 행 처리
- [SQLite — Built-in Scalar SQL Functions](https://www.sqlite.org/lang_corefunc.html#max_scalar) — 인자가 둘 이상인 `max(X,Y,...)`·`min(X,Y,...)`가 스칼라 함수로 동작한다
- [SQLite — The Query Optimizer Overview: Automatic Indexes](https://www.sqlite.org/optoverview.html#autoindex) — 질의 중에 임시 인덱스를 만드는 조건
- 같은 저장소: [겹치는 예약 시간을 하나로 합치기 — 바로 앞 행의 끝과 비교하면 틀리는 이유](../2026-11-29-sql-merge-overlapping-intervals/index.md)(구간 겹침을 다른 방향에서 다룬 글), [재고자산 평가 — 선입선출과 가중평균에서 이익이 달라지는 이유](../../../Finance/statements/2026-10-12-inventory-cost-formula-fifo-average/index.md)(회계에서 본 선입선출)
