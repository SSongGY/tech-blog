-- Oracle 19c 실행계획 보기 — EXPLAIN PLAN, DBMS_XPLAN, AUTOTRACE
WHENEVER SQLERROR CONTINUE
SET ECHO ON
SET TAB OFF
SET LINESIZE 100
SET PAGESIZE 100
SET FEEDBACK ON
SET SERVEROUTPUT OFF
COLUMN banner FORMAT A72
COLUMN plan_line FORMAT A96
COLUMN statement_id FORMAT A12
COLUMN operation FORMAT A18
COLUMN options FORMAT A10
COLUMN object_name FORMAT A12
COLUMN privilege FORMAT A28
COLUMN granted_role FORMAT A28
COLUMN table_name FORMAT A14
COLUMN temporary FORMAT A9
COLUMN duration FORMAT A16
COLUMN table_owner FORMAT A12
COLUMN synonym_name FORMAT A14

SELECT banner FROM v$version WHERE banner LIKE 'Oracle%';

PROMPT [0] 예제 데이터

CREATE TABLE xp_emp (
  emp_id   NUMBER       NOT NULL,
  emp_name VARCHAR2(20) NOT NULL,
  dept_id  NUMBER       NOT NULL,
  status   VARCHAR2(10) NOT NULL,
  CONSTRAINT pk_xp_emp PRIMARY KEY (emp_id)
);
INSERT INTO xp_emp
SELECT LEVEL, 'EMP' || LEVEL, MOD(LEVEL, 100) + 1,
       CASE WHEN MOD(LEVEL, 100) = 0 THEN 'LEAVE' ELSE 'ACTIVE' END
  FROM dual CONNECT BY LEVEL <= 20000;
COMMIT;
CREATE INDEX ix_xp_emp_dept ON xp_emp (dept_id);
CREATE INDEX ix_xp_emp_status ON xp_emp (status);
EXEC DBMS_STATS.GATHER_TABLE_STATS(USER, 'XP_EMP', method_opt => 'FOR ALL COLUMNS SIZE 1')

SELECT status, COUNT(*) AS row_count FROM xp_emp GROUP BY status ORDER BY status;

PROMPT [0-B] 이 계정이 가진 권한과 롤

SELECT privilege FROM session_privs ORDER BY privilege;
SELECT granted_role FROM user_role_privs ORDER BY granted_role;

PROMPT [1-A] EXPLAIN PLAN 과 DISPLAY 기본 형식

EXPLAIN PLAN FOR
SELECT emp_name FROM xp_emp WHERE dept_id = 7;
SELECT plan_table_output AS plan_line FROM TABLE(DBMS_XPLAN.DISPLAY);

PROMPT [1-B] PLAN_TABLE 은 무엇인가

SELECT synonym_name, table_owner, table_name FROM all_synonyms
 WHERE synonym_name = 'PLAN_TABLE' AND owner = 'PUBLIC';
SELECT table_name, temporary, duration FROM all_tables
 WHERE owner = 'SYS' AND table_name = 'PLAN_TABLE$';
SELECT statement_id, id, parent_id, operation, options, object_name, cardinality
  FROM plan_table ORDER BY id;

PROMPT [1-C] STATEMENT_ID 로 여러 계획을 구별한다

EXPLAIN PLAN SET STATEMENT_ID = 'by_dept' FOR
SELECT emp_name FROM xp_emp WHERE dept_id = 7;
EXPLAIN PLAN SET STATEMENT_ID = 'by_pk' FOR
SELECT emp_name FROM xp_emp WHERE emp_id = 7;
SELECT statement_id, COUNT(*) AS plan_rows FROM plan_table
 GROUP BY statement_id ORDER BY statement_id;
SELECT plan_table_output AS plan_line FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC'));
SELECT plan_table_output AS plan_line FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, 'by_dept', 'BASIC'));

PROMPT [1-D] 형식 — 묶음과 가감

SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, 'by_dept', 'BASIC +PREDICATE +ROWS'));
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, 'by_dept', 'TYPICAL -BYTES -COST'));
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, 'by_dept', 'ALL'));
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, 'by_dept', 'BASIC +NOSUCH'));

PROMPT [1-E] EXPLAIN PLAN 은 문장을 수행하지 않는다

EXPLAIN PLAN SET STATEMENT_ID = 'upd' FOR
UPDATE xp_emp SET status = 'LEAVE' WHERE dept_id = 7;
SELECT plan_table_output AS plan_line FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, 'upd', 'BASIC +ROWS'));
SELECT COUNT(*) AS leave_in_dept7 FROM xp_emp WHERE dept_id = 7 AND status = 'LEAVE';

PROMPT [1-F] 자동 커밋이 없다 — ROLLBACK 하면 계획도 사라진다

SELECT COUNT(*) AS plan_rows FROM plan_table;
ROLLBACK;
SELECT COUNT(*) AS plan_rows FROM plan_table;
SELECT plan_table_output AS plan_line FROM TABLE(DBMS_XPLAN.DISPLAY);

PROMPT [1-G] 바인드 변수가 있는 문장

VARIABLE v_dept NUMBER
EXEC :v_dept := 7
EXPLAIN PLAN FOR
SELECT emp_name FROM xp_emp WHERE dept_id = :v_dept;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +PREDICATE'));

PROMPT [1-H] 예측 행 수는 통계에서 나온 값이다

EXPLAIN PLAN FOR
SELECT emp_name FROM xp_emp WHERE status = 'LEAVE';
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +ROWS +PREDICATE'));
SELECT COUNT(*) AS actual_rows FROM xp_emp WHERE status = 'LEAVE';

PROMPT [2-A] DISPLAY_CURSOR — 방금 수행한 문장의 계획

SELECT /*+ GATHER_PLAN_STATISTICS */ COUNT(emp_name) AS leave_count
  FROM xp_emp WHERE status = 'LEAVE';
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY_CURSOR(NULL, NULL, 'ALLSTATS LAST'));

PROMPT [2-B] 필요한 뷰를 이 계정이 읽을 수 있는가

SELECT COUNT(*) AS cnt FROM v$session;
SELECT COUNT(*) AS cnt FROM v$sql;
SELECT COUNT(*) AS cnt FROM v$sql_plan;
SELECT COUNT(*) AS cnt FROM v$sql_plan_statistics_all;

PROMPT [3-A] AUTOTRACE — 계획만

SET AUTOTRACE TRACEONLY EXPLAIN
SELECT emp_name FROM xp_emp WHERE dept_id = 7;
SET AUTOTRACE OFF

PROMPT [3-B] AUTOTRACE — 수행하고 계획을 붙인다

SET AUTOTRACE ON EXPLAIN
SELECT COUNT(emp_name) AS leave_count FROM xp_emp WHERE status = 'LEAVE';
SET AUTOTRACE OFF

PROMPT [3-C] AUTOTRACE — 통계

SET AUTOTRACE ON STATISTICS
SELECT COUNT(emp_name) AS leave_count FROM xp_emp WHERE status = 'LEAVE';
SET AUTOTRACE OFF

PROMPT [3-D] AUTOTRACE TRACEONLY EXPLAIN 은 DML 을 수행하는가

SET AUTOTRACE TRACEONLY EXPLAIN
UPDATE xp_emp SET status = 'LEAVE' WHERE dept_id = 7;
SET AUTOTRACE OFF
SELECT COUNT(*) AS leave_in_dept7 FROM xp_emp WHERE dept_id = 7 AND status = 'LEAVE';
ROLLBACK;

PROMPT [정리]

DROP TABLE xp_emp PURGE;
SELECT COUNT(*) AS tab_left FROM user_tables;
