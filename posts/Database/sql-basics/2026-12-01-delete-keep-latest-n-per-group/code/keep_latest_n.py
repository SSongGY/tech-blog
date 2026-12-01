"""고객마다 최근 주문 3건만 남기고 나머지를 지운다.

0) 데이터 — 고객 2는 3번째·4번째 주문이 같은 시각(동점)이다
1) 지우기 전에 같은 조건으로 SELECT 해서 몇 건이 지워질지 본다
2) 방법 A: ROW_NUMBER 부질의로 순번을 매기고 4번째부터 지운다
3) 방법 B: 상관 COUNT 부질의 — "나보다 최근 주문이 3건 이상이면 지운다"
4) 동점에서 갈린다 — 정렬 키에 고유한 열이 없으면 무엇이 남을지 정해지지 않는다
5) 창 함수를 DELETE 의 WHERE 에 바로 쓰면 에러다
6) DELETE ... ORDER BY ... LIMIT 은 기본 빌드에서 문법 에러다
7) 실행계획과 VDBE 명령 수 — 행이 늘 때 두 방법의 비용
"""
import random
import sqlite3

from dbshow import print_dataset, print_environment

KEEP_COUNT = 3
CUSTOMER_COUNT = 50

ORDERS = [
    # (order_id, customer_id, ordered_at, amount)
    (1, 1, "2026-11-01 09:00", 12000),
    (2, 1, "2026-11-05 10:30", 8000),
    (3, 1, "2026-11-12 14:00", 23000),
    (4, 1, "2026-11-20 11:15", 5000),
    (5, 1, "2026-11-28 19:40", 17000),
    (6, 2, "2026-11-02 08:10", 9000),
    (7, 2, "2026-11-09 13:00", 4000),
    (8, 2, "2026-11-09 13:00", 6000),   # 7과 같은 시각
    (9, 2, "2026-11-18 16:20", 15000),
    (10, 2, "2026-11-27 21:05", 11000),
    (11, 3, "2026-11-03 12:00", 7000),
    (12, 3, "2026-11-25 18:30", 3000),
]

DDL = """
    CREATE TABLE order_log (
        order_id    INTEGER PRIMARY KEY,
        customer_id INTEGER NOT NULL,
        ordered_at  TEXT    NOT NULL,
        amount      INTEGER NOT NULL
    );
"""


def build_database(rows=ORDERS):
    conn = sqlite3.connect(":memory:")
    conn.executescript(DDL)
    conn.executemany("INSERT INTO order_log VALUES (?, ?, ?, ?)", rows)
    conn.commit()
    return conn


def show_rows(conn, sql, params=()):
    cursor = conn.execute(sql, params)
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


# 순번은 최신부터 1이다. order_id 를 붙여 동점의 순서를 고정한다
RANKED_SELECT = """
    SELECT order_id, customer_id, ordered_at,
           ROW_NUMBER() OVER (PARTITION BY customer_id
                              ORDER BY ordered_at DESC, order_id DESC) AS rn
    FROM order_log
"""

SQL_PREVIEW = f"""
    SELECT order_id, customer_id, ordered_at, rn
    FROM ({RANKED_SELECT})
    WHERE rn > {KEEP_COUNT}
    ORDER BY customer_id, ordered_at
"""

DELETE_BY_ROW_NUMBER = f"""
    DELETE FROM order_log
    WHERE order_id IN (SELECT order_id FROM ({RANKED_SELECT}) WHERE rn > {KEEP_COUNT})
"""

# "나보다 최근인 주문"을 센다. 같은 시각은 최근으로 치지 않는다
DELETE_BY_COUNT = f"""
    DELETE FROM order_log AS o
    WHERE (SELECT COUNT(*) FROM order_log AS newer
           WHERE newer.customer_id = o.customer_id
             AND newer.ordered_at > o.ordered_at) >= {KEEP_COUNT}
"""

SQL_LEFT = """
    SELECT customer_id, COUNT(*) AS kept, GROUP_CONCAT(order_id) AS kept_ids
    FROM (SELECT * FROM order_log ORDER BY customer_id, order_id)
    GROUP BY customer_id
"""

# 동점 순서를 정하지 않은 순번
DELETE_NO_TIEBREAK = f"""
    DELETE FROM order_log
    WHERE order_id IN (
        SELECT order_id FROM (
            SELECT order_id,
                   ROW_NUMBER() OVER (PARTITION BY customer_id
                                      ORDER BY ordered_at DESC) AS rn
            FROM order_log)
        WHERE rn > {KEEP_COUNT})
"""


def run_delete(conn, sql):
    """트랜잭션 안에서 지우고, 지운 건수와 남은 행을 돌려준 뒤 되돌린다."""
    cursor = conn.execute(sql)
    deleted = cursor.rowcount
    left = conn.execute(SQL_LEFT).fetchall()
    conn.rollback()
    return deleted, left


def try_sql(conn, label, sql):
    print(label)
    try:
        conn.execute(sql)
        print("    성공")
    except sqlite3.Error as exc:
        print(f"    {type(exc).__name__}: {exc}")
    conn.rollback()


def build_large(customer_count, orders_per_customer, seed=7, with_index=True):
    rng = random.Random(seed)
    rows = []
    order_id = 0
    for customer_id in range(1, customer_count + 1):
        for _ in range(orders_per_customer):
            order_id += 1
            minute = rng.randrange(0, 60 * 24 * 365)
            ordered_at = f"{minute // (60 * 24):03d}-{minute % (60 * 24):04d}"
            rows.append((order_id, customer_id, ordered_at, rng.randint(1, 100) * 1000))
    rng.shuffle(rows)
    conn = build_database(rows)
    if with_index:
        conn.execute("CREATE INDEX order_log_customer_time ON order_log (customer_id, ordered_at)")
    conn.execute("ANALYZE")
    conn.commit()
    return conn


def count_vdbe(conn, sql):
    counter = [0]

    def tick():
        counter[0] += 1
        return 0

    conn.set_progress_handler(tick, 1)
    cursor = conn.execute(sql)
    deleted = cursor.rowcount
    conn.set_progress_handler(None, 0)
    conn.rollback()
    return counter[0], deleted


def main():
    conn = build_database()
    print_environment()
    print(f"ENABLE_UPDATE_DELETE_LIMIT 컴파일 옵션: "
          f"{any('UPDATE_DELETE_LIMIT' in r[0] for r in conn.execute('PRAGMA compile_options'))}")
    print_dataset(conn)

    print(f"[1] 지우기 전 확인 — 순번이 {KEEP_COUNT}보다 큰 행 (최신이 1)")
    show_rows(conn, SQL_PREVIEW)

    print("\n[2] 방법 A — ROW_NUMBER 부질의로 지운다")
    deleted, left = run_delete(conn, DELETE_BY_ROW_NUMBER)
    print(f"    지운 행 {deleted}건")
    for row in left:
        print("   ", row)

    print("\n[3] 방법 B — 상관 COUNT 부질의로 지운다")
    deleted, left = run_delete(conn, DELETE_BY_COUNT)
    print(f"    지운 행 {deleted}건")
    for row in left:
        print("   ", row)

    print("\n[4] 동점 순서를 정하지 않으면 — 넣는 순서와 인덱스만 바꿔 본다")
    for order_label, rows in (("오름차순으로 넣음", ORDERS),
                              ("내림차순으로 넣음", list(reversed(ORDERS)))):
        for index_label, index_sql in (
                ("인덱스 없음", None),
                ("(customer_id, ordered_at)",
                 "CREATE INDEX ix ON order_log (customer_id, ordered_at)"),
                ("(customer_id, ordered_at DESC)",
                 "CREATE INDEX ix ON order_log (customer_id, ordered_at DESC)")):
            other = build_database(rows)
            if index_sql:
                other.execute(index_sql)
            deleted, left = run_delete(other, DELETE_NO_TIEBREAK)
            kept_2 = [r for r in left if r[0] == 2][0]
            print(f"    {order_label} · {index_label:<31} 고객 2 남은 주문: {kept_2[2]}")
            other.close()

    print()
    try_sql(conn, "[5] 창 함수를 DELETE 의 WHERE 에 바로 쓰면",
            "DELETE FROM order_log WHERE ROW_NUMBER() OVER "
            "(PARTITION BY customer_id ORDER BY ordered_at DESC) > 3")

    try_sql(conn, "[6-1] DELETE ... ORDER BY ... LIMIT",
            "DELETE FROM order_log ORDER BY ordered_at LIMIT 2")
    try_sql(conn, "[6-2] 같은 일을 부질의로 — rowid IN (SELECT ... ORDER BY ... LIMIT)",
            "DELETE FROM order_log WHERE order_id IN "
            "(SELECT order_id FROM order_log ORDER BY ordered_at LIMIT 2)")

    print("\n[7-1] 실행계획 — 방법 A (ROW_NUMBER)")
    show_plan(conn, DELETE_BY_ROW_NUMBER)
    print("[7-2] 실행계획 — 방법 B (상관 COUNT), (customer_id, ordered_at) 인덱스 있음")
    conn.execute("CREATE INDEX order_log_customer_time ON order_log (customer_id, ordered_at)")
    show_plan(conn, DELETE_BY_COUNT)
    conn.close()

    print(f"\n[7-3] VDBE 명령 수 — 고객 {CUSTOMER_COUNT}명, 최근 {KEEP_COUNT}건만 남긴다 (시드 고정)")
    print(f"    {'고객당 주문':>10} {'전체 행':>8} {'지운 행':>8} {'A: ROW_NUMBER':>14} "
          f"{'B: COUNT(인덱스)':>16} {'B: COUNT(인덱스 없음)':>20}", flush=True)
    for per_customer in (10, 40, 160):
        big = build_large(CUSTOMER_COUNT, per_customer)
        ops_a, deleted_a = count_vdbe(big, DELETE_BY_ROW_NUMBER)
        ops_b, deleted_b = count_vdbe(big, DELETE_BY_COUNT)
        big.close()
        bare = build_large(CUSTOMER_COUNT, per_customer, with_index=False)
        ops_c, deleted_c = count_vdbe(bare, DELETE_BY_COUNT)
        bare.close()
        same = deleted_a == deleted_b == deleted_c
        print(f"    {per_customer:>10} {CUSTOMER_COUNT * per_customer:>8,} {deleted_a:>8,} "
              f"{ops_a:>14,} {ops_b:>16,} {ops_c:>20,}  지운 건수 같음={same}", flush=True)


if __name__ == "__main__":
    main()
