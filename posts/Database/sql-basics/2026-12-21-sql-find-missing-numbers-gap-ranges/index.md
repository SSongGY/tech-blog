---
title: "빠진 번호 찾기 — 일련번호의 틈을 범위로 뽑는 세 가지 방법"
date: 2026-12-21
categories: [Database]
subcategory: sql-basics
track: basics
tags: [sql, window-function, gaps-and-islands, basics]
description: "SQLite 3.49.1 에서 송장 번호의 빠진 자리를 NOT EXISTS, LEAD, 재귀 CTE EXCEPT 세 가지로 찾았다. 앞의 둘은 첫 번호 앞과 마지막 번호 뒤의 틈을 놓쳤고, 경계 행 두 개를 붙이자 세 방식이 같은 범위를 냈다. 'INV-0009' 같은 TEXT 번호는 에러 없이 틈 0개를 냈고, 번호가 듬성듬성하면 전체 수열 방식이 VDBE 명령을 1,200배 넘게 더 썼다."
difficulty: 입문
feature: gaps-and-islands
environment: ["SQLite 3.49.1", "Python 3.13.5"]
verification: executed
verified: true
topic_id: db-158
---

<!-- related:start -->
> **같은 기능을 다른 환경에서 다룬 글** (`gaps-and-islands`)
> - [연속 구간 찾기 — 날짜에서 행 번호를 빼서 연속 출석을 묶는 법](../2026-11-07-sql-gaps-and-islands-consecutive-days/index.md) — SQLite 3.49.1, Python 3.13.5
<!-- related:end -->

## 들어가며

이번 글에서는 하나씩 매긴 일련번호 중 빠진 번호를 찾아 범위로 묶어 뽑는 방법을 다룬다.

다음 상황을 가정해 보자. 송장 발급 시스템을 맡고 있는데, 연말 감사에서 "발급 번호 중 빠진 것이 있느냐"는 질문을 받는다. 취소되어 지운 건인지, 저장이 실패한 건인지는 빠진 번호를 찾아야 따질 수 있다. 이때 흔히 1부터 마지막 번호까지 반복문을 돌며 번호마다 `SELECT ... WHERE invoice_no = ?` 를 한 번씩 보낸다. 번호가 100만까지 있으면 질의가 100만 번 오간다. 빠진 번호는 SQL 한 문장으로 범위까지 묶어 뽑을 수 있다.

## 개념

**틈**(gap)은 정렬된 번호 사이에서 값이 비어 있는 구간이다. 반대로 끊김 없이 이어진 구간을 **섬**(island)이라 부른다. 섬을 찾는 쪽은 [연속 구간 찾기](../2026-11-07-sql-gaps-and-islands-consecutive-days/index.md) 글에서 다뤘다. 이 글은 반대편, 빠진 자리를 `6~8` 처럼 범위로 뽑는 쪽이다.

방법은 세 가지다.

| | NOT EXISTS(n+1) | LEAD | 전체 수열 EXCEPT |
|---|---|---|---|
| 생각하는 방식 | 내 다음 번호가 없으면 틈의 시작이다 | 바로 다음 번호와의 차이가 1보다 크면 틈이다 | 있어야 할 번호를 전부 만들고 있는 번호를 뺀다 |
| 쓰는 문법 | 상관 부질의 | 윈도 함수 `LEAD()` | 재귀 CTE, `EXCEPT` |
| 양 끝의 틈 | 못 찾는다 | 경계 행을 붙여야 찾는다 | 찾는다 |
| 일의 양 | 있는 행 수에 비례 | 있는 행 수에 비례 | 범위 전체 길이에 비례 |

**윈도 함수**(window function)는 행을 하나로 줄이지 않고 각 행 옆에 "정렬된 묶음 안에서 계산한 값"을 붙인다. SQLite 문서는 `lead(expr)` 를 파티션에서 바로 다음 행의 `expr` 값을 돌려주고 다음 행이 없으면 NULL 을 돌려주는 함수로 정의한다. **재귀 CTE**는 자기 자신을 다시 읽으며 행을 하나씩 늘려 가는 `WITH RECURSIVE` 질의다. **상관 부질의**는 바깥 행의 값을 받아 행마다 다시 도는 부질의다.

## 구조

![발급 범위 1~20 에서 LEAD 로 이웃 번호를 짝지어 틈을 찾는 과정](fig/gap-ranges-lead-bounds.svg)

> **출처**: [SQLite — Window Functions, Built-in Window Functions](https://www.sqlite.org/windowfunctions.html#built_in_window_functions) · [SQLite — The WITH Clause, Recursive Common Table Expressions](https://www.sqlite.org/lang_with.html#recursive_common_table_expressions)

표에는 3~5, 9~12, 14~17 이 있다. 빠진 번호는 1, 2, 6, 7, 8, 13, 18, 19, 20 의 9개이고, 범위로 묶으면 네 개다.

## 동작 원리

**NOT EXISTS(n+1).** 번호 `n` 에 대해 `n + 1` 이 표에 없으면 `n` 은 틈 바로 앞이다. 틈의 끝은 `n` 보다 큰 번호 중 가장 작은 것에서 1을 뺀 값이다. 표의 마지막 번호도 다음 번호가 없으므로 틈 앞으로 잡히는데, 이것을 빼려고 `invoice_no < MAX(invoice_no)` 조건을 붙인다.

```sql
SELECT i.invoice_no + 1 AS gap_start,
       (SELECT MIN(n.invoice_no) FROM invoice n
         WHERE n.invoice_no > i.invoice_no) - 1 AS gap_end
FROM invoice i
WHERE NOT EXISTS (SELECT 1 FROM invoice x WHERE x.invoice_no = i.invoice_no + 1)
  AND i.invoice_no < (SELECT MAX(invoice_no) FROM invoice)
```

**LEAD.** 정렬한 상태에서 각 번호 옆에 다음 번호를 붙이고 차이를 본다. 위 도식의 빨간 호가 이 쌍이다. 차이가 1 이면 이어진 것이고, 1 보다 크면 그 사이가 틈이다. 마지막 행은 다음 번호가 NULL 이라 `next_no - invoice_no > 1` 이 NULL 이 되고, `WHERE` 는 참인 행만 남기므로 따로 막지 않아도 빠진다.

```sql
SELECT invoice_no + 1 AS gap_start, next_no - 1 AS gap_end
FROM (SELECT invoice_no,
             LEAD(invoice_no) OVER (ORDER BY invoice_no) AS next_no
      FROM invoice)
WHERE next_no - invoice_no > 1
```

**양 끝은 '사이'가 아니다.** 두 방식 모두 표에 있는 번호 두 개 사이만 본다. 발급 범위가 1~20 인데 표가 3 에서 시작하면 1~2 는 어떤 쌍의 사이에도 들지 않는다. 그래서 범위 바로 바깥의 0 과 21 을 `UNION ALL` 로 붙여 쌍을 만들어 준다. 도식의 주황 호가 이렇게 생긴 쌍이다.

**전체 수열 EXCEPT.** 재귀 CTE 로 1부터 20까지를 만들고, `EXCEPT` 로 표에 있는 번호를 뺀다. 결과는 범위가 아니라 번호 한 개씩이므로, 섬 찾기와 같은 방법(번호 − 행 번호가 같으면 한 묶음)으로 다시 묶는다.

## 실습 예제

전체 소스: [`code/`](code/) · 수행 기록: [`code/output.txt`](code/output.txt)

`invoice` 표에 송장 11건이 있다. 표 정의와 전체 행은 `output.txt` 앞부분에 있다. `invoice_no` 에는 `UNIQUE` 제약이 있는데, 예제가 쓰는 `dbshow` 는 이 제약을 찍지 않으므로 아래 실행계획의 `sqlite_autoindex_invoice_1` 로 확인한다.

**두 방식은 같은 틈을 냈고, 둘 다 양 끝을 놓쳤다.**

```text
  [NOT EXISTS(n+1) 방식]
>> SELECT i.invoice_no + 1 AS gap_start,
>>        (SELECT MIN(n.invoice_no) FROM invoice n
>>          WHERE n.invoice_no > i.invoice_no) - 1 AS gap_end
>> FROM invoice i
>> WHERE NOT EXISTS (SELECT 1 FROM invoice x WHERE x.invoice_no = i.invoice_no + 1)
>>   AND i.invoice_no < (SELECT MAX(invoice_no) FROM invoice)
>> ORDER BY gap_start
    gap_start | gap_end
            6 |       8
           13 |      13
>> SELECT invoice_no + 1 AS gap_start, next_no - 1 AS gap_end
>> FROM (SELECT invoice_no,
>>              LEAD(invoice_no) OVER (ORDER BY invoice_no) AS next_no
>>       FROM invoice)
>> WHERE next_no - invoice_no > 1
>> ORDER BY gap_start
  두 결과가 같은가: True
>> SELECT MIN(invoice_no), MAX(invoice_no) FROM invoice
  표에 있는 가장 작은 번호, 가장 큰 번호: (3, 17)
  [LEAD + 경계 행(0, 21)]
>> WITH bounded AS (
>>     SELECT 1 - 1 AS invoice_no
>>     UNION ALL SELECT invoice_no FROM invoice
>>     UNION ALL SELECT 20 + 1
>> )
>> SELECT invoice_no + 1 AS gap_start, next_no - 1 AS gap_end
>> FROM (SELECT invoice_no,
>>              LEAD(invoice_no) OVER (ORDER BY invoice_no) AS next_no
>>       FROM bounded)
>> WHERE next_no - invoice_no > 1
>> ORDER BY gap_start
    gap_start | gap_end
            1 |       2
            6 |       8
           13 |      13
           18 |      20
```

1~2 와 18~20 이 처음 결과에 없다. 에러도 경고도 없이 두 범위가 빠진다. 경계 행을 붙이자 네 범위가 모두 나왔다.

**전체 수열 방식은 처음부터 양 끝을 찾았다.**

```text
>> WITH RECURSIVE seq(n) AS (
>>     SELECT 1
>>     UNION ALL SELECT n + 1 FROM seq WHERE n < 20
>> )
>> SELECT n AS missing_no FROM seq
>> EXCEPT
>> SELECT invoice_no FROM invoice
>> ORDER BY missing_no
  빠진 번호: [1, 2, 6, 7, 8, 13, 18, 19, 20] → 9 개
  [번호 - 행 번호 로 묶어 범위로]
>> WITH RECURSIVE seq(n) AS (
>>     SELECT 1
>>     UNION ALL SELECT n + 1 FROM seq WHERE n < 20
>> ), missing AS (
>>     SELECT n FROM seq
>>     EXCEPT
>>     SELECT invoice_no FROM invoice
>> )
>> SELECT MIN(n) AS gap_start, MAX(n) AS gap_end, COUNT(*) AS missing_count
>> FROM (SELECT n, n - ROW_NUMBER() OVER (ORDER BY n) AS grp FROM missing)
>> GROUP BY grp
>> ORDER BY gap_start
    gap_start | gap_end | missing_count
            1 |       2 |             2
            6 |       8 |             3
           13 |      13 |             1
           18 |      20 |             3
```

```text
>> WITH RECURSIVE seq(n) AS (
>>     SELECT 1
>>     UNION ALL SELECT n + 1 FROM seq WHERE n < 20
>> ), missing AS (
>>     SELECT n FROM seq
>>     EXCEPT
>>     SELECT invoice_no FROM invoice
>> )
>> SELECT MIN(n) AS gap_start, MAX(n) AS gap_end, COUNT(*) AS missing_count
>> FROM (SELECT n, n - ROW_NUMBER() OVER (ORDER BY n) AS grp FROM missing)
>> GROUP BY grp
>> ORDER BY gap_start
>> WITH bounded AS (
>>     SELECT 1 - 1 AS invoice_no
>>     UNION ALL SELECT invoice_no FROM invoice
>>     UNION ALL SELECT 20 + 1
>> )
>> SELECT invoice_no + 1 AS gap_start, next_no - 1 AS gap_end
>> FROM (SELECT invoice_no,
>>              LEAD(invoice_no) OVER (ORDER BY invoice_no) AS next_no
>>       FROM bounded)
>> WHERE next_no - invoice_no > 1
>> ORDER BY gap_start
  LEAD + 경계 행 결과와 같은 범위인가: True
```

있어야 할 번호를 질의가 직접 만들기 때문에 "범위가 어디서 시작하는가"를 놓칠 자리가 없다. 대신 범위 전체를 만들어야 한다.

**번호가 TEXT 이면 틈이 0개로 나왔다.** 번호가 `'INV-0009'` 처럼 접두사가 붙은 문자열인 경우가 흔하다. 같은 데이터를 이 형식으로 바꿔 LEAD 를 그대로 돌렸다.

```text
>> SELECT invoice_code, invoice_code + 0 AS as_number FROM invoice_text ORDER BY invoice_code LIMIT 3
    invoice_code | as_number
    INV-0003     |         0
    INV-0004     |         0
>> SELECT COUNT(*) FROM (
>>     SELECT invoice_code,
>>            LEAD(invoice_code) OVER (ORDER BY invoice_code) AS next_code
>>     FROM invoice_text)
>> WHERE next_code - invoice_code > 1
  찾은 틈: 0 개  (에러 없음)
```

SQLite 문서는 TEXT 를 숫자로 바꿀 때 앞부분에서 숫자로 읽히는 가장 긴 부분만 쓰고, 그런 부분이 없으면 0 이 된다고 적는다. `'INV-0003'` 은 `I` 로 시작하므로 0 이고, 모든 행의 차이가 0 이라 틈이 하나도 안 잡혔다. `CAST(substr(invoice_code, 5) AS INTEGER)` 로 숫자 부분만 잘라 바꾸자 6~8, 13 이 다시 나왔다.

**번호가 듬성듬성하면 전체 수열 방식의 일이 크게 늘었다.** 이 글에서 예상보다 차이가 컸던 부분이다. 1부터 100만 사이에 1,000 간격으로 1,000건이 있는 표에서, SQLite 가상 머신(VDBE)이 실행한 명령 수를 `set_progress_handler` 로 셌다. 시간과 달리 매번 같은 값이 나온다.

```text
>> INSERT INTO invoice VALUES (2000)
>> WITH bounded AS (
>>     SELECT 1 - 1 AS invoice_no
>>     UNION ALL SELECT invoice_no FROM invoice
>>     UNION ALL SELECT 1000000 + 1
>> )
>> SELECT invoice_no + 1 AS gap_start, next_no - 1 AS gap_end
>> FROM (SELECT invoice_no,
>>              LEAD(invoice_no) OVER (ORDER BY invoice_no) AS next_no
>>       FROM bounded)
>> WHERE next_no - invoice_no > 1
>> ORDER BY gap_start
>> WITH RECURSIVE seq(n) AS (
>>     SELECT 1
>>     UNION ALL SELECT n + 1 FROM seq WHERE n < 1000000
>> ), missing AS (
>>     SELECT n FROM seq
>>     EXCEPT
>>     SELECT invoice_no FROM invoice
>> )
>> SELECT MIN(n) AS gap_start, MAX(n) AS gap_end, COUNT(*) AS missing_count
>> FROM (SELECT n, n - ROW_NUMBER() OVER (ORDER BY n) AS grp FROM missing)
>> GROUP BY grp
>> ORDER BY gap_start
    method             | gap_rows | vdbe_steps
    LEAD + 경계 행     |     1000 |      57134
    재귀 CTE 범위 묶기 |     1000 |   70973064
```

결과는 같은 1,000개 범위인데 명령 수는 약 1,242배다. LEAD 는 있는 1,000행만 읽고, 전체 수열 방식은 100만 행을 만들어 하나씩 빼야 하기 때문이다.

**실행계획.** `UNIQUE` 가 만든 인덱스를 세 방식 모두 썼다. NOT EXISTS 방식은 행마다 인덱스를 두 번(`invoice_no=?`, `invoice_no>?`) 찾는다.

```text
>> EXPLAIN QUERY PLAN
>> SELECT i.invoice_no + 1 AS gap_start,
>>        (SELECT MIN(n.invoice_no) FROM invoice n
>>          WHERE n.invoice_no > i.invoice_no) - 1 AS gap_end
>> FROM invoice i
>> WHERE NOT EXISTS (SELECT 1 FROM invoice x WHERE x.invoice_no = i.invoice_no + 1)
>>   AND i.invoice_no < (SELECT MAX(invoice_no) FROM invoice)
>> ORDER BY gap_start
  QUERY PLAN
  |--SEARCH i USING COVERING INDEX sqlite_autoindex_invoice_1 (invoice_no<?)
  |--SCALAR SUBQUERY 3
  |  `--SEARCH invoice USING COVERING INDEX sqlite_autoindex_invoice_1
  |--CORRELATED SCALAR SUBQUERY 2
  |  `--SEARCH x USING COVERING INDEX sqlite_autoindex_invoice_1 (invoice_no=?)
  |--CORRELATED SCALAR SUBQUERY 1
  |  `--SEARCH n USING COVERING INDEX sqlite_autoindex_invoice_1 (invoice_no>?)
  `--USE TEMP B-TREE FOR ORDER BY
```

`MAX` 를 구하려고 붙인 조건이 바깥 표를 `invoice_no<?` 범위 탐색으로 바꿨다. LEAD 방식은 인덱스를 한 번 순서대로 훑는(`SCAN invoice USING COVERING INDEX`) 계획이었다. 두 계획 모두 마지막 줄의 임시 B-Tree 는 `ORDER BY gap_start` 때문이다. `gap_start` 가 계산한 값이라 인덱스 순서를 그대로 쓰지 못한다.

## 실무에서 주의할 점

**첫째, 발급 범위의 시작과 끝을 질의에 알려 준다.** 표만 보는 NOT EXISTS 와 LEAD 는 첫 번호 앞, 마지막 번호 뒤의 틈을 에러 없이 놓친다. "1번부터 발급했다", "오늘 마지막 발급 번호는 20번이다" 같은 사실은 표 밖에 있다. 경계 행을 붙이거나 발급 시작·끝 번호를 따로 기록해 둔다.

**둘째, 번호 칸의 타입을 확인한다.** 접두사가 붙은 TEXT 번호에 산술을 걸면 0 으로 바뀌어 틈이 하나도 안 잡힌다. 숫자 부분을 잘라 `CAST` 하거나, 처음부터 숫자 칸과 표시용 접두사를 나눠 저장한다. 자릿수를 0 으로 채우지 않은 TEXT(`'INV-9'`, `'INV-10'`)는 문자열 정렬에서 `'INV-10'` 이 앞에 오므로 `LEAD` 의 `ORDER BY` 도 숫자 칸으로 해야 한다.

**셋째, 범위가 넓으면 전체 수열 방식을 피한다.** 전체 수열 방식은 읽기 쉽고 양 끝도 저절로 찾지만, 일의 양이 행 수가 아니라 범위 길이를 따른다. 100만 범위에 1,000건이면 명령 수가 천 배 넘게 늘었다. 범위가 작거나 빠진 번호를 한 개씩 나열해야 할 때만 쓴다.

**넷째, 번호 칸에 인덱스가 있어야 한다.** 세 방식 모두 `UNIQUE` 가 만든 인덱스를 썼다. NOT EXISTS 방식은 행마다 인덱스를 두 번 찾으므로, 인덱스가 없으면 행마다 표 전체를 훑게 된다.

## 정리

- 빠진 번호는 NOT EXISTS(n+1), LEAD, 전체 수열 EXCEPT 세 가지로 찾을 수 있고, 같은 데이터에서 같은 범위를 냈다
- 앞의 두 방식은 표 안의 '사이'만 보므로 양 끝 틈을 놓친다 — 범위 바깥의 경계 행 두 개를 붙인다
- 접두사가 붙은 TEXT 번호는 숫자로 바뀌며 0 이 되어 틈 0개를 낸다 — 숫자 부분을 잘라 `CAST` 한다
- 전체 수열 방식은 범위 길이만큼 일하므로, 듬성듬성한 번호에서는 LEAD 보다 명령 수가 천 배 넘게 많았다

## 참고 자료

- [SQLite — Window Functions, Built-in Window Functions](https://www.sqlite.org/windowfunctions.html#built_in_window_functions) — `lead()` 의 정의, 다음 행이 없으면 NULL
- [SQLite — The WITH Clause, Recursive Common Table Expressions](https://www.sqlite.org/lang_with.html#recursive_common_table_expressions) — 재귀 CTE 로 수열 만들기
- [SQLite — SELECT, Compound Select Statements](https://www.sqlite.org/lang_select.html#compound_select_statements) — `EXCEPT`
- [SQLite — SQL Language Expressions, CAST expressions](https://www.sqlite.org/lang_expr.html#cast_expressions) — TEXT 를 숫자로 바꿀 때 앞부분만 읽고, 없으면 0
- [SQLite — The C language interface, Query Progress Callbacks](https://www.sqlite.org/c3ref/progress_handler.html) — VDBE 명령 수를 세는 데 쓴 콜백
- [SQLite — EXPLAIN QUERY PLAN](https://www.sqlite.org/eqp.html)
