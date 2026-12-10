"""두 날짜 사이 영업일을 SQLite 로 세는 두 가지 방법을 맞춰 본다.

0) 데이터 — 문의 6건(접수일·완료일)과 사내 휴무일 3일. 휴무일 하나는 토요일이다
1) strftime('%w') 요일 번호 — 0 이 일요일, 6 이 토요일. 결과는 TEXT 다
   1-1) 숫자 0·6 과 비교하면 한 건도 걸리지 않는다
2) 방법 A: 재귀 CTE 로 날짜를 하루씩 펼쳐 평일이면서 휴무일이 아닌 날을 센다
3) 방법 B: 월요일 기준일부터 센 평일 수의 차로 바로 계산하고, 평일에 낀 휴무일만 뺀다
   3-1) 휴무일을 요일 확인 없이 빼면 토요일 휴무일을 두 번 뺀다
4) 끝날을 넣느냐 — julianday 차, 양 끝 포함, 접수 다음 날부터 세기
5) 방법 A·B 를 60일 구간의 모든 (시작, 끝) 쌍에 돌려 어긋나는 쌍이 있는지 센다
6) 달력 표를 만들어 두고 "접수 후 3영업일째" 기한을 구한다
"""
import sqlite3

from dbshow import print_dataset, print_environment

TICKET_ROWS = [
    # (received_on, closed_on) — 'YYYY-MM-DD' 문자열
    ("2026-03-02", "2026-03-06"),
    ("2026-03-06", "2026-03-09"),
    ("2026-03-07", "2026-03-10"),
    ("2026-03-10", "2026-03-10"),
    ("2026-03-13", "2026-03-23"),
    ("2026-03-27", "2026-04-03"),
]

HOLIDAY_ROWS = [
    ("2026-03-18", "창립기념일"),
    ("2026-03-28", "체육대회 대체 휴무"),  # 토요일에 겹친 휴무일
    ("2026-04-01", "전사 휴무"),
]

DDL = """
    CREATE TABLE ticket (
        ticket_id   INTEGER PRIMARY KEY,
        received_on TEXT NOT NULL,
        closed_on   TEXT NOT NULL
    );
    CREATE TABLE holiday (
        holiday_on TEXT PRIMARY KEY,
        reason     TEXT NOT NULL
    );
"""

# 2001-01-01 은 월요일이다([1] 에서 확인). 이날부터 n 일 동안의 평일 수는
# (n / 7) * 5 + min(n % 7, 5) — 한 주의 앞 5일이 평일이기 때문이다
WEEKDAYS_BEFORE = """
    ((CAST(julianday({d}) - julianday('2001-01-01') AS INTEGER) / 7) * 5
     + min(CAST(julianday({d}) - julianday('2001-01-01') AS INTEGER) % 7, 5))
"""


def weekdays_between(start: str, end: str) -> str:
    """[start, end] 양 끝을 포함한 평일 수를 내는 SQL 식."""
    end_next = f"date({end}, '+1 day')"
    return (f"({WEEKDAYS_BEFORE.format(d=end_next)}"
            f" - {WEEKDAYS_BEFORE.format(d=start)})")


def build_database() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.executescript(DDL)
    conn.executemany("INSERT INTO ticket (received_on, closed_on) VALUES (?, ?)",
                     TICKET_ROWS)
    conn.executemany("INSERT INTO holiday VALUES (?, ?)", HOLIDAY_ROWS)
    return conn


def show(conn: sqlite3.Connection, title: str, sql: str) -> None:
    cursor = conn.execute(sql)
    rows = cursor.fetchall()
    print(title)
    print("    " + str(tuple(col[0] for col in cursor.description)))
    for row in rows:
        print("    " + str(row))
    print()


CALENDAR_COUNT = """
    WITH RECURSIVE day(ticket_id, d, closed_on) AS (
        SELECT ticket_id, received_on, closed_on FROM ticket
        UNION ALL
        SELECT ticket_id, date(d, '+1 day'), closed_on FROM day
        WHERE d < closed_on
    )
    SELECT ticket_id, COUNT(*) AS business_days
    FROM day
    WHERE strftime('%w', d) NOT IN ('0', '6')
      AND d NOT IN (SELECT holiday_on FROM holiday)
    GROUP BY ticket_id
"""


def main() -> None:
    conn = build_database()
    print_environment()
    print_dataset(conn)

    show(conn, "[1] strftime('%w') 요일 번호",
         """SELECT d, strftime('%w', d) AS dow, typeof(strftime('%w', d)) AS dow_type
            FROM (SELECT '2001-01-01' AS d UNION ALL SELECT '2026-03-01'
                  UNION ALL SELECT '2026-03-07' UNION ALL SELECT '2026-03-28')""")

    show(conn, "[1-1] 주말 판정 — 문자열과 비교 vs 숫자와 비교",
         """SELECT d,
                   strftime('%w', d) IN ('0', '6') AS weekend_text,
                   strftime('%w', d) IN (0, 6)     AS weekend_number,
                   CAST(strftime('%w', d) AS INTEGER) IN (0, 6) AS weekend_cast
            FROM (SELECT '2026-03-07' AS d UNION ALL SELECT '2026-03-08'
                  UNION ALL SELECT '2026-03-09')""")

    show(conn, "[2] 방법 A — 날짜를 펼쳐 센 영업일 (양 끝 포함)",
         CALENDAR_COUNT.replace("GROUP BY ticket_id",
                                "GROUP BY ticket_id ORDER BY ticket_id"))

    formula = weekdays_between("t.received_on", "t.closed_on")
    show(conn, "[3] 방법 B — 평일 수 식에서 평일 휴무일만 뺀 영업일",
         f"""SELECT t.ticket_id, t.received_on, t.closed_on,
                    {formula} AS weekdays,
                    (SELECT COUNT(*) FROM holiday h
                     WHERE h.holiday_on BETWEEN t.received_on AND t.closed_on
                       AND strftime('%w', h.holiday_on) NOT IN ('0', '6'))
                        AS weekday_holidays,
                    {formula}
                    - (SELECT COUNT(*) FROM holiday h
                       WHERE h.holiday_on BETWEEN t.received_on AND t.closed_on
                         AND strftime('%w', h.holiday_on) NOT IN ('0', '6'))
                        AS business_days
             FROM ticket t ORDER BY t.ticket_id""")

    show(conn, "[3-1] 휴무일을 요일 확인 없이 빼면",
         f"""SELECT t.ticket_id,
                    {formula}
                    - (SELECT COUNT(*) FROM holiday h
                       WHERE h.holiday_on BETWEEN t.received_on AND t.closed_on)
                        AS business_days_wrong
             FROM ticket t ORDER BY t.ticket_id""")

    show(conn, "[4] 끝날을 넣느냐에 따라 갈리는 일수",
         f"""SELECT t.ticket_id, t.received_on, t.closed_on,
                    CAST(julianday(t.closed_on) - julianday(t.received_on) AS INTEGER)
                        AS julian_diff,
                    {formula} AS weekdays_inclusive,
                    {weekdays_between("date(t.received_on, '+1 day')", "t.closed_on")}
                        AS weekdays_after_receipt
             FROM ticket t ORDER BY t.ticket_id""")

    # 5) 60일 구간의 모든 (시작 <= 끝) 쌍에서 A 와 B 를 맞춰 본다
    conn.executescript("""
        CREATE TABLE span_day AS
        WITH RECURSIVE s(d) AS (
            SELECT '2026-03-01' UNION ALL
            SELECT date(d, '+1 day') FROM s WHERE d < '2026-04-29'
        ) SELECT d FROM s;
        CREATE TABLE span_pair AS
        SELECT a.d AS start_on, b.d AS end_on
        FROM span_day a JOIN span_day b ON a.d <= b.d;
    """)
    show(conn, "[5] 두 방법을 모든 (시작, 끝) 쌍에 맞춰 보기",
         f"""WITH by_calendar AS (
                 SELECT p.start_on, p.end_on,
                        (SELECT COUNT(*) FROM span_day c
                         WHERE c.d BETWEEN p.start_on AND p.end_on
                           AND strftime('%w', c.d) NOT IN ('0', '6')) AS a_count,
                        {weekdays_between("p.start_on", "p.end_on")} AS b_count
                 FROM span_pair p
             )
             SELECT COUNT(*) AS pairs,
                    SUM(a_count = b_count) AS matched,
                    SUM(a_count <> b_count) AS mismatched
             FROM by_calendar""")

    # 6) 달력 표 — 영업일 여부를 미리 계산해 저장해 둔다
    conn.executescript("""
        CREATE TABLE work_calendar (
            cal_on          TEXT PRIMARY KEY,
            is_business_day INTEGER NOT NULL
        );
        INSERT INTO work_calendar
        SELECT d,
               strftime('%w', d) NOT IN ('0', '6')
               AND d NOT IN (SELECT holiday_on FROM holiday)
        FROM span_day;
    """)
    show(conn, "[6] 접수 후 3영업일째 기한 (접수일은 세지 않는다)",
         """SELECT t.ticket_id, t.received_on,
                   (SELECT c.cal_on FROM work_calendar c
                    WHERE c.cal_on > t.received_on AND c.is_business_day = 1
                    ORDER BY c.cal_on LIMIT 1 OFFSET 2) AS due_on,
                   t.closed_on,
                   t.closed_on <= (SELECT c.cal_on FROM work_calendar c
                                   WHERE c.cal_on > t.received_on
                                     AND c.is_business_day = 1
                                   ORDER BY c.cal_on LIMIT 1 OFFSET 2) AS on_time
            FROM ticket t ORDER BY t.ticket_id""")

    conn.close()


if __name__ == "__main__":
    main()
