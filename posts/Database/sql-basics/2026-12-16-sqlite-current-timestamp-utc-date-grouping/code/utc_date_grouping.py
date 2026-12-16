"""CURRENT_TIMESTAMP 는 UTC 다 — 기본값으로 찍은 시각을 날짜별로 묶을 때 어긋나는 자리.

1) DEFAULT CURRENT_TIMESTAMP 가 찍는 값이 UTC 인지 이 컴퓨터의 시계로 확인한다
2) date(created_at) 로 묶으면 한국 시각 0~9시 주문이 전날로 넘어간다
3) 한국 날짜 하루치를 고르는 두 방법 — 컬럼에 보정을 걸면 SCAN, 경계값에 걸면 SEARCH
4) 'localtime'·'utc' 수정자는 운영체제 시간대를 따른다
5) 앱이 한국 시각 문자열을 같은 컬럼에 넣으면 9시간이 두 번 더해진다
"""
import sqlite3
import time
from datetime import datetime, timezone

from dbshow import _render, print_dataset, print_environment

KST_OFFSET = "+9 hours"
KST_TO_UTC = "-9 hours"

DDL = """
    CREATE TABLE purchase (
        purchase_id INTEGER PRIMARY KEY,
        amount      INTEGER NOT NULL,
        created_at  TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    CREATE INDEX ix_purchase_created_at ON purchase (created_at);
"""

# DEFAULT 로 찍혔다면 들어갔을 UTC 값. 주석은 같은 순간의 한국 시각(KST)
PURCHASES = [
    (1, 12000, "2026-11-30 15:10:00"),  # KST 12-01 00:10
    (2, 8000, "2026-11-30 23:40:00"),   # KST 12-01 08:40
    (3, 15000, "2026-12-01 02:00:00"),  # KST 12-01 11:00
    (4, 4000, "2026-12-01 09:30:00"),   # KST 12-01 18:30
    (5, 21000, "2026-12-01 14:50:00"),  # KST 12-01 23:50
    (6, 7000, "2026-12-01 15:05:00"),   # KST 12-02 00:05
    (7, 9000, "2026-12-01 22:20:00"),   # KST 12-02 07:20
    (8, 13000, "2026-12-02 03:00:00"),  # KST 12-02 12:00
]


def show(title: str, conn: sqlite3.Connection, sql: str, params=()) -> None:
    cursor = conn.execute(sql, params)
    headers = [d[0] for d in cursor.description]
    rows = cursor.fetchall()
    aligns = [isinstance(v, (int, float)) for v in rows[0]] if rows else []
    print(title)
    for line in _render(headers, rows, aligns or [False] * len(headers)):
        print("    " + line)
    print()


def print_plan(conn: sqlite3.Connection, sql: str, params=()) -> None:
    """sqlite3 CLI 와 같은 모양으로 그린다. CLI 도 (id, parent) 두 칸으로 트리를 만든다."""
    rows = conn.execute("EXPLAIN QUERY PLAN " + sql, params).fetchall()
    children: dict[int, list] = {}
    for node_id, parent_id, _, detail in rows:
        children.setdefault(parent_id, []).append((node_id, detail))

    def walk(parent_id: int, prefix: str) -> None:
        nodes = children.get(parent_id, [])
        for i, (node_id, detail) in enumerate(nodes):
            is_last = i == len(nodes) - 1
            print(f"    {prefix}{'`--' if is_last else '|--'}{detail}")
            walk(node_id, prefix + ("   " if is_last else "|  "))

    print("    QUERY PLAN")
    walk(0, "")
    print()


def check_default_is_utc(conn: sqlite3.Connection) -> None:
    conn.execute(
        "CREATE TEMP TABLE clock_check ("
        " id INTEGER PRIMARY KEY, created_at TEXT DEFAULT CURRENT_TIMESTAMP)"
    )
    conn.execute("INSERT INTO clock_check DEFAULT VALUES")
    stored = conn.execute("SELECT created_at FROM clock_check").fetchone()[0]
    utc_now = datetime.now(timezone.utc).replace(tzinfo=None)
    drift = abs((utc_now - datetime.fromisoformat(stored)).total_seconds())
    local_gap = conn.execute(
        "SELECT round((julianday(created_at, 'localtime')"
        " - julianday(created_at)) * 24, 2) FROM clock_check"
    ).fetchone()[0]
    print("[1] DEFAULT CURRENT_TIMESTAMP 가 찍은 값")
    print(f"    저장된 문자열              : {stored}  (길이 {len(stored)})")
    print(f"    파이썬 UTC 현재 시각과 차이 : {drift:.0f}초 이내 → {drift < 2}")
    print(f"    운영체제 시간대 이름        : {time.tzname[0]}")
    print(f"    'localtime' 로 바꾸면 더해지는 시간 : {local_gap}시간")
    print()


def main() -> None:
    conn = sqlite3.connect(":memory:", cached_statements=0)
    try:
        conn.executescript(DDL)
        conn.executemany("INSERT INTO purchase VALUES (?, ?, ?)", PURCHASES)
        print_environment()
        print_dataset(conn)

        check_default_is_utc(conn)

        show("[2-A] date(created_at) 로 묶는다 — UTC 날짜", conn, """
            SELECT date(created_at) AS day, count(*) AS orders, sum(amount) AS total
            FROM purchase GROUP BY day ORDER BY day""")
        show("[2-B] date(created_at, '+9 hours') 로 묶는다 — 한국 날짜", conn, """
            SELECT date(created_at, ?) AS day, count(*) AS orders, sum(amount) AS total
            FROM purchase GROUP BY day ORDER BY day""", (KST_OFFSET,))

        on_column = "SELECT purchase_id, created_at FROM purchase WHERE date(created_at, ?) = ?"
        on_bounds = (
            "SELECT purchase_id, created_at FROM purchase"
            " WHERE created_at >= datetime(?, ?) AND created_at < datetime(?, ?)"
        )
        kst_day = ("2026-12-01", KST_TO_UTC, "2026-12-02", KST_TO_UTC)
        show("[3-A] 한국 12-01 주문 — 컬럼 쪽에 '+9 hours'", conn, on_column,
             (KST_OFFSET, "2026-12-01"))
        print_plan(conn, on_column, (KST_OFFSET, "2026-12-01"))
        show("[3-B] 한국 12-01 주문 — 경계값을 UTC 로 바꿔 둔다", conn, on_bounds, kst_day)
        print_plan(conn, on_bounds, kst_day)
        show("[3-C] 경계값이 실제로 무엇이 되는가", conn, """
            SELECT datetime('2026-12-01', '-9 hours') AS lower_bound,
                   datetime('2026-12-02', '-9 hours') AS upper_bound""")
        # 계획에는 >= 가 > 로 찍힌다. 경계값 행이 실제로 들어오는지 따로 본다
        show("[3-D] 경계에 걸친 값 — 두 조건이 같은 답을 내는가", conn, """
            WITH probe(created_at) AS (VALUES
                ('2026-11-30 14:59:59'), ('2026-11-30 15:00:00'),
                ('2026-12-01 14:59:59'), ('2026-12-01 15:00:00'))
            SELECT created_at,
                   date(created_at, '+9 hours') = '2026-12-01' AS on_column,
                   (created_at >= datetime('2026-12-01', '-9 hours')
                    AND created_at < datetime('2026-12-02', '-9 hours')) AS on_bounds
            FROM probe""")

        show("[4] 'localtime' 과 '+9 hours', 'utc' — 이 컴퓨터에서", conn, """
            SELECT purchase_id, created_at,
                   datetime(created_at, 'localtime') AS by_localtime,
                   datetime(created_at, '+9 hours')  AS by_offset,
                   datetime(datetime(created_at, 'localtime'), 'utc') AS back_to_utc
            FROM purchase WHERE purchase_id IN (1, 6)""")

        # 앱이 한국 시각을 그대로 문자열로 만들어 넣은 행
        conn.execute("INSERT INTO purchase VALUES (9, 5000, '2026-12-01 16:30:00')")
        show("[5-A] 9번은 앱이 한국 시각 16:30 을 그대로 넣었다", conn, """
            SELECT purchase_id, created_at, datetime(created_at, '+9 hours') AS as_kst
            FROM purchase WHERE purchase_id IN (4, 9)""")
        show("[5-B] 한국 날짜로 묶으면 9번이 12-02 로 간다", conn, """
            SELECT date(created_at, ?) AS day, count(*) AS orders,
                   group_concat(purchase_id) AS ids
            FROM purchase GROUP BY day ORDER BY day""", (KST_OFFSET,))
    finally:
        conn.close()


if __name__ == "__main__":
    main()
