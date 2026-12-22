-- Oracle 19c 시퀀스 예제 모음
--
-- Oracle Database 19c Enterprise Edition 19.3.0.0.0 에서 전부 실행해 확인했다.
-- 주석에 적은 에러 번호와 기대값은 실제로 받은 것이다.
--
-- 실행: sqlplus <사용자>/<비밀번호>@<접속문자열> @sequence_examples.sql
--
-- 빈 스키마에서 돌리는 것을 권한다. 같은 이름의 객체가 이미 있으면 ORA-00955 로 막힌다.
-- 마지막 정리 블록이 이 스크립트가 만든 것을 전부 지운다.

SET LINESIZE 200
SET PAGESIZE 100
SET ECHO ON

-- ================================================================
-- 1. 기본형. 생략한 속성의 실측 기본값을 바로 확인한다.
-- ================================================================
CREATE SEQUENCE order_seq;

COL sequence_name FORMAT A14
COL max_value FORMAT 9999999999999999999999999999
SELECT sequence_name, min_value, max_value, increment_by,
       cycle_flag, order_flag, cache_size, last_number
  FROM user_sequences WHERE sequence_name = 'ORDER_SEQ';

-- ================================================================
-- 2. CURRVAL 은 같은 세션에서 NEXTVAL 을 먼저 불러야 한다.
--    첫 문장은 에러, 이어지는 두 문장은 각각 1 을 반환한다.
-- ================================================================
SELECT order_seq.CURRVAL FROM dual;
SELECT order_seq.NEXTVAL FROM dual;
SELECT order_seq.CURRVAL FROM dual;

-- ================================================================
-- 3. 내림차순. START WITH 를 생략하면 MAXVALUE 에서 시작한다.
-- ================================================================
CREATE SEQUENCE countdown_seq INCREMENT BY -1 MAXVALUE 1000 MINVALUE 1 NOCYCLE;
SELECT countdown_seq.NEXTVAL FROM dual;

-- ================================================================
-- 4. 생성 단계에서 막히는 조합들. 전부 일부러 일으킨 에러다.
-- ================================================================

-- 오름차순 CYCLE 인데 MAXVALUE 가 없다
CREATE SEQUENCE bad_cycle_seq START WITH 1 MINVALUE 1 INCREMENT BY 1 CYCLE;

-- 캐시 크기가 한 사이클보다 크다 (사이클 12 개에 캐시 20 개)
CREATE SEQUENCE bad_cache_seq START WITH 1 MINVALUE 1 MAXVALUE 12
    INCREMENT BY 1 CYCLE CACHE 20;

-- INCREMENT 가 MAXVALUE - MINVALUE 보다 크다
CREATE SEQUENCE big_step_seq MINVALUE 1 MAXVALUE 10 INCREMENT BY 100;

-- START WITH 가 MINVALUE 보다 작다
CREATE SEQUENCE below_min_seq MINVALUE 10 MAXVALUE 100 START WITH 5;

-- ================================================================
-- 5. 캐시가 소진되는 지점. CACHE 2 로 두고 세 번 뽑는다.
--    last_number 는 "다음에 디스크에서 가져올 값"이지 마지막으로 준 값이 아니다.
-- ================================================================
CREATE SEQUENCE tiny_seq START WITH 1 INCREMENT BY 1 CACHE 2;

SELECT sequence_name, last_number, cache_size FROM user_sequences
 WHERE sequence_name = 'TINY_SEQ';

SELECT tiny_seq.NEXTVAL FROM dual;
SELECT sequence_name, last_number FROM user_sequences WHERE sequence_name = 'TINY_SEQ';

SELECT tiny_seq.NEXTVAL FROM dual;
SELECT tiny_seq.NEXTVAL FROM dual;
SELECT sequence_name, last_number FROM user_sequences WHERE sequence_name = 'TINY_SEQ';

-- ================================================================
-- 6. CYCLE. 한 바퀴를 돌면 MINVALUE 로 돌아간다.
--    캐시는 사이클보다 작아야 하므로 NOCACHE 로 둔다.
-- ================================================================
CREATE SEQUENCE ring_seq START WITH 1 MINVALUE 1 MAXVALUE 3
    INCREMENT BY 1 CYCLE NOCACHE;
SELECT ring_seq.NEXTVAL FROM dual;
SELECT ring_seq.NEXTVAL FROM dual;
SELECT ring_seq.NEXTVAL FROM dual;
SELECT ring_seq.NEXTVAL FROM dual;

-- ================================================================
-- 7. NOCYCLE 은 끝에 닿으면 에러로 멈춘다. 값을 돌려주지 않는다.
-- ================================================================
CREATE SEQUENCE wall_seq START WITH 1 MINVALUE 1 MAXVALUE 2
    INCREMENT BY 1 NOCYCLE NOCACHE;
SELECT wall_seq.NEXTVAL FROM dual;
SELECT wall_seq.NEXTVAL FROM dual;
SELECT wall_seq.NEXTVAL FROM dual;

-- ================================================================
-- 8. IDENTITY 컬럼 (12c 이상). 뒤에 시퀀스가 자동으로 생긴다.
--    GENERATED ALWAYS 는 값을 직접 넣는 것을 막는다.
-- ================================================================
CREATE TABLE emp_identity (
    id   NUMBER GENERATED ALWAYS AS IDENTITY,
    name VARCHAR2(20)
);

COL table_name FORMAT A14
COL column_name FORMAT A8
COL generation_type FORMAT A10
COL sequence_name FORMAT A22
SELECT table_name, column_name, generation_type, sequence_name
  FROM user_tab_identity_cols WHERE table_name = 'EMP_IDENTITY';

INSERT INTO emp_identity (name) VALUES ('kim');
INSERT INTO emp_identity (name) VALUES ('lee');
SELECT id, name FROM emp_identity ORDER BY id;

-- GENERATED ALWAYS 라서 막힌다
INSERT INTO emp_identity (id, name) VALUES (99, 'park');

-- ================================================================
-- 9. ALTER SEQUENCE. START WITH 는 못 바꾸고 나머지는 바뀐다.
-- ================================================================
CREATE SEQUENCE alt_seq START WITH 1 INCREMENT BY 1 CACHE 20;
SELECT alt_seq.NEXTVAL FROM dual;

-- START WITH 는 ALTER 로 못 바꾼다
ALTER SEQUENCE alt_seq START WITH 100;

-- 증가폭과 캐시는 바뀐다
ALTER SEQUENCE alt_seq INCREMENT BY 10 CACHE 5;
SELECT alt_seq.NEXTVAL FROM dual;
SELECT sequence_name, increment_by, cache_size, last_number
  FROM user_sequences WHERE sequence_name = 'ALT_SEQ';

-- 19c 에는 RESTART 가 있다 (18c 에서 들어왔다)
ALTER SEQUENCE alt_seq RESTART START WITH 1;
SELECT alt_seq.NEXTVAL FROM dual;

-- ================================================================
-- 11. RESTART 는 어디로 돌아가는가. START WITH 를 생략했을 때를 본다.
--     START WITH 1000 으로 만들었으니 1000 으로 갈지 MINVALUE 로 갈지가 갈린다.
-- ================================================================
CREATE SEQUENCE back_seq START WITH 1000 INCREMENT BY 1 NOCACHE;
SELECT back_seq.NEXTVAL FROM dual;

ALTER SEQUENCE back_seq RESTART;
SELECT back_seq.NEXTVAL FROM dual;

-- CREATE 에서도 RESTART 를 쓸 수 있는지
CREATE SEQUENCE bad_restart_seq RESTART START WITH 5;

-- ================================================================
-- 10. 정리. 남은 개수가 0 이어야 한다.
-- ================================================================
DROP SEQUENCE back_seq;
DROP SEQUENCE order_seq;
DROP SEQUENCE countdown_seq;
DROP SEQUENCE tiny_seq;
DROP SEQUENCE ring_seq;
DROP SEQUENCE wall_seq;
DROP SEQUENCE alt_seq;
DROP TABLE emp_identity PURGE;

SELECT COUNT(*) AS seq_left FROM user_sequences;
SELECT COUNT(*) AS tab_left FROM user_tables;

EXIT
