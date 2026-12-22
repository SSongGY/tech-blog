---
title: "누진 요금 계산 — 구간 표와 조인해 구간마다 나눠 곱하기"
date: 2026-12-14
categories: [Database]
subcategory: sql-basics
track: basics
tags: [sql, join, tiered-pricing, basics]
description: "SQLite 3.49.1로 누진 요금을 구간 표와의 조인으로 계산했다. 속한 구간 하나를 BETWEEN으로 찾아 전체에 곱하면 사용량 201의 요금이 두 배(40,200 대 20,200)가 되고, 경계값 200은 행이 두 개, 상한이 NULL인 마지막 구간 고객은 행이 사라졌다."
difficulty: 입문
environment: ["SQLite 3.49.1", "Python 3.13.5"]
verification: executed
verified: true
topic_id: db-150
---

## 들어가며

이번 글에서는 쓸수록 단가가 오르는 누진 요금을 구간 표와 조인해 계산하는 방법을 다룬다.

다음 상황을 가정해 보자. 입주사별 전기 사용량으로 청구 금액을 내는 사내 정산 도구를 맡았는데, 사용량이 많을수록 단가가 오르는 요금제다.
처음에는 "사용량이 어느 구간에 속하는지 찾아서 그 단가를 곱한다"고 생각하기 쉽고, 실제로 그렇게 짠 질의가
테스트 몇 건을 통과하기도 한다. 그런데 이 방식은 구간 경계를 한 단위만 넘어도 요금이 크게 뛴다.
이 글의 예제에서 사용량 200은 20,000원인데 201은 40,200원이 나왔다. 정답은 20,200원이다.

## 개념

**누진 요금**(tiered pricing)은 사용량을 구간으로 나누고, **각 구간에 들어간 몫에만** 그 구간 단가를 곱해 더하는 방식이다.
650을 쓰면 처음 200은 1구간 단가, 다음 200은 2구간 단가, 나머지 250은 3구간 단가로 계산한다.

구간 정보는 질의에 숫자로 박지 않고 **구간 표**에 둔다. 단가가 바뀌어도 표만 고치면 되고, 구간이 늘어도 질의는 그대로다.

| band_no | lower_qty | upper_qty | unit_price |
|---|---|---|---|
| 1 | 0 | 200 | 100 |
| 2 | 200 | 400 | 200 |
| 3 | 400 | NULL | 300 |

구간은 `(하한, 상한]`, 즉 하한은 빼고 상한은 넣는 **반열린 구간**으로 정했다. 마지막 구간은 끝이 없으므로 상한이 `NULL`이다.

## 구조

![사용량 650을 구간 표에 겹쳐 구간마다 잘라 곱하는 모습과 오답이 틀리는 자리](fig/band-split.svg)

> **출처**: [SQLite — The BETWEEN operator](https://www.sqlite.org/lang_expr.html#the_between_operator) (BETWEEN을 두 비교의 AND로 정의), [SQLite — max(X,Y,...)](https://www.sqlite.org/lang_corefunc.html#max_scalar) (인자에 NULL이 있으면 NULL), 금액은 이 글의 실습 [2]·[5] 출력

사용량 하나가 구간 표의 여러 행과 동시에 맞물린다는 점이 핵심이다. 그래서 고객 1명 대 구간 1개가 아니라
**고객 1명 대 구간 여러 개**로 조인해야 한다.

## 동작 원리

조인 조건은 `used_qty > lower_qty`다. 사용량이 하한을 넘는 구간이 전부 붙는다. 650이면 세 구간, 350이면 두 구간이다.
붙은 행마다 그 구간에 들어간 몫을 계산한다.

```sql
min(u.used_qty, coalesce(b.upper_qty, u.used_qty)) - b.lower_qty
```

`min(사용량, 상한)`은 "그 구간의 꼭대기"다. 사용량이 상한보다 크면 상한까지만, 작으면 사용량까지만 센다.
여기서 하한을 빼면 그 구간의 몫이 된다. 몫에 단가를 곱해 `GROUP BY`로 고객마다 더하면 요금이다.

`coalesce`(NULL이면 대신 쓸 값을 주는 함수)는 상한이 `NULL`인 마지막 구간 때문에 넣었다. 상한이 없으면
꼭대기는 사용량 자신이다.

## 실습 예제

전체 소스: [`code/`](code/) · 실행 기록: [`code/output.txt`](code/output.txt)

먼저 흔한 오답이다. 사용량이 `lower_qty`와 `upper_qty` 사이에 있는 구간 하나를 찾아 전체에 그 단가를 곱했다.

```text
[1] 오답 — 사용량이 속한 구간을 BETWEEN 으로 찾아 전체에 그 단가를 곱한다
>> SELECT u.customer_id, u.used_qty, b.band_no, u.used_qty * b.unit_price AS amount
>> FROM meter_usage u
>> JOIN rate_band b ON u.used_qty BETWEEN b.lower_qty AND b.upper_qty
>> ORDER BY u.customer_id, b.band_no
      customer_id | used_qty | band_no | amount
      ------------+----------+---------+-------
                1 |        0 |       1 |      0
                2 |      150 |       1 |  15000
                3 |      200 |       1 |  20000
                3 |      200 |       2 |  40000
                4 |      201 |       2 |  40200
                5 |      350 |       2 |  70000
                6 |      400 |       2 |  80000
    (7행)
```

고객은 7명인데 결과도 7행이다. 얼핏 맞아 보이지만 고객 3이 두 번, 고객 7이 0번 나왔다. `BETWEEN`은 양 끝을 모두
포함하므로 200은 1구간·2구간 둘 다에 걸린다. 650은 `650 BETWEEN 400 AND NULL`이 참이 아니라서 아무 구간에도 안 붙었다.

정답 질의가 고객 5·7을 구간마다 어떻게 자르는지 중간 결과를 찍었다.

```text
[2] 정답의 중간 결과 — 고객 5(350), 7(650)이 구간마다 몇씩 잘리는가
>> SELECT u.customer_id, u.used_qty, b.band_no,
>>        min(u.used_qty, coalesce(b.upper_qty, u.used_qty)) - b.lower_qty AS band_qty,
>>        b.unit_price,
>>        (min(u.used_qty, coalesce(b.upper_qty, u.used_qty)) - b.lower_qty)
>>            * b.unit_price AS band_amount
>> FROM meter_usage u
>> JOIN rate_band b ON u.used_qty > b.lower_qty
>> WHERE u.customer_id IN (5, 7)
>> ORDER BY u.customer_id, b.band_no
      customer_id | used_qty | band_no | band_qty | unit_price | band_amount
      ------------+----------+---------+----------+------------+------------
                5 |      350 |       1 |      200 |        100 |       20000
                5 |      350 |       2 |      150 |        200 |       30000
                7 |      650 |       1 |      200 |        100 |       20000
                7 |      650 |       2 |      200 |        200 |       40000
                7 |      650 |       3 |      250 |        300 |       75000
    (5행)
```

고객별 합계를 오답, SQL 정답, 파이썬 반복문으로 따로 계산한 값과 나란히 놓았다.

```text
[5] 고객별 금액 — 오답, SQL 정답, 파이썬 반복문 계산
>> SELECT u.customer_id, u.used_qty, b.band_no, u.used_qty * b.unit_price AS amount
>> FROM meter_usage u
>> JOIN rate_band b ON u.used_qty BETWEEN b.lower_qty AND b.upper_qty
>> ORDER BY u.customer_id, b.band_no
      customer_id | used_qty | 오답(BETWEEN) | 정답(SQL) | 정답(파이썬) | 일치
      ------------+----------+---------------+-----------+--------------+-----
                1 |        0 |             0 |         0 |            0 | True
                2 |      150 |         15000 |     15000 |        15000 | True
                3 |      200 |   20000/40000 |     20000 |        20000 | True
                4 |      201 |         40200 |     20200 |        20200 | True
                5 |      350 |         70000 |     50000 |        50000 | True
                6 |      400 |         80000 |     60000 |        60000 | True
                7 |      650 |       행 없음 |    135000 |       135000 | True
```

오답이 맞은 것은 1구간 안에만 있는 고객 1·2뿐이었다. 고객 6(400)은 3구간 하한과 같아서 `BETWEEN 400 AND NULL`에
걸릴 것 같지만 결과는 2구간 한 행이었다. 상한 `NULL`과의 비교가 참이 되지 않기 때문이다.

## 실무에서 주의할 점

**① 마지막 구간의 NULL 상한을 그대로 `min()`에 넣지 않는다.** `coalesce` 없이 `min(used_qty, upper_qty)`를 쓰자
고객 7의 3구간 몫이 `NULL`이 됐고, `sum()`은 `NULL`을 빼고 더해 요금이 135,000원이 아니라 **60,000원**으로 나왔다([3]·[3-1]).
에러가 나지 않아 조용히 덜 청구된다. SQLite 문서는 다중 인자 `max()`가 인자에 NULL이 있으면 NULL을 돌려준다고 적고,
`min()` 항목에는 NULL 언급이 없다. 이 예제에서 `min()`도 같은 결과를 냈다.

**② 사용량 0인 고객은 내부 조인에서 사라진다.** `0 > 0`이 거짓이라 붙는 구간이 없다. 내부 조인 결과는 6행, `LEFT JOIN`에
`coalesce(sum(...), 0)`을 씌우면 7행이 되고 고객 1이 0원으로 남았다([4-1]). 청구서를 고객마다 한 장씩 만들어야 하면 `LEFT JOIN`을 쓴다.

**③ 구간 경계 규칙을 표에 맞춰 한 가지로 정한다.** 이 글은 `(하한, 상한]`이라 조인 조건이 `>`이다. 경계를 `[하한, 상한)`으로
정하면 조건과 몫 계산이 함께 바뀐다. 구간 표의 상한과 다음 구간의 하한이 같은 값이어야 빈틈이나 겹침이 없다.

**④ 결과를 다른 방법으로 한 번 더 계산해 대조한다.** 금액 계산은 틀려도 에러가 나지 않는다. 이 글에서는 같은 규칙을 파이썬 반복문으로
따로 계산해 7명 전원이 일치하는 것을 확인했다([5]). 구간 표가 작으므로 실행계획은 두 표를 모두 훑는 `SCAN u`·`SCAN b LEFT-JOIN`이었다([6]).

## 정리

- 누진 요금은 구간마다 들어간 몫에만 그 구간 단가를 곱해 더한다.
- 구간 표와 `used_qty > lower_qty`로 조인해 고객 1명에 구간 여러 행을 붙이고, `min(사용량, 상한) − 하한`으로 몫을 잘라 낸다.
- 속한 구간 하나를 `BETWEEN`으로 찾으면 경계값은 행이 두 개, 상한이 `NULL`인 구간의 고객은 행이 사라진다.
- 마지막 구간 상한은 `coalesce`로 채우고, 사용량 0인 고객까지 남기려면 `LEFT JOIN`을 쓴다.

## 참고 자료

- [SQLite — The BETWEEN operator](https://www.sqlite.org/lang_expr.html#the_between_operator) — `x BETWEEN y AND z`를 `x>=y AND x<=z`와 같은 것으로 정의
- [SQLite — max(X,Y,...)](https://www.sqlite.org/lang_corefunc.html#max_scalar) — 인자에 NULL이 있으면 NULL을 돌려준다
- [SQLite — min(X,Y,...)](https://www.sqlite.org/lang_corefunc.html#min_scalar) — 최솟값 인자를 돌려준다(NULL 규칙은 적혀 있지 않음)
- [SQLite — sum() and total()](https://www.sqlite.org/lang_aggfunc.html#sumunc) — NULL이 아닌 값만 더한다
- 같은 저장소: [LEFT JOIN — 조건을 ON에 쓸 때와 WHERE에 쓸 때 결과가 다른 이유](../2026-09-23-left-join-basics/index.md), [COALESCE와 NULLIF](../2026-09-28-coalesce-nullif-null-handling/index.md), [BETWEEN과 IN](../2026-10-13-between-in-range-list/index.md), [스칼라 max와 집계 MAX](../2026-11-07-scalar-max-vs-aggregate-max/index.md)
