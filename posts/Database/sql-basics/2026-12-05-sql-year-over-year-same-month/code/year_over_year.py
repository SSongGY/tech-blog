"""월별 매출을 전년 같은 달과 나란히 놓고, 날짜를 1년 밀 때 생기는 일을 본다.

0) 데이터 — 월 합계 표(2025-03 은 휴점으로 행이 없다)와 2월 말 일별 매출 표
1) LAG(amount, 12) — 행 12개 앞을 집는다. 빠진 달이 있으면 엉뚱한 달이 온다
2) date(월, '-1 year') 로 자기 조인 — 빠진 달은 NULL 로 드러난다
3) date 수정자가 없는 날짜를 만드는 자리 — 2월 29일, 3월 31일
4) 일별 자기 조인 — 2024 년 날짜를 1년 빼서 2023 년에 붙인다 (ceiling / floor)
5) 기간 합계를 비교할 때 — 조인 합계와 범위 합계
6) 실행계획 — date() 를 어느 쪽 컬럼에 씌우느냐
"""
import sqlite3

from dbshow import print_dataset, print_environment

MONTH_ROWS = [
    # (sale_month, amount) — 2025-03 은 휴점이라 행이 없다
    ("2025-01-01", 120), ("2025-02-01", 110), ("2025-04-01", 150),
    ("2025-05-01", 160), ("2025-06-01", 170), ("2025-07-01", 165),
    ("2025-08-01", 180), ("2025-09-01", 175), ("2025-10-01", 190),
    ("2025-11-01", 200), ("2025-12-01", 260), ("2026-01-01", 130),
    ("2026-02-01", 125), ("2026-03-01", 140), ("2026-04-01", 155),
    ("2026-05-01", 172), ("2026-06-01", 180),
]

DAY_ROWS = [
    ("2023-02-27", 10), ("2023-02-28", 11), ("2023-03-01", 30), ("2023-03-02", 12),
    ("2024-02-27", 13), ("2024-02-28", 14), ("2024-02-29", 15), ("2024-03-01", 16),
    ("2024-03-02", 17),
]

DDL = """
    CREATE TABLE month_total (
        sale_month TEXT PRIMARY KEY,   -- 그 달 1일, 'YYYY-MM-01'
        amount     INTEGER NOT NULL
    );
    CREATE TABLE daily_sale (
        sale_date TEXT PRIMARY KEY,    -- 'YYYY-MM-DD'
        amount    INTEGER NOT NULL
    );
"""

LAG_SQL = """
    SELECT sale_month,
           amount,
           LAG(sale_month, 12) OVER (ORDER BY sale_month) AS lag_month,
           LAG(amount, 12)     OVER (ORDER BY sale_month) AS lag_amount
    FROM month_total
    ORDER BY sale_month
"""

# 전년 달을 키로 만들어 붙인다. 짝이 없으면 LEFT JOIN 이 NULL 을 남긴다
SELF_JOIN_SQL = """
    SELECT c.sale_month,
           c.amount,
           p.sale_month AS prev_month,
           p.amount     AS prev_amount,
           ROUND(100.0 * (c.amount - p.amount) / p.amount, 1) AS growth_pct
    FROM month_total AS c
    LEFT JOIN month_total AS p
           ON p.sale_month = date(c.sale_month, '-1 year')
    WHERE c.sale_month >= '2026-01-01'
    ORDER BY c.sale_month
"""

MODIFIER_SQL = """
    SELECT '2024-02-29 -1 year'        , date('2024-02-29', '-1 year')
    UNION ALL SELECT '2024-02-29 -1 year floor'  , date('2024-02-29', '-1 year', 'floor')
    UNION ALL SELECT '2024-02-29 +1 year'        , date('2024-02-29', '+1 year')
    UNION ALL SELECT '2025-03-31 -1 month'       , date('2025-03-31', '-1 month')
    UNION ALL SELECT '2025-03-31 -1 month floor' , date('2025-03-31', '-1 month', 'floor')
    UNION ALL SELECT '2025-03-31 start of month -1 month',
                     date('2025-03-31', 'start of month', '-1 month')
    UNION ALL SELECT '2024-03-01 -365 days'      , date('2024-03-01', '-365 days')
"""

DAILY_JOIN_SQL = """
    SELECT c.sale_date,
           c.amount,
           date(c.sale_date, '-1 year' {mode}) AS prev_key,
           p.amount AS prev_amount
    FROM daily_sale AS c
    LEFT JOIN daily_sale AS p
           ON p.sale_date = date(c.sale_date, '-1 year' {mode})
    WHERE c.sale_date BETWEEN '2024-02-27' AND '2024-03-02'
    ORDER BY c.sale_date
"""

JOIN_TOTAL_SQL = """
    SELECT SUM(c.amount), SUM(p.amount)
    FROM daily_sale AS c
    LEFT JOIN daily_sale AS p
           ON p.sale_date = date(c.sale_date, '-1 year' {mode})
    WHERE c.sale_date BETWEEN '2024-02-27' AND '2024-03-02'
"""

# 기간의 양 끝만 1년 밀고, 그 범위의 행을 그대로 더한다
RANGE_TOTAL_SQL = """
    SELECT (SELECT SUM(amount) FROM daily_sale
             WHERE sale_date BETWEEN '2024-02-27' AND '2024-03-02'),
           (SELECT SUM(amount) FROM daily_sale
             WHERE sale_date BETWEEN date('2024-02-27', '-1 year')
                                 AND date('2024-03-02', '-1 year'))
"""

PLAN_PREV_SIDE_SQL = """
    SELECT c.sale_month, p.amount
    FROM month_total AS c
    LEFT JOIN month_total AS p ON p.sale_month = date(c.sale_month, '-1 year')
"""

PLAN_CURR_SIDE_SQL = """
    SELECT c.sale_month, p.amount
    FROM month_total AS c
    LEFT JOIN month_total AS p ON date(p.sale_month, '+1 year') = c.sale_month
"""


def build_database() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.executescript(DDL)
    conn.executemany("INSERT INTO month_total VALUES (?, ?)", MONTH_ROWS)
    conn.executemany("INSERT INTO daily_sale VALUES (?, ?)", DAY_ROWS)
    conn.commit()
    return conn


def show(title: str, conn: sqlite3.Connection, sql: str) -> list[tuple]:
    print(title)
    cursor = conn.execute(sql)
    print("    " + str(tuple(d[0] for d in cursor.description)))
    rows = cursor.fetchall()
    for row in rows:
        print("    " + str(row))
    print()
    return rows


def print_plan(conn: sqlite3.Connection, sql: str) -> None:
    """EXPLAIN QUERY PLAN 의 (id, parent) 로 sqlite3 CLI 와 같은 트리를 그린다."""
    plan = conn.execute("EXPLAIN QUERY PLAN " + sql).fetchall()
    children: dict[int, list[tuple]] = {}
    for node_id, parent_id, _, detail in plan:
        children.setdefault(parent_id, []).append((node_id, detail))

    def walk(parent_id: int, prefix: str) -> None:
        nodes = children.get(parent_id, [])
        for i, (node_id, detail) in enumerate(nodes):
            last = i == len(nodes) - 1
            print("    " + prefix + ("`--" if last else "|--") + detail)
            walk(node_id, prefix + ("   " if last else "|  "))

    print("    QUERY PLAN")
    walk(0, "")
    print()


def main() -> None:
    conn = build_database()
    print_environment()
    print_dataset(conn)

    show("[1] LAG(amount, 12) — 2026 년 행만 보면", conn,
         "SELECT * FROM (" + LAG_SQL + ") WHERE sale_month >= '2026-01-01'")
    show("[2] date(월, '-1 year') 로 LEFT JOIN", conn, SELF_JOIN_SQL)
    show("[3] date 수정자 결과", conn, MODIFIER_SQL)

    show("[4-1] 일별 조인 — 기본(ceiling)", conn, DAILY_JOIN_SQL.format(mode=""))
    show("[4-2] 일별 조인 — floor", conn, DAILY_JOIN_SQL.format(mode=", 'floor'"))

    print("[5] 2024-02-27 ~ 03-02 와 전년 같은 기간의 합계")
    ceiling_total = conn.execute(JOIN_TOTAL_SQL.format(mode="")).fetchone()
    floor_total = conn.execute(JOIN_TOTAL_SQL.format(mode=", 'floor'")).fetchone()
    range_total = conn.execute(RANGE_TOTAL_SQL).fetchone()
    print("    조인 합계(ceiling) : 올해 {}, 전년 {}".format(*ceiling_total))
    print("    조인 합계(floor)   : 올해 {}, 전년 {}".format(*floor_total))
    print("    범위 합계          : 올해 {}, 전년 {}".format(*range_total))
    print()

    print("[6-1] 실행계획 — 전년 쪽 키를 그대로 두고 올해 쪽에 date()")
    print_plan(conn, PLAN_PREV_SIDE_SQL)
    print("[6-2] 실행계획 — 전년 쪽 컬럼에 date() 를 씌우면")
    print_plan(conn, PLAN_CURR_SIDE_SQL)
    conn.close()


if __name__ == "__main__":
    main()
