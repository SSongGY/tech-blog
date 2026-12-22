---
title: "문자열 함수 기본 — 자르기, 붙이기, 바꾸기"
date: 2026-09-30
categories: [Database]
subcategory: sql-basics
track: basics
tags: [sql, basics, beginner, string-function, index]
description: "SUBSTR·INSTR·LENGTH로 자르고, ||·CONCAT·CONCAT_WS로 잇고, REPLACE·TRIM·LOWER로 바꾼다. SQLite 3.55.0에서 NULL을 만난 ||, 탭을 남기는 TRIM, 한글을 못 바꾸는 LOWER를 확인하고, WHERE 절 컬럼에 함수를 씌우면 인덱스를 처음부터 끝까지 읽는다는 것을 실행계획과 VM 명령 수로 본다."
difficulty: 입문
feature: string-functions
environment: ["SQLite 3.55.0", "Windows 11"]
verification: executed
verified: true
topic_id: bas-023
---

## 들어가며

이번 글에서는 글자 값을 자르고, 붙이고, 바꾸는 문자열 함수와, 그 함수를 `WHERE` 절에 쓸 때 늘어나는 비용을 다룬다.

다음 상황을 가정해 보자. 회원 표에서 한국 상품을 산 사람만 뽑으라는 요청을 받았다. 상품 코드가 `KOR-1001`처럼
생겼으니 앞 세 글자를 잘라 `'KOR'`과 비교하면 되겠다 싶어 `WHERE SUBSTR(product_code, 1, 3) = 'KOR'`을 쓴다.
결과는 맞게 나온다. 그런데 이 조건은 상품 코드에 인덱스가 있어도 회원 2,005명의 코드를 전부 꺼내
하나씩 잘라 본다. 같은 결과를 범위 조건으로 쓰면 SQLite 가상 머신(VM, SQL을 작은 명령으로 바꿔 실행하는
내부 구성 요소)이 수행하는 명령이 8,034개에서 18개로 줄어든다. 문자열 함수는 결과만 보고 쓰면 이 차이가
드러나지 않는다.

## 개념

**문자열 함수**는 글자 값을 받아 가공한 값을 돌려주는 함수다. 표에 저장된 값은 바뀌지 않고,
조회 결과에서만 바뀐 값이 나온다. 하는 일로 나누면 세 갈래다.

| 갈래 | 함수 | 하는 일 |
|---|---|---|
| 자르기 | `SUBSTR(x, 시작, 길이)` | 시작 위치부터 길이만큼 잘라 낸다. 위치는 1부터 센다 |
| | `INSTR(x, 찾을 글자)` | 찾을 글자가 처음 나오는 위치. 없으면 0 |
| | `LENGTH(x)` | 글자 수 |
| 붙이기 | `x \|\| y` | 두 값을 잇는다. 표준 SQL의 연결 연산자 |
| | `CONCAT(x, y, …)` | 여러 값을 잇는다. NULL은 빈 문자열로 친다 |
| | `CONCAT_WS(구분자, x, y, …)` | 사이사이에 구분자를 넣어 잇는다. NULL은 건너뛴다 |
| 바꾸기 | `REPLACE(x, 찾을 것, 바꿀 것)` | 찾은 곳을 전부 바꾼다 |
| | `TRIM(x)` / `LTRIM` / `RTRIM` | 양끝(왼쪽·오른쪽) 공백을 지운다 |
| | `UPPER(x)` / `LOWER(x)` | 대문자·소문자로 바꾼다 |

`CONCAT`과 `CONCAT_WS`는 SQLite 3.44.0에서 들어왔다. 그보다 낮은 판에서는 `||`만 쓸 수 있다.

## 구조

![정렬된 인덱스 항목에서 범위 조건은 구간만 읽고 함수를 씌운 조건은 전부 읽는다](fig/index-range-vs-scan.svg)

> **출처**: LIKE·GLOB을 범위 조건으로 바꾸는 규칙과 그 조건은 [SQLite — The SQLite Query Optimizer Overview: The LIKE Optimization](https://www.sqlite.org/optoverview.html#the_like_optimization),
> 식 인덱스는 [SQLite — Indexes On Expressions](https://www.sqlite.org/expridx.html)를 따랐다. VM 명령 수는 이 글의 예제([`code/output.txt`](code/output.txt))에서 센 값이다.

## 동작 원리

인덱스는 컬럼 값을 **정렬해 둔 목록**이다. 사전에서 단어를 찾듯 `'KOR'`이 들어갈 자리를 곧장 찾아
들어가고, `'KOS'` 이상인 값이 나오면 멈출 수 있다. 실행계획에 `SEARCH`로 찍히는 경우다.

`SUBSTR(product_code, 1, 3)`은 사정이 다르다. 인덱스는 `product_code`의 순서만 알고, 그 값을
잘라 만든 결과의 순서는 모른다. 그래서 SQLite는 항목을 처음부터 하나씩 꺼내 함수를 계산하고 비교한다.
실행계획에는 `SCAN`으로 찍힌다. 인덱스 이름이 같이 찍혀도 인덱스를 **다 읽는다**는 뜻이다.

`LIKE 'KOR%'`은 함수 호출이 아닌데도 같은 일이 생긴다. SQLite 문서에 따르면 `LIKE`는 기본적으로
대소문자를 가리지 않으므로, 컬럼 인덱스가 대소문자를 가리지 않는 `NOCASE` 정렬일 때만 범위 조건으로
바뀐다. 이 예제의 인덱스는 기본 정렬(`BINARY`)이라 `kor-1003`이 표 맨 끝에 가 있고, `'KOR'`~`'KOS'`
구간 하나로는 그 값을 담을 수 없다. 대소문자를 가리는 `GLOB`은 `BINARY` 인덱스를 범위로 탄다.

## 실습 예제

`sqlite3` 명령줄 도구를 아래처럼 열고 SQL 블록을 위에서부터 차례로 붙여 넣으면 같은 결과가
나온다. 전체 소스: [`code/string_functions.sql`](code/string_functions.sql), 실행 기록: [`code/output.txt`](code/output.txt)

```bash
sqlite3 -table -nullvalue NULL
```

### 예제 데이터 만들기

메모리 DB에 회원 5명을 넣는다. 2번의 메모는 탭 문자로 시작하고(`CHAR(9) || '신규'`),
3번은 메모가 NULL, 4번은 상품 코드가 소문자다. 표로 찍으면 탭은 빈칸으로 보인다.

```sql
CREATE TABLE member (
    id            INTEGER PRIMARY KEY,
    member_name   TEXT NOT NULL,
    email         TEXT NOT NULL,
    product_code  TEXT NOT NULL,
    memo          TEXT
);
INSERT INTO member VALUES
    (1, '김도윤', 'Doyun.Kim@Example.com', 'KOR-1001', '  VIP  '),
    (2, '이서준', 'seojun@example.com',    'KOR-1002', CHAR(9) || '신규'),
    (3, '박하은', 'HAEUN@example.COM',     'USA-2001', NULL),
    (4, '최유나', 'yuna@example.com',      'kor-1003', '재구매'),
    (5, 'Émile',  'emile@example.fr',      'FRA-3001', '해외');
CREATE INDEX ix_member_product_code ON member (product_code);
CREATE INDEX ix_member_email ON member (email);

SELECT * FROM member;
```

**실행 결과**

```text
+----+-------------+-----------------------+--------------+--------------+
| id | member_name |         email         | product_code |     memo     |
+----+-------------+-----------------------+--------------+--------------+
|  1 | 김도윤      | Doyun.Kim@Example.com | KOR-1001     |   VIP        |
|  2 | 이서준      | seojun@example.com    | KOR-1002     |         신규 |
|  3 | 박하은      | HAEUN@example.COM     | USA-2001     | NULL         |
|  4 | 최유나      | yuna@example.com      | kor-1003     | 재구매       |
|  5 | Émile       | emile@example.fr      | FRA-3001     | 해외         |
+----+-------------+-----------------------+--------------+--------------+
```

### 자르기

```sql
-- 1-A 상품 코드 앞 3자리와 하이픈 뒤
SELECT product_code,
       SUBSTR(product_code, 1, 3) AS country,
       SUBSTR(product_code, 5)    AS serial
FROM member ORDER BY id;
```

**실행 결과**

```text
+--------------+---------+--------+
| product_code | country | serial |
+--------------+---------+--------+
| KOR-1001     | KOR     | 1001   |
| KOR-1002     | KOR     | 1002   |
| USA-2001     | USA     | 2001   |
| kor-1003     | kor     | 1003   |
| FRA-3001     | FRA     | 3001   |
+--------------+---------+--------+
```

```sql
-- 1-B 음수 시작 위치 — 뒤에서부터 센다
SELECT product_code,
       SUBSTR(product_code, -4)    AS from_minus_4,
       SUBSTR(product_code, -4, 2) AS from_minus_4_len_2
FROM member WHERE id <= 2;
```

**실행 결과**

```text
+--------------+--------------+--------------------+
| product_code | from_minus_4 | from_minus_4_len_2 |
+--------------+--------------+--------------------+
| KOR-1001     | 1001         | 10                 |
| KOR-1002     | 1002         | 10                 |
+--------------+--------------+--------------------+
```

1-A에서 `SUBSTR(x, 1, 3)`은 첫 글자부터 세 글자, `SUBSTR(x, 5)`는 다섯 번째 글자부터 끝까지다.
길이를 빼면 끝까지 자른다. 1-B의 `SUBSTR(x, -4)`는 뒤에서 네 번째 글자부터 끝까지다.

```sql
-- 1-C 이메일에서 @ 앞뒤 나누기
SELECT email,
       INSTR(email, '@')                       AS at_pos,
       SUBSTR(email, 1, INSTR(email, '@') - 1) AS local_part,
       SUBSTR(email, INSTR(email, '@') + 1)    AS domain
FROM member WHERE id <= 2;
```

**실행 결과**

```text
+-----------------------+--------+------------+-------------+
|         email         | at_pos | local_part |   domain    |
+-----------------------+--------+------------+-------------+
| Doyun.Kim@Example.com |     10 | Doyun.Kim  | Example.com |
| seojun@example.com    |      7 | seojun     | example.com |
+-----------------------+--------+------------+-------------+
```

```sql
-- 1-D LENGTH — 글자 수인가 바이트 수인가
SELECT member_name,
       LENGTH(member_name)               AS chars,
       LENGTH(CAST(member_name AS BLOB)) AS utf8_bytes
FROM member WHERE id IN (1, 5);
```

**실행 결과**

```text
+-------------+-------+------------+
| member_name | chars | utf8_bytes |
+-------------+-------+------------+
| 김도윤      |     3 |          9 |
| Émile       |     5 |          6 |
+-------------+-------+------------+
```

1-C는 `INSTR`로 `@`의 위치를 찾고, 그 앞은
`위치 - 1`글자, 뒤는 `위치 + 1`부터 잘랐다. 길이가 제각각인 값을 자를 때 쓰는 모양이다.
1-D에서 `LENGTH`는 한글 이름을 3으로 셌다. 바이트가 아니라 글자를 센다. 같은 값을 `BLOB`으로
바꿔 세면 UTF-8 바이트 수인 9가 나온다. 컬럼 크기를 바이트로 제한하는 다른 DB로 옮길 때 이 차이가 드러난다.

### 붙이기 — NULL을 만났을 때 셋이 다르다

```sql
-- 2-A || 로 이름과 메모 잇기
SELECT id, member_name || ' / ' || memo AS joined
FROM member WHERE id IN (3, 4);
```

**실행 결과**

```text
+----+-----------------+
| id |     joined      |
+----+-----------------+
|  3 | NULL            |
|  4 | 최유나 / 재구매 |
+----+-----------------+
```

```sql
-- 2-B CONCAT 으로 같은 일
SELECT id, CONCAT(member_name, ' / ', memo) AS joined
FROM member WHERE id IN (3, 4);
```

**실행 결과**

```text
+----+-----------------+
| id |     joined      |
+----+-----------------+
|  3 | 박하은 /        |
|  4 | 최유나 / 재구매 |
+----+-----------------+
```

```sql
-- 2-C CONCAT_WS — 구분자를 한 번만 쓰고 NULL 은 건너뛴다
SELECT id, CONCAT_WS(' / ', member_name, memo, product_code) AS joined
FROM member WHERE id IN (3, 4);
```

**실행 결과**

```text
+----+----------------------------+
| id |           joined           |
+----+----------------------------+
|  3 | 박하은 / USA-2001          |
|  4 | 최유나 / 재구매 / kor-1003 |
+----+----------------------------+
```

메모가 NULL인 3번과 메모가 있는 4번을 같이 뽑았다. 4번은 어느 방법으로든 그대로 이어지고,
갈리는 것은 3번이다. `||`는 한쪽이 NULL이면 결과 전체가 NULL이 되어 이름까지 사라졌다.
`CONCAT`은 NULL을 빈 문자열로 치고 이었으므로 구분자 `' / '`가 꼬리에 남았다. `CONCAT_WS`는 NULL 인자를
아예 건너뛰어 구분자도 넣지 않았다. 빈 칸이 섞인 값을 이어 붙일 때는 `CONCAT_WS`가 가장 손이 덜 간다.

### 바꾸기 — 기본값이 생각보다 좁다

```sql
-- 3-A REPLACE — 대소문자를 구분한다
SELECT email, REPLACE(email, 'example.com', 'example.net') AS moved
FROM member WHERE id <= 3;
```

**실행 결과**

```text
+-----------------------+-----------------------+
|         email         |         moved         |
+-----------------------+-----------------------+
| Doyun.Kim@Example.com | Doyun.Kim@Example.com |
| seojun@example.com    | seojun@example.net    |
| HAEUN@example.COM     | HAEUN@example.COM     |
+-----------------------+-----------------------+
```

```sql
-- 3-B TRIM — 기본은 공백만 지운다. 앞뒤 공백이 보이도록 값을 따옴표로 감싸 찍는다
.mode qbox
SELECT id,
       memo,
       TRIM(memo)                   AS trimmed,
       TRIM(memo, ' ' || CHAR(9))   AS trimmed_with_tab
FROM member WHERE id IN (1, 2);
.mode table
```

**실행 결과**

```text
╭────┬──────────────────────┬──────────────────────┬──────────────────╮
│ id │         memo         │       trimmed        │ trimmed_with_tab │
╞════╪══════════════════════╪══════════════════════╪══════════════════╡
│  1 │ '  VIP  '            │ 'VIP'                │ 'VIP'            │
│  2 │ unistr('\u0009신규') │ unistr('\u0009신규') │ '신규'           │
╰────┴──────────────────────┴──────────────────────┴──────────────────╯
```

```sql
-- 3-C UPPER/LOWER — ASCII 밖의 글자는 그대로
SELECT member_name,
       UPPER(member_name) AS upper_name,
       LOWER(member_name) AS lower_name,
       LOWER(email)       AS lower_email
FROM member WHERE id = 5;
```

**실행 결과**

```text
+-------------+------------+------------+------------------+
| member_name | upper_name | lower_name |   lower_email    |
+-------------+------------+------------+------------------+
| Émile       | ÉMILE      | Émile      | emile@example.fr |
+-------------+------------+------------+------------------+
```

`REPLACE`는 `Example.com`과 `example.COM`을 바꾸지 않았다. 글자를 정확히 같은지로 비교하기 때문이다.
3-B는 공백이 보이도록 `.mode qbox`로 바꿔 찍었다. 이 모드는 글자 값을 따옴표로 감싸고, 탭처럼 화면에
안 보이는 글자가 들어 있으면 `unistr('\u0009신규')`처럼 찍는다. `\u0009`가 탭이다.
`TRIM(memo)`는 1번의 공백은 지웠지만 2번 앞의 탭은 남겼다. 기본으로 지우는 글자는 공백 하나뿐이고,
탭도 지우려면 두 번째 인자에 지울 글자를 넘긴다. `LOWER('Émile')`은 `É`를 그대로 뒀다. SQLite 기본
`LOWER`·`UPPER`는 ASCII 글자(영문자·숫자·기본 기호)만 바꾸고, 다른 글자까지 바꾸려면 ICU 확장(여러 나라 글자를 다루는 추가 모듈)을 올려야 한다고 문서가 적는다.

### WHERE 절에 함수를 쓰면 — 예상과 달랐던 결과

JPN- 코드 회원 2,000명을 더 넣고 `ANALYZE`로 통계를 만든다.

```sql
-- 4. WHERE 절의 함수와 인덱스 — JPN- 코드 회원 2,000명을 더 넣고 통계를 만든다
WITH RECURSIVE seq(i) AS (
    SELECT 0 UNION ALL SELECT i + 1 FROM seq WHERE i < 1999
)
INSERT INTO member
SELECT 100 + i, '회원' || i, 'user' || i || '@example.com',
       PRINTF('JPN-%04d', i), NULL
FROM seq;
ANALYZE;
SELECT COUNT(*) AS row_count FROM member;
```

**실행 결과**

```text
+-----------+
| row_count |
+-----------+
|      2005 |
+-----------+
```

그다음 도구의 설정 두 개를 켠다. `.eqp on`은 문장마다 실행계획을 결과 앞에, `.stats vmstep`은
SQLite 가상 머신이 수행한 명령 수를 결과 뒤에 찍는다. 이 상태로 일곱 가지 조건을 돌렸다.
먼저 컬럼에 함수를 씌운 조건과 `LIKE`다.

```sql
-- 여기부터 문장마다 실행계획과 가상 머신이 수행한 명령 수를 같이 찍는다
.eqp on
.stats vmstep

-- 4-A 컬럼에 SUBSTR 을 씌운 조건
SELECT id FROM member WHERE SUBSTR(product_code, 1, 3) = 'KOR';
```

**실행 결과**

```text
QUERY PLAN
`--SCAN member USING COVERING INDEX ix_member_product_code
+----+
| id |
+----+
|  1 |
|  2 |
+----+
VM-steps: 8034
```

```sql
-- 4-B LIKE 'KOR%'
SELECT id FROM member WHERE product_code LIKE 'KOR%';
```

**실행 결과**

```text
QUERY PLAN
`--SCAN member USING COVERING INDEX ix_member_product_code
+----+
| id |
+----+
|  1 |
|  2 |
|  4 |
+----+
VM-steps: 8034
```

`LIKE 'KOR%'`이 인덱스를 범위로 탈 것이라 예상했지만 4-B는 `SUBSTR`과 똑같이 `SCAN`이었고, 결과도
한 행 많은 3행이었다. 소문자 `kor-1003`인 4번까지 맞았기 때문이다. 결과 행 수가 다르니 4-B는 4-A의
대체가 아니다. 같은 조건을 범위와 `GLOB`으로 쓰면 이렇게 된다.

```sql
-- 4-C 범위 조건으로 바꿔 쓴 접두 검색
SELECT id FROM member WHERE product_code >= 'KOR' AND product_code < 'KOS';
```

**실행 결과**

```text
QUERY PLAN
`--SEARCH member USING COVERING INDEX ix_member_product_code (product_code>? AND product_code<?)
+----+
| id |
+----+
|  1 |
|  2 |
+----+
VM-steps: 18
```

```sql
-- 4-D GLOB 'KOR*'
SELECT id FROM member WHERE product_code GLOB 'KOR*';
```

**실행 결과**

```text
QUERY PLAN
`--SEARCH member USING COVERING INDEX ix_member_product_code (product_code>? AND product_code<?)
+----+
| id |
+----+
|  1 |
|  2 |
+----+
VM-steps: 23
```

둘 다 `SEARCH`로 바뀌었고 4-A와 같은 두 행을 돌려준다. 명령 수는 8,034개에서 18개와 23개가 됐다.
대소문자를 가려 찾으려면 4-C처럼 범위로 쓰거나 4-D의 `GLOB`을 쓴다. 대소문자를 가리지 않고
찾아야 하는 경우가 남는다. 이메일이 그렇다.

```sql
-- 4-E 컬럼에 LOWER 를 씌운 이메일 검색
SELECT id FROM member WHERE LOWER(email) = 'haeun@example.com';
```

**실행 결과**

```text
QUERY PLAN
`--SCAN member USING COVERING INDEX ix_member_email
+----+
| id |
+----+
|  3 |
+----+
VM-steps: 8030
```

```sql
-- 4-F 식 인덱스 LOWER(email) 을 만든 뒤 같은 질의
.eqp off
.stats off
CREATE INDEX ix_member_lower_email ON member (LOWER(email));
.eqp on
.stats vmstep
SELECT id FROM member WHERE LOWER(email) = 'haeun@example.com';
```

**실행 결과**

```text
QUERY PLAN
`--SEARCH member USING COVERING INDEX ix_member_lower_email (<expr>=?)
+----+
| id |
+----+
|  3 |
+----+
VM-steps: 14
```

```sql
-- 4-G 식 인덱스는 그대로 두고 UPPER 로 찾으면
SELECT id FROM member WHERE UPPER(email) = 'HAEUN@EXAMPLE.COM';
```

**실행 결과**

```text
QUERY PLAN
`--SCAN member USING COVERING INDEX ix_member_email
+----+
| id |
+----+
|  3 |
+----+
VM-steps: 8030
```

4-E·4-F처럼 `LOWER(email)` 식 자체에 인덱스를 만들면 같은 질의가 `SEARCH`로 바뀐다. 명령 수가
8,030개에서 14개가 됐다. 인덱스를 만드는 문장에는 실행계획과 명령 수가 필요 없어 그 앞뒤로 설정을
껐다 켰다. 4-G는 같은 회원을 `UPPER`로 찾은 것인데, 인덱스가 있어도 다시 `SCAN`이다.

이 글을 처음 쓸 때는 파이썬 내장 SQLite 3.49.1에서 진행 콜백(progress handler)이 불린 횟수로 세었고,
그때는 같은 일곱 문장이 8,035 · 8,035 · 23 · 24 · 8,031 · 16 · 8,031개였다. 판과 세는 방법이 달라
몇 개씩 차이가 나지만, `SCAN`과 `SEARCH`의 갈림과 두 묶음의 자릿수 차이는 같다.

## 실무에서 주의할 점

- **`WHERE` 절에서 함수는 컬럼 쪽이 아니라 비교 값 쪽에 둔다.** `SUBSTR(code, 1, 3) = 'KOR'`보다
  `code >= 'KOR' AND code < 'KOS'`가 같은 뜻이면서 인덱스를 구간으로 탄다. 바꿔 쓸 수 없으면 식 인덱스(컬럼 값이 아니라 계산식의 결과를 정렬해 둔 인덱스)를 만든다.
- **식 인덱스는 질의에 적힌 식과 모양이 같아야 쓰인다.** `LOWER(email)`로 만들었으면 조건도
  `LOWER(email) = …`이어야 한다. 4-G처럼 같은 뜻의 `UPPER(email)`로 찾으면 다시 `SCAN`이다.
- **`||`로 이을 컬럼에 NULL이 있을 수 있으면 `CONCAT_WS`나 `COALESCE`로 감싼다.** 한 칸이 비면
  문자열 전체가 NULL이 되고, 화면에는 빈칸으로만 보여 원인을 찾기 어렵다.
- **입력 값 다듬기를 `TRIM` 하나로 끝내지 않는다.** 탭·줄바꿈·전각 공백은 기본 `TRIM`이 지우지 않는다.
  저장하기 전에 애플리케이션에서 정리하거나, 지울 글자를 두 번째 인자로 명시한다.
- **`LENGTH`의 단위를 확인한다.** SQLite는 글자 수를 돌려주지만, MySQL 8.0 문서는 `LENGTH()`가 바이트
  수를, `CHAR_LENGTH()`가 글자 수를 돌려준다고 적는다(이 글에서 MySQL은 실행하지 않았다).
  한글이 섞인 값의 길이 검사는 엔진을 옮기면 결과가 달라질 수 있다.

## 정리

- `SUBSTR`·`INSTR`·`LENGTH`로 자르고, `||`·`CONCAT`·`CONCAT_WS`로 잇고, `REPLACE`·`TRIM`·`UPPER`/`LOWER`로 바꾼다.
- NULL을 만나면 `||`는 전체가 NULL, `CONCAT`은 빈 문자열로 치고, `CONCAT_WS`는 그 인자를 건너뛴다.
- SQLite 기본 `TRIM`은 공백만, `LOWER`·`UPPER`는 ASCII만, `REPLACE`는 대소문자를 구분해 다룬다.
- `WHERE` 절 컬럼에 함수를 씌우면 인덱스를 전부 읽는다. 범위 조건으로 바꾸거나 식 인덱스를 만든다.

## 참고 자료

- [SQLite — Built-In Scalar SQL Functions](https://www.sqlite.org/lang_corefunc.html) — [substr()](https://www.sqlite.org/lang_corefunc.html#substr), [instr()](https://www.sqlite.org/lang_corefunc.html#instr), [length()](https://www.sqlite.org/lang_corefunc.html#length), [concat()](https://www.sqlite.org/lang_corefunc.html#concat), [concat_ws()](https://www.sqlite.org/lang_corefunc.html#concat_ws), [replace()](https://www.sqlite.org/lang_corefunc.html#replace), [trim()](https://www.sqlite.org/lang_corefunc.html#trim), [lower()](https://www.sqlite.org/lang_corefunc.html#lower)
- [SQLite — The SQLite Query Optimizer Overview: The LIKE Optimization](https://www.sqlite.org/optoverview.html#the_like_optimization) — LIKE·GLOB이 범위 조건으로 바뀌는 조건
- [MySQL 8.0 Reference Manual — 14.8 String Functions and Operators](https://dev.mysql.com/doc/refman/8.0/en/string-functions.html#function_length) — `LENGTH()`는 바이트, `CHAR_LENGTH()`는 글자 수
- [SQLite — Indexes On Expressions](https://www.sqlite.org/expridx.html) — 식 인덱스가 쓰이려면 질의의 식이 인덱스 정의와 같아야 한다는 규칙
- [SQLite Release 3.44.0](https://www.sqlite.org/releaselog/3_44_0.html) — `concat()`·`concat_ws()` 추가
