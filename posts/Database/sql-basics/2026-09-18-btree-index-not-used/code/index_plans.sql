-- 0-A 표와 인덱스
CREATE TABLE app_user (
    user_id     INTEGER PRIMARY KEY,
    email       TEXT    NOT NULL,
    login_name  TEXT    NOT NULL,
    status      TEXT    NOT NULL,
    region_code TEXT    NOT NULL,
    created_at  INTEGER NOT NULL
);
CREATE INDEX ix_app_user_email             ON app_user(email);
CREATE INDEX ix_app_user_status_created_at ON app_user(status, created_at);
CREATE INDEX ix_app_user_region_code       ON app_user(region_code);

-- 0-B status 70% · 25% · 5%, region_code 5개가 고르게 섞인 20만 행
WITH RECURSIVE seq(n) AS (
    SELECT 0 UNION ALL SELECT n + 1 FROM seq WHERE n < 199999
)
INSERT INTO app_user
SELECT n,
       printf('user%06d@example.com', n),
       printf('login_%06d', n),
       CASE WHEN n % 20 < 14 THEN 'active'
            WHEN n % 20 < 19 THEN 'dormant'
            ELSE 'locked' END,
       substr('KRUSJPDESG', (n / 20) % 5 * 2 + 1, 2),
       1700000000 + (n * 1000003) % 31536000
FROM seq;
ANALYZE;

SELECT COUNT(*) AS row_count FROM app_user;
SELECT status, COUNT(*) AS row_count FROM app_user GROUP BY status;
SELECT * FROM app_user LIMIT 3;

-- [A] SELECT user_id — 커버링

-- ① 단일 컬럼 등치
EXPLAIN QUERY PLAN
SELECT user_id FROM app_user WHERE email = 'user123456@example.com';
-- ② 컬럼에 함수 적용
EXPLAIN QUERY PLAN
SELECT user_id FROM app_user WHERE lower(email) = 'user123456@example.com';
-- ③ 컬럼에 연산 적용
EXPLAIN QUERY PLAN
SELECT user_id FROM app_user WHERE created_at + 0 > 1725920000;
-- ④ 접두 LIKE (기본)
EXPLAIN QUERY PLAN
SELECT user_id FROM app_user WHERE email LIKE 'user12345%';
-- ⑤ 접두 LIKE (case_sensitive_like=ON)
PRAGMA case_sensitive_like = ON;
EXPLAIN QUERY PLAN
SELECT user_id FROM app_user WHERE email LIKE 'user12345%';
PRAGMA case_sensitive_like = OFF;
-- ⑥ 선행 와일드카드 LIKE
EXPLAIN QUERY PLAN
SELECT user_id FROM app_user WHERE email LIKE '%12345@example.com';
-- ⑦ 복합 인덱스 선행 컬럼 사용
EXPLAIN QUERY PLAN
SELECT user_id FROM app_user WHERE status = 'locked' AND created_at >= 1725920000;
-- ⑧ 복합 인덱스 선행 컬럼 생략
EXPLAIN QUERY PLAN
SELECT user_id FROM app_user WHERE created_at >= 1725920000;
-- ⑨ 선택도가 낮은 등치
EXPLAIN QUERY PLAN
SELECT user_id FROM app_user WHERE status = 'active';
-- ⑩ 부정 조건
EXPLAIN QUERY PLAN
SELECT user_id FROM app_user WHERE email <> 'user123456@example.com';
-- ⑪ OR 로 묶인 서로 다른 인덱스
EXPLAIN QUERY PLAN
SELECT user_id FROM app_user
WHERE email = 'user123456@example.com' OR region_code = 'SG';

-- [B] SELECT login_name — 테이블 재접근 필요

-- ① 단일 컬럼 등치
EXPLAIN QUERY PLAN
SELECT login_name FROM app_user WHERE email = 'user123456@example.com';
-- ② 컬럼에 함수 적용
EXPLAIN QUERY PLAN
SELECT login_name FROM app_user WHERE lower(email) = 'user123456@example.com';
-- ⑦ 복합 인덱스 선행 컬럼 사용
EXPLAIN QUERY PLAN
SELECT login_name FROM app_user WHERE status = 'locked' AND created_at >= 1725920000;
-- ⑧ 복합 인덱스 선행 컬럼 생략
EXPLAIN QUERY PLAN
SELECT login_name FROM app_user WHERE created_at >= 1725920000;
-- ⑨ 선택도가 낮은 등치
EXPLAIN QUERY PLAN
SELECT login_name FROM app_user WHERE status = 'active';
-- ⑩ 부정 조건
EXPLAIN QUERY PLAN
SELECT login_name FROM app_user WHERE email <> 'user123456@example.com';

-- [통계] 통계를 비우고 다시 읽게 하면 ⑧이 어떻게 바뀌는가
DELETE FROM sqlite_stat1;
ANALYZE sqlite_schema;
EXPLAIN QUERY PLAN
SELECT user_id FROM app_user WHERE created_at >= 1725920000;

-- [추가] lower(email) 에 표현식 인덱스를 만들면 ②가 어떻게 바뀌는가
CREATE INDEX ix_app_user_email_lower ON app_user(lower(email));
ANALYZE;

EXPLAIN QUERY PLAN
SELECT user_id FROM app_user WHERE lower(email) = 'user123456@example.com';
