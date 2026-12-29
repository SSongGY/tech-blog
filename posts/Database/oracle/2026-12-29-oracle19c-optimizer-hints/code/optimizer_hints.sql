-- Oracle 19c 옵티마이저 힌트 — 문법과 적용 확인
WHENEVER SQLERROR CONTINUE
SET ECHO ON
SET TAB OFF
SET LINESIZE 100
SET PAGESIZE 100
SET FEEDBACK ON
COLUMN banner FORMAT A72
COLUMN plan_line FORMAT A96
COLUMN index_name FORMAT A26
COLUMN column_name FORMAT A14

SELECT banner FROM v$version WHERE banner LIKE 'Oracle%';

PROMPT [0] 예제 데이터

CREATE TABLE customer (
  customer_id NUMBER       NOT NULL,
  region      VARCHAR2(10) NOT NULL,
  CONSTRAINT pk_customer PRIMARY KEY (customer_id)
);
CREATE TABLE purchase (
  purchase_id NUMBER       NOT NULL,
  customer_id NUMBER       NOT NULL,
  status      VARCHAR2(10) NOT NULL,
  memo        VARCHAR2(10),
  CONSTRAINT pk_purchase PRIMARY KEY (purchase_id)
);
INSERT INTO customer
SELECT LEVEL, DECODE(MOD(LEVEL, 4), 0, 'SEOUL', 1, 'BUSAN', 2, 'DAEGU', 'JEJU')
  FROM dual CONNECT BY LEVEL <= 1000;
INSERT INTO purchase
SELECT LEVEL, MOD(LEVEL, 1000) + 1, DECODE(MOD(LEVEL, 10), 0, 'CANCEL', 'DONE'), 'M' || LEVEL
  FROM dual CONNECT BY LEVEL <= 50000;
COMMIT;
CREATE INDEX ix_purchase_customer ON purchase (customer_id);
CREATE INDEX ix_purchase_status ON purchase (status);
CREATE INDEX ix_purchase_memo ON purchase (memo);
EXEC DBMS_STATS.GATHER_TABLE_STATS(USER, 'CUSTOMER')
EXEC DBMS_STATS.GATHER_TABLE_STATS(USER, 'PURCHASE')
SELECT index_name, column_name FROM user_ind_columns ORDER BY index_name;

PROMPT [1] 기준과 적용된 힌트

-- 1-A 힌트 없음
EXPLAIN PLAN FOR
SELECT memo FROM purchase p WHERE customer_id = 77;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));

-- 1-B FULL(p)
EXPLAIN PLAN FOR
SELECT /*+ FULL(p) */ memo FROM purchase p WHERE customer_id = 77;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));

-- 1-C 형식을 TYPICAL 로 두면
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'TYPICAL'));

PROMPT [2] 이름과 자리

-- 2-A 별칭 대신 테이블 이름
EXPLAIN PLAN FOR
SELECT /*+ FULL(purchase) */ memo FROM purchase p WHERE customer_id = 77;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));

-- 2-B 스키마 이름을 붙임
EXPLAIN PLAN FOR
SELECT /*+ FULL(blogdemo.purchase) */ memo FROM blogdemo.purchase WHERE customer_id = 77;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));

-- 2-C 별표와 + 사이에 공백
EXPLAIN PLAN FOR
SELECT /* +FULL(p) */ memo FROM purchase p WHERE customer_id = 77;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));

-- 2-D SELECT 바로 뒤가 아닌 자리
EXPLAIN PLAN FOR
SELECT memo /*+ FULL(p) */ FROM purchase p WHERE customer_id = 77;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));

-- 2-E 힌트 주석이 둘
EXPLAIN PLAN FOR
SELECT /*+ NO_PARALLEL(p) */ /*+ FULL(p) */ memo FROM purchase p WHERE customer_id = 77;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));

PROMPT [3] 잘못 쓴 힌트가 같은 주석의 다른 힌트에 주는 영향

-- 3-A 없는 힌트 이름이 앞
EXPLAIN PLAN FOR
SELECT /*+ FUL(p) FULL(p) */ memo FROM purchase p WHERE customer_id = 77;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));

-- 3-B 없는 힌트 이름이 뒤
EXPLAIN PLAN FOR
SELECT /*+ FULL(p) FUL(p) */ memo FROM purchase p WHERE customer_id = 77;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));

-- 3-C 설명 글이 앞
EXPLAIN PLAN FOR
SELECT /*+ batch tuning FULL(p) */ memo FROM purchase p WHERE customer_id = 77;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));

-- 3-D 설명 글에 SQL 예약어가 있음
EXPLAIN PLAN FOR
SELECT /*+ batch for index tuning FULL(p) */ memo FROM purchase p WHERE customer_id = 77;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));

-- 3-E 괄호를 닫지 않은 힌트가 앞
EXPLAIN PLAN FOR
SELECT /*+ NO_PARALLEL(p FULL(p) */ memo FROM purchase p WHERE customer_id = 77;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));

-- 3-F 인자가 빠진 힌트가 앞
EXPLAIN PLAN FOR
SELECT /*+ INDEX() FULL(p) */ memo FROM purchase p WHERE customer_id = 77;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));

-- 3-G 힌트 사이에 쉼표
EXPLAIN PLAN FOR
SELECT /*+ NO_PARALLEL(p), FULL(p) */ memo FROM purchase p WHERE customer_id = 77;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));

-- 3-H 단어 하나가 앞 (batch)
EXPLAIN PLAN FOR
SELECT /*+ batch FULL(p) */ memo FROM purchase p WHERE customer_id = 77;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));

-- 3-I 단어 하나가 앞 (tuning)
EXPLAIN PLAN FOR
SELECT /*+ tuning FULL(p) */ memo FROM purchase p WHERE customer_id = 77;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));

-- 3-J 괄호 없는 FUL 이 앞
EXPLAIN PLAN FOR
SELECT /*+ FUL FULL(p) */ memo FROM purchase p WHERE customer_id = 77;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));

-- 3-K SQL 예약어 하나가 앞 (for)
EXPLAIN PLAN FOR
SELECT /*+ for FULL(p) */ memo FROM purchase p WHERE customer_id = 77;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));

-- 3-L 설명 글이 뒤
EXPLAIN PLAN FOR
SELECT /*+ FULL(p) batch tuning */ memo FROM purchase p WHERE customer_id = 77;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));

-- 3-M 설명 글을 별도 주석으로
EXPLAIN PLAN FOR
SELECT /*+ FULL(p) */ /* batch tuning */ memo FROM purchase p WHERE customer_id = 77;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));

PROMPT [4] 문법은 맞지만 쓰이지 않는 힌트

-- 4-A 같은 테이블에 FULL 과 INDEX
EXPLAIN PLAN FOR
SELECT /*+ FULL(p) INDEX(p ix_purchase_status) */ memo FROM purchase p WHERE customer_id = 77;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));

-- 4-B 없는 인덱스 이름
EXPLAIN PLAN FOR
SELECT /*+ INDEX(p ix_purchase_cust) */ memo FROM purchase p WHERE status = 'DONE';
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));

-- 4-C 조건과 상관없는 인덱스, 키가 NOT NULL
EXPLAIN PLAN FOR
SELECT /*+ INDEX(p ix_purchase_customer) */ memo FROM purchase p WHERE status = 'DONE';
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));

-- 4-D 조건과 상관없는 인덱스, 키가 NULL 허용
EXPLAIN PLAN FOR
SELECT /*+ INDEX(p ix_purchase_memo) */ memo FROM purchase p WHERE status = 'DONE';
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));

-- 4-E memo 를 NOT NULL 로 바꾸고 4-D 를 다시
ALTER TABLE purchase MODIFY memo NOT NULL;
EXPLAIN PLAN FOR
SELECT /*+ INDEX(p ix_purchase_memo) */ memo FROM purchase p WHERE status = 'DONE';
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));
ALTER TABLE purchase MODIFY memo NULL;

-- 4-F 같은 조건, 힌트 없음
EXPLAIN PLAN FOR
SELECT memo FROM purchase p WHERE status = 'DONE';
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));

PROMPT [5] 조인 힌트

-- 5-A 힌트 없음
EXPLAIN PLAN FOR
SELECT c.region, p.memo
  FROM customer c JOIN purchase p ON p.customer_id = c.customer_id
 WHERE p.status = 'CANCEL';
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));

-- 5-B 먼저 읽히는 테이블에 USE_NL
EXPLAIN PLAN FOR
SELECT /*+ USE_NL(c) */ c.region, p.memo
  FROM customer c JOIN purchase p ON p.customer_id = c.customer_id
 WHERE p.status = 'CANCEL';
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));

-- 5-C LEADING 으로 c 를 먼저 읽게 하고 USE_NL(c)
EXPLAIN PLAN FOR
SELECT /*+ LEADING(c) USE_NL(c) */ c.region, p.memo
  FROM customer c JOIN purchase p ON p.customer_id = c.customer_id
 WHERE p.status = 'CANCEL';
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));

-- 5-C 의 계획을 TYPICAL 과 HINT_REPORT_UNUSED 로
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'TYPICAL -ROWS -BYTES -COST -PREDICATE'));
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT_UNUSED'));

-- 5-D LEADING 으로 c 를 먼저 읽게 하고 USE_NL(p)
EXPLAIN PLAN FOR
SELECT /*+ LEADING(c) USE_NL(p) */ c.region, p.memo
  FROM customer c JOIN purchase p ON p.customer_id = c.customer_id
 WHERE p.status = 'CANCEL';
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));

-- 5-E 서로 다른 LEADING 둘
EXPLAIN PLAN FOR
SELECT /*+ LEADING(c) LEADING(p) */ c.region, p.memo
  FROM customer c JOIN purchase p ON p.customer_id = c.customer_id
 WHERE p.status = 'CANCEL';
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));

-- 5-F ORDERED 와 LEADING
EXPLAIN PLAN FOR
SELECT /*+ ORDERED LEADING(p) */ c.region, p.memo
  FROM customer c JOIN purchase p ON p.customer_id = c.customer_id
 WHERE p.status = 'CANCEL';
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));

PROMPT [6] 질의 블록

-- 6-A 바깥 SELECT 에 적은 힌트가 안쪽 테이블을 가리킴
EXPLAIN PLAN FOR
SELECT /*+ FULL(p) */ v.memo
  FROM (SELECT p.memo FROM purchase p WHERE p.customer_id = 77) v;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));

-- 6-B 뷰 이름을 앞에 붙임
EXPLAIN PLAN FOR
SELECT /*+ FULL(v.p) */ v.memo
  FROM (SELECT p.memo FROM purchase p WHERE p.customer_id = 77) v;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));

-- 6-C 안쪽 블록에 QB_NAME 으로 이름을 주고 바깥에서 가리킴
EXPLAIN PLAN FOR
SELECT /*+ FULL(@target p) */ v.memo
  FROM (SELECT /*+ QB_NAME(target) */ p.memo FROM purchase p WHERE p.customer_id = 77) v;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +ALIAS +HINT_REPORT'));

PROMPT [7] OPTIMIZER_IGNORE_HINTS

ALTER SESSION SET optimizer_ignore_hints = TRUE;
EXPLAIN PLAN FOR
SELECT /*+ FULL(p) */ memo FROM purchase p WHERE customer_id = 77;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +HINT_REPORT'));
ALTER SESSION SET optimizer_ignore_hints = FALSE;

PROMPT [8] 결과를 바꾸는 힌트

INSERT INTO customer VALUES (1, 'SEOUL');
INSERT /*+ IGNORE_ROW_ON_DUPKEY_INDEX(customer, pk_customer) */ INTO customer
VALUES (1, 'SEOUL');
INSERT /*+ IGNORE_ROW_ON_DUPKEY_INDEX(customer, pk_customr) */ INTO customer
VALUES (1, 'SEOUL');
ROLLBACK;

PROMPT [정리]

DROP TABLE purchase PURGE;
DROP TABLE customer PURGE;
SELECT COUNT(*) AS tab_left FROM user_tables;
