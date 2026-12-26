---
title: "Oracle 19c 인덱스 종류 — B-Tree 말고 무엇이 있는가"
date: 2026-12-26
categories: [Database]
subcategory: oracle
track: product
tags: [oracle, index-types, bitmap-index, function-based-index, sql]
description: "Oracle 19c에서 UNIQUE·함수 기반·비트맵·리버스 키·내림차순 인덱스를 직접 만들어, 사전 뷰에 어떻게 기록되는지와 실행계획이 어떻게 달라지는지 확인했다. 키에 쓴 함수의 본문을 바꾸면 인덱스가 VALID로 남은 채 조회 결과에서 행이 빠졌다."
difficulty: 중급
product: Oracle
product_version: "19c"
feature: index-types
environment: ["Oracle Database 19c Enterprise Edition 19.3.0.0.0"]
verification: executed
verified: true
topic_id: or-006
---

<!-- related:start -->
> **같은 기능을 다른 환경에서 다룬 글** (`index-types`)
> - [Tibero 7 인덱스 종류 — B-Tree 말고 무엇이 있는가](../../tibero/2026-09-28-tibero7-index-types/index.md) — Tibero 7
<!-- related:end -->

## 들어가며

이번 글에서는 Oracle 19c에서 기본 B-Tree 말고 만들 수 있는 인덱스 종류와, 어떤 자리에 무엇을 쓰는지를 다룬다.

다음 상황을 가정해 보자. 연락처 테이블에서 이메일 도메인으로 찾는 화면이 느려서, 도메인을 뽑는 함수 `email_domain`을 키로 하는 인덱스를 만들어 두었다. 몇 달 뒤 그 함수가 소문자 대신 대문자를 돌려주도록 본문이 바뀌어 배포된다. 그날부터 화면에서 예전에 등록한 연락처가 보이지 않는다는 제보가 온다. 이때 보통은 인덱스 상태부터 조회하는데, `STATUS`는 `VALID`이고 오류도 없어서 인덱스를 의심 대상에서 뺀다. 아래 실습에서는 같은 조건의 조회가 인덱스를 타면 1행, 테이블을 전부 읽으면 2행을 돌려줬다. 종류마다 이런 식으로 어긋나는 자리가 따로 있다.

## 개념

Oracle 인덱스의 기본 구조는 B-Tree다. Database Concepts는 인덱스를 B-Tree 계열과 그 밖의 구조로 나눈다. 리버스 키 인덱스와 내림차순 인덱스는 B-Tree의 하위 유형이고, 비트맵 인덱스와 함수 기반 인덱스는 따로 묶인다. 함수 기반 인덱스는 B-Tree로도 비트맵으로도 만들 수 있다.

이 글은 `CREATE INDEX`에서 고르는 다섯 가지를 쓸 자리 기준으로 본다.

| 종류 | 무엇이 달라지는가 | 쓸 자리 |
|---|---|---|
| `UNIQUE` | 중복된 키를 거부한다 | 값이 겹치면 안 되는 컬럼 |
| 함수 기반 | 컬럼 대신 식의 결과를 키로 저장한다 | `WHERE UPPER(email) = …`처럼 식으로 찾는 조회 |
| 내림차순(`DESC`) | 해당 컬럼을 큰 값부터 정렬해 둔다 | 정렬 방향이 섞인 `ORDER BY` |
| 리버스 키(`REVERSE`) | 키의 바이트 순서를 뒤집어 저장한다 | 순번처럼 연속된 값이 한 블록에 몰려 들어올 때 |
| 비트맵(`BITMAP`) | 키 값마다 비트맵을 하나씩 둔다 | 값의 가짓수가 적고 동시 변경이 적은 테이블 |

## 구조

![Oracle 19c 인덱스 종류를 무엇을 바꾸는가로 묶은 분류](fig/index-types.svg)

> **출처**: [Oracle Database 19c Concepts — Types of Indexes](https://docs.oracle.com/en/database/oracle/oracle-database/19/cncpt/indexes-and-index-organized-tables.html#GUID-ACA0308E-5F01-4236-81D3-D0CDE5CB6695), [SQL Language Reference 19c — CREATE INDEX](https://docs.oracle.com/en/database/oracle/oracle-database/19/sqlrf/CREATE-INDEX.html). 세 갈래로 묶은 것은 글쓴이의 분류이고, 각 칸 아래의 `INDEX_TYPE` 값은 아래 실습의 출력이다.

## 동작 원리

B-Tree 인덱스는 키를 정렬해 두고, 조건에 맞는 첫 키를 찾은 뒤 이웃한 키를 차례로 읽는다. 다섯 종류는 이 과정의 서로 다른 부분을 바꾼다.

`UNIQUE`는 키를 넣을 때 같은 키가 이미 있는지 확인한다. 함수 기반 인덱스는 행을 넣거나 고칠 때 식을 계산해 그 결과를 키로 저장하고, 조회할 때는 저장해 둔 값을 읽는다. 저장한 뒤에 함수가 달라져도 이미 저장된 키는 그대로다. 내림차순 인덱스도 같은 방식으로 만들어진다. SQL Language Reference의 `ASC | DESC` 항목은 Oracle이 내림차순 인덱스를 함수 기반 인덱스처럼 다룬다고 적는다.

리버스 키 인덱스는 키의 바이트를 뒤집어 저장하므로, 500과 501처럼 이어진 값도 인덱스 안에서는 이웃하지 않는다. Concepts는 이렇게 해서 삽입이 여러 블록으로 퍼진다고 적는다. 그 대신 이웃한 키를 차례로 읽어 범위를 찾는 방법은 쓸 수 없다. 비트맵 인덱스는 키 값 하나에 대해 어느 행이 그 값을 갖는지를 비트로 기록한다. 조건이 둘이면 비트맵끼리 AND 연산을 한 뒤에 행을 찾는다.

## 실습 예제

전체 소스: [`code/index_types.sql`](code/index_types.sql), 수행 기록: [`code/output.txt`](code/output.txt)

회원 100,000행을 만든다. 등급은 5가지, 지역은 4가지, 가입일은 1,000가지다.

```sql
SET LINESIZE 100
SET PAGESIZE 100
SET LONG 80
SET NULL (null)
COLUMN index_name FORMAT A30
COLUMN index_type FORMAT A22
COLUMN status FORMAT A8
COLUMN column_name FORMAT A14
COLUMN descend FORMAT A7
COLUMN column_expression FORMAT A30
COLUMN plan_line FORMAT A96

CREATE TABLE member_account (
  member_id NUMBER       NOT NULL,
  email     VARCHAR2(60) NOT NULL,
  grade     VARCHAR2(10) NOT NULL,
  region    VARCHAR2(10) NOT NULL,
  joined_at DATE         NOT NULL,
  CONSTRAINT pk_member_account PRIMARY KEY (member_id)
);
INSERT INTO member_account
SELECT LEVEL,
       'User' || LEVEL || '@Example.com',
       DECODE(MOD(LEVEL, 5), 0, 'VIP', 1, 'GOLD', 2, 'SILVER', 3, 'BRONZE', 'BASIC'),
       DECODE(MOD(LEVEL, 4), 0, 'SEOUL', 1, 'BUSAN', 2, 'DAEGU', 'JEJU'),
       DATE '2024-01-01' + MOD(LEVEL, 1000)
  FROM dual CONNECT BY LEVEL <= 100000;
COMMIT;
EXEC DBMS_STATS.GATHER_TABLE_STATS(USER, 'MEMBER_ACCOUNT')
```

### 1. UNIQUE — 제약이 이미 만든 인덱스와 NULL

기본 키 제약은 유일 인덱스를 만든다. 같은 컬럼 목록으로 하나 더 만들어 본다.

```sql
SELECT index_name, index_type, uniqueness
  FROM user_indexes WHERE table_name = 'MEMBER_ACCOUNT';
CREATE UNIQUE INDEX ux_member_account_dup ON member_account (member_id);
```

**실행 결과**

```text
INDEX_NAME                     INDEX_TYPE             UNIQUENESS
------------------------------ ---------------------- ----------
PK_MEMBER_ACCOUNT              NORMAL                 UNIQUE

1 row selected.

CREATE UNIQUE INDEX ux_member_account_dup ON member_account (member_id)
                                                             *
ERROR at line 1:
ORA-01408: such column list already indexed
```

유일 인덱스가 `NULL`을 어떻게 다루는지는 컬럼 수에 따라 달랐다. 컬럼 하나짜리와 둘짜리를 차례로 만든다.

```sql
CREATE TABLE coupon (
  coupon_id NUMBER NOT NULL,
  owner_id  NUMBER,
  code      VARCHAR2(10)
);
CREATE UNIQUE INDEX ux_coupon_code ON coupon (code);
INSERT INTO coupon VALUES (1, NULL, NULL);
INSERT INTO coupon VALUES (2, NULL, NULL);
CREATE UNIQUE INDEX ux_coupon_owner_code ON coupon (owner_id, code);
INSERT INTO coupon VALUES (3, NULL, NULL);
INSERT INTO coupon VALUES (4, 7, NULL);
INSERT INTO coupon VALUES (5, 7, NULL);
```

**실행 결과**

```text
INSERT INTO coupon VALUES (5, 7, NULL)
*
ERROR at line 1:
ORA-00001: unique constraint (BLOGDEMO.UX_COUPON_OWNER_CODE) violated
```

앞의 네 문장은 모두 성공했다. 키 컬럼이 전부 `NULL`인 행은 몇 개든 들어간다. Oracle은 키 컬럼이 모두 `NULL`인 행을 인덱스에 넣지 않기 때문이다(비트맵 인덱스는 예외다). 반면 `(7, NULL)`은 한 컬럼에 값이 있어 인덱스에 들어가고, 같은 조합이 두 번째로 오면 중복으로 거부됐다.

### 2. 함수 기반 — 식으로 찾는 조회

`email`에 인덱스가 있어도 `UPPER(email)`로 찾으면 쓰이지 않는다.

```sql
CREATE INDEX ix_member_account_email ON member_account (email);
EXPLAIN PLAN FOR
SELECT member_id FROM member_account WHERE UPPER(email) = 'USER777@EXAMPLE.COM';
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +PREDICATE'));
```

**실행 결과**

```text
PLAN_LINE
------------------------------------------------------------------------------------------------
Plan hash value: 1527872767

--------------------------------------------
| Id  | Operation         | Name           |
--------------------------------------------
|   0 | SELECT STATEMENT  |                |
|*  1 |  TABLE ACCESS FULL| MEMBER_ACCOUNT |
--------------------------------------------

Predicate Information (identified by operation id):
---------------------------------------------------

   1 - filter(UPPER("EMAIL")='USER777@EXAMPLE.COM')
```

같은 식을 키로 하는 인덱스를 만들면 계획이 바뀐다.

```sql
CREATE INDEX ix_member_account_upper_email ON member_account (UPPER(email));
EXPLAIN PLAN FOR
SELECT member_id FROM member_account WHERE UPPER(email) = 'USER777@EXAMPLE.COM';
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +PREDICATE'));
```

**실행 결과**

```text
PLAN_LINE
------------------------------------------------------------------------------------------------
Plan hash value: 565931193

-----------------------------------------------------------------------------
| Id  | Operation                           | Name                          |
-----------------------------------------------------------------------------
|   0 | SELECT STATEMENT                    |                               |
|   1 |  TABLE ACCESS BY INDEX ROWID BATCHED| MEMBER_ACCOUNT                |
|*  2 |   INDEX RANGE SCAN                  | IX_MEMBER_ACCOUNT_UPPER_EMAIL |
-----------------------------------------------------------------------------

Predicate Information (identified by operation id):
---------------------------------------------------

   2 - access(UPPER("EMAIL")='USER777@EXAMPLE.COM')
```

이 인덱스의 `INDEX_TYPE`은 `FUNCTION-BASED NORMAL`이고, 식은 `USER_IND_EXPRESSIONS`에 `UPPER("EMAIL")`로 기록됐다.

키로 쓸 수 있는 식에는 조건이 있다. 값이 때마다 달라지는 식과, `DETERMINISTIC`(같은 입력에 늘 같은 값을 낸다는 선언)이 없는 사용자 함수는 거부된다.

```sql
CREATE INDEX ix_member_account_days ON member_account (SYSDATE - joined_at);

CREATE TABLE contact (
  contact_id NUMBER       NOT NULL,
  email      VARCHAR2(60) NOT NULL
);
INSERT INTO contact VALUES (1, 'Doyun.Kim@Example.com');
COMMIT;
CREATE OR REPLACE FUNCTION email_domain (p_email IN VARCHAR2) RETURN VARCHAR2
IS
BEGIN
  RETURN LOWER(SUBSTR(p_email, INSTR(p_email, '@') + 1));
END;
/
CREATE INDEX ix_contact_domain ON contact (email_domain(email));
```

**실행 결과**

```text
CREATE INDEX ix_member_account_days ON member_account (SYSDATE - joined_at)
                                                       *
ERROR at line 1:
ORA-01743: only pure functions can be indexed


CREATE INDEX ix_contact_domain ON contact (email_domain(email))
                                           *
ERROR at line 1:
ORA-30553: The function is not deterministic
```

### 3. 함수 본문을 바꾸면 — 인덱스는 VALID인데 결과가 틀린다

`DETERMINISTIC`을 붙여 인덱스를 만든 뒤, 함수가 대문자를 돌려주도록 본문만 바꾼다. 그리고 행을 하나 더 넣는다.

```sql
CREATE OR REPLACE FUNCTION email_domain (p_email IN VARCHAR2) RETURN VARCHAR2
DETERMINISTIC
IS
BEGIN
  RETURN LOWER(SUBSTR(p_email, INSTR(p_email, '@') + 1));
END;
/
CREATE INDEX ix_contact_domain ON contact (email_domain(email));

CREATE OR REPLACE FUNCTION email_domain (p_email IN VARCHAR2) RETURN VARCHAR2
DETERMINISTIC
IS
BEGIN
  RETURN UPPER(SUBSTR(p_email, INSTR(p_email, '@') + 1));
END;
/
SELECT index_name, status, funcidx_status FROM user_indexes
 WHERE index_name = 'IX_CONTACT_DOMAIN';
INSERT INTO contact VALUES (2, 'seojun@example.com');
COMMIT;
```

**실행 결과**

```text
INDEX_NAME                     STATUS   FUNCIDX_STATUS
------------------------------ -------- --------------
IX_CONTACT_DOMAIN              VALID    ENABLED

1 row selected.


1 row created.
```

상태는 그대로이고 `INSERT`도 성공한다. 이제 두 행 모두 새 함수로는 `EXAMPLE.COM`이다. 같은 조건을 그대로 한 번, 테이블을 전부 읽게 하는 힌트를 붙여 한 번 조회한다.

```sql
SELECT contact_id FROM contact WHERE email_domain(email) = 'EXAMPLE.COM';
SELECT /*+ FULL(c) */ contact_id FROM contact c
 WHERE email_domain(email) = 'EXAMPLE.COM' ORDER BY contact_id;
```

**실행 결과**

```text
CONTACT_ID
----------
         2

1 row selected.


CONTACT_ID
----------
         1
         2

2 rows selected.
```

첫 조회에서 1번 행이 빠졌다. 1번 행의 키는 함수를 바꾸기 전에 계산한 `example.com`으로 인덱스에 남아 있기 때문이다. 오류도 경고도 없다. 인덱스를 다시 만들면 두 조회가 같아진다.

```sql
ALTER INDEX ix_contact_domain REBUILD;
SELECT contact_id FROM contact WHERE email_domain(email) = 'EXAMPLE.COM';
```

**실행 결과**

```text
CONTACT_ID
----------
         1
         2

2 rows selected.
```

함수를 아예 지우면 그때는 상태가 바뀌고 DML이 막힌다.

```sql
DROP FUNCTION email_domain;
SELECT index_name, status, funcidx_status FROM user_indexes
 WHERE index_name = 'IX_CONTACT_DOMAIN';
INSERT INTO contact VALUES (3, 'jiwoo@example.com');
```

**실행 결과**

```text
INDEX_NAME                     STATUS   FUNCIDX_STATUS
------------------------------ -------- --------------
IX_CONTACT_DOMAIN              VALID    DISABLED

1 row selected.

INSERT INTO contact VALUES (3, 'jiwoo@example.com')
*
ERROR at line 1:
ORA-30554: function-based index BLOGDEMO.IX_CONTACT_DOMAIN is disabled
```

이때도 `STATUS`는 `VALID`다. 함수 기반 인덱스의 상태는 `FUNCIDX_STATUS`에서 본다.

### 4. 비트맵 — 값의 가짓수에 따라 크기가 뒤집힌다

같은 컬럼에 B-Tree와 비트맵을 차례로 만들어 리프 블록 수를 비교한다. 먼저 값이 5가지인 `grade`다.

```sql
CREATE INDEX ix_member_account_grade ON member_account (grade);
SELECT index_name, index_type, leaf_blocks, distinct_keys FROM user_indexes
 WHERE index_name = 'IX_MEMBER_ACCOUNT_GRADE';
DROP INDEX ix_member_account_grade;
CREATE BITMAP INDEX bx_member_account_grade ON member_account (grade);
SELECT index_name, index_type, leaf_blocks, distinct_keys FROM user_indexes
 WHERE index_name = 'BX_MEMBER_ACCOUNT_GRADE';
```

**실행 결과**

```text
INDEX_NAME                     INDEX_TYPE             LEAF_BLOCKS DISTINCT_KEYS
------------------------------ ---------------------- ----------- -------------
IX_MEMBER_ACCOUNT_GRADE        NORMAL                         235             5

1 row selected.


INDEX_NAME                     INDEX_TYPE             LEAF_BLOCKS DISTINCT_KEYS
------------------------------ ---------------------- ----------- -------------
BX_MEMBER_ACCOUNT_GRADE        BITMAP                          13             5

1 row selected.
```

235블록이 13블록이 됐다. 값이 전부 다른 `email`에서는 반대다.

```sql
SELECT index_name, index_type, leaf_blocks, distinct_keys FROM user_indexes
 WHERE index_name = 'IX_MEMBER_ACCOUNT_EMAIL';
DROP INDEX ix_member_account_email;
CREATE BITMAP INDEX bx_member_account_email ON member_account (email);
SELECT index_name, index_type, leaf_blocks, distinct_keys FROM user_indexes
 WHERE index_name = 'BX_MEMBER_ACCOUNT_EMAIL';
DROP INDEX bx_member_account_email;
```

**실행 결과**

```text
INDEX_NAME                     INDEX_TYPE             LEAF_BLOCKS DISTINCT_KEYS
------------------------------ ---------------------- ----------- -------------
IX_MEMBER_ACCOUNT_EMAIL        NORMAL                         459        100000

1 row selected.


INDEX_NAME                     INDEX_TYPE             LEAF_BLOCKS DISTINCT_KEYS
------------------------------ ---------------------- ----------- -------------
BX_MEMBER_ACCOUNT_EMAIL        BITMAP                         585        100000

1 row selected.
```

키마다 비트맵을 하나씩 두므로, 키가 100,000가지면 비트맵도 100,000개다. 이 경우에는 비트맵 쪽이 더 컸다.

비트맵 인덱스가 둘이면 조건 두 개를 인덱스 안에서 겹쳐 본다.

```sql
CREATE BITMAP INDEX bx_member_account_region ON member_account (region);
EXPLAIN PLAN FOR
SELECT COUNT(*) FROM member_account WHERE grade = 'VIP' AND region = 'JEJU';
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +PREDICATE'));
```

**실행 결과**

```text
PLAN_LINE
------------------------------------------------------------------------------------------------
Plan hash value: 236952894

-----------------------------------------------------------------
| Id  | Operation                    | Name                     |
-----------------------------------------------------------------
|   0 | SELECT STATEMENT             |                          |
|   1 |  SORT AGGREGATE              |                          |
|   2 |   BITMAP CONVERSION COUNT    |                          |
|   3 |    BITMAP AND                |                          |
|*  4 |     BITMAP INDEX SINGLE VALUE| BX_MEMBER_ACCOUNT_GRADE  |
|*  5 |     BITMAP INDEX SINGLE VALUE| BX_MEMBER_ACCOUNT_REGION |
-----------------------------------------------------------------

Predicate Information (identified by operation id):
---------------------------------------------------

   4 - access("GRADE"='VIP')
   5 - access("REGION"='JEJU')
```

테이블은 읽지 않는다. 두 비트맵을 AND 한 뒤 켜진 비트를 세어 답을 낸다. 실제로 돌리면 5,000이 나온다.

비트맵과 함께 쓸 수 없는 선택지도 확인했다.

```sql
CREATE UNIQUE BITMAP INDEX bx_member_account_u ON member_account (joined_at);
CREATE BITMAP INDEX bx_member_account_rev ON member_account (joined_at) REVERSE;
CREATE BITMAP INDEX bx_member_account_cmp ON member_account (joined_at) COMPRESS;
```

**실행 결과**

```text
CREATE UNIQUE BITMAP INDEX bx_member_account_u ON member_account (joined_at)
              *
ERROR at line 1:
ORA-00968: missing INDEX keyword


CREATE BITMAP INDEX bx_member_account_rev ON member_account (joined_at) REVERSE
                                                                              *
ERROR at line 1:
ORA-28605: bitmap indexes cannot be reversed


CREATE BITMAP INDEX bx_member_account_cmp ON member_account (joined_at) COMPRESS
                                                                        *
ERROR at line 1:
ORA-02158: invalid CREATE INDEX option
```

### 5. 리버스 키 — 범위 조건에서는 쓰이지 않는다

```sql
CREATE TABLE order_log (
  order_id NUMBER       NOT NULL,
  note     VARCHAR2(10) NOT NULL
);
INSERT INTO order_log SELECT LEVEL, 'N' || LEVEL FROM dual CONNECT BY LEVEL <= 100000;
COMMIT;
CREATE UNIQUE INDEX ux_order_log_id ON order_log (order_id) REVERSE;
EXEC DBMS_STATS.GATHER_TABLE_STATS(USER, 'ORDER_LOG')
EXPLAIN PLAN FOR SELECT note FROM order_log WHERE order_id BETWEEN 500 AND 510;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +PREDICATE'));
```

**실행 결과**

```text
PLAN_LINE
------------------------------------------------------------------------------------------------
Plan hash value: 3443447561

---------------------------------------
| Id  | Operation         | Name      |
---------------------------------------
|   0 | SELECT STATEMENT  |           |
|*  1 |  TABLE ACCESS FULL| ORDER_LOG |
---------------------------------------

Predicate Information (identified by operation id):
---------------------------------------------------

   1 - filter("ORDER_ID"<=510 AND "ORDER_ID">=500)
```

11건을 찾는데 테이블을 전부 읽는다. `order_id = 500` 같은 등치 조건은 `INDEX UNIQUE SCAN`으로 풀렸다. `INDEX` 힌트로 이 인덱스를 지정해도 범위 조건에서는 `INDEX FULL SCAN`에 `filter`가 붙었다. 인덱스 전체를 읽으며 하나씩 걸러낸다는 뜻이다. 원래 순서로 다시 만들면 달라진다.

```sql
ALTER INDEX ux_order_log_id REBUILD NOREVERSE;
EXPLAIN PLAN FOR SELECT note FROM order_log WHERE order_id BETWEEN 500 AND 510;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +PREDICATE'));
```

**실행 결과**

```text
PLAN_LINE
------------------------------------------------------------------------------------------------
Plan hash value: 1080704591

---------------------------------------------------------------
| Id  | Operation                           | Name            |
---------------------------------------------------------------
|   0 | SELECT STATEMENT                    |                 |
|   1 |  TABLE ACCESS BY INDEX ROWID BATCHED| ORDER_LOG       |
|*  2 |   INDEX RANGE SCAN                  | UX_ORDER_LOG_ID |
---------------------------------------------------------------

Predicate Information (identified by operation id):
---------------------------------------------------

   2 - access("ORDER_ID">=500 AND "ORDER_ID"<=510)
```

`INDEX_TYPE`은 리버스일 때 `NORMAL/REV`, 되돌린 뒤 `NORMAL`이었다.

### 6. 내림차순 — 사전에는 함수 기반으로 기록된다

지역은 오름차순, 가입일은 내림차순으로 정렬하는 조회다. 두 컬럼 모두 오름차순인 인덱스 `(region, joined_at)`만 있을 때는 계획에 `SORT ORDER BY`가 들어갔다. 둘째 컬럼만 `DESC`로 만든다.

```sql
CREATE INDEX ix_member_account_reg_desc ON member_account (region, joined_at DESC);
SELECT index_name, index_type FROM user_indexes
 WHERE index_name = 'IX_MEMBER_ACCOUNT_REG_DESC';
SELECT column_position AS pos, column_name, descend FROM user_ind_columns
 WHERE index_name = 'IX_MEMBER_ACCOUNT_REG_DESC' ORDER BY column_position;
```

**실행 결과**

```text
INDEX_NAME                     INDEX_TYPE
------------------------------ ----------------------
IX_MEMBER_ACCOUNT_REG_DESC     FUNCTION-BASED NORMAL

1 row selected.


       POS COLUMN_NAME    DESCEND
---------- -------------- -------
         1 REGION         ASC
         2 SYS_NC00007$   DESC

2 rows selected.
```

함수를 쓴 적이 없는데 `FUNCTION-BASED NORMAL`이다. 둘째 키 컬럼의 이름도 `JOINED_AT`이 아니라 엔진이 붙인 `SYS_NC00007$`다. 원래 컬럼은 `USER_IND_EXPRESSIONS`에 `"JOINED_AT"`으로 기록돼 있다.

```sql
EXPLAIN PLAN FOR
SELECT region, joined_at FROM member_account
 WHERE region IN ('JEJU', 'SEOUL')
 ORDER BY region, joined_at DESC;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +PREDICATE'));
```

**실행 결과**

```text
PLAN_LINE
------------------------------------------------------------------------------------------------
Plan hash value: 1506587273

--------------------------------------------------------
| Id  | Operation         | Name                       |
--------------------------------------------------------
|   0 | SELECT STATEMENT  |                            |
|   1 |  INLIST ITERATOR  |                            |
|*  2 |   INDEX RANGE SCAN| IX_MEMBER_ACCOUNT_REG_DESC |
--------------------------------------------------------

Predicate Information (identified by operation id):
---------------------------------------------------

   2 - access("REGION"='JEJU' OR "REGION"='SEOUL')
```

정렬 단계가 없다. 인덱스에 저장된 순서가 `ORDER BY`와 같기 때문이다.

## 다른 환경에서는

같은 주제를 [Tibero 7에서 다룬 글](../../tibero/2026-09-28-tibero7-index-types/index.md)과 나란히 둔다. **Oracle 쪽은 이 글에서 19.3으로 직접 돌린 결과이고, Tibero 쪽은 7.2.6 매뉴얼에 적힌 내용이다.** Tibero 쪽은 실행으로 확인한 값이 아니다.

| 항목 | Oracle 19c (19.3, 실행) | Tibero 7 (7.2.6 매뉴얼) |
|---|---|---|
| 같은 키로 인덱스를 또 만든다 | `ORA-01408` | `TBR-7124` |
| 값이 변하는 식을 키로 쓴다 | `ORA-01743` | `TBR-8082` |
| `DETERMINISTIC` 없는 사용자 함수 | `ORA-30553` | `TBR-8082` |
| `BITMAP`에 `COMPRESS` | `ORA-02158` | `TBR-7013` |
| 키에 쓴 함수의 본문을 바꾼다 | 상태 변화 없음, 옛 키가 남는다 | 인덱스가 `UNUSABLE`이 된다고 적는다 |
| 키에 쓴 함수를 지운다 | `FUNCIDX_STATUS`가 `DISABLED`, DML은 `ORA-30554` | 인덱스가 `UNUSABLE`이 된다고 적는다 |
| 키 컬럼을 보는 사전 뷰 | `USER_IND_COLUMNS` | `USER_IDX_COLUMNS` |
| `INDEX_TYPE`에서 리버스·비트맵 구분 | `NORMAL/REV`, `BITMAP` | 설명에 적힌 값은 `NORMAL`·`FUNCTION-BASED`·`LOB` |

옮길 때 걸리는 것은 오류 코드를 잡는 코드와 사전 뷰 이름(`_IND_`와 `_IDX_`)이다. 함수가 바뀐 뒤의 동작은 Tibero에서 실행으로 확인하기 전에는 같다고도 다르다고도 단정할 수 없다.

## 실무에서 주의할 점

- **인덱스 키로 쓰는 함수를 고칠 때는 인덱스를 다시 만드는 단계를 배포에 넣는다.** 본문만 바꾸면 상태가 `VALID`·`ENABLED`로 남아 점검 쿼리에 걸리지 않고, 조회 결과만 조용히 틀린다. 배포 전에 `USER_IND_EXPRESSIONS`에서 그 함수를 쓰는 인덱스를 찾는다. Administrator's Guide는 함수 본문을 고치는 동안 `ALTER INDEX … DISABLE`로 인덱스를 꺼 두는 방법을 적는다.
- **`DETERMINISTIC`은 엔진이 검증한 사실이 아니라 작성자의 선언이다.** 실습에서 본문을 바꾼 함수도 선언은 그대로였고 Oracle은 받아들였다. 날짜나 세션 값을 읽는 함수에는 붙이지 않는다.
- **비트맵 인덱스는 동시에 변경이 많은 테이블에 두지 않는다.** SQL Language Reference는 비트맵 인덱스가 동시 트랜잭션이 적은 응용에 가장 맞다고 적는다. 값의 가짓수가 많은 컬럼에서는 크기 이점도 없었다(459블록 대 585블록).
- **리버스 키 인덱스를 만들기 전에 그 컬럼의 범위 조회가 있는지 확인한다.** `BETWEEN`·부등호 조건은 전체 읽기로 바뀐다. 힌트로도 범위 탐색은 되지 않았다.
- **내림차순 인덱스를 찾을 때는 `USER_IND_COLUMNS`의 컬럼 이름으로 검색하지 않는다.** `SYS_NC…$`로 기록되므로 `JOINED_AT`으로 찾으면 빠진다. `USER_IND_EXPRESSIONS`를 함께 본다.
- **여러 컬럼 유일 인덱스는 일부만 `NULL`인 행의 중복을 막는다.** 전부 `NULL`인 행만 여러 개 들어간다. 선택 입력 컬럼을 묶어 유일 조건을 걸 때 이 차이를 먼저 정한다.

## 정리

- 기본은 B-Tree이고, `UNIQUE`는 키 값을, 함수 기반과 `DESC`는 키를 만드는 방법을, `REVERSE`와 `BITMAP`은 저장 방식을 바꾼다.
- 함수 기반 인덱스는 함수 본문이 바뀌어도 `VALID`로 남는다. 이미 저장된 키는 다시 계산되지 않아 조회에서 행이 빠졌고, `REBUILD` 뒤에 바로잡혔다.
- 비트맵은 값이 5가지인 컬럼에서 235블록을 13블록으로 줄였고, 값이 전부 다른 컬럼에서는 B-Tree보다 컸다.
- 리버스 키 인덱스는 등치 조건에만 쓰였다.
- 내림차순 인덱스는 사전에 `FUNCTION-BASED NORMAL`로 기록되고, 방향이 섞인 `ORDER BY`에서 정렬 단계를 없앴다.

## 참고 자료

- [Oracle Database 19c Concepts — Indexes and Index-Organized Tables](https://docs.oracle.com/en/database/oracle/oracle-database/19/cncpt/indexes-and-index-organized-tables.html) — 인덱스 종류의 분류, 키가 모두 `NULL`인 행을 인덱스에 넣지 않는다는 설명, 리버스 키·비트맵·함수 기반 인덱스 개요
- [Oracle Database 19c SQL Language Reference — CREATE INDEX](https://docs.oracle.com/en/database/oracle/oracle-database/19/sqlrf/CREATE-INDEX.html) — `UNIQUE`·`BITMAP`·`ASC | DESC`·`REVERSE`, 함수 기반 인덱스의 제약과 함수가 무효가 되거나 지워졌을 때의 `DISABLED`
- [Oracle Database 19c Administrator's Guide — Managing Indexes](https://docs.oracle.com/en/database/oracle/oracle-database/19/admin/managing-indexes.html) — 함수 기반 인덱스 만들기(21.3.7)의 `ALTER INDEX … ENABLE`·`DISABLE`
- [Oracle Database 19c Reference — ALL_INDEXES](https://docs.oracle.com/en/database/oracle/oracle-database/19/refrn/ALL_INDEXES.html) — `INDEX_TYPE`·`FUNCIDX_STATUS`·`VISIBILITY` 컬럼
