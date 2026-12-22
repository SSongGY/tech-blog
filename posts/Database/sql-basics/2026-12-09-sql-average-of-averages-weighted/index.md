---
title: "지점별 평균을 다시 평균 내면 전체 평균과 다른 이유 — 합계와 건수로 계산하기"
date: 2026-12-09
categories: [Database]
subcategory: sql-basics
track: basics
tags: [sql, avg, aggregate, basics]
description: "주문 수가 2·7·4건인 지점 셋의 평균을 SQLite 3.49.1로 다시 묶었다. 지점 평균의 AVG는 30,000, 원본 AVG와 SUM/COUNT 가중 평균은 20,769.2였다. 가중치를 COUNT(*)로 잡으면 취소 주문 NULL이 무게에 섞여 20,000이 나왔고, 평균만 남긴 요약표로는 전체 평균을 되살릴 수 없었다."
difficulty: 입문
environment: ["SQLite 3.49.1", "Python 3.13.5"]
verification: executed
verified: true
topic_id: db-147
---

## 들어가며

이번 글에서는 묶음마다 낸 평균을 다시 평균 내면 왜 전체 평균과 달라지는지, 어떻게 계산해야 맞는지를 다룬다.

다음 상황을 가정해 보자. 지점별 실적표를 맡아 지점마다 객단가(주문 한 건당 평균 결제 금액)를 뽑아 두었다.
회의에서 팀장이 "그럼 전체 객단가는 얼마냐"고 묻는다. 대부분 그 표의 평균 칸을 다시 `AVG`로
묶는다. 숫자 세 개를 더해 3으로 나누는 일이라 한 줄이면 끝난다. 그런데 이 글의 데이터에서 그렇게 낸 값은
30,000원이었고, 주문 13건을 그대로 평균하면 20,769원이었다. 주문 두 건뿐인 지점이 일곱 건인 지점과 같은
무게로 섞였기 때문이다. 집계를 한 번 더 집계할 때는 **무엇이 한 표를 갖는지**를 먼저 따져야 한다.

## 개념

**평균**(`AVG`)은 값의 합을 값의 개수로 나눈 것이다. SQLite 문서는 `avg(X)`가 묶음 안에서 NULL이 아닌
X의 평균을 돌려준다고 적는다. 즉 분모는 행 수가 아니라 **NULL이 아닌 값의 수**다.

지점별로 `GROUP BY` 한 뒤에는 한 행이 한 지점이다. 그 결과를 다시 `AVG`로 묶으면 지점 하나가 한 표를 갖는다.
주문 하나하나가 한 표를 갖는 원래 평균과 질문이 달라진다. 원래 평균을 되살리려면 지점 평균에 **그 평균을 만든
값의 개수**를 곱해 더하고, 개수의 합으로 나눠야 한다. 이것을 **가중 평균**(weighted average)이라 한다.

| 계산 | 한 표를 갖는 것 | 이 글의 값 |
|---|---|---|
| `AVG(amount)` (원본) | 결제된 주문 1건 | 20,769.2 |
| `AVG(지점 평균)` | 지점 1곳 | 30,000 |
| `SUM(지점 평균 × 건수) / SUM(건수)` | 결제된 주문 1건 | 20,769.2 |

## 구조

![지점 평균을 AVG로 다시 묶을 때와 합계÷건수로 묶을 때 값이 갈리는 모습](fig/average-of-averages.svg)

> **출처**: [SQLite — Built-in Aggregate Functions: avg(X)](https://www.sqlite.org/lang_aggfunc.html#avg), 숫자는 이 글의 실습 [1]·[2] 출력

왼쪽 세 상자가 `GROUP BY store`의 결과다. ①은 세 평균을 같은 무게로 더해 3으로 나눈다. ②는 지점마다 합계와
건수를 따로 더해 나눈다. ②는 원본 행을 한 번에 평균한 것과 정확히 같다. 합계의 합은 전체 합계이고 건수의 합은
전체 건수이기 때문이다.

## 동작 원리

**① 집계는 행을 줄이면서 정보를 버린다.** `AVG`가 지점마다 숫자 하나를 남기는 순간, 그 숫자가 몇 건에서
나왔는지는 결과에 남지 않는다. 바깥 `AVG`는 행이 세 개라는 것만 보고 3으로 나눈다.

**② 합계와 건수는 다시 더해도 뜻이 유지된다.** 지점별 `SUM`을 모두 더하면 전체 `SUM`이 되고, 지점별
`COUNT`를 더하면 전체 `COUNT`가 된다. 이렇게 쪼갠 조각을 더해 전체를 되살릴 수 있는 집계를 묶어서 다시 쓸 수
있다. 평균은 그렇지 않으므로 합계와 건수로 나눠 들고 다니다가 마지막에 한 번만 나눈다.

**③ 분모가 무엇인지가 숫자를 바꾼다.** `AVG`의 분모는 NULL이 아닌 값의 수다. `COUNT(*)`는 NULL 행까지
센다. 가중치나 분모를 고를 때 둘 중 무엇을 쓰느냐에 따라 같은 데이터에서 다른 평균이 나온다. 실습 [2-1]과 [3]이
이 차이를 보인다.

## 실습 예제

전체 소스: [`code/`](code/) · 실행 기록: [`code/output.txt`](code/output.txt)

`shop_order` 표(14행)를 쓴다. 강남점 2건, 마포점 8건, 수원점 4건이고, 마포점의 9번 주문은 결제 전에 취소돼
`amount`가 NULL이다. 표 정의와 앞 12행은 `output.txt`에 있다.

```text
[1] 지점별 평균과 건수
>> SELECT store, COUNT(*) AS rows_all, COUNT(amount) AS paid,
>>        SUM(amount) AS total, AVG(amount) AS avg_amount
>> FROM shop_order GROUP BY store ORDER BY store
    ('store', 'rows_all', 'paid', 'total', 'avg_amount')
    ('강남점', 2, 2, 120000, 60000.0)
    ('마포점', 8, 7, 70000, 10000.0)
    ('수원점', 4, 4, 80000, 20000.0)

[2] 전체 평균 세 가지
>> WITH per_store AS (
>>     SELECT store, AVG(amount) AS avg_amount, COUNT(amount) AS paid
>>     FROM shop_order GROUP BY store
>> )
>> SELECT (SELECT AVG(amount) FROM shop_order) AS avg_of_rows,
>>        AVG(avg_amount)                      AS avg_of_avgs,
>>        SUM(avg_amount * paid) / SUM(paid)   AS weighted_avg
>> FROM per_store
    ('avg_of_rows', 'avg_of_avgs', 'weighted_avg')
    (20769.23076923077, 30000.0, 20769.23076923077)
```

마포점은 행이 8개지만 `paid`(`COUNT(amount)`)는 7이다. [2]의 가운데 값이 평균의 평균이고, 양쪽 값이 원본
평균과 가중 평균이다. 가중 평균은 `SUM(avg_amount * paid) / SUM(paid)`로 계산했다.

가중치를 `COUNT(*)`로 잡으면 어떻게 될까.

```text
[2-1] 가중치를 COUNT(*) 로 잡으면 — 취소 주문이 무게에 들어간다
>> WITH per_store AS (
>>     SELECT store, AVG(amount) AS avg_amount,
>>            COUNT(*) AS rows_all, COUNT(amount) AS paid
>>     FROM shop_order GROUP BY store
>> )
>> SELECT SUM(avg_amount * rows_all) / SUM(rows_all) AS weight_rows_all,
>>        SUM(avg_amount * paid) / SUM(paid)         AS weight_paid
>> FROM per_store
    ('weight_rows_all', 'weight_paid')
    (20000.0, 20769.23076923077)
```

20,000이 나왔다. 원본 평균(20,769.2)과도, NULL을 0으로 본 평균(아래 [3]의 19,285.7)과도 다르다. 마포점 평균
10,000은 7건으로 낸 값인데 무게는 8로 매겼기 때문이다. 어느 질문에도 답하지 않는 숫자다.

```text
[3] NULL 을 어떻게 보느냐에 따라 갈리는 평균
>> SELECT AVG(amount)              AS avg_skip_null,
>>        SUM(amount) * 1.0 / COUNT(*) AS sum_over_all_rows,
>>        AVG(COALESCE(amount, 0)) AS avg_null_as_zero
>> FROM shop_order
    ('avg_skip_null', 'sum_over_all_rows', 'avg_null_as_zero')
    (20769.23076923077, 19285.714285714286, 19285.714285714286)

[4] 정수 나눗셈과 AVG 의 반환 타입
>> SELECT SUM(amount) / COUNT(amount)         AS int_div,
>>        typeof(SUM(amount) / COUNT(amount)) AS int_div_type,
>>        AVG(amount)                         AS avg_amount,
>>        typeof(AVG(amount))                 AS avg_type,
>>        AVG(amount) FILTER (WHERE store = '없는점') AS avg_empty
>> FROM shop_order
    ('int_div', 'int_div_type', 'avg_amount', 'avg_type', 'avg_empty')
    (20769, 'integer', 20769.23076923077, 'real', None)
```

[3]에서 `AVG`는 결제된 13건으로 나눴고, `SUM(amount) * 1.0 / COUNT(*)`와 `AVG(COALESCE(amount, 0))`은
취소 주문까지 14건으로 나눴다. [4]의 `SUM(amount) / COUNT(amount)`는 정수끼리 나눠 소수가 버려진 20769가
나왔다. `AVG`는 정수 컬럼이어도 `real`(실수)을 돌려줬고, 행이 하나도 없는 묶음에서는 NULL을 돌려줬다.

마지막은 요약표다. 하루치 집계를 표로 남겨 두고 나중에 그 표만 보고 다시 묶는 상황이다.

```text
[5-1] 평균만 남긴 요약표에서 다시 묶기
>> SELECT AVG(avg_amount) AS rebuilt FROM store_summary_avg_only
    ('rebuilt',)
    (30000.0,)

[5-2] 합계와 건수를 남긴 요약표에서 다시 묶기
>> SELECT SUM(total) AS total, SUM(paid) AS paid,
>>        SUM(total) * 1.0 / SUM(paid) AS rebuilt
>> FROM store_summary
    ('total', 'paid', 'rebuilt')
    (270000, 13, 20769.23076923077)
```

평균만 남긴 표에서는 건수가 사라졌으니 원래 평균으로 돌아갈 길이 없다. 합계와 건수를 남긴 표는 원본을 다시
읽지 않고도 같은 값을 냈다.

## 실무에서 주의할 점

**① 요약표에는 평균 대신 합계와 건수를 저장한다.** 일별·지점별 요약표를 만들 때 `AVG` 칸만 두면 나중에
주별·전사 평균을 낼 수 없다. `SUM`과 `COUNT`를 저장하고 평균은 조회할 때 나눈다. 화면에 평균 칸이 꼭 필요하면
합계·건수와 함께 둔다.

**② 가중치는 평균의 분모와 같은 것으로 잡는다.** `AVG(amount)`의 분모는 `COUNT(amount)`다. 같은 지점 평균에
`COUNT(*)`를 곱하면 [2-1]처럼 어느 정의와도 맞지 않는 값이 나온다. 가장 안전한 방법은 지점 평균을 쓰지 않고
`SUM(total) / SUM(paid)`처럼 합계와 건수로 바로 계산하는 것이다.

**③ NULL을 빼고 나눌지, 0으로 볼지는 업무가 정한다.** 취소 주문을 객단가에서 빼려면 `AVG`가 맞다. "주문
한 건당 실제로 들어온 돈"을 묻는다면 취소도 한 건이므로 `COALESCE(amount, 0)`이 맞다. [3]에서 둘은
1,483.5원 차이가 났다. 어느 쪽을 쓰는지 보고서에 적어 둔다.

**④ 정수끼리 나누지 않는다.** SQLite는 정수끼리 나누면 몫만 돌려준다. `SUM / COUNT`를 직접 쓸 때는 한쪽에
`1.0`을 곱한다. `AVG`는 이 문제가 없다.

**⑤ "평균의 평균"이 맞는 질문도 있다.** "지점들은 보통 객단가가 얼마인가"처럼 지점 자체를 한 단위로 보는
질문이면 ①이 답이다. 틀린 계산이 아니라 다른 질문이다. 숫자를 낼 때 무엇이 한 표를 갖는지를 이름에 드러낸다
(`avg_of_store_avg`처럼).

## 정리

- 묶음 평균을 다시 `AVG`로 묶으면 묶음마다 같은 무게가 된다. 이 데이터에서 30,000이 나왔고 원래 평균은 20,769.2였다.
- 원래 평균을 되살리려면 합계의 합을 건수의 합으로 나눈다. 합계와 건수는 다시 더해도 뜻이 유지된다.
- `AVG`의 분모는 NULL이 아닌 값의 수다. 가중치를 `COUNT(*)`로 잡으면 20,000이라는 엉뚱한 값이 나왔다.
- 요약표에는 평균 대신 합계와 건수를 남긴다.

## 참고 자료

- [SQLite — Built-in Aggregate Functions: avg(X)](https://www.sqlite.org/lang_aggfunc.html#avg) — NULL이 아닌 값의 평균, 실수 반환, 입력이 없으면 NULL
- [SQLite — Built-in Aggregate Functions: count(X)](https://www.sqlite.org/lang_aggfunc.html#count) — `count(X)`와 `count(*)`의 차이
- [SQLite — SQL Language Expressions: Operators](https://www.sqlite.org/lang_expr.html#operators_and_parse_affecting_attributes) — 정수 나눗셈
- 같은 저장소: [COUNT(*)와 COUNT(컬럼)](../2026-10-02-count-star-vs-column-null/index.md), [GROUP BY와 집계, 그리고 NULL](../2026-09-22-group-by-aggregate-null/index.md), [조인 팬아웃으로 부풀어 오른 SUM](../2026-11-10-join-fan-out-inflated-sum/index.md), [구성비와 반올림](../2026-11-20-sql-percent-of-total-rounding/index.md)
