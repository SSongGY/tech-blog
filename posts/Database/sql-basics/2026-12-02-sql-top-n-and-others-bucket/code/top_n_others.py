"""매출 상위 3개 품목만 이름으로 보이고 나머지는 '기타' 한 줄로 합친다.

0) 데이터 — 강남점 8개 품목, 3위와 4위가 같은 금액(동점)이다
1) 품목별 합계 전체
2) 상위 3개 + 기타 — ROW_NUMBER 로 순번을 매기고 CASE 로 이름을 바꾼다
3) 정렬 — 합계 내림차순으로 두면 기타 줄이 위로 올라온다
4) 동점 — ROW_NUMBER·RANK·DENSE_RANK 가 3위 자리에서 갈린다
5) 품목 수가 N 이하면 기타 줄이 생기지 않는다
6) 품목 이름이 실제로 '기타'면 묶음과 합쳐진다
7) LIMIT 으로 나눠 UNION ALL 하는 방법과 실행계획·VDBE 명령 수 비교
"""
import random
import sqlite3

from dbshow import print_dataset, print_environment

TOP_COUNT = 3
OTHERS_LABEL = "기타"

SALES = [
    # (sale_id, store, product_name, amount) — 금액 단위는 천 원
    (1, "강남", "노트북", 300),
    (2, "강남", "노트북", 200),
    (3, "강남", "모니터", 200),
    (4, "강남", "모니터", 120),
    (5, "강남", "키보드", 90),
    (6, "강남", "키보드", 60),
    (7, "강남", "마우스", 100),
    (8, "강남", "마우스", 50),     # 키보드와 합계가 같다 (150)
    (9, "강남", "헤드셋", 90),
    (10, "강남", "웹캠", 50),
    (11, "강남", "웹캠", 30),
    (12, "강남", "허브", 60),
    (13, "강남", "거치대", 40),
    (14, "판교", "노트북", 180),
    (15, "판교", "모니터", 70),
]

DDL = """
    CREATE TABLE sale (
        sale_id      INTEGER PRIMARY KEY,
        store        TEXT    NOT NULL,
        product_name TEXT    NOT NULL,
        amount       INTEGER NOT NULL
    );
"""

# 품목별 합계 → 순번 → 이름 바꾸기. {rank_expr} 와 {order_by} 만 바꿔 가며 쓴다
TOP_N_TEMPLATE = """
    WITH product_total AS (
        SELECT product_name, SUM(amount) AS total
        FROM sale
        WHERE store = :store
        GROUP BY product_name
    ),
    ranked AS (
        SELECT product_name, total,
               {rank_expr} AS rn
        FROM product_total
    )
    SELECT CASE WHEN rn <= :top_count THEN product_name ELSE :others END AS label,
           SUM(total) AS total,
           COUNT(*)   AS product_count,
           ROUND(100.0 * SUM(total) / SUM(SUM(total)) OVER (), 1) AS share_pct
    FROM ranked
    GROUP BY {group_by}
    ORDER BY {order_by}
"""

ROW_NUMBER_FIXED = "ROW_NUMBER() OVER (ORDER BY total DESC, product_name)"
ROW_NUMBER_LOOSE = "ROW_NUMBER() OVER (ORDER BY total DESC)"
RANK_EXPR = "RANK() OVER (ORDER BY total DESC)"
DENSE_RANK_EXPR = "DENSE_RANK() OVER (ORDER BY total DESC)"

# 기타 줄을 맨 아래에 두는 정렬: 묶음 안의 가장 앞 순번으로 줄을 세운다
ORDER_BY_RANK = "MIN(rn)"
# 품목 이름이 '기타'인 줄과 묶음을 가르는 GROUP BY
GROUP_BY_SAFE = "rn > :top_count, label"

# LIMIT 으로 상위 3개를 고르고, 나머지 합계를 UNION ALL 로 붙이는 방법
UNION_SQL = """
    WITH product_total AS (
        SELECT product_name, SUM(amount) AS total
        FROM sale
        WHERE store = :store
        GROUP BY product_name
    ),
    top_product AS (
        SELECT product_name, total
        FROM product_total
        ORDER BY total DESC, product_name
        LIMIT :top_count
    )
    SELECT label, total FROM (
        SELECT product_name AS label, total, 0 AS is_others FROM top_product
        UNION ALL
        SELECT :others, SUM(total), 1
        FROM product_total
        WHERE product_name NOT IN (SELECT product_name FROM top_product)
    )
    ORDER BY is_others, total DESC, label
"""


def build_database(rows=SALES):
    conn = sqlite3.connect(":memory:")
    conn.executescript(DDL)
    conn.executemany("INSERT INTO sale VALUES (?, ?, ?, ?)", rows)
    conn.commit()
    return conn


def top_n_sql(rank_expr=ROW_NUMBER_FIXED, order_by=ORDER_BY_RANK, group_by="label"):
    return TOP_N_TEMPLATE.format(rank_expr=rank_expr, order_by=order_by, group_by=group_by)


def params(store="강남"):
    return {"store": store, "top_count": TOP_COUNT, "others": OTHERS_LABEL}


def show_rows(conn, sql, bind=None):
    cursor = conn.execute(sql, bind or {})
    print("   ", tuple(d[0] for d in cursor.description))
    for row in cursor:
        print("   ", row)


def show_plan(conn, sql, bind):
    """sqlite3 CLI 가 그리는 것과 같은 모양의 트리로 EXPLAIN QUERY PLAN 을 찍는다."""
    rows = conn.execute("EXPLAIN QUERY PLAN " + sql, bind).fetchall()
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


def build_large(product_count, rows_per_product, seed=7):
    rng = random.Random(seed)
    rows = []
    for product_no in range(product_count):
        for _ in range(rows_per_product):
            rows.append(("강남", f"품목{product_no:05d}", rng.randint(1, 500)))
    rng.shuffle(rows)
    conn = sqlite3.connect(":memory:")
    conn.executescript(DDL)
    conn.executemany(
        "INSERT INTO sale (store, product_name, amount) VALUES (?, ?, ?)", rows)
    conn.commit()
    return conn


def count_vdbe(conn, sql, bind):
    counter = [0]

    def tick():
        counter[0] += 1
        return 0

    conn.set_progress_handler(tick, 1)
    rows = conn.execute(sql, bind).fetchall()
    conn.set_progress_handler(None, 0)
    return counter[0], rows


def main():
    conn = build_database()
    print_environment()
    print_dataset(conn)

    print("[1] 강남점 품목별 합계 — 전체 8줄")
    show_rows(conn, """
        SELECT product_name, SUM(amount) AS total
        FROM sale WHERE store = '강남'
        GROUP BY product_name
        ORDER BY total DESC, product_name
    """)

    print(f"\n[2] 상위 {TOP_COUNT}개 + 기타 — ROW_NUMBER(total DESC, product_name), 순번으로 정렬")
    show_rows(conn, top_n_sql(), params())

    print("\n[3] 같은 질의를 ORDER BY total DESC 로만 정렬하면")
    show_rows(conn, top_n_sql(order_by="total DESC"), params())

    print("\n[4-1] 동점 — ROW_NUMBER 에서 product_name 을 빼면 (동점 순서를 정하지 않음)")
    show_rows(conn, top_n_sql(rank_expr=ROW_NUMBER_LOOSE), params())
    print("[4-2] 동점 — RANK() 로 바꾸면")
    show_rows(conn, top_n_sql(rank_expr=RANK_EXPR), params())
    print("[4-3] 동점 — DENSE_RANK() 로 바꾸면")
    show_rows(conn, top_n_sql(rank_expr=DENSE_RANK_EXPR), params())
    print("[4-4] 세 함수가 매긴 번호를 나란히")
    show_rows(conn, f"""
        SELECT product_name, total,
               {ROW_NUMBER_FIXED} AS row_number,
               {RANK_EXPR} AS rank,
               {DENSE_RANK_EXPR} AS dense_rank
        FROM (SELECT product_name, SUM(amount) AS total
              FROM sale WHERE store = '강남' GROUP BY product_name)
        ORDER BY row_number
    """)

    print(f"\n[5-1] 품목이 2개뿐인 판교점 — 상위 {TOP_COUNT}개 + 기타")
    show_rows(conn, top_n_sql(), params("판교"))
    print("[5-2] 기타 줄을 항상 보이려면 — 0원짜리 기타 줄을 UNION ALL 로 깔아 둔다")
    show_rows(conn, f"""
        SELECT label, SUM(total) AS total, SUM(product_count) AS product_count
        FROM (
            SELECT label, total, product_count, 0 AS is_others, rn_min FROM (
                SELECT CASE WHEN rn <= :top_count THEN product_name ELSE :others END AS label,
                       SUM(total) AS total, COUNT(*) AS product_count, MIN(rn) AS rn_min
                FROM (SELECT product_name, total, {ROW_NUMBER_FIXED} AS rn
                      FROM (SELECT product_name, SUM(amount) AS total
                            FROM sale WHERE store = :store GROUP BY product_name))
                GROUP BY label)
            UNION ALL
            SELECT :others, 0, 0, 1, :top_count + 1
        )
        GROUP BY label
        ORDER BY MIN(rn_min)
    """, params("판교"))

    print("\n[6-1] 품목 이름이 실제로 '기타'(악기)인 행을 넣으면 — GROUP BY label")
    conn.execute("INSERT INTO sale VALUES (16, '강남', '기타', 400)")
    show_rows(conn, top_n_sql(), params())
    print("[6-2] 묶음 여부를 GROUP BY 에 같이 넣으면 — GROUP BY rn > 3, label")
    show_rows(conn, top_n_sql(group_by=GROUP_BY_SAFE), params())
    conn.rollback()

    print("\n[7-1] LIMIT + UNION ALL 방법의 결과")
    show_rows(conn, UNION_SQL, params())
    print("[7-2] 실행계획 — ROW_NUMBER + CASE")
    show_plan(conn, top_n_sql(), params())
    print("[7-3] 실행계획 — LIMIT + UNION ALL")
    show_plan(conn, UNION_SQL, params())
    conn.close()

    print("\n[7-4] VDBE 명령 수 — 품목당 판매 20건 (시드 고정)")
    print(f"    {'품목 수':>8} {'판매 행':>9} {'ROW_NUMBER+CASE':>16} {'LIMIT+UNION ALL':>16}  결과 같음")
    for product_count in (100, 1000, 10000):
        big = build_large(product_count, 20)
        ops_window, rows_window = count_vdbe(big, top_n_sql(), params())
        ops_union, rows_union = count_vdbe(big, UNION_SQL, params())
        same = [(r[0], r[1]) for r in rows_window] == rows_union
        print(f"    {product_count:>8,} {product_count * 20:>9,} {ops_window:>16,} "
              f"{ops_union:>16,}  {same}")
        big.close()


if __name__ == "__main__":
    main()
