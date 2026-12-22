---
title: "0 아래로 내려가지 않는 누적 합 — 재고 잔량을 재귀 CTE와 창 함수로 구하기"
date: 2026-12-06
categories: [Database]
subcategory: sql-basics
track: basics
tags: [sql, window-function, recursive-cte, basics]
description: "재고처럼 바닥이 0인 누적 합을 SQLite 3.49.1로 구했다. max(0, SUM OVER)는 자른 값이 다음 행에 이어지지 않아 틀리고, 누적 합에서 누적 최솟값을 빼는 창 함수 공식은 재귀 CTE와 4,000행 전부에서 같은 답을 냈다. 재귀 CTE는 자동 인덱스가 있을 때만 선형이고, 끄면 행이 2배일 때 VDBE 명령이 4배가 됐다."
difficulty: 중급
feature: bounded-running-sum
environment: ["SQLite 3.49.1", "Python 3.13.5"]
verification: executed
verified: true
topic_id: db-144
---

## 들어가며

이번 글에서는 재고처럼 0보다 작아질 수 없는 값을 입고·출고 순서대로 더해 가는 SQL을 다룬다.

다음 상황을 가정해 보자. 사내 비품의 입고와 출고를 한 표에 쌓아 두고 "지금 재고가 몇 개인가"를 구해야 한다.
처음에는 `SUM(qty) OVER (ORDER BY 시각)`으로 누적 합을 내는데, 재고보다 큰 출고 요청이 한 번 들어오면 재고가
-3 같은 음수로 찍힌다. 실제로는 있는 만큼만 나가고 재고는 0에서 멈췄을 것이다. 그래서 흔히 결과를 내려받아
엑셀에서 `=MAX(0, 위칸+수량)`을 행마다 끌어내리거나, 애플리케이션에서 품목마다 반복문을 돌린다.
품목이 수백 개면 내려받기와 반복이 품목 수만큼 늘어난다. SQL 한 문장으로 끝낼 방법이 두 가지 있다.

## 개념

바닥이 0인 누적 합은 **앞 행의 결과에 이번 값을 더하고 0에서 자르는** 계산이다. 식으로 쓰면
`잔량ₙ = max(0, 잔량ₙ₋₁ + 수량ₙ)`이다. 앞 행의 **잘린 결과**가 다음 행의 입력이 된다는 점이 보통 누적 합과 다르다.

| 방법 | 쓰는 것 | 어떻게 푸나 |
|---|---|---|
| 재귀 CTE | `WITH RECURSIVE` | 식을 그대로 한 행씩 따라간다 |
| 창 함수 공식 | `SUM() OVER`, `MIN() OVER` | 누적 합에서 "누적 합이 가장 낮았던 값"을 뺀다 |

재귀 CTE(자기 자신을 다시 부르는 공통 테이블 식)는 앞 단계가 만든 행을 받아 다음 행을 만든다.
창 함수(행을 줄이지 않고 앞뒤 행을 보며 계산하는 함수)는 앞 행의 **결과**를 다시 읽지 못하므로 식을 그대로 옮길
수 없다. 대신 같은 값을 내는 다른 식을 쓴다.

## 구조

![품목 A의 누적 합, 누적 최솟값, 그 사이 간격인 잔량](fig/gap-between-sum-and-min.svg)

> **출처**: [SQLite — Window Functions: Aggregate Window Functions](https://www.sqlite.org/windowfunctions.html#aggwinfunc) (`SUM`·`MIN`을 창 함수로 쓰는 규칙), 값은 이 글의 실습 [4] 출력

회색 점선이 보통 누적 합, 빨간 계단이 "지금까지 누적 합이 가장 낮았던 값(0보다 높으면 0)"이다.
초록 막대가 그 둘의 간격이고, 이 간격이 바닥이 0인 잔량과 행마다 같다.

## 동작 원리

**① 왜 간격이 잔량인가.** 누적 합을 `Sₙ`, `mₙ = min(0, S₁, …, Sₙ)`이라 하자.
`Sₙ − mₙ`이 위 식을 만족하는지 한 줄씩 따져 보면 된다.

```text
Sₙ − mₙ = Sₙ − min(mₙ₋₁, Sₙ)          mₙ 은 앞의 최솟값과 이번 Sₙ 중 작은 쪽
        = max(Sₙ − mₙ₋₁, 0)
        = max((Sₙ₋₁ − mₙ₋₁) + 수량ₙ, 0)  Sₙ = Sₙ₋₁ + 수량ₙ
        = max(잔량ₙ₋₁ + 수량ₙ, 0)
```

첫 행에서 `m₀ = 0`이면 시작도 맞으므로 모든 행에서 같다. 실습 [3]과 [4]가 이것을 행마다 확인한다.

**② 빨간 선이 내려간 만큼이 부족분이다.** 재고를 넘는 출고 요청이 오면 누적 합은 그만큼 바닥 아래로
내려가고, 누적 최솟값도 함께 내려간다. 그래서 `-mₙ`은 지금까지 **채우지 못한 출고 요청의 합**이다.
실습 [4]의 `short_total` 칸이 이것이다.

**③ 재귀 CTE는 조인이 비용을 정한다.** 재귀 단계는 앞 행(`w`)마다 다음 번호(`rn = w.rn + 1`)의 행을 찾는다.
SQLite는 이 조인을 위해 실행 중에 **자동 인덱스**(질의 동안만 쓰는 임시 인덱스)를 만든다. 실행계획 [6-1]의
`AUTOMATIC COVERING INDEX`가 그것이다.

## 실습 예제

전체 소스: [`code/`](code/) · 실행 기록: [`code/output.txt`](code/output.txt)

입출고 표 `stock_move`(품목 A 8행, 품목 B 3행)를 쓴다. 컬럼 정의와 행은 `output.txt` 앞부분에 있다.
창 함수 공식의 핵심은 아래 두 줄이다.

```sql
SELECT move_id, qty, run_sum,
       run_sum - min(0, MIN(run_sum) OVER w) AS balance
FROM (SELECT move_id, item, moved_at, qty,
             SUM(qty) OVER (PARTITION BY item ORDER BY moved_at, move_id
                            ROWS UNBOUNDED PRECEDING) AS run_sum
      FROM stock_move)
WINDOW w AS (PARTITION BY item ORDER BY moved_at, move_id ROWS UNBOUNDED PRECEDING);
```

`min(0, …)`은 인자 두 개를 받는 스칼라 함수(한 행 안의 값만 보고 결과를 내는 함수)이고 `MIN(…) OVER`는 창 집계다. 이름은 같아도 다른 함수다.

```text
[1]·[2] SUM OVER 그대로, 그리고 max(0, …) 로 자르기
>> SELECT move_id, item, qty,
>>        SUM(qty) OVER w           AS run_sum,
>>        max(0, SUM(qty) OVER w)   AS clipped
>> FROM stock_move
>> WINDOW w AS (PARTITION BY item ORDER BY moved_at, move_id
>>              ROWS UNBOUNDED PRECEDING)
>> ORDER BY item, moved_at, move_id
    ('move_id', 'item', 'qty', 'run_sum', 'clipped')
    (3, 'A', -9, -3, 0)
    (4, 'A', 5, 2, 2)
    (5, 'A', -2, 0, 0)
    (6, 'A', -6, -6, 0)
    (7, 'A', 8, 2, 2)
    (8, 'A', -3, -1, 0)

[4] 창 함수 공식
>> WITH s AS (
>>     SELECT move_id, item, moved_at, qty,
>>            SUM(qty) OVER (PARTITION BY item ORDER BY moved_at, move_id
>>                           ROWS UNBOUNDED PRECEDING) AS run_sum
>>     FROM stock_move
>> )
>> SELECT move_id, item, qty, run_sum,
>>        -min(0, MIN(run_sum) OVER w)          AS short_total,
>>        run_sum - min(0, MIN(run_sum) OVER w) AS balance
>> FROM s
>> WINDOW w AS (PARTITION BY item ORDER BY moved_at, move_id
>>              ROWS UNBOUNDED PRECEDING)
>> ORDER BY item, moved_at, move_id
    ('move_id', 'item', 'qty', 'run_sum', 'short_total', 'balance')
    (3, 'A', -9, -3, 3, 0)
    (4, 'A', 5, 2, 3, 5)
    (5, 'A', -2, 0, 3, 3)
    (6, 'A', -6, -6, 6, 0)
    (7, 'A', 8, 2, 6, 8)
    (8, 'A', -3, -1, 6, 5)

    [3]과 [4]의 잔량이 모든 행에서 같은가: True
```

품목 A의 id 3 이후만 옮겼다(전체는 `output.txt`). `max(0, SUM OVER)`로 자르면 id 4가 2가 된다. 실제로는
id 3에서 0이 된 재고에 5가 들어와 5여야 한다. 자른 값이 다음 행에 이어지지 않으니 바닥 아래로 내려갔던
3이 계속 빠진 채 남는다. 공식은 그 3을 `short_total`로 따로 들고 있다가 돌려준다.

```text
[5] 대량 데이터 — 품목 수 × 품목당 기록 수
>> WITH RECURSIVE numbered AS (
>>     SELECT item, move_id, qty,
>>            ROW_NUMBER() OVER (PARTITION BY item ORDER BY moved_at, move_id) AS rn
>>     FROM stock_move
>> ),
>> walk(item, rn, move_id, qty, balance) AS (
>>     SELECT item, rn, move_id, qty, max(0, qty)
>>     FROM numbered WHERE rn = 1
>>     UNION ALL
>>     SELECT n.item, n.rn, n.move_id, n.qty, max(0, w.balance + n.qty)
>>     FROM walk AS w
>>     JOIN numbered AS n ON n.item = w.item AND n.rn = w.rn + 1
>> )
>> SELECT move_id, item, qty, balance FROM walk ORDER BY item, rn
>> WITH s AS (
>>     SELECT move_id, item, moved_at, qty,
>>            SUM(qty) OVER (PARTITION BY item ORDER BY moved_at, move_id
>>                           ROWS UNBOUNDED PRECEDING) AS run_sum
>>     FROM stock_move
>> )
>> SELECT move_id, item, qty, run_sum,
>>        -min(0, MIN(run_sum) OVER w)          AS short_total,
>>        run_sum - min(0, MIN(run_sum) OVER w) AS balance
>> FROM s
>> WINDOW w AS (PARTITION BY item ORDER BY moved_at, move_id
>>              ROWS UNBOUNDED PRECEDING)
>> ORDER BY item, moved_at, move_id
     10 × 100 =  1000행 | 재귀      103,090 | 창 함수   110,270 | 결과 같음 True
     10 × 400 =  4000행 | 재귀      412,090 | 창 함수   440,270 | 결과 같음 True
     40 × 100 =  4000행 | 재귀      412,210 | 창 함수   440,900 | 결과 같음 True

[5-2] PRAGMA automatic_index = OFF 로 같은 재귀 CTE
     10 × 100 =  1000행 | 재귀    4,484,127
     10 × 200 =  2000행 | 재귀   17,768,127
```

숫자는 질의 하나가 실행한 VDBE(SQLite 가상 머신) 명령 수다. 재귀 CTE가 느릴 것이라 예상했는데, 자동
인덱스가 있으면 오히려 창 함수보다 7% 적었고 두 방법 모두 행 수에 비례했다. 자동 인덱스를 끄자 재귀 단계가
매번 전체를 훑어(`SCAN n`) 행이 2배일 때 명령 수가 4배로 늘었다.

```text
[6-3] 실행계획 — 자동 인덱스를 끈 재귀 CTE
>> EXPLAIN QUERY PLAN
>> WITH RECURSIVE numbered AS (
>>     SELECT item, move_id, qty,
>>            ROW_NUMBER() OVER (PARTITION BY item ORDER BY moved_at, move_id) AS rn
>>     FROM stock_move
>> ),
>> walk(item, rn, move_id, qty, balance) AS (
>>     SELECT item, rn, move_id, qty, max(0, qty)
>>     FROM numbered WHERE rn = 1
>>     UNION ALL
>>     SELECT n.item, n.rn, n.move_id, n.qty, max(0, w.balance + n.qty)
>>     FROM walk AS w
>>     JOIN numbered AS n ON n.item = w.item AND n.rn = w.rn + 1
>> )
>> SELECT move_id, item, qty, balance FROM walk ORDER BY item, rn
    QUERY PLAN
    |--CO-ROUTINE walk
    |  |--SETUP
    |  |  |--MATERIALIZE numbered
    |  |  |  |--CO-ROUTINE (subquery-5)
    |  |  |  |  `--SCAN stock_move USING INDEX stock_move_item_time
    |  |  |  `--SCAN (subquery-5)
    |  |  `--SCAN numbered
    |  `--RECURSIVE STEP
    |     |--SCAN w
    |     `--SCAN n
    |--SCAN walk
    `--USE TEMP B-TREE FOR ORDER BY
```

자동 인덱스가 켜진 [6-1]에서는 재귀 단계의 `SCAN n` 자리가 두 줄, `BLOOM FILTER ON n (item=? AND rn=?)`과
`SEARCH n USING AUTOMATIC COVERING INDEX (item=? AND rn=?)`였다.

## 실무에서 주의할 점

**① 위쪽 한도까지 있으면 공식이 깨진다.** 창고 용량이 10이라 그 이상은 못 받는 경우를 돌렸다.

```text
[7-1] 재귀 CTE 에 min(용량, …) 을 더하면
>> WITH RECURSIVE numbered AS (
>>     SELECT item, move_id, qty,
>>            ROW_NUMBER() OVER (PARTITION BY item ORDER BY moved_at, move_id) AS rn
>>     FROM stock_move
>> ),
>> walk(item, rn, move_id, qty, balance) AS (
>>     SELECT item, rn, move_id, qty, min(10, max(0, qty))
>>     FROM numbered WHERE rn = 1
>>     UNION ALL
>>     SELECT n.item, n.rn, n.move_id, n.qty, min(10, max(0, w.balance + n.qty))
>>     FROM walk AS w
>>     JOIN numbered AS n ON n.item = w.item AND n.rn = w.rn + 1
>> )
>> SELECT move_id, item, qty, balance FROM walk ORDER BY item, rn
    ('move_id', 'item', 'qty', 'balance')
    (1, 'C', 8, 8)
    (2, 'C', 8, 10)
    (3, 'C', -5, 5)

[7-2] 창 함수 공식 결과에 min(용량, …) 만 씌우면
>> SELECT move_id, qty, balance, min(10, balance) AS capped FROM (
>>     WITH s AS (
>>         SELECT move_id, item, moved_at, qty,
>>                SUM(qty) OVER (PARTITION BY item ORDER BY moved_at, move_id
>>                               ROWS UNBOUNDED PRECEDING) AS run_sum
>>         FROM stock_move
>>     )
>>     SELECT move_id, item, qty, run_sum,
>>            -min(0, MIN(run_sum) OVER w)          AS short_total,
>>            run_sum - min(0, MIN(run_sum) OVER w) AS balance
>>     FROM s
>>     WINDOW w AS (PARTITION BY item ORDER BY moved_at, move_id
>>                  ROWS UNBOUNDED PRECEDING)
>>     ORDER BY item, moved_at, move_id
>> )
    ('move_id', 'qty', 'balance', 'capped')
    (1, 8, 8, 8)
    (2, 8, 16, 10)
    (3, -5, 11, 10)
```

마지막 행의 실제 재고는 5인데 공식 쪽은 10이다. 위로 넘쳐 버린 6을 공식이 기억하지 못한다. 바닥과 천장이
둘 다 있으면 재귀 CTE로 식을 그대로 따라간다.

**② 정렬 기준에 동점이 있으면 결과가 흔들린다.** 품목 B는 10:00에 +5와 −8이 같이 있다.

```text
[8] 같은 시각(10:00) 두 건 — 동점을 무엇으로 푸느냐
>> WITH RECURSIVE numbered AS (
>>     SELECT item, move_id, qty,
>>            ROW_NUMBER() OVER (PARTITION BY item ORDER BY moved_at, move_id) AS rn
>>     FROM stock_move
>> ),
>> walk(item, rn, move_id, qty, balance) AS (
>>     SELECT item, rn, move_id, qty, max(0, qty)
>>     FROM numbered WHERE rn = 1 AND item = 'B'
>>     UNION ALL
>>     SELECT n.item, n.rn, n.move_id, n.qty, max(0, w.balance + n.qty)
>>     FROM walk AS w
>>     JOIN numbered AS n ON n.item = w.item AND n.rn = w.rn + 1
>> )
>> SELECT move_id, item, qty, balance FROM walk ORDER BY item, rn
    move_id 오름차순 (+5 먼저): id 9(+4)→4, id 11(+5)→9, id 12(-8)→1
>> WITH RECURSIVE numbered AS (
>>     SELECT item, move_id, qty,
>>            ROW_NUMBER() OVER (PARTITION BY item ORDER BY moved_at, move_id DESC) AS rn
>>     FROM stock_move
>> ),
>> walk(item, rn, move_id, qty, balance) AS (
>>     SELECT item, rn, move_id, qty, max(0, qty)
>>     FROM numbered WHERE rn = 1 AND item = 'B'
>>     UNION ALL
>>     SELECT n.item, n.rn, n.move_id, n.qty, max(0, w.balance + n.qty)
>>     FROM walk AS w
>>     JOIN numbered AS n ON n.item = w.item AND n.rn = w.rn + 1
>> )
>> SELECT move_id, item, qty, balance FROM walk ORDER BY item, rn
    move_id 내림차순 (-8 먼저): id 9(+4)→4, id 12(-8)→0, id 11(+5)→5
```

같은 데이터에서 최종 재고가 1과 5로 갈렸다. 보통 누적 합은 순서와 무관하게 마지막 값이 같지만, 바닥이 있으면
순서가 결과를 바꾼다. `ORDER BY`에 기본키 같은 유일한 열을 끝에 붙여 순서를 하나로 정한다.

**③ 창 범위는 `ROWS`로 적는다.** `ORDER BY`만 쓰면 기본 범위가 `RANGE`라 정렬 값이 같은 행을 한꺼번에 묶는다.
유일한 열까지 정렬했다면 결과는 같지만, 동점이 남아 있으면 같은 시각의 행들이 같은 누적 합을 받는다.

**④ 재귀 CTE는 번호가 빈틈없이 이어져야 한다.** 다음 행을 `rn + 1`로 찾으므로 `ROW_NUMBER()`로 번호를 새로
매긴다. 원래 `move_id`로 이으면 품목 B처럼 id 10이 비는 자리에서 재귀가 멈춘다.

## 정리

- 바닥이 0인 누적 합은 `max(0, SUM() OVER)`로 구할 수 없다. 자른 값이 다음 행에 이어지지 않는다.
- `누적 합 − min(0, 누적 합의 누적 최솟값)`이 재귀 계산과 같은 값을 낸다. 뺀 값의 크기는 누적 부족분이다.
- 재귀 CTE는 바닥·천장을 함께 다룰 수 있다. 자동 인덱스가 있으면 일의 양이 행 수에 비례하고(선형), 없으면 행 수의 제곱으로 늘었다.
- 바닥이 있는 계산은 순서가 결과를 바꾼다. 정렬 끝에 유일한 열을 붙인다.

## 참고 자료

- [SQLite — Window Functions: Aggregate Window Functions](https://www.sqlite.org/windowfunctions.html#aggwinfunc) — `SUM`·`MIN` 같은 집계 함수를 창 함수로 쓰는 규칙
- [SQLite — Window Functions: Frame Specifications](https://www.sqlite.org/windowfunctions.html#frame_specifications) — `ORDER BY`만 있을 때 기본 범위가 `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`라는 규정
- [SQLite — The WITH Clause: Recursive Common Table Expressions](https://www.sqlite.org/lang_with.html#recursive_common_table_expressions) — 재귀 CTE가 앞 단계 행을 받아 다음 행을 만드는 방식
- [SQLite — Built-in Scalar SQL Functions: min(X,Y,...)](https://www.sqlite.org/lang_corefunc.html#min_scalar) — 인자 여러 개를 받는 스칼라 `min`
- [SQLite — The SQLite Query Optimizer Overview: Automatic Query-Time Indexes](https://www.sqlite.org/optoverview.html#autoindex) — 실행 중에 임시 인덱스를 만드는 조건
- [SQLite — PRAGMA automatic_index](https://www.sqlite.org/pragma.html#pragma_automatic_index) — 자동 인덱스를 켜고 끄는 설정
- 같은 저장소: [SUM OVER와 ROWS·RANGE 범위](../2026-10-06-sum-over-frame-rows-range/index.md), [재귀 CTE로 계층 따라가기](../2026-10-07-recursive-cte-hierarchy/index.md), [스칼라 max와 집계 MAX](../2026-11-07-scalar-max-vs-aggregate-max/index.md), [누적 MAX로 기록 갱신 행 찾기](../2026-11-23-sql-running-max-record-breaking-rows/index.md), [FIFO 매칭과 누적 합 구간](../2026-11-30-sql-fifo-matching-cumulative-ranges/index.md)
