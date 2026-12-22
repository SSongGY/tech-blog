-- Oracle 19c — 인덱스를 못 타는 조건들
--
-- SQLite 로 쓴 같은 주제의 글과 **같은 11개 케이스**를 Oracle 에서 돌린다.
-- 표 구조·행 수·조건식을 되도록 그대로 옮겨, 차이가 엔진에서 오는 것인지
-- 데이터에서 오는 것인지 헷갈리지 않게 했다.
--
-- 실행: sqlplus <사용자>/<비밀번호>@<접속문자열> @index_probe.sql
--
-- 빈 스키마에서 돌린다. 마지막 정리 블록이 만든 것을 전부 지운다.

SET LINESIZE 200
SET PAGESIZE 1000
SET SERVEROUTPUT ON SIZE UNLIMITED
SET ECHO OFF
SET FEEDBACK OFF

PROMPT ================================================================
PROMPT 환경
PROMPT ================================================================
COL banner FORMAT A62
SELECT banner FROM v$version WHERE banner LIKE 'Oracle%';
SELECT 'NLS_SORT = ' || value AS nls FROM nls_session_parameters WHERE parameter = 'NLS_SORT';
SELECT 'NLS_COMP = ' || value AS nls FROM nls_session_parameters WHERE parameter = 'NLS_COMP';

PROMPT
PROMPT ================================================================
PROMPT 표와 데이터 — 20만 행
PROMPT ================================================================

CREATE TABLE app_user (
    user_id     NUMBER        NOT NULL,
    email       VARCHAR2(64)  NOT NULL,
    login_name  VARCHAR2(64)  NOT NULL,
    status      VARCHAR2(10)  NOT NULL,
    region_code VARCHAR2(8)   NOT NULL,
    created_at  DATE          NOT NULL,
    CONSTRAINT pk_app_user PRIMARY KEY (user_id)
);

INSERT /*+ APPEND */ INTO app_user (user_id, email, login_name, status, region_code, created_at)
SELECT lv,
       'user' || LPAD(lv, 6, '0') || '@example.com',
       'login' || LPAD(lv, 6, '0'),
       -- SQLite 판 글과 같은 치우침이다: active 70% / dormant 25% / locked 5%.
       -- 선택도가 인덱스 사용 여부를 가르는 것을 보려면 분포가 같아야 한다.
       CASE WHEN MOD(lv, 100) < 70 THEN 'active'
            WHEN MOD(lv, 100) < 95 THEN 'dormant'
            ELSE 'locked' END,
       -- 지역도 SQLite 판과 같은 다섯 값이다. 'SG' 가 전체의 1/5 이 되도록 넣는다.
       CASE MOD(lv, 5) WHEN 0 THEN 'KR' WHEN 1 THEN 'US'
                       WHEN 2 THEN 'JP' WHEN 3 THEN 'DE' ELSE 'SG' END,
       -- 700일에 고르게 흩는다. 기준일(2025-07-29) 이후가 전체의 약 18% 가 되어
       -- SQLite 판의 35,744행과 거의 같은 크기가 나온다.
       DATE '2024-01-01' + MOD(lv, 700)
  FROM (SELECT LEVEL AS lv FROM dual CONNECT BY LEVEL <= 200000);
COMMIT;

CREATE INDEX ix_app_user_email ON app_user(email);
CREATE INDEX ix_app_user_status_created_at ON app_user(status, created_at);
CREATE INDEX ix_app_user_region_code ON app_user(region_code);

-- 옵티마이저가 통계로 판단하도록 수집한다. 통계가 없으면 동적 샘플링으로
-- 돌아가 계획이 흔들린다.
EXEC DBMS_STATS.GATHER_TABLE_STATS(USER, 'APP_USER', cascade => TRUE);

COL cnt FORMAT 999,999
SELECT COUNT(*) AS cnt FROM app_user;
COL status FORMAT A10
SELECT status, COUNT(*) AS cnt FROM app_user GROUP BY status ORDER BY status;

PROMPT
PROMPT ================================================================
PROMPT 측정 — 케이스마다 5회 돌려 최소 ms
PROMPT ================================================================
PROMPT [A] SELECT user_id — 인덱스만으로 끝나는 커버링 상황
PROMPT

DECLARE
    TYPE t_label IS TABLE OF VARCHAR2(60);
    TYPE t_query IS TABLE OF VARCHAR2(400);

    -- SQLite 판과 같은 순서·같은 조건이다. ⑤만 다르다 —
    -- SQLite 의 PRAGMA case_sensitive_like 에 해당하는 설정이 Oracle 에 없어,
    -- 그 자리에서는 NLS_COMP/NLS_SORT 를 바꿔 본다.
    labels t_label := t_label(
        '(1) 단일 컬럼 등치',
        '(2) 컬럼에 함수 적용',
        '(3) 컬럼에 연산 적용',
        '(4) 접두 LIKE',
        '(5) 접두 LIKE (대소문자 무시 설정)',
        '(6) 선행 와일드카드 LIKE',
        '(7) 복합 인덱스 선행 컬럼 사용',
        '(8) 복합 인덱스 선행 컬럼 생략',
        '(9) 선택도가 낮은 등치',
        '(10) 부정 조건',
        '(11) OR 로 묶인 서로 다른 인덱스');

    qa t_query := t_query(
        'SELECT user_id FROM app_user WHERE email = ''user123456@example.com''',
        'SELECT user_id FROM app_user WHERE lower(email) = ''user123456@example.com''',
        'SELECT user_id FROM app_user WHERE created_at + 0 > DATE ''2025-07-29''',
        'SELECT user_id FROM app_user WHERE email LIKE ''user12345%''',
        'SELECT user_id FROM app_user WHERE email LIKE ''user12345%''',
        'SELECT user_id FROM app_user WHERE email LIKE ''%12345@example.com''',
        'SELECT user_id FROM app_user WHERE status = ''locked'' AND created_at >= DATE ''2025-07-29''',
        'SELECT user_id FROM app_user WHERE created_at >= DATE ''2025-07-29''',
        'SELECT user_id FROM app_user WHERE status = ''active''',
        'SELECT user_id FROM app_user WHERE email <> ''user123456@example.com''',
        'SELECT user_id FROM app_user WHERE email = ''user123456@example.com'' OR region_code = ''SG''');

    v_id    NUMBER;
    v_rows  PLS_INTEGER;
    v_best  NUMBER;
    v_ms    NUMBER;
    v_t0    TIMESTAMP;
    c       SYS_REFCURSOR;
BEGIN
    DBMS_OUTPUT.PUT_LINE(RPAD('케이스', 38) || LPAD('결과행', 10) || LPAD('ms', 10));
    DBMS_OUTPUT.PUT_LINE(RPAD('-', 58, '-'));
    FOR i IN 1 .. labels.COUNT LOOP
        IF i = 5 THEN
            EXECUTE IMMEDIATE 'ALTER SESSION SET NLS_COMP = LINGUISTIC';
            EXECUTE IMMEDIATE 'ALTER SESSION SET NLS_SORT = BINARY_CI';
        END IF;
        v_best := NULL;
        FOR r IN 1 .. 5 LOOP
            v_rows := 0;
            v_t0 := SYSTIMESTAMP;
            OPEN c FOR qa(i);
            LOOP
                FETCH c INTO v_id;
                EXIT WHEN c%NOTFOUND;
                v_rows := v_rows + 1;
            END LOOP;
            CLOSE c;
            v_ms := EXTRACT(SECOND FROM (SYSTIMESTAMP - v_t0)) * 1000;
            IF v_best IS NULL OR v_ms < v_best THEN v_best := v_ms; END IF;
        END LOOP;
        IF i = 5 THEN
            EXECUTE IMMEDIATE 'ALTER SESSION SET NLS_COMP = BINARY';
            EXECUTE IMMEDIATE 'ALTER SESSION SET NLS_SORT = BINARY';
        END IF;
        DBMS_OUTPUT.PUT_LINE(RPAD(labels(i), 38)
            || LPAD(TO_CHAR(v_rows, '999,999'), 10)
            || LPAD(TO_CHAR(v_best, '9990.00'), 10));
    END LOOP;
END;
/

PROMPT
PROMPT [B] SELECT login_name — 인덱스에 없는 컬럼이라 표를 다시 읽어야 한다
PROMPT

DECLARE
    TYPE t_label IS TABLE OF VARCHAR2(60);
    TYPE t_query IS TABLE OF VARCHAR2(400);
    labels t_label := t_label(
        '(1) 단일 컬럼 등치',
        '(2) 컬럼에 함수 적용',
        '(7) 복합 인덱스 선행 컬럼 사용',
        '(8) 복합 인덱스 선행 컬럼 생략',
        '(9) 선택도가 낮은 등치',
        '(10) 부정 조건');
    qb t_query := t_query(
        'SELECT login_name FROM app_user WHERE email = ''user123456@example.com''',
        'SELECT login_name FROM app_user WHERE lower(email) = ''user123456@example.com''',
        'SELECT login_name FROM app_user WHERE status = ''locked'' AND created_at >= DATE ''2025-07-29''',
        'SELECT login_name FROM app_user WHERE created_at >= DATE ''2025-07-29''',
        'SELECT login_name FROM app_user WHERE status = ''active''',
        'SELECT login_name FROM app_user WHERE email <> ''user123456@example.com''');
    v_name VARCHAR2(64);
    v_rows PLS_INTEGER;
    v_best NUMBER;
    v_ms   NUMBER;
    v_t0   TIMESTAMP;
    c      SYS_REFCURSOR;
BEGIN
    DBMS_OUTPUT.PUT_LINE(RPAD('케이스', 38) || LPAD('결과행', 10) || LPAD('ms', 10));
    DBMS_OUTPUT.PUT_LINE(RPAD('-', 58, '-'));
    FOR i IN 1 .. labels.COUNT LOOP
        v_best := NULL;
        FOR r IN 1 .. 5 LOOP
            v_rows := 0;
            v_t0 := SYSTIMESTAMP;
            OPEN c FOR qb(i);
            LOOP
                FETCH c INTO v_name;
                EXIT WHEN c%NOTFOUND;
                v_rows := v_rows + 1;
            END LOOP;
            CLOSE c;
            v_ms := EXTRACT(SECOND FROM (SYSTIMESTAMP - v_t0)) * 1000;
            IF v_best IS NULL OR v_ms < v_best THEN v_best := v_ms; END IF;
        END LOOP;
        DBMS_OUTPUT.PUT_LINE(RPAD(labels(i), 38)
            || LPAD(TO_CHAR(v_rows, '999,999'), 10)
            || LPAD(TO_CHAR(v_best, '9990.00'), 10));
    END LOOP;
END;
/

PROMPT
PROMPT ================================================================
PROMPT 실행계획 — 같은 조건을 EXPLAIN PLAN 으로
PROMPT ================================================================

SET FEEDBACK OFF
COL plan_line FORMAT A96

-- PROMPT 줄 끝에 '-' 를 두지 않는다. SQL*Plus 는 줄 끝의 '-' 를 줄 연결 문자로
-- 읽어서, 구분선으로 '---' 를 붙이면 바로 다음 줄의 EXPLAIN PLAN 까지 PROMPT 의
-- 일부로 삼켜 버린다. 한 번 그렇게 돌려 계획이 전부 비어 나왔다.

PROMPT
PROMPT [A](1) 단일 컬럼 등치
EXPLAIN PLAN FOR SELECT user_id FROM app_user WHERE email = 'user123456@example.com';
SELECT plan_table_output AS plan_line FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC'));

PROMPT
PROMPT [A](2) 컬럼에 함수 적용
EXPLAIN PLAN FOR SELECT user_id FROM app_user WHERE lower(email) = 'user123456@example.com';
SELECT plan_table_output AS plan_line FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC'));

PROMPT
PROMPT [A](3) 컬럼에 연산 적용
EXPLAIN PLAN FOR SELECT user_id FROM app_user WHERE created_at + 0 > DATE '2025-07-29';
SELECT plan_table_output AS plan_line FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC'));

PROMPT
PROMPT [A](4) 접두 LIKE
EXPLAIN PLAN FOR SELECT user_id FROM app_user WHERE email LIKE 'user12345%';
SELECT plan_table_output AS plan_line FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC'));

PROMPT
PROMPT [A](5) 접두 LIKE — NLS_COMP=LINGUISTIC, NLS_SORT=BINARY_CI 를 걸면
ALTER SESSION SET NLS_COMP = LINGUISTIC;
ALTER SESSION SET NLS_SORT = BINARY_CI;
EXPLAIN PLAN FOR SELECT user_id FROM app_user WHERE email LIKE 'user12345%';
SELECT plan_table_output AS plan_line FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC'));
ALTER SESSION SET NLS_COMP = BINARY;
ALTER SESSION SET NLS_SORT = BINARY;

PROMPT
PROMPT [A](6) 선행 와일드카드 LIKE
EXPLAIN PLAN FOR SELECT user_id FROM app_user WHERE email LIKE '%12345@example.com';
SELECT plan_table_output AS plan_line FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC'));

PROMPT
PROMPT [A](7) 복합 인덱스 선행 컬럼 사용
EXPLAIN PLAN FOR SELECT user_id FROM app_user WHERE status = 'locked' AND created_at >= DATE '2025-07-29';
SELECT plan_table_output AS plan_line FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC'));

PROMPT
PROMPT [A](8) 복합 인덱스 선행 컬럼 생략 — 스킵 스캔이 뜨는가
EXPLAIN PLAN FOR SELECT user_id FROM app_user WHERE created_at >= DATE '2025-07-29';
SELECT plan_table_output AS plan_line FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC'));

PROMPT
PROMPT [A](11) OR 로 묶인 서로 다른 인덱스
EXPLAIN PLAN FOR SELECT user_id FROM app_user WHERE email = 'user123456@example.com' OR region_code = 'SG';
SELECT plan_table_output AS plan_line FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC'));

PROMPT
PROMPT [B](9) 선택도가 낮은 등치 — 표를 다시 읽어야 할 때
EXPLAIN PLAN FOR SELECT login_name FROM app_user WHERE status = 'active';
SELECT plan_table_output AS plan_line FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC'));

PROMPT
PROMPT [B](10) 부정 조건
EXPLAIN PLAN FOR SELECT login_name FROM app_user WHERE email <> 'user123456@example.com';
SELECT plan_table_output AS plan_line FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC'));

PROMPT
PROMPT ================================================================
PROMPT 함수 조건을 되살리는 법 — 함수 기반 인덱스
PROMPT ================================================================
CREATE INDEX ix_app_user_email_lower ON app_user(lower(email));
EXEC DBMS_STATS.GATHER_TABLE_STATS(USER, 'APP_USER', cascade => TRUE);

EXPLAIN PLAN FOR SELECT user_id FROM app_user WHERE lower(email) = 'user123456@example.com';
SELECT plan_table_output AS plan_line FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC'));

PROMPT
PROMPT ================================================================
PROMPT 정리 — 남은 개수가 0 이어야 한다
PROMPT ================================================================
DROP TABLE app_user PURGE;
SELECT COUNT(*) AS tab_left FROM user_tables;
SELECT COUNT(*) AS idx_left FROM user_indexes;

EXIT
