-- Oracle 19c 인덱스 종류
WHENEVER SQLERROR CONTINUE
SET ECHO ON
SET TAB OFF
SET LINESIZE 100
SET PAGESIZE 100
SET LONG 80
SET NULL (null)
SET FEEDBACK ON
COLUMN banner FORMAT A72
COLUMN index_name FORMAT A30
COLUMN index_type FORMAT A22
COLUMN uniqueness FORMAT A10
COLUMN status FORMAT A8
COLUMN funcidx_status FORMAT A14
COLUMN visibility FORMAT A10
COLUMN column_name FORMAT A14
COLUMN descend FORMAT A7
COLUMN column_expression FORMAT A30
COLUMN email FORMAT A24
COLUMN grade FORMAT A8
COLUMN region FORMAT A8
COLUMN joined_at FORMAT A10
COLUMN code FORMAT A8
COLUMN note FORMAT A10
COLUMN plan_line FORMAT A96

SELECT banner FROM v$version WHERE banner LIKE 'Oracle%';

PROMPT [0] 예제 데이터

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
SELECT member_id, email, grade, region, TO_CHAR(joined_at, 'YYYY-MM-DD') AS joined_at
  FROM member_account WHERE member_id <= 3 ORDER BY member_id;
SELECT COUNT(*) AS row_count, COUNT(DISTINCT grade) AS grades,
       COUNT(DISTINCT region) AS regions, COUNT(DISTINCT joined_at) AS join_days
  FROM member_account;

PROMPT [1] UNIQUE

-- 1-A 기본 키 제약이 만든 인덱스
SELECT index_name, index_type, uniqueness
  FROM user_indexes WHERE table_name = 'MEMBER_ACCOUNT';

-- 1-B 같은 컬럼 목록으로 하나 더
CREATE UNIQUE INDEX ux_member_account_dup ON member_account (member_id);

-- 1-C 중복 키
INSERT INTO member_account
VALUES (1, 'dup@example.com', 'VIP', 'SEOUL', DATE '2026-01-01');

-- 1-D 유일 인덱스와 NULL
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
COMMIT;
SELECT coupon_id, owner_id, code FROM coupon ORDER BY coupon_id;

PROMPT [2] 함수 기반 인덱스

-- 2-A 컬럼 인덱스만 있을 때
CREATE INDEX ix_member_account_email ON member_account (email);
EXPLAIN PLAN FOR
SELECT member_id FROM member_account WHERE UPPER(email) = 'USER777@EXAMPLE.COM';
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +PREDICATE'));

-- 2-B 식으로 키를 만든 뒤
CREATE INDEX ix_member_account_upper_email ON member_account (UPPER(email));
EXPLAIN PLAN FOR
SELECT member_id FROM member_account WHERE UPPER(email) = 'USER777@EXAMPLE.COM';
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +PREDICATE'));
SELECT index_name, index_type FROM user_indexes
 WHERE index_name = 'IX_MEMBER_ACCOUNT_UPPER_EMAIL';
SELECT index_name, column_expression FROM user_ind_expressions
 WHERE index_name = 'IX_MEMBER_ACCOUNT_UPPER_EMAIL';

-- 2-C 값이 변하는 식
CREATE INDEX ix_member_account_days ON member_account (SYSDATE - joined_at);

-- 2-D 사용자 함수: DETERMINISTIC 이 없을 때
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

-- 2-E DETERMINISTIC 을 붙인 뒤
CREATE OR REPLACE FUNCTION email_domain (p_email IN VARCHAR2) RETURN VARCHAR2
DETERMINISTIC
IS
BEGIN
  RETURN LOWER(SUBSTR(p_email, INSTR(p_email, '@') + 1));
END;
/
CREATE INDEX ix_contact_domain ON contact (email_domain(email));
SELECT index_name, status, funcidx_status FROM user_indexes
 WHERE index_name = 'IX_CONTACT_DOMAIN';

-- 2-F 키에 쓴 함수를 다시 만들면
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
SELECT contact_id FROM contact WHERE email_domain(email) = 'EXAMPLE.COM';
SELECT /*+ FULL(c) */ contact_id FROM contact c
 WHERE email_domain(email) = 'EXAMPLE.COM' ORDER BY contact_id;

-- 2-G REBUILD 로 고쳐지는가
ALTER INDEX ix_contact_domain REBUILD;
SELECT contact_id FROM contact WHERE email_domain(email) = 'EXAMPLE.COM';

-- 2-H 지우고 다시 만든 뒤
DROP INDEX ix_contact_domain;
CREATE INDEX ix_contact_domain ON contact (email_domain(email));
SELECT contact_id FROM contact WHERE email_domain(email) = 'EXAMPLE.COM';

-- 2-I 키에 쓴 함수를 지우면
DROP FUNCTION email_domain;
SELECT index_name, status, funcidx_status FROM user_indexes
 WHERE index_name = 'IX_CONTACT_DOMAIN';
INSERT INTO contact VALUES (3, 'jiwoo@example.com');
SELECT contact_id FROM contact ORDER BY contact_id;

PROMPT [3] 비트맵 인덱스

-- 3-A 값이 5가지인 컬럼: B-Tree 와 비트맵의 크기
CREATE INDEX ix_member_account_grade ON member_account (grade);
SELECT index_name, index_type, leaf_blocks, distinct_keys FROM user_indexes
 WHERE index_name = 'IX_MEMBER_ACCOUNT_GRADE';
DROP INDEX ix_member_account_grade;
CREATE BITMAP INDEX bx_member_account_grade ON member_account (grade);
SELECT index_name, index_type, leaf_blocks, distinct_keys FROM user_indexes
 WHERE index_name = 'BX_MEMBER_ACCOUNT_GRADE';

-- 3-B 값이 전부 다른 컬럼: B-Tree 와 비트맵의 크기
SELECT index_name, index_type, leaf_blocks, distinct_keys FROM user_indexes
 WHERE index_name = 'IX_MEMBER_ACCOUNT_EMAIL';
DROP INDEX ix_member_account_email;
CREATE BITMAP INDEX bx_member_account_email ON member_account (email);
SELECT index_name, index_type, leaf_blocks, distinct_keys FROM user_indexes
 WHERE index_name = 'BX_MEMBER_ACCOUNT_EMAIL';
DROP INDEX bx_member_account_email;

-- 3-C 비트맵 두 개를 겹쳐 쓰는 계획
CREATE BITMAP INDEX bx_member_account_region ON member_account (region);
EXPLAIN PLAN FOR
SELECT COUNT(*) FROM member_account WHERE grade = 'VIP' AND region = 'JEJU';
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +PREDICATE'));
SELECT COUNT(*) AS vip_jeju FROM member_account WHERE grade = 'VIP' AND region = 'JEJU';

-- 3-D 막히는 조합
CREATE UNIQUE BITMAP INDEX bx_member_account_u ON member_account (joined_at);
CREATE BITMAP INDEX bx_member_account_rev ON member_account (joined_at) REVERSE;
CREATE BITMAP INDEX bx_member_account_cmp ON member_account (joined_at) COMPRESS;

PROMPT [4] 리버스 키 인덱스

CREATE TABLE order_log (
  order_id NUMBER       NOT NULL,
  note     VARCHAR2(10) NOT NULL
);
INSERT INTO order_log SELECT LEVEL, 'N' || LEVEL FROM dual CONNECT BY LEVEL <= 100000;
COMMIT;
CREATE UNIQUE INDEX ux_order_log_id ON order_log (order_id) REVERSE;
EXEC DBMS_STATS.GATHER_TABLE_STATS(USER, 'ORDER_LOG')
SELECT index_name, index_type, uniqueness FROM user_indexes
 WHERE index_name = 'UX_ORDER_LOG_ID';

-- 4-A 등치 조건
EXPLAIN PLAN FOR SELECT note FROM order_log WHERE order_id = 500;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +PREDICATE'));

-- 4-B 범위 조건
EXPLAIN PLAN FOR SELECT note FROM order_log WHERE order_id BETWEEN 500 AND 510;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +PREDICATE'));

-- 4-C 힌트로 인덱스를 지정해도
EXPLAIN PLAN FOR
SELECT /*+ INDEX(order_log ux_order_log_id) */ note
  FROM order_log WHERE order_id BETWEEN 500 AND 510;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +PREDICATE'));

-- 4-D 원래 순서로 다시 만든 뒤
ALTER INDEX ux_order_log_id REBUILD NOREVERSE;
SELECT index_name, index_type FROM user_indexes WHERE index_name = 'UX_ORDER_LOG_ID';
EXPLAIN PLAN FOR SELECT note FROM order_log WHERE order_id BETWEEN 500 AND 510;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +PREDICATE'));

PROMPT [5] 내림차순 키

-- 5-A 두 컬럼 모두 오름차순인 인덱스
CREATE INDEX ix_member_account_reg_asc ON member_account (region, joined_at);
EXPLAIN PLAN FOR
SELECT region, joined_at FROM member_account
 WHERE region IN ('JEJU', 'SEOUL')
 ORDER BY region, joined_at DESC;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +PREDICATE'));
DROP INDEX ix_member_account_reg_asc;

-- 5-B 둘째 컬럼만 내림차순인 인덱스
CREATE INDEX ix_member_account_reg_desc ON member_account (region, joined_at DESC);
SELECT index_name, index_type FROM user_indexes
 WHERE index_name = 'IX_MEMBER_ACCOUNT_REG_DESC';
SELECT column_position AS pos, column_name, descend FROM user_ind_columns
 WHERE index_name = 'IX_MEMBER_ACCOUNT_REG_DESC' ORDER BY column_position;
SELECT column_position AS pos, column_expression FROM user_ind_expressions
 WHERE index_name = 'IX_MEMBER_ACCOUNT_REG_DESC';
EXPLAIN PLAN FOR
SELECT region, joined_at FROM member_account
 WHERE region IN ('JEJU', 'SEOUL')
 ORDER BY region, joined_at DESC;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +PREDICATE'));

PROMPT [6] INVISIBLE

ALTER INDEX ix_member_account_upper_email INVISIBLE;
SELECT index_name, status, visibility FROM user_indexes
 WHERE index_name = 'IX_MEMBER_ACCOUNT_UPPER_EMAIL';
EXPLAIN PLAN FOR
SELECT member_id FROM member_account WHERE UPPER(email) = 'USER777@EXAMPLE.COM';
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC'));
ALTER INDEX ix_member_account_upper_email VISIBLE;

PROMPT [정리]

DROP TABLE member_account PURGE;
DROP TABLE coupon PURGE;
DROP TABLE contact PURGE;
DROP TABLE order_log PURGE;
SELECT COUNT(*) AS tab_left FROM user_tables;
