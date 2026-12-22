-- 회원 5명. 2번은 메모가 탭 문자로 시작하고, 3번은 메모가 NULL, 4번은 상품 코드가 소문자다
CREATE TABLE member (
    id            INTEGER PRIMARY KEY,
    member_name   TEXT NOT NULL,
    email         TEXT NOT NULL,
    product_code  TEXT NOT NULL,
    memo          TEXT
);
INSERT INTO member VALUES
    (1, '김도윤', 'Doyun.Kim@Example.com', 'KOR-1001', '  VIP  '),
    (2, '이서준', 'seojun@example.com',    'KOR-1002', CHAR(9) || '신규'),
    (3, '박하은', 'HAEUN@example.COM',     'USA-2001', NULL),
    (4, '최유나', 'yuna@example.com',      'kor-1003', '재구매'),
    (5, 'Émile',  'emile@example.fr',      'FRA-3001', '해외');
CREATE INDEX ix_member_product_code ON member (product_code);
CREATE INDEX ix_member_email ON member (email);

.schema member
SELECT * FROM member;

-- 1-A 상품 코드 앞 3자리와 하이픈 뒤
SELECT product_code,
       SUBSTR(product_code, 1, 3) AS country,
       SUBSTR(product_code, 5)    AS serial
FROM member ORDER BY id;

-- 1-B 음수 시작 위치 — 뒤에서부터 센다
SELECT product_code,
       SUBSTR(product_code, -4)    AS from_minus_4,
       SUBSTR(product_code, -4, 2) AS from_minus_4_len_2
FROM member WHERE id <= 2;

-- 1-C 이메일에서 @ 앞뒤 나누기
SELECT email,
       INSTR(email, '@')                       AS at_pos,
       SUBSTR(email, 1, INSTR(email, '@') - 1) AS local_part,
       SUBSTR(email, INSTR(email, '@') + 1)    AS domain
FROM member WHERE id <= 2;

-- 1-D LENGTH — 글자 수인가 바이트 수인가
SELECT member_name,
       LENGTH(member_name)               AS chars,
       LENGTH(CAST(member_name AS BLOB)) AS utf8_bytes
FROM member WHERE id IN (1, 5);

-- 2-A || 로 이름과 메모 잇기
SELECT id, member_name || ' / ' || memo AS joined
FROM member WHERE id IN (3, 4);

-- 2-B CONCAT 으로 같은 일
SELECT id, CONCAT(member_name, ' / ', memo) AS joined
FROM member WHERE id IN (3, 4);

-- 2-C CONCAT_WS — 구분자를 한 번만 쓰고 NULL 은 건너뛴다
SELECT id, CONCAT_WS(' / ', member_name, memo, product_code) AS joined
FROM member WHERE id IN (3, 4);

-- 3-A REPLACE — 대소문자를 구분한다
SELECT email, REPLACE(email, 'example.com', 'example.net') AS moved
FROM member WHERE id <= 3;

-- 3-B TRIM — 기본은 공백만 지운다. 앞뒤 공백이 보이도록 값을 따옴표로 감싸 찍는다
.mode qbox
SELECT id,
       memo,
       TRIM(memo)                   AS trimmed,
       TRIM(memo, ' ' || CHAR(9))   AS trimmed_with_tab
FROM member WHERE id IN (1, 2);
.mode table

-- 3-C UPPER/LOWER — ASCII 밖의 글자는 그대로
SELECT member_name,
       UPPER(member_name) AS upper_name,
       LOWER(member_name) AS lower_name,
       LOWER(email)       AS lower_email
FROM member WHERE id = 5;

-- 4. WHERE 절의 함수와 인덱스 — JPN- 코드 회원 2,000명을 더 넣고 통계를 만든다
WITH RECURSIVE seq(i) AS (
    SELECT 0 UNION ALL SELECT i + 1 FROM seq WHERE i < 1999
)
INSERT INTO member
SELECT 100 + i, '회원' || i, 'user' || i || '@example.com',
       PRINTF('JPN-%04d', i), NULL
FROM seq;
ANALYZE;
SELECT COUNT(*) AS row_count FROM member;

-- 여기부터 문장마다 실행계획과 가상 머신이 수행한 명령 수를 같이 찍는다
.eqp on
.stats vmstep

-- 4-A 컬럼에 SUBSTR 을 씌운 조건
SELECT id FROM member WHERE SUBSTR(product_code, 1, 3) = 'KOR';

-- 4-B LIKE 'KOR%'
SELECT id FROM member WHERE product_code LIKE 'KOR%';

-- 4-C 범위 조건으로 바꿔 쓴 접두 검색
SELECT id FROM member WHERE product_code >= 'KOR' AND product_code < 'KOS';

-- 4-D GLOB 'KOR*'
SELECT id FROM member WHERE product_code GLOB 'KOR*';

-- 4-E 컬럼에 LOWER 를 씌운 이메일 검색
SELECT id FROM member WHERE LOWER(email) = 'haeun@example.com';

-- 4-F 식 인덱스 LOWER(email) 을 만든 뒤 같은 질의
.eqp off
.stats off
CREATE INDEX ix_member_lower_email ON member (LOWER(email));
.eqp on
.stats vmstep
SELECT id FROM member WHERE LOWER(email) = 'haeun@example.com';

-- 4-G 식 인덱스는 그대로 두고 UPPER 로 찾으면
SELECT id FROM member WHERE UPPER(email) = 'HAEUN@EXAMPLE.COM';
