-- Oracle 19c — 분석 함수의 윈도우 절 (ROWS 와 RANGE)
--
-- 확인하려는 것은 네 가지다.
--   1. 윈도우 절을 생략하면 무엇이 기본값이 되는가
--   2. 정렬 키에 구멍이 있을 때 ROWS 2 PRECEDING 과 RANGE 2 PRECEDING 이 어떻게 갈리는가
--   3. 정렬 키에 같은 값이 여럿일 때 RANGE 가 어떻게 묶는가
--   4. LAST_VALUE 가 왜 마지막 값을 안 돌려주는가
--
-- 실행: sqlplus <사용자>/<비밀번호>@<접속문자열> @window_probe.sql
--
-- 빈 스키마에서 돌린다. 마지막 정리 블록이 만든 것을 전부 지운다.

SET LINESIZE 180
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
PROMPT 표와 데이터 — 일자에 구멍이 있다
PROMPT ================================================================

CREATE TABLE daily_sale (
    sale_day NUMBER(2)  NOT NULL,
    amount   NUMBER(6)  NOT NULL,
    CONSTRAINT pk_daily_sale PRIMARY KEY (sale_day)
);

-- 3, 6, 7 일이 비어 있다. 이 구멍이 ROWS 와 RANGE 를 갈라놓는다.
INSERT INTO daily_sale VALUES (1, 100);
INSERT INTO daily_sale VALUES (2, 200);
INSERT INTO daily_sale VALUES (4, 400);
INSERT INTO daily_sale VALUES (5, 500);
INSERT INTO daily_sale VALUES (8, 800);
INSERT INTO daily_sale VALUES (9, 900);
COMMIT;

PROMPT -- 들어 있는 행
SELECT sale_day, amount FROM daily_sale ORDER BY sale_day;

PROMPT
PROMPT ================================================================
PROMPT [1] 윈도우 절을 생략하면
PROMPT ================================================================
PROMPT -- ORDER BY 가 있으면 RANGE UNBOUNDED PRECEDING 이 기본값이다
SELECT sale_day, amount,
       SUM(amount) OVER (ORDER BY sale_day)                         AS 생략,
       SUM(amount) OVER (ORDER BY sale_day
            RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)      AS 명시,
       SUM(amount) OVER ()                                          AS 정렬없음
  FROM daily_sale ORDER BY sale_day;

PROMPT
PROMPT ================================================================
PROMPT [2] 구멍이 있으면 같은 2 PRECEDING 이 갈린다
PROMPT ================================================================
PROMPT -- ROWS 는 앞의 두 '행', RANGE 는 값이 2 이내인 '범위'를 센다
SELECT sale_day, amount,
       SUM(amount) OVER (ORDER BY sale_day
            ROWS  BETWEEN 2 PRECEDING AND CURRENT ROW)  AS rows_2,
       COUNT(*)    OVER (ORDER BY sale_day
            ROWS  BETWEEN 2 PRECEDING AND CURRENT ROW)  AS rows_cnt,
       SUM(amount) OVER (ORDER BY sale_day
            RANGE BETWEEN 2 PRECEDING AND CURRENT ROW)  AS range_2,
       COUNT(*)    OVER (ORDER BY sale_day
            RANGE BETWEEN 2 PRECEDING AND CURRENT ROW)  AS range_cnt
  FROM daily_sale ORDER BY sale_day;

PROMPT
PROMPT ================================================================
PROMPT [3] 정렬 키에 같은 값이 여럿일 때
PROMPT ================================================================
CREATE TABLE tie_sale (
    grade  NUMBER(2) NOT NULL,
    amount NUMBER(6) NOT NULL
);
-- 등급 2 가 세 행이다. RANGE 는 이 셋을 한 덩어리로 본다.
INSERT INTO tie_sale VALUES (1, 10);
INSERT INTO tie_sale VALUES (2, 20);
INSERT INTO tie_sale VALUES (2, 30);
INSERT INTO tie_sale VALUES (2, 40);
INSERT INTO tie_sale VALUES (3, 50);
COMMIT;

SELECT grade, amount,
       SUM(amount) OVER (ORDER BY grade)                             AS range_기본,
       SUM(amount) OVER (ORDER BY grade
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)        AS rows_명시,
       ROW_NUMBER() OVER (ORDER BY grade)                            AS rn,
       RANK()       OVER (ORDER BY grade)                            AS rnk,
       DENSE_RANK() OVER (ORDER BY grade)                            AS dns
  FROM tie_sale ORDER BY grade, amount;

PROMPT
PROMPT ================================================================
PROMPT [4] LAST_VALUE 가 마지막 값을 안 주는 이유
PROMPT ================================================================
SELECT sale_day, amount,
       FIRST_VALUE(amount) OVER (ORDER BY sale_day)                  AS first_기본,
       LAST_VALUE(amount)  OVER (ORDER BY sale_day)                  AS last_기본,
       LAST_VALUE(amount)  OVER (ORDER BY sale_day
            ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING) AS last_전체
  FROM daily_sale ORDER BY sale_day;

PROMPT
PROMPT ================================================================
PROMPT [5] 막히는 것 — RANGE 는 정렬 키가 하나여야 한다
PROMPT ================================================================
PROMPT -- (5-1) RANGE 에 숫자 경계를 주면서 ORDER BY 를 두 개로
SELECT grade, amount,
       SUM(amount) OVER (ORDER BY grade, amount
            RANGE BETWEEN 1 PRECEDING AND CURRENT ROW) AS bad
  FROM tie_sale;

PROMPT -- (5-2) 같은 질의를 ROWS 로 바꾸면
SELECT grade, amount,
       SUM(amount) OVER (ORDER BY grade, amount
            ROWS BETWEEN 1 PRECEDING AND CURRENT ROW)  AS ok
  FROM tie_sale ORDER BY grade, amount;

PROMPT
PROMPT ================================================================
PROMPT [6] 실행계획 — 윈도우 절에 따라 WINDOW 연산이 갈린다
PROMPT ================================================================
COL plan_line FORMAT A96
PROMPT -- RANGE 기본값
EXPLAIN PLAN FOR
SELECT sale_day, SUM(amount) OVER (ORDER BY sale_day) FROM daily_sale;
SELECT plan_table_output AS plan_line FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC'));

PROMPT -- ROWS 로 지정
EXPLAIN PLAN FOR
SELECT sale_day, SUM(amount) OVER (ORDER BY sale_day
    ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) FROM daily_sale;
SELECT plan_table_output AS plan_line FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC'));

PROMPT
PROMPT ================================================================
PROMPT 정리 — 남은 개수가 0 이어야 한다
PROMPT ================================================================
DROP TABLE daily_sale PURGE;
DROP TABLE tie_sale PURGE;
SELECT COUNT(*) AS tab_left FROM user_tables;

EXIT
