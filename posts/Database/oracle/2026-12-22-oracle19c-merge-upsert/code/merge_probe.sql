-- Oracle 19c — MERGE 문
--
-- 확인하려는 것은 다섯 가지다.
--   1. 기본형에서 어느 행이 넣기로, 어느 행이 갱신으로 가는가
--   2. 한쪽 절만 써도 되는가
--   3. UPDATE 에 WHERE 를 달면 걸러진 행이 어떻게 되는가
--   4. DELETE 는 어느 행을 지우는가 — UPDATE 의 WHERE 에 걸러진 행도 보는가
--   5. 같은 대상 행을 여러 번 맞히면 어떻게 되는가
--
-- 실행: sqlplus <사용자>/<비밀번호>@<접속문자열> @merge_probe.sql
--
-- 빈 스키마에서 돌린다. 마지막 정리 블록이 만든 것을 전부 지운다.

SET LINESIZE 160
SET PAGESIZE 1000
SET FEEDBACK ON
WHENEVER SQLERROR CONTINUE

PROMPT ================================================================
PROMPT 환경
PROMPT ================================================================
SET FEEDBACK OFF
COL banner FORMAT A64
SELECT banner FROM v$version WHERE banner LIKE 'Oracle%';

PROMPT
PROMPT ================================================================
PROMPT 표와 데이터
PROMPT ================================================================

CREATE TABLE stock_item (
    item_id  NUMBER(3)    NOT NULL,
    item_nm  VARCHAR2(20) NOT NULL,
    qty      NUMBER(5)    NOT NULL,
    state    VARCHAR2(10) DEFAULT '정상' NOT NULL,
    CONSTRAINT pk_stock_item PRIMARY KEY (item_id)
);

CREATE TABLE stock_feed (
    item_id NUMBER(3)    NOT NULL,
    item_nm VARCHAR2(20) NOT NULL,
    qty     NUMBER(5)    NOT NULL
);

-- 타깃: 1,2,3 이 있다
INSERT INTO stock_item (item_id, item_nm, qty) VALUES (1, '볼트', 10);
INSERT INTO stock_item (item_id, item_nm, qty) VALUES (2, '너트', 20);
INSERT INTO stock_item (item_id, item_nm, qty) VALUES (3, '와셔', 30);
-- 들어오는 자료: 2,3 은 겹치고 4 는 새것이다. 3 은 수량이 0 이다.
INSERT INTO stock_feed VALUES (2, '너트', 25);
INSERT INTO stock_feed VALUES (3, '와셔', 0);
INSERT INTO stock_feed VALUES (4, '핀',   40);
COMMIT;

SET FEEDBACK ON
COL item_nm FORMAT A10
COL state FORMAT A8
PROMPT -- 타깃
SELECT * FROM stock_item ORDER BY item_id;
PROMPT -- 들어오는 자료
SELECT * FROM stock_feed ORDER BY item_id;

PROMPT
PROMPT ================================================================
PROMPT [1] 기본형 — 맞으면 갱신, 안 맞으면 넣기
PROMPT ================================================================
MERGE INTO stock_item t
USING stock_feed s ON (t.item_id = s.item_id)
WHEN MATCHED THEN UPDATE SET t.qty = s.qty
WHEN NOT MATCHED THEN INSERT (item_id, item_nm, qty) VALUES (s.item_id, s.item_nm, s.qty);
SELECT * FROM stock_item ORDER BY item_id;
ROLLBACK;

PROMPT
PROMPT ================================================================
PROMPT [2] 한쪽 절만 쓰기
PROMPT ================================================================
PROMPT -- (2-1) WHEN MATCHED 만
MERGE INTO stock_item t
USING stock_feed s ON (t.item_id = s.item_id)
WHEN MATCHED THEN UPDATE SET t.qty = s.qty;
SELECT * FROM stock_item ORDER BY item_id;
ROLLBACK;

PROMPT -- (2-2) WHEN NOT MATCHED 만
MERGE INTO stock_item t
USING stock_feed s ON (t.item_id = s.item_id)
WHEN NOT MATCHED THEN INSERT (item_id, item_nm, qty) VALUES (s.item_id, s.item_nm, s.qty);
SELECT * FROM stock_item ORDER BY item_id;
ROLLBACK;

PROMPT
PROMPT ================================================================
PROMPT [3] UPDATE 에 WHERE 를 달면
PROMPT ================================================================
PROMPT -- 수량이 늘어나는 행만 갱신한다. 3번(0) 은 걸러진다
MERGE INTO stock_item t
USING stock_feed s ON (t.item_id = s.item_id)
WHEN MATCHED THEN UPDATE SET t.qty = s.qty WHERE s.qty > t.qty
WHEN NOT MATCHED THEN INSERT (item_id, item_nm, qty) VALUES (s.item_id, s.item_nm, s.qty);
SELECT * FROM stock_item ORDER BY item_id;
ROLLBACK;

PROMPT
PROMPT ================================================================
PROMPT [4] DELETE 는 어느 행을 보는가
PROMPT ================================================================
PROMPT -- (4-1) WHERE 없이: 갱신한 뒤 수량 0 인 행을 지운다
MERGE INTO stock_item t
USING stock_feed s ON (t.item_id = s.item_id)
WHEN MATCHED THEN UPDATE SET t.qty = s.qty DELETE WHERE t.qty = 0
WHEN NOT MATCHED THEN INSERT (item_id, item_nm, qty) VALUES (s.item_id, s.item_nm, s.qty);
SELECT * FROM stock_item ORDER BY item_id;
ROLLBACK;

PROMPT -- (4-2) UPDATE 의 WHERE 에 걸러진 행도 DELETE 판정을 받는가
MERGE INTO stock_item t
USING stock_feed s ON (t.item_id = s.item_id)
WHEN MATCHED THEN UPDATE SET t.qty = s.qty WHERE s.qty > t.qty DELETE WHERE t.qty = 0
WHEN NOT MATCHED THEN INSERT (item_id, item_nm, qty) VALUES (s.item_id, s.item_nm, s.qty);
SELECT * FROM stock_item ORDER BY item_id;
ROLLBACK;

PROMPT
PROMPT ================================================================
PROMPT [5] 막히는 것
PROMPT ================================================================
PROMPT -- (5-1) 같은 대상 행을 두 번 맞히면
INSERT INTO stock_feed VALUES (2, '너트', 99);
COMMIT;
MERGE INTO stock_item t
USING stock_feed s ON (t.item_id = s.item_id)
WHEN MATCHED THEN UPDATE SET t.qty = s.qty;
ROLLBACK;
DELETE FROM stock_feed WHERE qty = 99;
COMMIT;

PROMPT -- (5-2) ON 절의 컬럼을 UPDATE 로 바꾸려 하면
MERGE INTO stock_item t
USING stock_feed s ON (t.item_id = s.item_id)
WHEN MATCHED THEN UPDATE SET t.item_id = s.item_id + 100;
ROLLBACK;

PROMPT
PROMPT ================================================================
PROMPT [6] 타깃에만 있는 행 — MERGE 로는 손대지 못한다
PROMPT ================================================================
PROMPT -- 1번은 들어오는 자료에 없다. ON 에 안 걸리므로 어느 절도 보지 않는다
MERGE INTO stock_item t
USING stock_feed s ON (t.item_id = s.item_id)
WHEN MATCHED THEN UPDATE SET t.state = '확인됨';
SELECT * FROM stock_item ORDER BY item_id;
ROLLBACK;

PROMPT
PROMPT ================================================================
PROMPT [7] 실행계획
PROMPT ================================================================
SET FEEDBACK OFF
COL plan_line FORMAT A96
EXPLAIN PLAN FOR
MERGE INTO stock_item t
USING stock_feed s ON (t.item_id = s.item_id)
WHEN MATCHED THEN UPDATE SET t.qty = s.qty
WHEN NOT MATCHED THEN INSERT (item_id, item_nm, qty) VALUES (s.item_id, s.item_nm, s.qty);
SELECT plan_table_output AS plan_line FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC'));

PROMPT
PROMPT ================================================================
PROMPT 정리 — 남은 개수가 0 이어야 한다
PROMPT ================================================================
DROP TABLE stock_item PURGE;
DROP TABLE stock_feed PURGE;
SELECT COUNT(*) AS tab_left FROM user_tables;

EXIT
