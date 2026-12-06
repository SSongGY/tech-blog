"""재고처럼 0 아래로 내려가지 않는 누적 합을 SQL 로 구한다.

0) 데이터 — 품목별 입출고 기록(출고 요청이 재고보다 크면 있는 만큼만 나간다)
1) SUM OVER 그대로 — 재고가 음수로 내려간다
2) MAX(0, SUM OVER) 로 자르기 — 자른 결과가 다음 행에 이어지지 않아 틀린다
3) 재귀 CTE — 앞 행의 잔량에 이번 수량을 더하고 0 에서 자른다
4) 창 함수 공식 — 누적 합 - min(0, 누적 합의 누적 최솟값)
5) 대량 데이터에서 [3]과 [4]가 같은지, VDBE 명령 수는 얼마인지
6) 실행계획
7) 위쪽 한도(창고 용량)까지 있으면 공식이 깨진다
8) 같은 시각에 두 건이 있으면 정렬 기준에 따라 잔량이 달라진다
"""
import random
import sqlite3

from dbshow import print_dataset, print_environment

MOVE_ROWS = [
    # (move_id, item, moved_at, qty) — 양수는 입고, 음수는 출고 요청
    (1, "A", "2026-12-01 09:00", 10),
    (2, "A", "2026-12-01 13:00", -4),
    (3, "A", "2026-12-02 09:00", -9),
    (4, "A", "2026-12-02 15:00", 5),
    (5, "A", "2026-12-03 10:00", -2),
    (6, "A", "2026-12-03 16:00", -6),
    (7, "A", "2026-12-04 09:00", 8),
    (8, "A", "2026-12-04 14:00", -3),
    (9, "B", "2026-12-01 09:00", 4),
    (11, "B", "2026-12-01 10:00", 5),
    (12, "B", "2026-12-01 10:00", -8),
]

DDL = """
    CREATE TABLE stock_move (
        move_id  INTEGER PRIMARY KEY,
        item     TEXT    NOT NULL,
        moved_at TEXT    NOT NULL,
        qty      INTEGER NOT NULL
    );
    CREATE INDEX stock_move_item_time ON stock_move (item, moved_at, move_id);
"""

ORDER_KEY = "moved_at, move_id"

NAIVE_SQL = f"""
    SELECT move_id, item, qty,
           SUM(qty) OVER w           AS run_sum,
           max(0, SUM(qty) OVER w)   AS clipped
    FROM stock_move
    WINDOW w AS (PARTITION BY item ORDER BY {ORDER_KEY}
                 ROWS UNBOUNDED PRECEDING)
    ORDER BY item, {ORDER_KEY}
"""

RECURSIVE_SQL = f"""
    WITH RECURSIVE numbered AS (
        SELECT item, move_id, qty,
               ROW_NUMBER() OVER (PARTITION BY item ORDER BY {ORDER_KEY}) AS rn
        FROM stock_move
    ),
    walk(item, rn, move_id, qty, balance) AS (
        SELECT item, rn, move_id, qty, max(0, qty)
        FROM numbered WHERE rn = 1
        UNION ALL
        SELECT n.item, n.rn, n.move_id, n.qty, max(0, w.balance + n.qty)
        FROM walk AS w
        JOIN numbered AS n ON n.item = w.item AND n.rn = w.rn + 1
    )
    SELECT move_id, item, qty, balance FROM walk ORDER BY item, rn
"""

# min(0, …) 는 인자 두 개짜리 스칼라 함수, MIN(…) OVER 는 창 집계다
WINDOW_SQL = f"""
    WITH s AS (
        SELECT move_id, item, moved_at, qty,
               SUM(qty) OVER (PARTITION BY item ORDER BY {ORDER_KEY}
                              ROWS UNBOUNDED PRECEDING) AS run_sum
        FROM stock_move
    )
    SELECT move_id, item, qty, run_sum,
           -min(0, MIN(run_sum) OVER w)          AS short_total,
           run_sum - min(0, MIN(run_sum) OVER w) AS balance
    FROM s
    WINDOW w AS (PARTITION BY item ORDER BY {ORDER_KEY}
                 ROWS UNBOUNDED PRECEDING)
    ORDER BY item, {ORDER_KEY}
"""

CAP_ROWS = [(1, "C", "2026-12-01 09:00", 8),
            (2, "C", "2026-12-01 10:00", 8),
            (3, "C", "2026-12-01 11:00", -5)]
CAPACITY = 10


def build_database(rows: list[tuple]) -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:", cached_statements=0)
    conn.executescript(DDL)
    conn.executemany("INSERT INTO stock_move VALUES (?, ?, ?, ?)", rows)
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


def count_vdbe(conn: sqlite3.Connection, sql: str) -> tuple[int, list[tuple]]:
    """progress handler 를 명령 1개마다 불러 실제로 돈 VDBE 명령 수를 센다."""
    steps = 0

    def tick() -> int:
        nonlocal steps
        steps += 1
        return 0

    conn.set_progress_handler(tick, 1)
    rows = conn.execute(sql).fetchall()
    conn.set_progress_handler(None, 1)
    return steps, rows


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


def make_bulk_rows(item_count: int, per_item: int) -> list[tuple]:
    rng = random.Random(20261206)  # 매번 같은 데이터
    rows = []
    move_id = 0
    for item_no in range(item_count):
        for k in range(per_item):
            move_id += 1
            moved_at = f"2026-12-01 {k // 60:02d}:{k % 60:02d}"
            rows.append((move_id, f"P{item_no:03d}", moved_at, rng.randint(-10, 9)))
    return rows


def main() -> None:
    conn = build_database(MOVE_ROWS)
    print_environment()
    print_dataset(conn)

    show("[1]·[2] SUM OVER 그대로, 그리고 max(0, …) 로 자르기", conn, NAIVE_SQL)
    recursive_rows = show("[3] 재귀 CTE", conn, RECURSIVE_SQL)
    window_rows = show("[4] 창 함수 공식", conn, WINDOW_SQL)
    same = [(r[0], r[3]) for r in recursive_rows] == [(r[0], r[5]) for r in window_rows]
    print(f"    [3]과 [4]의 잔량이 모든 행에서 같은가: {same}")
    print()
    conn.close()

    print("[5] 대량 데이터 — 품목 수 × 품목당 기록 수")
    for item_count, per_item in [(10, 100), (10, 400), (40, 100)]:
        bulk = build_database(make_bulk_rows(item_count, per_item))
        rec_steps, rec_rows = count_vdbe(bulk, RECURSIVE_SQL)
        win_steps, win_rows = count_vdbe(bulk, WINDOW_SQL)
        same = [(r[0], r[3]) for r in rec_rows] == [(r[0], r[5]) for r in win_rows]
        print(f"    {item_count:>3} × {per_item:>3} = {item_count * per_item:>5}행"
              f" | 재귀 {rec_steps:>12,} | 창 함수 {win_steps:>9,}"
              f" | 결과 같음 {same}")
        bulk.close()
    print()

    # 재귀 단계의 조인은 SQLite 가 즉석에서 만드는 자동 인덱스에 기대고 있다
    print("[5-2] PRAGMA automatic_index = OFF 로 같은 재귀 CTE")
    for item_count, per_item in [(10, 100), (10, 200)]:
        bulk = build_database(make_bulk_rows(item_count, per_item))
        bulk.execute("PRAGMA automatic_index = OFF")
        rec_steps, _ = count_vdbe(bulk, RECURSIVE_SQL)
        print(f"    {item_count:>3} × {per_item:>3} = {item_count * per_item:>5}행"
              f" | 재귀 {rec_steps:>12,}")
        bulk.close()
    print()

    conn = build_database(MOVE_ROWS)
    print("[6-1] 실행계획 — 재귀 CTE")
    print_plan(conn, RECURSIVE_SQL)
    print("[6-2] 실행계획 — 창 함수 공식")
    print_plan(conn, WINDOW_SQL)
    conn.execute("PRAGMA automatic_index = OFF")
    print("[6-3] 실행계획 — 자동 인덱스를 끈 재귀 CTE")
    print_plan(conn, RECURSIVE_SQL)
    conn.close()

    print(f"[7] 위쪽 한도가 있을 때 — 용량 {CAPACITY}")
    cap_conn = build_database(CAP_ROWS)
    capped_recursive = RECURSIVE_SQL.replace(
        "max(0, qty)", f"min({CAPACITY}, max(0, qty))").replace(
        "max(0, w.balance + n.qty)", f"min({CAPACITY}, max(0, w.balance + n.qty))")
    show("[7-1] 재귀 CTE 에 min(용량, …) 을 더하면", cap_conn, capped_recursive)
    show("[7-2] 창 함수 공식 결과에 min(용량, …) 만 씌우면", cap_conn,
         f"SELECT move_id, qty, balance, min({CAPACITY}, balance) AS capped "
         f"FROM ({WINDOW_SQL})")
    cap_conn.close()

    print("[8] 같은 시각(10:00) 두 건 — 동점을 무엇으로 푸느냐")
    tie_conn = build_database(MOVE_ROWS)
    for label, key in [("move_id 오름차순 (+5 먼저)", "moved_at, move_id"),
                       ("move_id 내림차순 (-8 먼저)", "moved_at, move_id DESC")]:
        rows = tie_conn.execute(
            RECURSIVE_SQL.replace(ORDER_KEY, key) .replace("WHERE rn = 1", "WHERE rn = 1 AND item = 'B'")
        ).fetchall()
        print(f"    {label}: " + ", ".join(f"id {r[0]}({r[2]:+d})→{r[3]}" for r in rows))
    tie_conn.close()


if __name__ == "__main__":
    main()
