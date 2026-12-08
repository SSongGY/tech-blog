"""조회 → 장바구니 → 구매 퍼널을 이벤트 로그에서 센다.

0) 데이터 — 사용자 8명의 이벤트 17건. 같은 단계를 여러 번 한 사람, 순서가 뒤바뀐 사람이 섞여 있다
1) 단계별 COUNT(*) — 이벤트 수
2) 단계별 COUNT(DISTINCT user_id) — 그 단계를 한 번이라도 한 사람 수 (순서 무시)
3) 사용자별로 단계마다 처음 시각을 한 줄로 접는다 (MIN(CASE ...))
4) 순서를 지킨 퍼널 — 앞 단계보다 뒤에 일어난 것만 센다
5) 전환율 — 정수 나눗셈 함정
6) 한 줄 피벗에서 CASE 에 ELSE 0 을 붙이면 COUNT(DISTINCT) 가 하나 더 센다
7) 실행계획 — COUNT(DISTINCT) 가 임시 B-Tree 를 쓰는지, 인덱스가 있으면 어떻게 바뀌는지
"""
import sqlite3

from dbshow import print_dataset, print_environment

EVENT_ROWS = [
    # (user_id, step, occurred_at)
    (1, "view", "2026-12-01 09:00"),
    (1, "cart", "2026-12-01 09:05"),
    (1, "purchase", "2026-12-01 09:10"),
    (2, "view", "2026-12-01 10:00"),
    (2, "view", "2026-12-01 10:01"),     # 같은 단계를 여러 번
    (2, "view", "2026-12-01 10:02"),
    (2, "cart", "2026-12-01 10:03"),
    (3, "view", "2026-12-01 11:00"),
    (4, "view", "2026-12-01 12:00"),
    (4, "cart", "2026-12-01 12:01"),
    (4, "purchase", "2026-12-01 12:02"),
    (4, "purchase", "2026-12-02 08:00"),  # 다음 날 한 번 더 구매
    (5, "purchase", "2026-12-01 13:00"),  # 조회·장바구니 기록 없이 구매만
    (6, "cart", "2026-12-01 14:00"),      # 장바구니가 조회보다 먼저
    (6, "view", "2026-12-01 14:05"),
    (7, "view", "2026-12-01 15:00"),
    (7, "purchase", "2026-12-01 15:10"),  # 장바구니보다 구매가 먼저 찍힘
    (7, "cart", "2026-12-01 15:20"),
    (8, "view", "2026-12-01 16:00"),
]

DDL = """
    CREATE TABLE event (
        user_id     INTEGER NOT NULL,
        step        TEXT    NOT NULL,
        occurred_at TEXT    NOT NULL
    );
"""

# 사용자마다 단계별 첫 시각을 한 줄로 접는다. 그 단계가 없으면 NULL 이 남는다
USER_FIRST_CTE = """
    WITH user_first AS (
        SELECT user_id,
               MIN(CASE WHEN step = 'view'     THEN occurred_at END) AS first_view,
               MIN(CASE WHEN step = 'cart'     THEN occurred_at END) AS first_cart,
               MIN(CASE WHEN step = 'purchase' THEN occurred_at END) AS first_purchase
        FROM event
        GROUP BY user_id
    )
"""


def build_database() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.executescript(DDL)
    conn.executemany("INSERT INTO event VALUES (?, ?, ?)", EVENT_ROWS)
    return conn


def show(conn: sqlite3.Connection, title: str, sql: str) -> list[tuple]:
    cursor = conn.execute(sql)
    rows = cursor.fetchall()
    print(title)
    print("    " + str(tuple(col[0] for col in cursor.description)))
    for row in rows:
        print("    " + str(row))
    print()
    return rows


def show_plan(conn: sqlite3.Connection, title: str, sql: str) -> None:
    """sqlite3 CLI 가 그리는 트리 모양을 그대로 흉내 낸다 (id·parent 로 들여쓰기)."""
    rows = conn.execute("EXPLAIN QUERY PLAN " + sql).fetchall()
    children: dict[int, list[tuple]] = {}
    for node_id, parent, _, detail in rows:
        children.setdefault(parent, []).append((node_id, detail))

    print(title)
    print("    QUERY PLAN")

    def walk(parent: int, prefix: str) -> None:
        kids = children.get(parent, [])
        for index, (node_id, detail) in enumerate(kids):
            last = index == len(kids) - 1
            print("    " + prefix + ("`--" if last else "|--") + detail)
            walk(node_id, prefix + ("   " if last else "|  "))

    walk(0, "")
    print()


def main() -> None:
    conn = build_database()
    print_environment()
    print_dataset(conn)

    step_order = "CASE step WHEN 'view' THEN 1 WHEN 'cart' THEN 2 ELSE 3 END"

    show(conn, "[1] 단계별 COUNT(*) — 이벤트 수",
         f"SELECT step, COUNT(*) AS events FROM event GROUP BY step ORDER BY {step_order}")

    show(conn, "[2] 단계별 COUNT(DISTINCT user_id) — 그 단계를 한 번이라도 한 사람 수",
         f"""SELECT step, COUNT(DISTINCT user_id) AS users,
                    group_concat(DISTINCT user_id) AS who
             FROM event GROUP BY step ORDER BY {step_order}""")

    show(conn, "[3] 사용자별 단계마다 첫 시각 (MIN(CASE ...))",
         USER_FIRST_CTE + "SELECT * FROM user_first ORDER BY user_id")

    show(conn, "[4] 순서를 지킨 퍼널 — 앞 단계 첫 시각보다 뒤에 일어난 것만",
         USER_FIRST_CTE + """
         , ordered AS (
             SELECT user_id,
                    first_view IS NOT NULL AS did_view,
                    first_view IS NOT NULL AND first_cart > first_view AS did_cart,
                    first_view IS NOT NULL AND first_cart > first_view
                        AND first_purchase > first_cart AS did_purchase
             FROM user_first
         )
         SELECT SUM(did_view) AS viewed, SUM(did_cart) AS carted,
                SUM(did_purchase) AS purchased,
                group_concat(CASE WHEN did_purchase THEN user_id END) AS purchased_who
         FROM ordered""")

    show(conn, "[4-1] [2] 와 [4] 가 갈린 사람 — 무엇 때문에 빠졌나",
         USER_FIRST_CTE + """
         SELECT user_id, first_view, first_cart, first_purchase,
                CASE
                    WHEN first_view IS NULL THEN '조회 기록 없음'
                    WHEN first_cart IS NOT NULL AND first_cart < first_view
                        THEN '장바구니가 조회보다 먼저'
                    WHEN first_purchase IS NOT NULL AND first_cart IS NOT NULL
                         AND first_purchase < first_cart THEN '구매가 장바구니보다 먼저'
                END AS reason
         FROM user_first
         WHERE first_view IS NULL
            OR (first_cart IS NOT NULL AND first_cart < first_view)
            OR (first_purchase IS NOT NULL AND first_cart IS NOT NULL
                AND first_purchase < first_cart)
         ORDER BY user_id""")

    funnel_cte = USER_FIRST_CTE + """
         , counted AS (
             SELECT SUM(first_view IS NOT NULL) AS viewed,
                    SUM(first_view IS NOT NULL AND first_cart > first_view) AS carted,
                    SUM(first_view IS NOT NULL AND first_cart > first_view
                        AND first_purchase > first_cart) AS purchased
             FROM user_first
         )
    """
    show(conn, "[5] 전환율 — 정수끼리 나누면 소수점이 버려진다",
         funnel_cte + """
         SELECT carted / viewed AS cart_rate_int,
                carted * 1.0 / viewed AS cart_rate_real,
                ROUND(100.0 * carted / viewed, 1) AS cart_pct,
                ROUND(100.0 * purchased / carted, 1) AS purchase_pct_of_cart,
                ROUND(100.0 * purchased / viewed, 1) AS purchase_pct_of_view
         FROM counted""")

    show(conn, "[6] 한 줄 피벗 — CASE 에 ELSE 0 을 붙이면 COUNT(DISTINCT) 가 0 도 값으로 센다",
         """SELECT COUNT(DISTINCT CASE WHEN step = 'cart' THEN user_id END) AS cart_null,
                   COUNT(DISTINCT CASE WHEN step = 'cart' THEN user_id ELSE 0 END) AS cart_else0,
                   COUNT(CASE WHEN step = 'cart' THEN user_id END) AS cart_no_distinct
            FROM event""")

    count_distinct_sql = "SELECT step, COUNT(DISTINCT user_id) FROM event GROUP BY step"
    show_plan(conn, "[7-1] 실행계획 — 인덱스 없이 단계별 COUNT(DISTINCT)", count_distinct_sql)
    conn.execute("CREATE INDEX ix_event_step_user_id ON event (step, user_id)")
    show_plan(conn, "[7-2] 실행계획 — (step, user_id) 인덱스를 만든 뒤", count_distinct_sql)

    conn.close()


if __name__ == "__main__":
    main()
