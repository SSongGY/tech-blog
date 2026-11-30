"""입고 묶음과 출고를 선입선출(FIFO)로 짝짓는다 — 누적 합 구간이 겹치는 길이로.

0) 입고·출고를 누적 합 구간 [시작, 끝) 으로 바꾼다
1) 두 구간이 겹치는 길이 = 그 출고가 그 입고에서 가져간 수량
2) 출고별 매출원가, 입고별 남은 재고
3) 경계에서 닫힌 조건(<=)을 쓰면 수량 0 짝이 생긴다
4) 같은 날 입고가 둘이면 — 기본 프레임(RANGE)이 같은 누적값을 준다
5) 재고보다 많이 나가면, 그리고 누적 합은 시점을 보지 않는다
6) 실행계획
7) 반복문으로 한 FIFO 와 결과를 대조한다
"""
import random
import sqlite3
from collections import deque

from dbshow import print_dataset, print_environment


def build_database():
    conn = sqlite3.connect(":memory:")
    conn.executescript(
        """
        CREATE TABLE receipt (
            lot_id    INTEGER PRIMARY KEY,
            item      TEXT    NOT NULL,
            recv_date TEXT    NOT NULL,
            qty       INTEGER NOT NULL CHECK (qty > 0),
            unit_cost INTEGER NOT NULL
        );
        CREATE TABLE shipment (
            ship_id   INTEGER PRIMARY KEY,
            item      TEXT    NOT NULL,
            ship_date TEXT    NOT NULL,
            qty       INTEGER NOT NULL CHECK (qty > 0)
        );
        INSERT INTO receipt VALUES
            (1, 'A', '11-01', 10, 100),
            (2, 'A', '11-03',  5, 120),
            (3, 'A', '11-05',  8, 110),
            (4, 'B', '11-01',  3, 200),
            (5, 'B', '11-04',  2, 210),   -- 6번 출고보다 늦게 들어온다
            (6, 'C', '11-01',  4,  50),   -- 같은 날 입고 둘
            (7, 'C', '11-01',  6,  60);
        INSERT INTO shipment VALUES
            (1, 'A', '11-02', 4),
            (2, 'A', '11-04', 9),         -- 1번 입고 남은 6 + 2번 입고 3
            (3, 'A', '11-06', 2),         -- 2번 입고의 끝에 정확히 맞닿는다
            (4, 'A', '11-07', 6),
            (5, 'B', '11-02', 5),         -- 이 날 재고는 3뿐이다
            (6, 'B', '11-05', 2),
            (7, 'C', '11-02', 5);
        """
    )
    return conn


def show_rows(conn, sql):
    cursor = conn.execute(sql)
    print("   ", tuple(d[0] for d in cursor.description))
    for row in cursor:
        print("   ", row)


def show_plan(conn, sql):
    """sqlite3 CLI 가 그리는 것과 같은 모양의 트리로 EXPLAIN QUERY PLAN 을 찍는다."""
    rows = conn.execute("EXPLAIN QUERY PLAN " + sql).fetchall()
    children = {}
    for node_id, parent, _, detail in rows:
        children.setdefault(parent, []).append((node_id, detail))

    def walk(parent, prefix):
        nodes = children.get(parent, [])
        for i, (node_id, detail) in enumerate(nodes):
            last = i == len(nodes) - 1
            print("    " + prefix + ("`--" if last else "|--") + detail)
            walk(node_id, prefix + ("   " if last else "|  "))

    print("    QUERY PLAN")
    walk(0, "")


# 누적 합에서 자기 수량을 빼면 구간 시작, 누적 합 자체가 구간 끝이다
RANGES_TEMPLATE = """
    WITH r AS (
        SELECT lot_id, item, recv_date, qty, unit_cost,
               SUM(qty) OVER (PARTITION BY item ORDER BY {r_order} {frame}) - qty AS r_start,
               SUM(qty) OVER (PARTITION BY item ORDER BY {r_order} {frame})       AS r_end
        FROM receipt
    ), s AS (
        SELECT ship_id, item, ship_date, qty,
               SUM(qty) OVER (PARTITION BY item ORDER BY ship_date, ship_id {frame}) - qty AS s_start,
               SUM(qty) OVER (PARTITION BY item ORDER BY ship_date, ship_id {frame})       AS s_end
        FROM shipment
    )
"""

ROWS_FRAME = "ROWS UNBOUNDED PRECEDING"
RANGES = RANGES_TEMPLATE.format(r_order="recv_date, lot_id", frame=ROWS_FRAME)
# 흔한 실수: 정렬 키에 날짜만 두고 프레임을 생략한다 (기본 프레임은 RANGE)
RANGES_DEFAULT = RANGES_TEMPLATE.format(r_order="recv_date", frame="")

OPEN_OVERLAP = "r.r_start < s.s_end AND s.s_start < r.r_end"
CLOSED_OVERLAP = "r.r_start <= s.s_end AND s.s_start <= r.r_end"

MATCH_TEMPLATE = """
    SELECT s.item, s.ship_id, r.lot_id,
           MIN(r.r_end, s.s_end) - MAX(r.r_start, s.s_start) AS take_qty,
           r.unit_cost
    FROM s JOIN r ON r.item = s.item AND {cond}
"""

SQL_SHOW_RANGES_R = RANGES + "SELECT lot_id, item, recv_date, qty, r_start, r_end FROM r ORDER BY item, r_start"
SQL_SHOW_RANGES_S = RANGES + "SELECT ship_id, item, ship_date, qty, s_start, s_end FROM s ORDER BY item, s_start"

SQL_MATCH = RANGES + MATCH_TEMPLATE.format(cond=OPEN_OVERLAP) + " ORDER BY s.item, s.ship_id, r.lot_id"
SQL_MATCH_CLOSED = RANGES + MATCH_TEMPLATE.format(cond=CLOSED_OVERLAP) + " ORDER BY s.item, s.ship_id, r.lot_id"

SQL_COGS = RANGES + """
    , m AS (""" + MATCH_TEMPLATE.format(cond=OPEN_OVERLAP) + """)
    SELECT s.item, s.ship_id, s.qty AS ship_qty,
           COALESCE(SUM(m.take_qty), 0)               AS matched_qty,
           s.qty - COALESCE(SUM(m.take_qty), 0)        AS short_qty,
           COALESCE(SUM(m.take_qty * m.unit_cost), 0)  AS cogs
    FROM s LEFT JOIN m ON m.ship_id = s.ship_id
    GROUP BY s.item, s.ship_id
    ORDER BY s.item, s.ship_id
"""

SQL_REMAINING = RANGES + """
    , m AS (""" + MATCH_TEMPLATE.format(cond=OPEN_OVERLAP) + """)
    SELECT r.item, r.lot_id, r.qty, COALESCE(SUM(m.take_qty), 0) AS taken,
           r.qty - COALESCE(SUM(m.take_qty), 0) AS remaining
    FROM r LEFT JOIN m ON m.lot_id = r.lot_id
    GROUP BY r.item, r.lot_id
    ORDER BY r.item, r.lot_id
"""

SQL_DEFAULT_RANGES_C = RANGES_DEFAULT + """
    SELECT lot_id, item, recv_date, qty, r_start, r_end FROM r WHERE item = 'C' ORDER BY lot_id
"""
SQL_MATCH_DEFAULT_C = RANGES_DEFAULT + MATCH_TEMPLATE.format(cond=OPEN_OVERLAP) + """
    WHERE s.item = 'C' ORDER BY s.ship_id, r.lot_id
"""
SQL_MATCH_C = RANGES + MATCH_TEMPLATE.format(cond=OPEN_OVERLAP) + """
    WHERE s.item = 'C' ORDER BY s.ship_id, r.lot_id
"""

SQL_TIMING_B = RANGES + """
    SELECT s.ship_id, s.ship_date, r.lot_id, r.recv_date,
           MIN(r.r_end, s.s_end) - MAX(r.r_start, s.s_start) AS take_qty,
           CASE WHEN r.recv_date > s.ship_date THEN '입고 전 출고' ELSE '' END AS note
    FROM s JOIN r ON r.item = s.item AND """ + OPEN_OVERLAP + """
    WHERE s.item = 'B' ORDER BY s.ship_id, r.lot_id
"""


def fifo_by_loop(receipts, shipments):
    """입고 큐에서 앞부터 꺼내 쓰는 반복문 FIFO. SQL 결과와 대조하는 기준이다."""
    result = []
    by_item = {}
    for lot_id, item, recv_date, qty, _ in sorted(receipts, key=lambda r: (r[1], r[2], r[0])):
        by_item.setdefault(item, deque()).append([lot_id, qty])
    for ship_id, item, ship_date, qty in sorted(shipments, key=lambda s: (s[1], s[2], s[0])):
        queue = by_item.get(item, deque())
        need = qty
        while need and queue:
            lot = queue[0]
            take = min(need, lot[1])
            result.append((item, ship_id, lot[0], take))
            lot[1] -= take
            need -= take
            if lot[1] == 0:
                queue.popleft()
    return sorted(result)


def build_large(item_count, lots_per_item, seed=11):
    rng = random.Random(seed)
    receipts, shipments = [], []
    lot_id = ship_id = 0
    for i in range(item_count):
        item = f"I{i:03d}"
        for day in range(lots_per_item):
            lot_id += 1
            receipts.append((lot_id, item, f"{day:05d}", rng.randint(1, 50), rng.randint(90, 130)))
            # 출고는 입고보다 조금 더 잦고 작다
            for _ in range(rng.randint(0, 3)):
                ship_id += 1
                shipments.append((ship_id, item, f"{day:05d}", rng.randint(1, 30)))
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE receipt (lot_id INTEGER PRIMARY KEY, item TEXT, recv_date TEXT, qty INTEGER, unit_cost INTEGER)")
    conn.execute("CREATE TABLE shipment (ship_id INTEGER PRIMARY KEY, item TEXT, ship_date TEXT, qty INTEGER)")
    conn.executemany("INSERT INTO receipt VALUES (?, ?, ?, ?, ?)", receipts)
    conn.executemany("INSERT INTO shipment VALUES (?, ?, ?, ?)", shipments)
    return conn, receipts, shipments


def count_vdbe(conn, sql):
    counter = [0]

    def tick():
        counter[0] += 1
        return 0

    conn.set_progress_handler(tick, 1)
    result = conn.execute(sql).fetchall()
    conn.set_progress_handler(None, 0)
    return counter[0], result


def main():
    conn = build_database()
    print_environment()
    print_dataset(conn)

    print("[0-1] 입고를 누적 합 구간으로 — [r_start, r_end)")
    show_rows(conn, SQL_SHOW_RANGES_R)
    print("[0-2] 출고를 누적 합 구간으로 — [s_start, s_end)")
    show_rows(conn, SQL_SHOW_RANGES_S)

    print("\n[1] 겹치는 길이 = 가져간 수량 (r_start < s_end AND s_start < r_end)")
    show_rows(conn, SQL_MATCH)

    print("\n[2-1] 출고별 매출원가와 모자란 수량")
    show_rows(conn, SQL_COGS)
    print("[2-2] 입고별 남은 재고")
    show_rows(conn, SQL_REMAINING)

    print("\n[3] 닫힌 조건 (<=) 으로 겹침을 판정하면")
    rows = conn.execute(SQL_MATCH_CLOSED).fetchall()
    for row in rows:
        print("   ", row)
    print(f"    짝 {len(rows)}개 중 수량 0 인 짝 {sum(1 for r in rows if r[3] == 0)}개"
          f" (열린 조건은 {len(conn.execute(SQL_MATCH).fetchall())}개)")

    print("\n[4-1] 같은 날 입고 둘 — ORDER BY recv_date 만, 프레임 생략(기본 RANGE)")
    show_rows(conn, SQL_DEFAULT_RANGES_C)
    print("[4-2] 그 구간으로 짝지으면")
    show_rows(conn, SQL_MATCH_DEFAULT_C)
    print("[4-3] ORDER BY recv_date, lot_id ROWS UNBOUNDED PRECEDING 으로 고치면")
    show_rows(conn, SQL_MATCH_C)

    print("\n[5] 품목 B — 누적 합은 날짜를 보지 않는다")
    show_rows(conn, SQL_TIMING_B)

    print("\n[6] 실행계획 — 짝짓기 질의")
    show_plan(conn, SQL_MATCH)
    conn.close()

    print("\n[7] 반복문 FIFO 와 대조 (품목 20개, 시드 고정)")
    print(f"    {'품목당 입고':>10} {'입고 행':>8} {'출고 행':>8} {'짝 수':>8} {'VDBE 명령 수':>14}  반복문과 일치")
    for lots_per_item in (50, 200, 800):
        big, receipts, shipments = build_large(20, lots_per_item)
        ops, rows = count_vdbe(big, SQL_MATCH)
        sql_pairs = sorted((item, ship, lot, take) for item, ship, lot, take, _ in rows)
        loop_pairs = fifo_by_loop(receipts, shipments)
        print(f"    {lots_per_item:>10} {len(receipts):>8,} {len(shipments):>8,} {len(rows):>8,} "
              f"{ops:>14,}  {sql_pairs == loop_pairs}")
        big.close()


if __name__ == "__main__":
    main()
