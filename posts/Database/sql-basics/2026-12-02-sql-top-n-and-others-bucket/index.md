---
title: "상위 N개만 남기고 나머지를 '기타'로 묶기 — 정렬·동점·이름 겹침에서 결과가 틀리는 이유"
date: 2026-12-02
categories: [Database]
subcategory: sql-basics
track: basics
tags: [sql, top-n, window-function, basics]
description: "매출 상위 3개 품목만 이름으로 보이고 나머지 5개를 기타 한 줄로 합치는 질의를 ROW_NUMBER와 CASE로 만들었다. 합계로만 정렬하면 기타 줄이 2위 자리로 올라왔고, RANK로 바꾸면 동점 때문에 이름이 4개가 됐으며, 품목 이름이 실제로 '기타'인 행은 묶음과 합쳐져 970이 됐다. SQLite 3.49.1에서 확인했다."
difficulty: 입문
feature: top-n-others
environment: ["SQLite 3.49.1", "Python 3.13.5"]
verification: executed
verified: true
topic_id: db-140
---

## 들어가며

이번 글에서는 합계가 큰 몇 개만 이름을 남기고 나머지를 '기타' 한 줄로 합치는 SQL을 다룬다.

다음 상황을 가정해 보자. 품목별 매출을 원 그래프로 그려 달라는 요청을 받고 `GROUP BY`로 품목별 합계를 뽑았다. 품목이 8개면
괜찮지만 300개면 그래프 조각이 300개가 되어 아무것도 읽히지 않는다. 그래서 흔히 결과를 엑셀로 내려받아
위에서 3줄만 남기고, 나머지 297줄을 손으로 더해 '기타' 한 줄을 만든다. 보고서가 지점별·월별로 나뉘면 이
일을 지점 수 × 달 수만큼 되풀이한다. 같은 일을 질의 하나로 할 수 있다. 다만 **정렬, 동점, 이름 겹침**
세 자리에서 눈에 띄지 않게 틀린다.

## 개념

**상위 N개 + 기타**는 묶음별 합계를 큰 순서로 줄 세워, 앞의 N개는 제 이름으로 두고 나머지는 이름을 '기타'로
바꿔 한 줄로 다시 합치는 일이다. 질의는 세 단계로 나뉜다.

| 단계 | 하는 일 | 쓰는 문법 |
|---|---|---|
| 1 | 품목별 합계를 낸다 | `GROUP BY product_name` |
| 2 | 합계가 큰 순서로 순번을 붙인다 | `ROW_NUMBER() OVER (ORDER BY ...)` |
| 3 | 순번이 N 이하면 품목 이름, 넘으면 '기타'로 바꿔 다시 묶는다 | `CASE` + `GROUP BY` |

`ROW_NUMBER()`는 **창 함수**(window function, 행을 묶어 없애지 않고 각 행 옆에 계산 값을 붙이는 함수)다.
`OVER (ORDER BY ...)`에 적은 순서대로 1, 2, 3을 매긴다. `CASE`는 조건에 따라 다른 값을 내는 식이다.
`LIMIT 3`만 쓰면 상위 3줄은 나오지만 나머지 합계가 버려진다. 전체 합계가 맞아야 하는 보고서에서는
버리지 않고 '기타'로 모아야 한다.

## 구조

![품목 8줄이 순번을 거쳐 결과 4줄이 되는 과정](fig/top-n-others-flow.svg)

> **출처**: [SQLite — Window Functions: Built-in Window Functions](https://www.sqlite.org/windowfunctions.html#built_in_window_functions) (`row_number()`는 파티션 안의 행 번호), 숫자는 이 글의 실습 [1]·[2]

왼쪽 8줄이 2단계까지의 결과다. 순번 1~3은 이름을 그대로 가져가고, 4~8은 이름이 전부 '기타'로 바뀌어
3단계의 `GROUP BY`에서 한 줄(150 + 90 + 80 + 60 + 40 = 420)로 합쳐진다. 마우스와 키보드는 합계가 같다.
누가 3번이 되느냐에 따라 결과에 찍히는 이름이 달라지므로, 이 자리가 뒤에서 다룰 동점 문제다.

## 동작 원리

```sql
WITH product_total AS (
    SELECT product_name, SUM(amount) AS total
    FROM sale
    WHERE store = '강남'
    GROUP BY product_name
),
ranked AS (
    SELECT product_name, total,
           ROW_NUMBER() OVER (ORDER BY total DESC, product_name) AS rn
    FROM product_total
)
SELECT CASE WHEN rn <= 3 THEN product_name ELSE '기타' END AS label,
       SUM(total) AS total,
       COUNT(*)   AS product_count,
       ROUND(100.0 * SUM(total) / SUM(SUM(total)) OVER (), 1) AS share_pct
FROM ranked
GROUP BY label
ORDER BY MIN(rn);
```

`WITH`는 질의 앞에서 중간 결과에 이름을 붙여 두는 문법(CTE)이다. `product_total`이 1단계, `ranked`가
2단계, 맨 아래 `SELECT`가 3단계다.

눈여겨볼 곳은 두 군데다. 첫째, `SUM(SUM(total)) OVER ()`는 안쪽 `SUM(total)`이 줄마다의 합계이고 바깥
`SUM(...) OVER ()`가 그 합계들을 전부 더한 전체 합계다. 창 함수는 `GROUP BY`가 끝난 뒤에 계산되므로 집계
결과를 다시 더할 수 있다. 둘째, `ORDER BY MIN(rn)`은 줄마다 그 안에 든 가장 앞 순번으로 정렬한다. 이름이
남은 줄은 자기 순번(1, 2, 3)이고 기타 줄은 4이므로 기타가 항상 맨 아래에 온다.

## 실습 예제

전체 소스: [`code/`](code/) · 실행 기록: [`code/output.txt`](code/output.txt)

`sale` 표는 `sale_id`(기본키), `store`(지점), `product_name`(품목), `amount`(금액, 천 원) 네 컬럼이고
15행이다. 강남점 13행, 판교점 2행이다. 컬럼 정의와 전체 행은 `output.txt` 앞부분에 있다. 강남점의 품목별
합계부터 본다.

```text
[1] 강남점 품목별 합계 — 전체 8줄
>> SELECT product_name, SUM(amount) AS total
>> FROM sale WHERE store = '강남'
>> GROUP BY product_name
>> ORDER BY total DESC, product_name
    ('product_name', 'total')
    ('노트북', 500)
    ('모니터', 320)
    ('마우스', 150)
    ('키보드', 150)
    ('헤드셋', 90)
    ('웹캠', 80)
    ('허브', 60)
    ('거치대', 40)

[2] 상위 3개 + 기타 — ROW_NUMBER(total DESC, product_name), 순번으로 정렬
    ('label', 'total', 'product_count', 'share_pct')
    ('노트북', 500, 1, 36.0)
    ('모니터', 320, 1, 23.0)
    ('마우스', 150, 1, 10.8)
    ('기타', 420, 5, 30.2)
```

8줄이 4줄이 됐다. 네 줄의 합계(500 + 320 + 150 + 420)는 1,390으로 [1]의 여덟 줄 합과 같다.
`product_count`를 같이 찍어 두면 기타에 몇 개 품목이 들어갔는지 보인다.

## 실무에서 주의할 점

**① 합계로만 정렬하면 기타 줄이 위로 올라온다.**

```text
[3] 같은 질의를 ORDER BY total DESC 로만 정렬하면
>> WITH product_total AS (
>>     SELECT product_name, SUM(amount) AS total
>>     FROM sale
>>     WHERE store = '강남'
>>     GROUP BY product_name
>> ),
>> ranked AS (
>>     SELECT product_name, total,
>>            ROW_NUMBER() OVER (ORDER BY total DESC, product_name) AS rn
>>     FROM product_total
>> )
>> SELECT CASE WHEN rn <= 3 THEN product_name ELSE '기타' END AS label,
>>        SUM(total) AS total,
>>        COUNT(*)   AS product_count,
>>        ROUND(100.0 * SUM(total) / SUM(SUM(total)) OVER (), 1) AS share_pct
>> FROM ranked
>> GROUP BY label
>> ORDER BY total DESC
    ('label', 'total', 'product_count', 'share_pct')
    ('노트북', 500, 1, 36.0)
    ('기타', 420, 5, 30.2)
    ('모니터', 320, 1, 23.0)
    ('마우스', 150, 1, 10.8)
```

기타는 여러 품목의 합이라 낱개 품목보다 큰 경우가 흔하다. 여기서도 420으로 모니터를 앞질러 2위 자리에
들어갔다. 표로 보면 "기타라는 품목이 2위"로 읽힌다. `ORDER BY MIN(rn)`을 쓴 [2]가 의도한 순서다.

**② 동점이 N번째 자리에 걸리면 함수에 따라 줄 수가 달라진다.** 순위를 매기는 창 함수는 셋이다.

```text
[4-4] 세 함수가 매긴 번호를 나란히
>> SELECT product_name, total,
>>        ROW_NUMBER() OVER (ORDER BY total DESC, product_name) AS row_number,
>>        RANK() OVER (ORDER BY total DESC) AS rank,
>>        DENSE_RANK() OVER (ORDER BY total DESC) AS dense_rank
>> FROM (SELECT product_name, SUM(amount) AS total
>>       FROM sale WHERE store = '강남' GROUP BY product_name)
>> ORDER BY row_number
    ('product_name', 'total', 'row_number', 'rank', 'dense_rank')
    ('노트북', 500, 1, 1, 1)
    ('모니터', 320, 2, 2, 2)
    ('마우스', 150, 3, 3, 3)
    ('키보드', 150, 4, 3, 3)
    ('헤드셋', 90, 5, 5, 4)
    ('웹캠', 80, 6, 6, 5)
    ('허브', 60, 7, 7, 6)
    ('거치대', 40, 8, 8, 7)
```

`ROW_NUMBER`는 동점에도 다른 번호를 준다. `RANK`는 동점에 같은 번호를 주고 다음 번호를 건너뛴다(3, 3, 5).
`DENSE_RANK`는 같은 번호를 주되 건너뛰지 않는다(3, 3, 4). 그래서 `RANK() <= 3`으로 바꾸면 이름이 4개가 된다.

```text
[4-2] 동점 — RANK() 로 바꾸면
>> WITH product_total AS (
>>     SELECT product_name, SUM(amount) AS total
>>     FROM sale
>>     WHERE store = '강남'
>>     GROUP BY product_name
>> ),
>> ranked AS (
>>     SELECT product_name, total,
>>            RANK() OVER (ORDER BY total DESC) AS rn
>>     FROM product_total
>> )
>> SELECT CASE WHEN rn <= 3 THEN product_name ELSE '기타' END AS label,
>>        SUM(total) AS total,
>>        COUNT(*)   AS product_count,
>>        ROUND(100.0 * SUM(total) / SUM(SUM(total)) OVER (), 1) AS share_pct
>> FROM ranked
>> GROUP BY label
>> ORDER BY MIN(rn)
    ('label', 'total', 'product_count', 'share_pct')
    ('노트북', 500, 1, 36.0)
    ('모니터', 320, 1, 23.0)
    ('마우스', 150, 1, 10.8)
    ('키보드', 150, 1, 10.8)
    ('기타', 270, 4, 19.4)
```

어느 쪽이 맞는지는 쓰임에 달렸다. 그래프 조각 수가 정확히 4개여야 하면 `ROW_NUMBER`, 같은 실적인데 한쪽만
이름이 빠지면 안 되는 순위표라면 `RANK`다. `ROW_NUMBER`를 쓸 때는 정렬 키에 `product_name`처럼 겹치지 않는
열을 붙인다. 붙이지 않은 [4-1]도 이 환경에서는 마우스가 3번을 받아 결과가 같았지만, 질의가 동점 순서를
정하지 않았으므로 그 결과가 유지된다는 근거는 없다.

**③ 품목 이름이 실제로 '기타'면 묶음과 합쳐진다.** 악기 '기타'를 400에 판 행을 하나 넣었다.

```text
[6-1] 품목 이름이 실제로 '기타'(악기)인 행을 넣으면 — GROUP BY label
>> WITH product_total AS (
>>     SELECT product_name, SUM(amount) AS total
>>     FROM sale
>>     WHERE store = '강남'
>>     GROUP BY product_name
>> ),
>> ranked AS (
>>     SELECT product_name, total,
>>            ROW_NUMBER() OVER (ORDER BY total DESC, product_name) AS rn
>>     FROM product_total
>> )
>> SELECT CASE WHEN rn <= 3 THEN product_name ELSE '기타' END AS label,
>>        SUM(total) AS total,
>>        COUNT(*)   AS product_count,
>>        ROUND(100.0 * SUM(total) / SUM(SUM(total)) OVER (), 1) AS share_pct
>> FROM ranked
>> GROUP BY label
>> ORDER BY MIN(rn)
    ('노트북', 500, 1, 27.9)
    ('기타', 970, 7, 54.2)
    ('모니터', 320, 1, 17.9)
```

```text
[6-2] 묶음 여부를 GROUP BY 에 같이 넣으면 — GROUP BY rn > 3, label
>> WITH product_total AS (
>>     SELECT product_name, SUM(amount) AS total
>>     FROM sale
>>     WHERE store = '강남'
>>     GROUP BY product_name
>> ),
>> ranked AS (
>>     SELECT product_name, total,
>>            ROW_NUMBER() OVER (ORDER BY total DESC, product_name) AS rn
>>     FROM product_total
>> )
>> SELECT CASE WHEN rn <= 3 THEN product_name ELSE '기타' END AS label,
>>        SUM(total) AS total,
>>        COUNT(*)   AS product_count,
>>        ROUND(100.0 * SUM(total) / SUM(SUM(total)) OVER (), 1) AS share_pct
>> FROM ranked
>> GROUP BY rn > 3, label
>> ORDER BY MIN(rn)
    ('노트북', 500, 1, 27.9)
    ('기타', 400, 1, 22.3)
    ('모니터', 320, 1, 17.9)
    ('기타', 570, 6, 31.8)
```

악기 기타는 2위라 이름이 그대로 남는데, 그 이름이 묶음 이름과 같아 `GROUP BY label`이 둘을 한 줄로
합쳤다(400 + 570 = 970, 품목 7개). 에러는 없고 결과도 3줄로 깔끔해서 알아채기 어렵다. `GROUP BY`에
`rn > 3`(묶음인지 여부)을 같이 넣으면 두 줄로 갈린다. 화면에는 묶음 줄을 '그 외 6개 품목'처럼 품목 이름으로
쓰일 수 없는 말로 찍는 편이 낫다. '미분류'·'기타'·'없음'은 실제 데이터에 흔한 값이다.

**④ 품목 수가 N 이하면 기타 줄이 아예 없다.** 품목이 2개뿐인 판교점은 2줄만 나온다([5-1]). 순번 4 이상인
행이 없으니 '기타'로 바뀔 행도 없다. 지점마다 줄 수가 같아야 하는 화면이면 0짜리 기타 줄을 `UNION ALL`로
깔아 두고 다시 합친다([5-2]의 결과는 `('기타', 0, 0)` 줄이 붙은 3줄이다).

**⑤ `LIMIT`으로 나눠 붙이는 방법과 비용 차이는 작았다.** 상위 3개를 `LIMIT 3`으로 뽑고, 나머지 합계를
`NOT IN`으로 구해 `UNION ALL`로 붙이는 방법도 같은 결과를 낸다([7-1]). `product_total`을 두 번 읽으니 더
비쌀 것으로 예상했는데 반대였다.

```text
[7-3] 실행계획 — LIMIT + UNION ALL
>> EXPLAIN QUERY PLAN
>>     WITH product_total AS (
>>         SELECT product_name, SUM(amount) AS total
>>         FROM sale
>>         WHERE store = :store
>>         GROUP BY product_name
>>     ),
>>     top_product AS (
>>         SELECT product_name, total
>>         FROM product_total
>>         ORDER BY total DESC, product_name
>>         LIMIT :top_count
>>     )
>>     SELECT label, total FROM (
>>         SELECT product_name AS label, total, 0 AS is_others FROM top_product
>>         UNION ALL
>>         SELECT :others, SUM(total), 1
>>         FROM product_total
>>         WHERE product_name NOT IN (SELECT product_name FROM top_product)
>>     )
>>     ORDER BY is_others, total DESC, label
>> -- 바인딩: {'store': '강남', 'top_count': 3, 'others': '기타'}
    QUERY PLAN
    |--CO-ROUTINE (subquery-5)
    |  `--COMPOUND QUERY
    |     |--LEFT-MOST SUBQUERY
    |     |  |--MATERIALIZE top_product
    |     |  |  |--MATERIALIZE product_total
    |     |  |  |  |--SCAN sale
    |     |  |  |  `--USE TEMP B-TREE FOR GROUP BY
    |     |  |  |--SCAN product_total
    |     |  |  `--USE TEMP B-TREE FOR ORDER BY
    |     |  `--SCAN top_product
    |     `--UNION ALL
    |        |--SCAN product_total
    |        `--LIST SUBQUERY 4
    |           |--SCAN product_total
    |           `--USE TEMP B-TREE FOR ORDER BY
    |--SCAN (subquery-5)
    `--USE TEMP B-TREE FOR ORDER BY
```

```text
[7-4] VDBE 명령 수 — 품목당 판매 20건 (시드 고정)
        품목 수      판매 행  ROW_NUMBER+CASE  LIMIT+UNION ALL  결과 같음
```

```text
>> INSERT INTO sale (store, product_name, amount) VALUES ('강남', '품목00018', 489)
>> WITH product_total AS (
>>     SELECT product_name, SUM(amount) AS total
>>     FROM sale
>>     WHERE store = '강남'
>>     GROUP BY product_name
>> ),
>> ranked AS (
>>     SELECT product_name, total,
>>            ROW_NUMBER() OVER (ORDER BY total DESC, product_name) AS rn
>>     FROM product_total
>> )
>> SELECT CASE WHEN rn <= 3 THEN product_name ELSE '기타' END AS label,
>>        SUM(total) AS total,
>>        COUNT(*)   AS product_count,
>>        ROUND(100.0 * SUM(total) / SUM(SUM(total)) OVER (), 1) AS share_pct
>> FROM ranked
>> GROUP BY label
>> ORDER BY MIN(rn)
>> WITH product_total AS (
>>     SELECT product_name, SUM(amount) AS total
>>     FROM sale
>>     WHERE store = '강남'
>>     GROUP BY product_name
>> ),
>> top_product AS (
>>     SELECT product_name, total
>>     FROM product_total
>>     ORDER BY total DESC, product_name
>>     LIMIT 3
>> )
>> SELECT label, total FROM (
>>     SELECT product_name AS label, total, 0 AS is_others FROM top_product
>>     UNION ALL
>>     SELECT '기타', SUM(total), 1
>>     FROM product_total
>>     WHERE product_name NOT IN (SELECT product_name FROM top_product)
>> )
>> ORDER BY is_others, total DESC, label
         100     2,000           39,642           36,931  True
       1,000    20,000          393,342          367,252  True
      10,000   200,000        3,930,342        3,670,294  True
```

`MATERIALIZE product_total`은 품목별 합계를 임시 표로 한 번 만들어 두고 다시 읽는다는 뜻이다. `SCAN sale`은
계획에 한 번만 나온다. 즉 CTE를 여러 번 써도 원본 표는 한 번만 훑었다. VDBE 명령 수(SQLite 가상 머신이
수행한 명령 개수)는 `UNION ALL` 쪽이 약 7% 적었고, 품목 수를 100배로 늘려도 그 비율이 유지됐다. 이 정도
차이면 비용이 아니라 읽기 쉬운 쪽을 고른다. `ROW_NUMBER` + `CASE`는 N을 한 군데서만 바꾸면 되고, `RANK`로
갈아 끼우기도 쉽다.

## 정리

- 상위 N개 + 기타는 품목별 합계 → `ROW_NUMBER()` 순번 → `CASE`로 이름을 바꿔 다시 `GROUP BY` 하는 세 단계다.
- 기타 줄을 맨 아래에 두려면 `ORDER BY MIN(rn)`으로 정렬한다. 합계로 정렬하면 기타가 중간에 끼어든다.
- 동점이 N번째에 걸리면 `ROW_NUMBER`는 N줄, `RANK`·`DENSE_RANK`는 N줄보다 많이 이름을 남겼다.
- 품목 이름이 묶음 이름과 같으면 조용히 합쳐진다. `GROUP BY`에 묶음 여부를 같이 넣는다.
- 품목 수가 N 이하면 기타 줄이 없다. 줄 수가 고정이어야 하면 0짜리 줄을 깔아 둔다.

## 참고 자료

- [SQLite — Window Functions: Built-in Window Functions](https://www.sqlite.org/windowfunctions.html#built_in_window_functions) — `row_number()`·`rank()`·`dense_rank()`의 정의
- [SQLite — Window Functions: Introduction](https://www.sqlite.org/windowfunctions.html#introduction_to_window_functions) — 창 함수가 행을 묶지 않고 값을 붙인다는 설명
- [SQLite — The WITH Clause](https://www.sqlite.org/lang_with.html) — CTE 문법과 구체화(materialization) 힌트
- [SQLite — EXPLAIN QUERY PLAN](https://www.sqlite.org/eqp.html) — 실행계획 출력 읽는 법
- 같은 저장소: [ROW_NUMBER로 그룹별 상위 N개 고르기](../2026-10-03-window-function-row-number-top-per-group/index.md), [RANK와 DENSE_RANK — 동점 다음 등수를 매기는 방식의 차이](../2026-10-06-rank-dense-rank-ties/index.md), [구성비와 반올림](../2026-11-20-sql-percent-of-total-rounding/index.md)
