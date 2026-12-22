---
title: "여러 컬럼 조합의 고유 개수 세기 — COUNT(DISTINCT a, b)가 막힐 때"
date: 2026-12-19
categories: [Database]
subcategory: sql-basics
track: basics
tags: [sql, distinct, count, "null", basics]
description: "매장과 고객 두 컬럼의 조합이 몇 가지인지 세려면 SQLite에서는 COUNT(DISTINCT a, b)가 에러다. DISTINCT 부질의·GROUP BY·문자열 이어 붙이기·json_array를 SQLite 3.49.1에서 같은 데이터에 돌려, 이어 붙이는 방법이 겹친 키와 NULL 때문에 10개를 7개로 세는 것을 확인한다."
difficulty: 입문
feature: count-distinct
environment: ["SQLite 3.49.1", "Python 3.13.5"]
verification: executed
verified: true
topic_id: db-156
---

## 들어가며

이번 글에서는 두 컬럼 이상을 묶은 조합이 몇 가지인지 정확히 세는 방법을 다룬다.

다음 상황을 가정해 보자. 매장별 방문 기록을 모아 둔 표가 있다. 상사가 "이번 달에 매장과 고객이 만난 경우가 몇 가지냐"고 묻는다. 한 고객이 같은 매장에 열 번 와도 한 번으로 쳐야 한다. 고객 수는 `COUNT(DISTINCT customer_code)`로 세 봤으니 컬럼 하나를 더 넣으면 될 것 같아 `COUNT(DISTINCT store_code, customer_code)`를 쳐 보면 SQLite는 에러를 낸다. 그러면 흔히 두 값을 문자열로 이어 붙여 `COUNT(DISTINCT store_code || customer_code)`로 바꾸고 숫자가 나오니 그대로 보고한다. 이 숫자는 틀릴 수 있다. 아래 예제의 13행짜리 표에서 실제 조합은 10개인데 이 방법은 7개를 냈다.

## 개념

`DISTINCT`는 중복을 지우라는 키워드다. `SELECT DISTINCT a, b`처럼 쓰면 **두 컬럼을 짝으로 묶어** 같은 짝이 여러 번 나와도 한 번만 남긴다. 반면 집계 함수 안의 `DISTINCT`는 SQLite 매뉴얼이 인자가 하나인 집계 함수에만 붙일 수 있다고 정해 두었다. 그래서 `COUNT(DISTINCT a, b)`는 인자 개수 에러가 난다.

MySQL 8.0은 `COUNT(DISTINCT a, b)` 문법을 받는다. 매뉴얼은 이 형태가 NULL이 들어 있지 않은 조합만 센다고 적는다(이 환경에 MySQL이 없어 실행 검증은 하지 않았다). 같은 질문이라도 제품마다 쓸 수 있는 문법이 다르고, NULL을 셀지도 달라진다.

## 구조

![같은 세 행을 조합 그대로 비교할 때와 이어 붙여 비교할 때](fig/pair-key-vs-concat-key.svg)

> **출처**: [SQLite — NULL Handling in SQLite Versus Other Database Engines](https://www.sqlite.org/nulls.html) ("nulls are distinct in SELECT DISTINCT" 행이 No), [SQLite Query Language: Expressions §2 Operators](https://www.sqlite.org/lang_expr.html#operators_and_parse_affecting_attributes) (`||`는 연결이고 피연산자가 NULL이면 결과가 NULL), [SQLite Built-in Aggregate Functions §count](https://www.sqlite.org/lang_aggfunc.html#count) (NULL이 아닌 값만 센다). 도식의 값은 아래 실습 출력과 같다.

## 동작 원리

①은 비교할 때 두 값을 각각 따로 본다. `('A1', '23')`과 `('A12', '3')`은 첫 칸부터 다르므로 다른 조합이다. 고객 코드가 NULL인 행도 버리지 않는다. SQLite는 `SELECT DISTINCT`에서 NULL끼리를 같은 값으로 취급하므로, 비회원 방문 여러 건이 매장마다 한 묶음이 된다.

②는 먼저 두 값을 하나의 문자열로 만든 다음 그 문자열을 센다. 이때 두 가지 정보가 사라진다.

- **경계가 사라진다.** `'A1'||'23'`과 `'A12'||'3'`이 둘 다 `'A123'`이 된다. 구분자 `'|'`를 끼워도 데이터 안에 `'|'`가 있으면 `'K|1'||'|'||'2'`와 `'K'||'|'||'1|2'`가 똑같이 `'K|1|2'`가 된다
- **NULL이 사라진다.** `||`는 피연산자(연산 기호 양쪽에 놓인 값) 하나가 NULL이면 전체가 NULL이 되고, `COUNT`는 NULL을 세지 않는다. 그래서 비회원 방문 조합이 통째로 빠진다

## 실습 예제

표 `visit`에 13행을 넣고 다섯 가지 방법으로 센다. 전체 소스: [`code/`](code/)

```python
QUERIES = [
    ("[1] DISTINCT 부질의",
     "SELECT COUNT(*) FROM (SELECT DISTINCT store_code, customer_code FROM visit)"),
    ("[2] GROUP BY 부질의",
     "SELECT COUNT(*) FROM (SELECT 1 FROM visit GROUP BY store_code, customer_code)"),
    ("[3] 구분자 없이 ||",
     "SELECT COUNT(DISTINCT store_code || customer_code) FROM visit"),
    ("[4] 구분자 '|' 를 넣어 ||",
     "SELECT COUNT(DISTINCT store_code || '|' || customer_code) FROM visit"),
    ("[5] json_array 로 묶기",
     "SELECT COUNT(DISTINCT json_array(store_code, customer_code)) FROM visit"),
]
```

실행 결과(`code/output.txt`에서 가져옴). 먼저 표와 데이터다.

```text
[visit]  13행
  visit_id | store_code | customer_code
  ---------+------------+--------------
         1 | A1         | C01
         2 | A1         | C01
         3 | A1         | C02
         4 | B2         | C01
         5 | B2         | C03
         6 | B2         | C03
         7 | A1         | 23
         8 | A12        | 3
         9 | K|1        | 2
        10 | K          | 1|2
        11 | A1         | NULL
        12 | A1         | NULL
        13 | B2         | NULL
```

인자 두 개짜리 `COUNT(DISTINCT)`는 두 형태 모두 에러다.

```text
SELECT COUNT(DISTINCT store_code, customer_code) FROM visit
  에러: OperationalError: wrong number of arguments to function COUNT()
SELECT COUNT(DISTINCT (store_code, customer_code)) FROM visit
  에러: OperationalError: row value misused
```

괄호로 묶은 `(a, b)`는 행 값(row value)이라는 문법인데, SQLite는 이것을 함수 인자로 받지 않는다. 다섯 방법의 결과다.

```text
== 같은 질문, 다섯 가지 답 ==
>> SELECT COUNT(*) FROM (SELECT DISTINCT store_code, customer_code FROM visit)
 10  [1] DISTINCT 부질의
>> SELECT COUNT(*) FROM (SELECT 1 FROM visit GROUP BY store_code, customer_code)
 10  [2] GROUP BY 부질의
>> SELECT COUNT(DISTINCT store_code || customer_code) FROM visit
  7  [3] 구분자 없이 ||
>> SELECT COUNT(DISTINCT store_code || '|' || customer_code) FROM visit
  7  [4] 구분자 '|' 를 넣어 ||
>> SELECT COUNT(DISTINCT json_array(store_code, customer_code)) FROM visit
 10  [5] json_array 로 묶기

== 이어 붙인 키가 겹친 것 ==
>> SELECT store_code || customer_code AS joined_key, COUNT(DISTINCT store_code) FROM visit WHERE customer_code IS NOT NULL GROUP BY joined_key HAVING COUNT(DISTINCT store_code) > 1
  구분자 없음 : ('A123', 2)
>> SELECT store_code || '|' || customer_code AS joined_key, COUNT(DISTINCT store_code) FROM visit WHERE customer_code IS NOT NULL GROUP BY joined_key HAVING COUNT(DISTINCT store_code) > 1
  구분자 '|'  : ('K|1|2', 2)
```

[3]과 [4]가 잃은 3개는 같은 방식으로 설명된다. NULL 조합 2개(`A1`과 `B2`의 비회원)가 빠지고, 겹친 키 하나가 두 조합을 하나로 합쳤다. 구분자를 넣었더니 `'A123'` 충돌은 사라졌지만 `'K|1|2'` 충돌이 새로 생겨 숫자는 그대로 7이다.

[5]의 `json_array`는 값을 따옴표와 쉼표로 감싼 JSON 문자열로 만든다. NULL은 `null`이라는 글자로 바뀌어(`'["A1",null]'`) 세어지고, 문자열 안의 `|`도 따옴표 안에 있어 경계가 지켜진다. 그런데 이 방법에도 갈리는 자리가 하나 있었다.

```text
== 정수 1 과 실수 1.0 — DISTINCT 와 json_array 가 갈린다 ==
>> INSERT INTO reading VALUES (7, 1)
>> INSERT INTO reading VALUES (7, 1.0)
>> SELECT sensor_id, value, typeof(value) FROM reading
  행      : [(7, 1, 'integer'), (7, 1.0, 'real')]
>> SELECT COUNT(*) FROM (SELECT DISTINCT sensor_id, value FROM reading)
  DISTINCT: 1
>> SELECT COUNT(DISTINCT json_array(sensor_id, value)) FROM reading
  json    : 2
>> SELECT json_array(sensor_id, value) FROM reading
  키 값   : [('[7,1]',), ('[7,1.0]',)]
```

`DISTINCT`는 정수 1과 실수 1.0을 같은 수로 보고 하나로 묶었다. `json_array`는 둘을 `'[7,1]'`과 `'[7,1.0]'`이라는 다른 글자로 만들어 따로 셌다. 마지막으로 실행계획이다. 인덱스가 없을 때 [1]은 임시 B-Tree(질의 동안만 값을 정렬해 담아 두는 트리 구조)로 중복을 지운다.

```text
>> EXPLAIN QUERY PLAN SELECT COUNT(*) FROM (SELECT DISTINCT store_code, customer_code FROM visit)
QUERY PLAN
|--CO-ROUTINE (subquery-1)
|  |--SCAN visit
|  `--USE TEMP B-TREE FOR DISTINCT
`--SCAN (subquery-1)
```

`(store_code, customer_code)` 인덱스를 만들면 [1]과 [2]는 인덱스를 차례로 읽기만 하고 임시 B-Tree가 사라진다. [4]는 인덱스가 있어도 계획이 그대로다.

```text
>> EXPLAIN QUERY PLAN SELECT COUNT(*) FROM (SELECT 1 FROM visit GROUP BY store_code, customer_code)
QUERY PLAN
|--CO-ROUTINE (subquery-1)
|  `--SCAN visit USING COVERING INDEX idx_visit_store_customer
`--SCAN (subquery-1)

>> EXPLAIN QUERY PLAN SELECT COUNT(DISTINCT store_code || '|' || customer_code) FROM visit
QUERY PLAN
|--USE TEMP B-TREE FOR count(DISTINCT)
`--SCAN visit
```

이어 붙인 문자열은 인덱스에 없는 새 값이라 정렬된 순서를 이용할 수 없기 때문이다.

## 실무에서 주의할 점

- **기본은 `SELECT DISTINCT` 부질의를 `COUNT(*)`로 감싸는 것이다.** 컬럼을 짝으로 비교하므로 경계가 섞이지 않고, 조합 컬럼에 인덱스가 있으면 그것을 탄다.
- **문자열 이어 붙이기는 숫자가 틀려도 에러가 나지 않는다.** 7이 나오든 10이 나오든 결과는 그럴듯해 보인다. 구분자를 쓰려면 데이터에 절대 나올 수 없는 글자인지 먼저 확인하고, NULL을 `COALESCE`로 바꿀 때는 원래 빈 문자열인 값과 섞이지 않는지 본다.
- **NULL을 한 조합으로 셀지는 미리 정한다.** SQLite의 `DISTINCT` 부질의는 NULL 조합을 센다. MySQL 매뉴얼은 `COUNT(DISTINCT a, b)`가 NULL이 든 조합을 세지 않는다고 적는다. 제품을 옮기면 같은 질문에 다른 답이 나올 수 있으므로, 빼야 한다면 `WHERE customer_code IS NOT NULL`을 명시한다.
- **`json_array`는 값의 타입까지 키에 넣는다.** 같은 컬럼에 정수와 실수가 섞여 들어갈 수 있는 표라면 `DISTINCT`와 답이 달라진다.

## 정리

- SQLite 3.49.1에서 `COUNT(DISTINCT a, b)`와 `COUNT(DISTINCT (a, b))`는 둘 다 에러다. 집계 함수의 `DISTINCT`는 인자 하나에만 붙는다.
- 조합 개수는 `SELECT COUNT(*) FROM (SELECT DISTINCT a, b ...)`로 센다. `GROUP BY`로 묶어도 같다.
- 문자열로 이어 붙이면 경계가 섞여 다른 조합이 겹치고, NULL 조합이 빠진다. 예제에서는 10이 7이 됐다.
- `json_array`는 경계와 NULL을 지키지만 정수 1과 실수 1.0을 다른 값으로 센다.

## 참고 자료

- [SQLite — NULL Handling in SQLite Versus Other Database Engines](https://www.sqlite.org/nulls.html) — SELECT DISTINCT에서 NULL을 같은 값으로 보는 동작
- [SQLite Built-in Aggregate Functions](https://www.sqlite.org/lang_aggfunc.html#count) — 인자가 하나인 집계 함수에만 DISTINCT를 붙인다는 규정, count(X)
- [SQLite Query Language: Expressions §2 Operators](https://www.sqlite.org/lang_expr.html#operators_and_parse_affecting_attributes) — `||` 연결 연산자와 NULL 피연산자
- [SQLite JSON Functions §4.3 json_array()](https://www.sqlite.org/json1.html#the_json_array_function) — 인자를 JSON 배열로 만드는 함수
- [MySQL 8.0 Reference Manual — Aggregate Function Descriptions](https://dev.mysql.com/doc/refman/8.0/en/aggregate-functions.html#function_count-distinct) — 여러 식을 받는 COUNT(DISTINCT)와 NULL이 든 조합
