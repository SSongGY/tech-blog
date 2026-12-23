-- Oracle 19c 파티션 테이블
WHENEVER SQLERROR CONTINUE
SET ECHO ON
SET TAB OFF
SET LINESIZE 100
SET PAGESIZE 100
SET LONG 60
SET NULL (null)
SET FEEDBACK ON
COLUMN banner FORMAT A72
COLUMN partition_name FORMAT A16
COLUMN subpartition_name FORMAT A20
COLUMN high_value FORMAT A44 TRUNCATED
COLUMN pos FORMAT 999
COLUMN part FORMAT A10
COLUMN region FORMAT A10
COLUMN index_name FORMAT A16
COLUMN status FORMAT A10
COLUMN orphaned FORMAT A8
COLUMN plan_line FORMAT A96

SELECT banner FROM v$version WHERE banner LIKE 'Oracle%';

PROMPT [1] RANGE

CREATE TABLE sale_range (
  sale_id NUMBER NOT NULL,
  sold_on DATE,
  amount  NUMBER NOT NULL
)
PARTITION BY RANGE (sold_on) (
  PARTITION p2026q1 VALUES LESS THAN (DATE '2026-04-01'),
  PARTITION p2026q2 VALUES LESS THAN (DATE '2026-07-01'),
  PARTITION p2026q3 VALUES LESS THAN (DATE '2026-10-01')
);
INSERT INTO sale_range VALUES (1, DATE '2026-02-10', 100);
INSERT INTO sale_range VALUES (2, DATE '2026-03-31', 200);
INSERT INTO sale_range VALUES (3, DATE '2026-04-01', 300);
INSERT INTO sale_range VALUES (4, DATE '2026-08-15', 400);

-- 1-A 마지막 경계와 같은 값, 그리고 NULL
INSERT INTO sale_range VALUES (5, DATE '2026-10-01', 500);
INSERT INTO sale_range VALUES (6, NULL, 600);

-- 1-B MAXVALUE 파티션을 더하고 다시 넣는다
ALTER TABLE sale_range ADD PARTITION pmax VALUES LESS THAN (MAXVALUE);
INSERT INTO sale_range VALUES (5, DATE '2026-10-01', 500);
INSERT INTO sale_range VALUES (6, NULL, 600);
COMMIT;
SELECT sale_id, TO_CHAR(sold_on, 'YYYY-MM-DD') AS sold_on
  FROM sale_range PARTITION (pmax) ORDER BY sale_id;

-- 1-C MAXVALUE 가 있으면 ADD 는 막히고 SPLIT 을 쓴다
ALTER TABLE sale_range ADD PARTITION p2026q4 VALUES LESS THAN (DATE '2027-01-01');
ALTER TABLE sale_range SPLIT PARTITION pmax AT (DATE '2027-01-01')
  INTO (PARTITION p2026q4, PARTITION pmax);
SELECT 'P2026Q4' AS part, sale_id FROM sale_range PARTITION (p2026q4)
UNION ALL
SELECT 'PMAX', sale_id FROM sale_range PARTITION (pmax);

-- 1-D 파티션 키를 바꾸는 UPDATE
UPDATE sale_range SET sold_on = DATE '2026-05-10' WHERE sale_id = 1;
ALTER TABLE sale_range ENABLE ROW MOVEMENT;
UPDATE sale_range SET sold_on = DATE '2026-05-10' WHERE sale_id = 1;
COMMIT;
SELECT sale_id FROM sale_range PARTITION (p2026q2) ORDER BY sale_id;

PROMPT [2] 프루닝

-- 2-A 키를 그대로 비교한다
EXPLAIN PLAN FOR
SELECT sale_id FROM sale_range
 WHERE sold_on >= DATE '2026-04-01' AND sold_on < DATE '2026-07-01';
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +PARTITION +PREDICATE'));

-- 2-B TO_CHAR 를 씌운다
EXPLAIN PLAN FOR
SELECT sale_id FROM sale_range WHERE TO_CHAR(sold_on, 'YYYYMM') = '202605';
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +PARTITION +PREDICATE'));

-- 2-C TRUNC 를 씌운다
EXPLAIN PLAN FOR
SELECT sale_id FROM sale_range WHERE TRUNC(sold_on) = DATE '2026-05-10';
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +PARTITION +PREDICATE'));

-- 2-D 월 단위로 TRUNC 를 씌운다
EXPLAIN PLAN FOR
SELECT sale_id FROM sale_range WHERE TRUNC(sold_on, 'MM') = DATE '2026-05-01';
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +PARTITION +PREDICATE'));

-- 2-E DATE 키를 TIMESTAMP 와 비교한다
EXPLAIN PLAN FOR
SELECT sale_id FROM sale_range WHERE sold_on = TIMESTAMP '2026-05-10 00:00:00';
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +PARTITION +PREDICATE'));

PROMPT [3] INTERVAL

CREATE TABLE sale_interval (
  sale_id NUMBER NOT NULL,
  sold_on DATE
)
PARTITION BY RANGE (sold_on)
INTERVAL (NUMTOYMINTERVAL(1, 'MONTH')) (
  PARTITION p202609 VALUES LESS THAN (DATE '2026-10-01')
);
INSERT INTO sale_interval VALUES (1, DATE '2026-10-05');
INSERT INTO sale_interval VALUES (2, DATE '2027-01-20');
COMMIT;
SELECT partition_position AS pos, partition_name, interval, high_value
  FROM user_tab_partitions
 WHERE table_name = 'SALE_INTERVAL' ORDER BY partition_position;

-- 3-A INTERVAL 테이블에 NULL 을 넣는다
INSERT INTO sale_interval VALUES (3, NULL);

-- 3-B 이름 대신 날짜로 파티션을 가리킨다
SELECT sale_id FROM sale_interval PARTITION FOR (DATE '2027-01-01');

PROMPT [4] LIST

CREATE TABLE store_list (
  store_id NUMBER NOT NULL,
  region   VARCHAR2(10)
)
PARTITION BY LIST (region) (
  PARTITION p_capital VALUES ('SEOUL', 'GYEONGGI'),
  PARTITION p_south   VALUES ('BUSAN', 'ULSAN')
);
INSERT INTO store_list VALUES (1, 'SEOUL');
INSERT INTO store_list VALUES (2, 'BUSAN');
INSERT INTO store_list VALUES (3, 'JEJU');
INSERT INTO store_list VALUES (4, NULL);

-- 4-A DEFAULT 파티션을 더한다
ALTER TABLE store_list ADD PARTITION p_etc VALUES (DEFAULT);
INSERT INTO store_list VALUES (3, 'JEJU');
INSERT INTO store_list VALUES (4, NULL);
COMMIT;
SELECT store_id, region FROM store_list PARTITION (p_etc) ORDER BY store_id;

-- 4-B 키 컬럼 두 개
CREATE TABLE store_list2 (
  store_id NUMBER NOT NULL,
  region   VARCHAR2(10),
  channel  VARCHAR2(10)
)
PARTITION BY LIST (region, channel) (
  PARTITION p_seoul_web VALUES (('SEOUL', 'WEB')),
  PARTITION p_etc       VALUES (DEFAULT)
);
INSERT INTO store_list2 VALUES (1, 'SEOUL', 'WEB');
INSERT INTO store_list2 VALUES (2, 'SEOUL', 'PHONE');
COMMIT;
SELECT store_id, region, channel FROM store_list2 PARTITION (p_seoul_web);

-- 4-C AUTOMATIC
CREATE TABLE store_auto (
  store_id NUMBER NOT NULL,
  region   VARCHAR2(10)
)
PARTITION BY LIST (region) AUTOMATIC (
  PARTITION p_seoul VALUES ('SEOUL')
);
INSERT INTO store_auto VALUES (1, 'SEOUL');
INSERT INTO store_auto VALUES (2, 'JEJU');
INSERT INTO store_auto VALUES (3, 'Jeju');
INSERT INTO store_auto VALUES (4, NULL);
COMMIT;
SELECT partition_position AS pos, partition_name, high_value
  FROM user_tab_partitions
 WHERE table_name = 'STORE_AUTO' ORDER BY partition_position;

PROMPT [5] HASH

CREATE TABLE member_hash3 (member_id NUMBER NOT NULL)
  PARTITION BY HASH (member_id) PARTITIONS 3;
CREATE TABLE member_hash4 (member_id NUMBER NOT NULL)
  PARTITION BY HASH (member_id) PARTITIONS 4;
CREATE TABLE member_hash5 (member_id NUMBER NOT NULL)
  PARTITION BY HASH (member_id) PARTITIONS 5;
CREATE TABLE member_hash8 (member_id NUMBER NOT NULL)
  PARTITION BY HASH (member_id) PARTITIONS 8;
INSERT INTO member_hash3 SELECT LEVEL FROM dual CONNECT BY LEVEL <= 1000;
INSERT INTO member_hash4 SELECT LEVEL FROM dual CONNECT BY LEVEL <= 1000;
INSERT INTO member_hash5 SELECT LEVEL FROM dual CONNECT BY LEVEL <= 1000;
INSERT INTO member_hash8 SELECT LEVEL FROM dual CONNECT BY LEVEL <= 1000;
COMMIT;
EXEC DBMS_STATS.GATHER_TABLE_STATS(USER, 'MEMBER_HASH3')
EXEC DBMS_STATS.GATHER_TABLE_STATS(USER, 'MEMBER_HASH4')
EXEC DBMS_STATS.GATHER_TABLE_STATS(USER, 'MEMBER_HASH5')
EXEC DBMS_STATS.GATHER_TABLE_STATS(USER, 'MEMBER_HASH8')

-- 5-A 파티션 개수별 행 수
SELECT partition_position AS pos,
       MAX(CASE table_name WHEN 'MEMBER_HASH3' THEN num_rows END) AS hash3,
       MAX(CASE table_name WHEN 'MEMBER_HASH4' THEN num_rows END) AS hash4,
       MAX(CASE table_name WHEN 'MEMBER_HASH5' THEN num_rows END) AS hash5,
       MAX(CASE table_name WHEN 'MEMBER_HASH8' THEN num_rows END) AS hash8
  FROM user_tab_partitions
 WHERE table_name LIKE 'MEMBER_HASH%'
 GROUP BY partition_position ORDER BY partition_position;

-- 5-B 등치 조건과 범위 조건
EXPLAIN PLAN FOR SELECT member_id FROM member_hash4 WHERE member_id = 77;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +PARTITION'));
EXPLAIN PLAN FOR SELECT member_id FROM member_hash4 WHERE member_id BETWEEN 77 AND 78;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +PARTITION'));

PROMPT [6] 복합

CREATE TABLE order_comp (
  order_id   NUMBER NOT NULL,
  ordered_on DATE NOT NULL,
  channel    VARCHAR2(10)
)
PARTITION BY RANGE (ordered_on)
SUBPARTITION BY LIST (channel)
SUBPARTITION TEMPLATE (
  SUBPARTITION s_web   VALUES ('WEB'),
  SUBPARTITION s_store VALUES ('STORE'),
  SUBPARTITION s_etc   VALUES (DEFAULT)
) (
  PARTITION p2026h1 VALUES LESS THAN (DATE '2026-07-01'),
  PARTITION p2026h2 VALUES LESS THAN (DATE '2027-01-01')
);
INSERT INTO order_comp VALUES (1, DATE '2026-03-02', 'WEB');
INSERT INTO order_comp VALUES (2, DATE '2026-08-11', 'PHONE');
COMMIT;
SELECT partition_name, subpartition_name
  FROM user_tab_subpartitions WHERE table_name = 'ORDER_COMP'
 ORDER BY partition_name, subpartition_position;
SELECT order_id, channel FROM order_comp SUBPARTITION (p2026h2_s_etc);

-- 6-A 채널 조건만 준다
EXPLAIN PLAN FOR SELECT order_id FROM order_comp WHERE channel = 'WEB';
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +PARTITION'));

PROMPT [7] DROP PARTITION 과 글로벌 인덱스

CREATE TABLE sale_drop (
  sale_id NUMBER NOT NULL,
  sold_on DATE NOT NULL,
  CONSTRAINT pk_sale_drop PRIMARY KEY (sale_id)
)
PARTITION BY RANGE (sold_on) (
  PARTITION p1 VALUES LESS THAN (DATE '2026-02-01'),
  PARTITION p2 VALUES LESS THAN (DATE '2026-03-01'),
  PARTITION p3 VALUES LESS THAN (DATE '2026-04-01')
);
CREATE INDEX ix_sale_drop_sold_on ON sale_drop (sold_on) LOCAL;
INSERT INTO sale_drop
  SELECT LEVEL, DATE '2026-01-01' + MOD(LEVEL, 90) FROM dual CONNECT BY LEVEL <= 9000;
COMMIT;

-- 7-A UPDATE INDEXES 없이 지운다
ALTER TABLE sale_drop DROP PARTITION p1;
SELECT index_name, status, orphaned_entries AS orphaned
  FROM user_indexes WHERE index_name = 'PK_SALE_DROP';
SELECT partition_name, status
  FROM user_ind_partitions WHERE index_name = 'IX_SALE_DROP_SOLD_ON'
 ORDER BY partition_position;
INSERT INTO sale_drop VALUES (9001, DATE '2026-03-05');

-- 7-B 다시 만든 뒤 UPDATE INDEXES 를 붙여 지운다
ALTER INDEX pk_sale_drop REBUILD;
ALTER TABLE sale_drop DROP PARTITION p2 UPDATE INDEXES;
SELECT index_name, status, orphaned_entries AS orphaned
  FROM user_indexes WHERE index_name = 'PK_SALE_DROP';
INSERT INTO sale_drop VALUES (9001, DATE '2026-03-05');
COMMIT;

-- 7-C 남은 항목을 직접 치운다
ALTER INDEX pk_sale_drop COALESCE CLEANUP;
SELECT index_name, status, orphaned_entries AS orphaned
  FROM user_indexes WHERE index_name = 'PK_SALE_DROP';

PROMPT 정리

DROP TABLE sale_range PURGE;
DROP TABLE sale_interval PURGE;
DROP TABLE store_list PURGE;
DROP TABLE store_list2 PURGE;
DROP TABLE store_auto PURGE;
DROP TABLE member_hash3 PURGE;
DROP TABLE member_hash4 PURGE;
DROP TABLE member_hash5 PURGE;
DROP TABLE member_hash8 PURGE;
DROP TABLE order_comp PURGE;
DROP TABLE sale_drop PURGE;
SELECT COUNT(*) AS tab_left FROM user_tables;
EXIT
