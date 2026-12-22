-- Oracle 19c — CONNECT BY 계층 질의
--
-- 확인하려는 것은 네 가지다.
--   1. 조건을 WHERE 에 둘 때와 CONNECT BY 에 둘 때 결과가 어떻게 갈리는가
--   2. 순환 참조에서 NOCYCLE 과 CONNECT_BY_ISCYCLE 이 어떻게 동작하는가
--   3. PRIOR 가 0개이거나 2개일 때 매뉴얼대로 에러가 나는가
--   4. 가지를 가리키는 연산자들(CONNECT_BY_ROOT, SYS_CONNECT_BY_PATH,
--      CONNECT_BY_ISLEAF, ORDER SIBLINGS BY)이 각각 무엇을 돌려주는가
--
-- 실행: sqlplus <사용자>/<비밀번호>@<접속문자열> @hierarchy_probe.sql
--
-- 빈 스키마에서 돌린다. 마지막 정리 블록이 만든 것을 전부 지운다.

SET LINESIZE 160
SET PAGESIZE 1000
SET FEEDBACK OFF
WHENEVER SQLERROR CONTINUE

PROMPT ================================================================
PROMPT 환경
PROMPT ================================================================
COL banner FORMAT A64
SELECT banner FROM v$version WHERE banner LIKE 'Oracle%';

PROMPT
PROMPT ================================================================
PROMPT 표와 데이터 — 조직도 한 그루
PROMPT ================================================================

CREATE TABLE org_member (
    emp_id    NUMBER(4)    NOT NULL,
    emp_name  VARCHAR2(20) NOT NULL,
    mgr_id    NUMBER(4),
    dept_name VARCHAR2(20) NOT NULL,
    CONSTRAINT pk_org_member PRIMARY KEY (emp_id)
);

-- Tibero 판 글과 같은 조직도다. 두 글의 출력을 나란히 놓고 보려면 데이터가 같아야 한다.
INSERT INTO org_member VALUES (1, '한지원', NULL, '경영');
INSERT INTO org_member VALUES (2, '오세훈', 1,    '개발');
INSERT INTO org_member VALUES (3, '배수진', 1,    '영업');
INSERT INTO org_member VALUES (4, '노태경', 2,    '개발');
INSERT INTO org_member VALUES (5, '임하윤', 2,    '개발');
INSERT INTO org_member VALUES (6, '구민재', 4,    '개발');
INSERT INTO org_member VALUES (7, '서아린', 3,    '영업');
COMMIT;

-- 들여쓴 이름이 10자를 넘어 줄이 접히지 않게 넉넉히 준다.
COL emp_name FORMAT A22
COL dept_name FORMAT A10
PROMPT -- 들어 있는 행
SELECT emp_id, emp_name, mgr_id, dept_name FROM org_member ORDER BY emp_id;

PROMPT
PROMPT ================================================================
PROMPT [1] 기본 — 뿌리에서 내려가며 LEVEL 과 가지 정보
PROMPT ================================================================
COL path FORMAT A34
COL root FORMAT A10
SELECT LEVEL,
       LPAD(' ', (LEVEL - 1) * 2) || emp_name AS emp_name,
       CONNECT_BY_ROOT emp_name            AS root,
       CONNECT_BY_ISLEAF                   AS is_leaf,
       SYS_CONNECT_BY_PATH(emp_name, '/')  AS path
  FROM org_member
 START WITH mgr_id IS NULL
 CONNECT BY PRIOR emp_id = mgr_id
 ORDER SIBLINGS BY emp_id;

PROMPT
PROMPT ================================================================
PROMPT [2] 조건을 어디에 두는가 — 같은 조건, 다른 작업
PROMPT ================================================================
PROMPT -- (2-1) WHERE 에 둔다: 다 내려간 뒤에 거른다
SELECT LEVEL, emp_name
  FROM org_member
 WHERE emp_name <> '오세훈'
 START WITH mgr_id IS NULL
 CONNECT BY PRIOR emp_id = mgr_id
 ORDER SIBLINGS BY emp_id;

PROMPT -- (2-2) CONNECT BY 에 둔다: 그 가지로 내려가지 않는다
SELECT LEVEL, emp_name
  FROM org_member
 START WITH mgr_id IS NULL
 CONNECT BY PRIOR emp_id = mgr_id AND emp_name <> '오세훈'
 ORDER SIBLINGS BY emp_id;

PROMPT
PROMPT ================================================================
PROMPT [3] PRIOR 개수 — 매뉴얼대로 에러가 나는가
PROMPT ================================================================
PROMPT -- (3-1) PRIOR 가 0개
SELECT LEVEL, emp_name FROM org_member
 START WITH mgr_id IS NULL
 CONNECT BY emp_id = mgr_id;

PROMPT -- (3-2) PRIOR 가 2개 — 부서가 같은 자식만 따라 내려간다
PROMPT --       뿌리(경영)에서 시작하면 한 걸음도 못 가므로 개발 부서장에서 시작한다
SELECT LEVEL, emp_name, dept_name FROM org_member
 START WITH emp_id = 2
 CONNECT BY PRIOR emp_id = mgr_id AND PRIOR dept_name = dept_name;

PROMPT
PROMPT ================================================================
PROMPT [4] 순환 참조
PROMPT ================================================================
CREATE TABLE cyc_member (
    emp_id   NUMBER(4)    NOT NULL,
    emp_name VARCHAR2(20) NOT NULL,
    mgr_id   NUMBER(4),
    CONSTRAINT pk_cyc_member PRIMARY KEY (emp_id)
);
-- 셋이 고리를 이룬다. 10 -> 11 -> 12 -> 10
INSERT INTO cyc_member VALUES (10, '문가영', 12);
INSERT INTO cyc_member VALUES (11, '표진우', 10);
INSERT INTO cyc_member VALUES (12, '연수아', 11);
COMMIT;

PROMPT -- (4-1) 그냥 내려간다
SELECT LEVEL, emp_id, emp_name FROM cyc_member
 START WITH emp_id = 10
 CONNECT BY PRIOR emp_id = mgr_id;

PROMPT -- (4-2) NOCYCLE 을 붙인다
SELECT LEVEL, emp_id, emp_name, CONNECT_BY_ISCYCLE AS is_cycle
  FROM cyc_member
 START WITH emp_id = 10
 CONNECT BY NOCYCLE PRIOR emp_id = mgr_id;

PROMPT -- (4-3) NOCYCLE 없이 CONNECT_BY_ISCYCLE 만 쓴다
SELECT LEVEL, emp_id, CONNECT_BY_ISCYCLE AS is_cycle
  FROM cyc_member
 START WITH emp_id = 10
 CONNECT BY PRIOR emp_id = mgr_id;

PROMPT -- (4-4) 깊이 제한을 CONNECT BY 에 둔다
SELECT LEVEL, emp_id, emp_name FROM cyc_member
 START WITH emp_id = 10
 CONNECT BY PRIOR emp_id = mgr_id AND LEVEL <= 3;

PROMPT -- (4-5) 같은 깊이 제한을 WHERE 절에 둔다
SELECT LEVEL, emp_id, emp_name FROM cyc_member
 WHERE LEVEL <= 3
 START WITH emp_id = 10
 CONNECT BY PRIOR emp_id = mgr_id;

PROMPT
PROMPT ================================================================
PROMPT [5] 재귀 WITH 로 같은 일을 하면
PROMPT ================================================================
WITH org_tree (emp_id, emp_name, mgr_id, depth) AS (
    SELECT emp_id, emp_name, mgr_id, 1
      FROM org_member
     WHERE mgr_id IS NULL
    UNION ALL
    SELECT c.emp_id, c.emp_name, c.mgr_id, p.depth + 1
      FROM org_tree p
      JOIN org_member c ON c.mgr_id = p.emp_id
)
SEARCH DEPTH FIRST BY emp_id SET ord
SELECT depth, LPAD(' ', (depth - 1) * 2) || emp_name AS emp_name
  FROM org_tree ORDER BY ord;

PROMPT
PROMPT ================================================================
PROMPT [6] 실행계획 — 계층 질의는 계획에 무엇으로 찍히는가
PROMPT ================================================================
COL plan_line FORMAT A96
EXPLAIN PLAN FOR
SELECT LEVEL, emp_name FROM org_member
 START WITH mgr_id IS NULL
 CONNECT BY PRIOR emp_id = mgr_id;
SELECT plan_table_output AS plan_line FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC'));

PROMPT
PROMPT ================================================================
PROMPT 정리 — 남은 개수가 0 이어야 한다
PROMPT ================================================================
DROP TABLE org_member PURGE;
DROP TABLE cyc_member PURGE;
SELECT COUNT(*) AS tab_left FROM user_tables;

EXIT
