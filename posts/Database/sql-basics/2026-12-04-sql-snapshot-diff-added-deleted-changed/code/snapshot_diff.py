"""어제와 오늘 상품 스냅샷을 비교해 추가·삭제·변경·그대로를 가른다.

0) 데이터 — 같은 상품 표를 어제(product_prev)와 오늘(product_curr) 두 번 떠 두었다
1) FULL OUTER JOIN + IS NOT — 한 질의로 네 가지 상태를 붙인다
2) 같은 질의를 <> 로 쓰면 — NULL 이 낀 변경을 놓친다
3) EXCEPT 두 방향 — 바뀐 행을 집합 차로 찾는다
4) FULL OUTER JOIN 이 없던 버전(3.39 미만)을 위한 LEFT JOIN 두 번 + UNION ALL
5) 세 방법이 같은 답을 내는지
6) 오늘 스냅샷을 타입 없는 표로 받으면 — 조인과 EXCEPT 가 갈린다
7) 적재 시각 컬럼까지 비교하면 — 전부 변경이 된다
8) 실행계획과 VDBE 명령 수
"""
import random
import sqlite3

from dbshow import print_dataset, print_environment

PREV_ROWS = [
    # (product_id, name, price, stock)
    (1, "볼펜", 1200, 50),
    (2, "공책", 3000, 20),
    (3, "지우개", 500, None),     # 재고를 아직 안 셌다
    (4, "자", 900, 15),
    (5, "풀", 1500, 8),
]

CURR_ROWS = [
    (1, "볼펜", 1200, 50),        # 그대로
    (2, "공책", 3200, 20),        # 가격만 바뀜
    (3, "지우개", 500, 30),       # 재고 NULL → 30
    (5, "풀", 1500, None),        # 재고 8 → NULL
    (6, "형광펜", 1800, 12),      # 새로 생김 (4 번 자는 사라짐)
]

DDL = """
    CREATE TABLE product_prev (
        product_id INTEGER PRIMARY KEY,
        name       TEXT    NOT NULL,
        price      INTEGER NOT NULL,
        stock      INTEGER
    );
    CREATE TABLE product_curr (
        product_id INTEGER PRIMARY KEY,
        name       TEXT    NOT NULL,
        price      INTEGER NOT NULL,
        stock      INTEGER
    );
"""

# IS NOT 은 NULL 끼리를 같다고, NULL 과 값을 다르다고 본다
FULL_JOIN_SQL = """
    SELECT COALESCE(c.product_id, p.product_id) AS product_id,
           CASE
               WHEN p.product_id IS NULL THEN 'added'
               WHEN c.product_id IS NULL THEN 'deleted'
               WHEN p.name  IS NOT c.name
                 OR p.price IS NOT c.price
                 OR p.stock IS NOT c.stock THEN 'changed'
               ELSE 'same'
           END AS diff_state
    FROM product_prev AS p
    FULL OUTER JOIN product_curr AS c ON c.product_id = p.product_id
    ORDER BY 1
"""

FULL_JOIN_NE_SQL = FULL_JOIN_SQL.replace("IS NOT", "<>")

# 집합 연산은 NULL 끼리를 같은 값으로 친다. 내용이 다른 행만 남는다
EXCEPT_SQL = """
    WITH new_side AS (
        SELECT * FROM product_curr EXCEPT SELECT * FROM product_prev
    ),
    old_side AS (
        SELECT * FROM product_prev EXCEPT SELECT * FROM product_curr
    )
    SELECT COALESCE(n.product_id, o.product_id) AS product_id,
           CASE
               WHEN o.product_id IS NULL THEN 'added'
               WHEN n.product_id IS NULL THEN 'deleted'
               ELSE 'changed'
           END AS diff_state
    FROM new_side AS n
    FULL OUTER JOIN old_side AS o ON o.product_id = n.product_id
    ORDER BY 1
"""

# EXCEPT 결과끼리 맞대지 않고, 바뀐 키만 모아 원래 표의 기본키로 확인한다
EXCEPT_KEYED_SQL = """
    WITH diff_key AS (
        SELECT product_id FROM (
            SELECT * FROM product_curr EXCEPT SELECT * FROM product_prev
        )
        UNION
        SELECT product_id FROM (
            SELECT * FROM product_prev EXCEPT SELECT * FROM product_curr
        )
    )
    SELECT k.product_id,
           CASE
               WHEN NOT EXISTS (SELECT 1 FROM product_prev AS p
                                WHERE p.product_id = k.product_id) THEN 'added'
               WHEN NOT EXISTS (SELECT 1 FROM product_curr AS c
                                WHERE c.product_id = k.product_id) THEN 'deleted'
               ELSE 'changed'
           END AS diff_state
    FROM diff_key AS k
    ORDER BY 1
"""

# FULL OUTER JOIN 이 없는 3.39 미만에서도 도는 모양
LEFT_UNION_SQL = """
    SELECT p.product_id,
           CASE
               WHEN c.product_id IS NULL THEN 'deleted'
               WHEN p.name  IS NOT c.name
                 OR p.price IS NOT c.price
                 OR p.stock IS NOT c.stock THEN 'changed'
               ELSE 'same'
           END AS diff_state
    FROM product_prev AS p
    LEFT JOIN product_curr AS c ON c.product_id = p.product_id
    UNION ALL
    SELECT c.product_id, 'added'
    FROM product_curr AS c
    WHERE NOT EXISTS (
        SELECT 1 FROM product_prev AS p WHERE p.product_id = c.product_id
    )
    ORDER BY 1
"""


def build_database() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.executescript(DDL)
    conn.executemany("INSERT INTO product_prev VALUES (?, ?, ?, ?)", PREV_ROWS)
    conn.executemany("INSERT INTO product_curr VALUES (?, ?, ?, ?)", CURR_ROWS)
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


def changed_only(rows: list[tuple]) -> list[tuple]:
    """EXCEPT 방식은 그대로인 행을 내지 않으므로, 비교할 때 same 을 뺀다."""
    return [row for row in rows if row[1] != "same"]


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


def count_vdbe(conn: sqlite3.Connection, sql: str) -> tuple[int, list[tuple]]:
    steps = 0

    def tick() -> int:
        nonlocal steps
        steps += 1
        return 0

    conn.set_progress_handler(tick, 1)
    try:
        rows = conn.execute(sql).fetchall()
    finally:
        conn.set_progress_handler(None, 1)
    return steps, rows


def build_large(row_count: int, change_rate: float) -> sqlite3.Connection:
    """어제 row_count 행, 오늘은 일부를 고치고 지우고 새로 넣는다 (시드 고정)."""
    rng = random.Random(20261204)
    conn = sqlite3.connect(":memory:")
    conn.executescript(DDL)
    prev = [
        (i, f"item-{i}", rng.randrange(500, 50000, 100), rng.choice([None, *range(100)]))
        for i in range(1, row_count + 1)
    ]
    curr = []
    for product_id, name, price, stock in prev:
        roll = rng.random()
        if roll < change_rate / 2:
            continue                                   # 삭제
        if roll < change_rate:
            price += 100                               # 변경
        curr.append((product_id, name, price, stock))
    extra = int(row_count * change_rate / 2)
    for i in range(row_count + 1, row_count + extra + 1):
        curr.append((i, f"item-{i}", 1000, 1))         # 추가
    conn.executemany("INSERT INTO product_prev VALUES (?, ?, ?, ?)", prev)
    conn.executemany("INSERT INTO product_curr VALUES (?, ?, ?, ?)", curr)
    conn.commit()
    return conn


def main() -> None:
    conn = build_database()
    print_environment()
    print_dataset(conn)

    full_rows = show("[1] FULL OUTER JOIN + IS NOT", conn, FULL_JOIN_SQL)
    show("[2] 같은 질의를 <> 로 쓰면", conn, FULL_JOIN_NE_SQL)
    except_rows = show("[3] EXCEPT 두 방향을 키로 맞댄다", conn, EXCEPT_SQL)
    union_rows = show("[4] LEFT JOIN + NOT EXISTS 를 UNION ALL", conn, LEFT_UNION_SQL)

    print("[5] 세 방법 비교 (EXCEPT 는 same 을 내지 않으므로 same 을 빼고 비교)")
    print("    [1] == [4] :", full_rows == union_rows)
    print("    [1] - same == [3] :", changed_only(full_rows) == except_rows)
    print()

    # 6) CSV 를 타입 없이 받은 표 — 값이 전부 TEXT 로 들어간다
    conn.execute("CREATE TABLE product_csv (product_id, name, price, stock)")
    conn.executemany(
        "INSERT INTO product_csv VALUES (?, ?, ?, ?)",
        [tuple(None if v is None else str(v) for v in row) for row in PREV_ROWS],
    )
    print("[6-0] product_csv — 어제 스냅샷을 문자열로 다시 받은 표")
    for row in conn.execute("SELECT product_id, typeof(product_id), price, typeof(price) FROM product_csv"):
        print("    " + str(row))
    print()
    show(
        "[6-1] product_prev 와 product_csv 를 조인 + IS NOT 으로 비교",
        conn,
        FULL_JOIN_SQL.replace("product_curr", "product_csv"),
    )
    show(
        "[6-2] 같은 두 표를 EXCEPT 로 비교",
        conn,
        EXCEPT_SQL.replace("product_curr", "product_csv"),
    )

    # 7) 적재할 때마다 바뀌는 컬럼이 비교에 들어가면
    conn.execute("ALTER TABLE product_prev ADD COLUMN loaded_at TEXT DEFAULT '2026-12-03 02:00'")
    conn.execute("ALTER TABLE product_curr ADD COLUMN loaded_at TEXT DEFAULT '2026-12-04 02:00'")
    show("[7-1] SELECT * 로 EXCEPT — loaded_at 이 끼면", conn, EXCEPT_SQL)
    show(
        "[7-2] 비교 컬럼을 이름으로 적으면",
        conn,
        EXCEPT_SQL.replace(
            "SELECT * FROM product_curr", "SELECT product_id, name, price, stock FROM product_curr"
        ).replace(
            "SELECT * FROM product_prev", "SELECT product_id, name, price, stock FROM product_prev"
        ),
    )
    conn.close()

    # 8) 큰 표에서 실행계획과 VDBE 명령 수
    print("[8-1] 실행계획 — FULL OUTER JOIN + IS NOT")
    big = build_large(1000, 0.1)
    print_plan(big, FULL_JOIN_SQL)
    print()
    print("[8-2] 실행계획 — EXCEPT 두 방향")
    print_plan(big, EXCEPT_SQL)
    print()
    print("[8-3] 실행계획 — EXCEPT 로 바뀐 키만 모으고 기본키로 확인")
    print_plan(big, EXCEPT_KEYED_SQL)
    print()
    big.close()

    print("[8-4] VDBE 명령 수 — 어제 N 행, 5% 변경·5% 삭제·5% 추가 (시드 고정)")
    print(
        "    {:>8} {:>13} {:>13} {:>13} {:>13}  {}".format(
            "N", "FULL JOIN", "EXCEPT", "EXCEPT+키", "LEFT+UNION", "같음"
        )
    )
    for row_count in (1_000, 10_000, 100_000):
        big = build_large(row_count, 0.1)
        full_steps, full_result = count_vdbe(big, FULL_JOIN_SQL)
        except_steps, except_result = count_vdbe(big, EXCEPT_SQL)
        keyed_steps, keyed_result = count_vdbe(big, EXCEPT_KEYED_SQL)
        union_steps, union_result = count_vdbe(big, LEFT_UNION_SQL)
        same = (
            full_result == union_result
            and changed_only(full_result) == except_result == keyed_result
        )
        print(
            "    {:>8,} {:>13,} {:>13,} {:>13,} {:>13,}  {}".format(
                row_count, full_steps, except_steps, keyed_steps, union_steps, same
            )
        )
        big.close()


if __name__ == "__main__":
    main()
