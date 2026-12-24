-- 0-A 예제 데이터: 직원 5명의 생년월일과 입사일
CREATE TABLE employee (
    id         INTEGER PRIMARY KEY,
    emp_name   TEXT NOT NULL,
    birth_date TEXT NOT NULL,
    hire_date  TEXT NOT NULL
);
INSERT INTO employee VALUES
    (1, '김도윤', '1990-12-24', '2016-12-24'),
    (2, '이서준', '1990-12-25', '2016-12-25'),
    (3, '박하은', '2000-02-29', '2024-01-31'),
    (4, '최지우', '1990-01-01', '2020-03-02'),
    (5, '정민재', '2025-12-24', '2026-11-30');
.schema employee
SELECT * FROM employee;

-- 0-B 이 글의 기준일은 2026-12-24 로 고정한다
SELECT sqlite_version() AS version, '2026-12-24' AS as_of;

-- 1-A 연도만 뺀다
SELECT emp_name, birth_date,
       CAST(strftime('%Y', '2026-12-24') AS INTEGER)
     - CAST(strftime('%Y', birth_date) AS INTEGER) AS year_only
  FROM employee;

-- 1-B 지난 일수를 365.25 로 나눈다
SELECT emp_name, birth_date,
       julianday('2026-12-24') - julianday(birth_date) AS days,
       CAST((julianday('2026-12-24') - julianday(birth_date)) / 365.25
            AS INTEGER) AS by_days
  FROM employee;

-- 1-C 연도를 빼고, 올해 생일이 아직 안 왔으면 1 을 더 뺀다
SELECT emp_name, birth_date,
       strftime('%m-%d', '2026-12-24') < strftime('%m-%d', birth_date)
           AS not_yet,
       CAST(strftime('%Y', '2026-12-24') AS INTEGER)
     - CAST(strftime('%Y', birth_date) AS INTEGER)
     - (strftime('%m-%d', '2026-12-24') < strftime('%m-%d', birth_date))
           AS by_month_day
  FROM employee;

-- 1-D timediff 가 돌려주는 문자열에서 연도 칸을 꺼낸다
SELECT emp_name, birth_date,
       timediff('2026-12-24', birth_date) AS diff,
       CAST(substr(timediff('2026-12-24', birth_date), 2, 4) AS INTEGER)
           AS by_timediff
  FROM employee;

-- 2-A 네 식을 뷰로 묶는다. 기준일은 day_list 가 준다
CREATE TABLE day_list (as_of TEXT PRIMARY KEY);
CREATE VIEW age_compare AS
SELECT e.id, e.emp_name, e.birth_date, d.as_of,
       CAST(strftime('%Y', d.as_of) AS INTEGER)
     - CAST(strftime('%Y', e.birth_date) AS INTEGER) AS year_only,
       CAST((julianday(d.as_of) - julianday(e.birth_date)) / 365.25
            AS INTEGER) AS by_days,
       CAST(strftime('%Y', d.as_of) AS INTEGER)
     - CAST(strftime('%Y', e.birth_date) AS INTEGER)
     - (strftime('%m-%d', d.as_of) < strftime('%m-%d', e.birth_date))
           AS by_month_day,
       CAST(substr(timediff(d.as_of, e.birth_date), 2, 4) AS INTEGER)
           AS by_timediff
  FROM employee AS e
  JOIN day_list AS d ON d.as_of >= e.birth_date;

-- 2-B 2020-01-01 부터 2030-12-31 까지 하루씩 기준일을 넣는다
INSERT INTO day_list
SELECT date('2020-01-01', '+' || value || ' days')
  FROM generate_series(0, 4017);
SELECT COUNT(*) AS day_count, MIN(as_of) AS first_day, MAX(as_of) AS last_day
  FROM day_list;

-- 2-C 월일 비교(1-C)와 답이 다른 날이 며칠인가
SELECT emp_name, birth_date,
       COUNT(*) AS day_count,
       SUM(year_only   <> by_month_day) AS year_only_diff,
       SUM(by_days     <> by_month_day) AS by_days_diff,
       SUM(by_timediff <> by_month_day) AS timediff_diff
  FROM age_compare
 GROUP BY id;

-- 2-D 일수 나누기가 틀린 날은 어디에 있는가 (이서준, 1990-12-25 생)
SELECT as_of, by_days, by_month_day
  FROM age_compare
 WHERE id = 2 AND by_days <> by_month_day
 ORDER BY as_of;

-- 2-E 일수 나누기가 틀린 날 (정민재, 2025-12-24 생)
SELECT as_of, by_days, by_month_day
  FROM age_compare
 WHERE id = 5 AND by_days <> by_month_day
 ORDER BY as_of;

-- 2-F 생일 전날과 생일 당일에 네 식이 내는 값 (이서준, 1990-12-25 생)
SELECT as_of, year_only, by_days, by_month_day, by_timediff
  FROM age_compare
 WHERE id = 2
   AND as_of IN ('2026-12-24', '2026-12-25', '2027-12-24', '2027-12-25');

-- 3-A 2월 29일생: 평년 2월 28일과 3월 1일, 윤년 2월 29일
SELECT as_of, year_only, by_days, by_month_day, by_timediff
  FROM age_compare
 WHERE id = 3
   AND as_of IN ('2025-02-28', '2025-03-01', '2028-02-28', '2028-02-29');

-- 3-B 2월 29일에 25년을 더하면 어느 날이 되는가
SELECT date('2000-02-29', '+25 years')          AS plus_25_years,
       date('2000-02-29', '+25 years', 'floor') AS with_floor,
       date('2000-02-29', '+28 years')          AS plus_28_years;

-- 3-C timediff 가 월일 비교와 갈린 날이 있으면 보인다
SELECT emp_name, as_of, by_month_day, by_timediff
  FROM age_compare
 WHERE by_timediff <> by_month_day
 ORDER BY id, as_of
 LIMIT 10;

-- 4-A 근속 연수와 개월 수. 같은 식에 hire_date 를 넣는다
SELECT emp_name, hire_date,
       timediff('2026-12-24', hire_date) AS diff,
       CAST(substr(timediff('2026-12-24', hire_date), 2, 4) AS INTEGER)
           AS years,
       CAST(substr(timediff('2026-12-24', hire_date), 7, 2) AS INTEGER)
           AS months
  FROM employee;

-- 4-B 1월 31일 입사자는 2월 말일에 한 달을 채웠는가
SELECT '2024-02-29' AS as_of,
       timediff('2024-02-29', '2024-01-31') AS diff,
       date('2024-01-31', '+1 month')          AS plus_1_month,
       date('2024-01-31', '+1 month', 'floor') AS with_floor;

-- 5-A 만 19세 이상 찾기: 컬럼에 식을 씌운 조건
CREATE INDEX idx_employee_birth ON employee (birth_date);
.eqp on
SELECT emp_name, birth_date
  FROM employee
 WHERE CAST(strftime('%Y', '2026-12-24') AS INTEGER)
     - CAST(strftime('%Y', birth_date) AS INTEGER)
     - (strftime('%m-%d', '2026-12-24') < strftime('%m-%d', birth_date))
       >= 19;

-- 5-B 같은 조건을 기준일 쪽으로 옮긴다
SELECT date('2026-12-24', '-19 years') AS born_on_or_before;
SELECT emp_name, birth_date
  FROM employee
 WHERE birth_date <= date('2026-12-24', '-19 years');
.eqp off
