"""판매가 없는 날이 일별 집계에서 사라지는 것과, 그 상태로 낸 이동 평균이 어긋나는 것을 본다."""
import sqlite3

from dbshow import _render, print_dataset, print_environment

# (sale_date, channel, amount) — 12-03, 12-04, 12-08, 12-09, 12-10, 12-12 에는 판매가 없다
SALES = [
    ("2026-12-01", "store", 100), ("2026-12-01", "online", 20),
    ("2026-12-02", "store", 80),
    ("2026-12-05", "online", 60), ("2026-12-05", "store", 40),
    ("2026-12-06", "store", 90),
    ("2026-12-07", "online", 30),
    ("2026-12-11", "store", 70),
    ("2026-12-13", "online", 50),
    ("2026-12-14", "store", 110),
]

# 달력의 시작과 끝은 데이터가 아니라 보고서 기간에서 정한다
CALENDAR = """
WITH RECURSIVE calendar(day) AS (
    SELECT :start_day
    UNION ALL
    SELECT date(day, '+1 day') FROM calendar WHERE day < :end_day
)
"""

DAILY_SPARSE = """
SELECT sale_date AS day, SUM(amount) AS total
FROM sale
GROUP BY sale_date
"""

DAILY_FILLED = CALENDAR + """
SELECT c.day, COALESCE(SUM(s.amount), 0) AS total
FROM calendar AS c
LEFT JOIN sale AS s ON s.sale_date = c.day
GROUP BY c.day
"""

PERIOD = {"start_day": "2026-12-01", "end_day": "2026-12-14"}


def show(conn: sqlite3.Connection, title: str, sql: str, params=()) -> None:
    cursor = conn.execute(sql, params)
    headers = [column[0] for column in cursor.description]
    rows = [tuple("NULL" if value is None else value for value in row) for row in cursor]
    aligns = [not isinstance(rows[0][i], str) if rows else False for i in range(len(headers))]
    print(f"\n== {title} ==  ({len(rows)}행)")
    for line in _render(headers, rows, aligns):
        print("  " + line)


def print_plan(conn: sqlite3.Connection, sql: str, params=()) -> None:
    """EXPLAIN QUERY PLAN 의 (id, parent) 로 sqlite3 CLI 와 같은 트리를 그린다."""
    rows = conn.execute("EXPLAIN QUERY PLAN " + sql, params).fetchall()
    children: dict[int, list[tuple[int, str]]] = {}
    for node_id, parent_id, _, detail in rows:
        children.setdefault(parent_id, []).append((node_id, detail))

    def walk(parent_id: int, prefix: str) -> None:
        kids = children.get(parent_id, [])
        for index, (node_id, detail) in enumerate(kids):
            last = index == len(kids) - 1
            print(f"{prefix}{'`--' if last else '|--'}{detail}")
            walk(node_id, prefix + ("   " if last else "|  "))

    print("QUERY PLAN")
    walk(0, "")


def build_database() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.execute(
        "CREATE TABLE sale ("
        " sale_id INTEGER PRIMARY KEY,"
        " sale_date TEXT NOT NULL,"
        " channel TEXT NOT NULL,"
        " amount INTEGER NOT NULL)"
    )
    conn.executemany(
        "INSERT INTO sale (sale_date, channel, amount) VALUES (?, ?, ?)", SALES
    )
    return conn


def main() -> None:
    conn = build_database()
    print_environment()
    print_dataset(conn, max_rows=20)

    show(conn, "[1] 일별 합계 — GROUP BY 만", DAILY_SPARSE + " ORDER BY day")
    show(conn, "[2] 달력 CTE + LEFT JOIN", DAILY_FILLED + " ORDER BY c.day", PERIOD)

    # 7일 이동 평균: 빈 날이 빠진 상태에서 ROWS 프레임은 '앞 6행' 이지 '앞 6일' 이 아니다
    show(conn, "[3] 빈 날이 빠진 채 ROWS 6 PRECEDING", f"""
        SELECT day, total,
               MIN(day) OVER w AS frame_start,
               COUNT(*) OVER w AS rows_in_frame,
               ROUND(AVG(total) OVER w, 1) AS avg_7
        FROM ({DAILY_SPARSE})
        WINDOW w AS (ORDER BY day ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)
        ORDER BY day""")

    show(conn, "[4] 빈 날이 빠진 채 RANGE 6 PRECEDING (julianday)", f"""
        SELECT day, total,
               MIN(day) OVER w AS frame_start,
               COUNT(*) OVER w AS rows_in_frame,
               ROUND(AVG(total) OVER w, 1) AS avg_7,
               ROUND(SUM(total) OVER w / 7.0, 1) AS sum_div_7
        FROM ({DAILY_SPARSE})
        WINDOW w AS (ORDER BY julianday(day) RANGE BETWEEN 6 PRECEDING AND CURRENT ROW)
        ORDER BY day""")

    show(conn, "[5] 달력으로 채운 뒤 ROWS 6 PRECEDING", CALENDAR + """
        , daily AS (
            SELECT c.day, COALESCE(SUM(s.amount), 0) AS total
            FROM calendar AS c
            LEFT JOIN sale AS s ON s.sale_date = c.day
            GROUP BY c.day
        )
        SELECT day, total,
               MIN(day) OVER w AS frame_start,
               COUNT(*) OVER w AS rows_in_frame,
               ROUND(AVG(total) OVER w, 1) AS avg_7
        FROM daily
        WINDOW w AS (ORDER BY day ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)
        ORDER BY day""", PERIOD)

    # 채널 조건을 WHERE 에 두면 LEFT JOIN 으로 살린 빈 날이 다시 사라진다
    show(conn, "[6] 온라인만 — 조건을 WHERE 에", CALENDAR + """
        SELECT c.day, COALESCE(SUM(s.amount), 0) AS total
        FROM calendar AS c
        LEFT JOIN sale AS s ON s.sale_date = c.day
        WHERE s.channel = 'online'
        GROUP BY c.day ORDER BY c.day""", PERIOD)

    show(conn, "[7] 온라인만 — 조건을 ON 에", CALENDAR + """
        SELECT c.day, COALESCE(SUM(s.amount), 0) AS total
        FROM calendar AS c
        LEFT JOIN sale AS s ON s.sale_date = c.day AND s.channel = 'online'
        GROUP BY c.day ORDER BY c.day""", PERIOD)

    # 기간을 데이터의 MIN/MAX 로 잡으면 앞뒤의 빈 날은 영영 안 나온다
    show(conn, "[8] 기간을 데이터에서 잡을 때 (보고 기간 11-29 ~ 12-16)", """
        WITH RECURSIVE calendar(day) AS (
            SELECT MIN(sale_date) FROM sale
            UNION ALL
            SELECT date(day, '+1 day') FROM calendar
            WHERE day < (SELECT MAX(sale_date) FROM sale)
        )
        SELECT COUNT(*) AS days, MIN(day) AS first_day, MAX(day) AS last_day
        FROM calendar""")

    print("\n== [9] 날짜 표기가 섞이면 조인이 빗나간다 ==")
    conn.execute("INSERT INTO sale (sale_date, channel, amount) VALUES ('2026-12-3', 'store', 999)")
    show(conn, "12-03 의 합계", DAILY_FILLED + " HAVING c.day = '2026-12-03'", PERIOD)
    print("  date('2026-12-3') ->", conn.execute("SELECT date('2026-12-3')").fetchone()[0])
    conn.execute("DELETE FROM sale WHERE sale_date = '2026-12-3'")

    print("\n== 실행계획: 달력 + LEFT JOIN (sale 인덱스 없음) ==")
    print_plan(conn, DAILY_FILLED, PERIOD)
    conn.execute("CREATE INDEX idx_sale_date ON sale (sale_date)")
    print("\n== 실행계획: sale_date 인덱스 ==")
    print_plan(conn, DAILY_FILLED, PERIOD)
    conn.close()


if __name__ == "__main__":
    main()
