-- 0-A 예제 데이터: 근무 한 번이 한 행이다
CREATE TABLE shift (
    id       INTEGER PRIMARY KEY,
    emp_name TEXT NOT NULL,
    start_at TEXT NOT NULL,
    end_at   TEXT
);
INSERT INTO shift VALUES
    (1, '김도윤', '2026-12-28 09:00:00', '2026-12-28 18:00:00'),
    (2, '이서준', '2026-12-28 22:00:00', '2026-12-29 06:00:00'),
    (3, '박하은', '2026-12-29 16:00:00', '2026-12-30 00:00:00'),
    (4, '최지우', '2026-12-30 20:00:00', '2027-01-01 08:00:00'),
    (5, '정민재', '2026-12-31 23:30:00', '2027-01-01 00:30:00');
SELECT * FROM shift;

-- 1-A 시작 날짜로만 묶는다
SELECT date(start_at) AS work_date,
       SUM(unixepoch(end_at) - unixepoch(start_at)) / 3600.0 AS hours
  FROM shift
 GROUP BY work_date;

-- 2-A 날짜마다 한 행, 그날 00:00 과 다음 날 00:00 을 둔다
CREATE TABLE calendar AS
WITH RECURSIVE day_range (day) AS (
    SELECT date(MIN(start_at)) FROM shift
    UNION ALL
    SELECT date(day, '+1 day')
      FROM day_range
     WHERE day < (SELECT date(MAX(end_at)) FROM shift)
)
SELECT day,
       datetime(day)           AS day_start,
       datetime(day, '+1 day') AS day_end
  FROM day_range;
SELECT * FROM calendar;

-- 2-B 근무와 겹치는 날을 붙이고, 겹친 부분만 잘라 낸다
CREATE VIEW shift_by_day AS
SELECT s.id, s.emp_name, c.day,
       MAX(s.start_at, c.day_start) AS part_start,
       MIN(s.end_at, c.day_end)     AS part_end
  FROM shift AS s
  JOIN calendar AS c
    ON s.start_at < c.day_end
   AND s.end_at   > c.day_start;
SELECT * FROM shift_by_day ORDER BY id, day;

-- 2-C 날짜별 합계
SELECT day,
       SUM(unixepoch(part_end) - unixepoch(part_start)) / 3600.0 AS hours,
       COUNT(*) AS shift_count
  FROM shift_by_day
 GROUP BY day;

-- 2-D 검산: 나눈 조각의 합이 원래 근무 시간과 같은가
SELECT (SELECT SUM(unixepoch(end_at) - unixepoch(start_at))
          FROM shift) AS original_seconds,
       (SELECT SUM(unixepoch(part_end) - unixepoch(part_start))
          FROM shift_by_day) AS split_seconds;

-- 3-A 겹침 조건에 등호를 넣으면 0초짜리 조각이 생긴다
SELECT s.id, s.emp_name, c.day,
       MAX(s.start_at, c.day_start) AS part_start,
       MIN(s.end_at, c.day_end)     AS part_end
  FROM shift AS s
  JOIN calendar AS c
    ON s.start_at <= c.day_end
   AND s.end_at   >= c.day_start
 WHERE MAX(s.start_at, c.day_start) = MIN(s.end_at, c.day_end);

-- 3-B 등호를 넣은 채로 센 날짜별 합계와 근무 건수
SELECT c.day,
       SUM(unixepoch(MIN(s.end_at, c.day_end))
         - unixepoch(MAX(s.start_at, c.day_start))) / 3600.0 AS hours,
       COUNT(*) AS shift_count
  FROM shift AS s
  JOIN calendar AS c
    ON s.start_at <= c.day_end
   AND s.end_at   >= c.day_start
 GROUP BY c.day;

-- 4-A 달력이 하루 모자라면 합계가 줄어든다. 에러는 나지 않는다
BEGIN;
DELETE FROM calendar WHERE day = '2027-01-01';
SELECT (SELECT SUM(unixepoch(end_at) - unixepoch(start_at))
          FROM shift) AS original_seconds,
       (SELECT SUM(unixepoch(part_end) - unixepoch(part_start))
          FROM shift_by_day) AS split_seconds;
ROLLBACK;

-- 4-B 아직 끝나지 않은 근무(end_at 이 NULL)는 조인에서 빠진다
BEGIN;
INSERT INTO shift VALUES (6, '한유진', '2027-01-01 06:00:00', NULL);
SELECT COUNT(*) AS part_count FROM shift_by_day WHERE id = 6;

-- 4-C 기준 시각을 정해 NULL 자리에 넣는다
SELECT s.id, c.day,
       MAX(s.start_at, c.day_start) AS part_start,
       MIN(COALESCE(s.end_at, '2027-01-01 10:00:00'), c.day_end) AS part_end
  FROM shift AS s
  JOIN calendar AS c
    ON s.start_at < c.day_end
   AND COALESCE(s.end_at, '2027-01-01 10:00:00') > c.day_start
 WHERE s.id = 6;
ROLLBACK;

-- 5-A 1분 차이를 julianday 로 구하면 1 이 되지 않는다
SELECT printf('%.9f', (julianday('2026-12-28 09:01:00')
                     - julianday('2026-12-28 09:00:00')) * 1440)
           AS by_julianday,
       (unixepoch('2026-12-28 09:01:00')
      - unixepoch('2026-12-28 09:00:00')) / 60 AS by_unixepoch;

-- 5-B 하루를 1분짜리 구간 1,440개로 두고, 답이 1 이 아닌 횟수를 센다
WITH minute_pair AS (
    SELECT datetime('2026-12-28', '+' || value || ' minutes')       AS from_at,
           datetime('2026-12-28', '+' || (value + 1) || ' minutes') AS to_at
      FROM generate_series(0, 1439)
)
SELECT COUNT(*) AS pair_count,
       SUM(CAST((julianday(to_at) - julianday(from_at)) * 1440
                AS INTEGER) <> 1) AS julianday_wrong,
       SUM(ROUND((julianday(to_at) - julianday(from_at)) * 1440) <> 1)
           AS rounded_wrong,
       SUM((unixepoch(to_at) - unixepoch(from_at)) / 60 <> 1)
           AS unixepoch_wrong
  FROM minute_pair;

-- 5-C 구분자가 'T' 인 시각이 섞이면 문자열 비교가 어긋난다
SELECT '2026-12-29T00:00:00' > '2026-12-29 23:59:59' AS t_is_later,
       datetime('2026-12-29T00:00:00') > '2026-12-29 23:59:59'
           AS after_datetime;
