"""날짜별 누적 고유 고객 수를 구한다.

0) 데이터 — 6일 동안의 방문 기록, 같은 고객이 여러 날 온다
1) 날짜별 고유 고객 수와, 그것을 그냥 누적한 값
2) COUNT(DISTINCT) OVER — SQLite 가 받아 주지 않는다
3) 첫 방문일로 줄이고 SUM OVER — 신규가 없는 날이 빠지는 함정
4) 날짜 목록에 LEFT JOIN 해서 빈 날을 채운다
5) ROW_NUMBER 로 첫 방문 행에 1을 붙이는 방법
6) 날짜마다 상관 부질의로 COUNT(DISTINCT) — 같은 답인지 확인
7) 고객 번호가 NULL 인 비회원 방문이 섞이면
8) 실행계획과 VDBE 명령 수
"""
import random
import sqlite3

from dbshow import print_dataset, print_environment

VISITS = [
    # (visit_id, visit_date, customer_id)
    (1, "2026-12-01", 101),
    (2, "2026-12-01", 102),
    (3, "2026-12-01", 101),       # 같은 날 두 번 온 고객
    (4, "2026-12-02", 102),
    (5, "2026-12-02", 103),
    (6, "2026-12-03", 101),
    (7, "2026-12-03", 102),       # 12-03 은 아는 고객만 왔다
    (8, "2026-12-04", 104),
    (9, "2026-12-04", 105),
    (10, "2026-12-04", 103),
    (11, "2026-12-06", 105),      # 12-05 는 방문이 없다
    (12, "2026-12-06", 106),
]

DDL = """
    CREATE TABLE visit (
        visit_id    INTEGER PRIMARY KEY,
        visit_date  TEXT    NOT NULL,
        customer_id INTEGER
    );
"""

DAILY_SQL = """
    SELECT visit_date,
           COUNT(DISTINCT customer_id) AS daily_distinct,
           SUM(COUNT(DISTINCT customer_id)) OVER (ORDER BY visit_date) AS naive_running
    FROM visit
    GROUP BY visit_date
    ORDER BY visit_date
"""

WINDOW_DISTINCT_SQL = """
    SELECT visit_date,
           COUNT(DISTINCT customer_id) OVER (ORDER BY visit_date) AS running_distinct
    FROM visit
"""

# 고객마다 첫 방문일 하나로 줄인 뒤, 날짜별 신규 수를 누적한다
FIRST_VISIT_SQL = """
    WITH first_visit AS (
        SELECT customer_id, MIN(visit_date) AS first_date
        FROM visit
        WHERE customer_id IS NOT NULL
        GROUP BY customer_id
    )
    SELECT first_date AS visit_date,
           COUNT(*) AS new_customers,
           SUM(COUNT(*)) OVER (ORDER BY first_date) AS running_distinct
    FROM first_visit
    GROUP BY first_date
    ORDER BY first_date
"""

# 방문이 있었던 날 전부를 기준으로 신규 수를 붙인다. 신규 0 인 날도 남는다
FIRST_VISIT_FILLED_SQL = """
    WITH first_visit AS (
        SELECT customer_id, MIN(visit_date) AS first_date
        FROM visit
        WHERE customer_id IS NOT NULL
        GROUP BY customer_id
    ),
    visit_day AS (
        SELECT DISTINCT visit_date FROM visit
    )
    SELECT d.visit_date,
           COUNT(f.customer_id) AS new_customers,
           SUM(COUNT(f.customer_id)) OVER (ORDER BY d.visit_date) AS running_distinct
    FROM visit_day AS d
    LEFT JOIN first_visit AS f ON f.first_date = d.visit_date
    GROUP BY d.visit_date
    ORDER BY d.visit_date
"""

# 고객별로 방문 순번을 매겨 첫 방문 행에만 1을 붙인다
ROW_NUMBER_TEMPLATE = """
    WITH flagged AS (
        SELECT visit_date, customer_id,
               CASE WHEN ROW_NUMBER() OVER (
                        PARTITION BY customer_id ORDER BY visit_date, visit_id) = 1
                    THEN 1 ELSE 0 END AS is_first
        FROM visit
        {where}
    )
    SELECT visit_date,
           SUM(is_first) AS new_customers,
           SUM(SUM(is_first)) OVER (ORDER BY visit_date) AS running_distinct
    FROM flagged
    GROUP BY visit_date
    ORDER BY visit_date
"""

# 날짜마다 그날까지의 방문 전체를 다시 훑어 고유 고객을 센다
CORRELATED_SQL = """
    SELECT d.visit_date,
           (SELECT COUNT(DISTINCT v.customer_id)
            FROM visit AS v
            WHERE v.visit_date <= d.visit_date) AS running_distinct
    FROM (SELECT DISTINCT visit_date FROM visit) AS d
    ORDER BY d.visit_date
"""


def build_database(rows=VISITS):
    conn = sqlite3.connect(":memory:")
    conn.executescript(DDL)
    conn.executemany("INSERT INTO visit VALUES (?, ?, ?)", rows)
    conn.commit()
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


def running_of(conn, sql):
    """(날짜, 누적 고유 고객 수) 쌍만 뽑아 방법끼리 비교한다."""
    cursor = conn.execute(sql)
    names = [d[0] for d in cursor.description]
    date_at, running_at = names.index("visit_date"), names.index("running_distinct")
    return [(row[date_at], row[running_at]) for row in cursor]


def build_large(day_count, visits_per_day, customer_pool, seed=7):
    rng = random.Random(seed)
    rows = []
    for day_no in range(day_count):
        visit_date = f"D{day_no:05d}"
        for _ in range(visits_per_day):
            rows.append((visit_date, rng.randint(1, customer_pool)))
    conn = sqlite3.connect(":memory:")
    conn.executescript(DDL)
    conn.executemany("INSERT INTO visit (visit_date, customer_id) VALUES (?, ?)", rows)
    conn.execute("CREATE INDEX visit_date_idx ON visit (visit_date)")
    conn.commit()
    return conn


def count_vdbe(conn, sql):
    counter = [0]

    def tick():
        counter[0] += 1
        return 0

    conn.set_progress_handler(tick, 1)
    result = running_of(conn, sql)
    conn.set_progress_handler(None, 0)
    return counter[0], result


def main():
    conn = build_database()
    print_environment()
    print_dataset(conn)

    print("[1] 날짜별 고유 고객 수와, 그 값을 그냥 누적하면")
    show_rows(conn, DAILY_SQL)

    print("\n[2] COUNT(DISTINCT customer_id) OVER (ORDER BY visit_date)")
    try:
        show_rows(conn, WINDOW_DISTINCT_SQL)
    except sqlite3.Error as error:
        print(f"    {type(error).__name__}: {error}")

    print("\n[3] 첫 방문일로 줄이고 SUM OVER — 첫 방문일 기준으로 묶으면")
    show_rows(conn, FIRST_VISIT_SQL)

    print("\n[4] 방문이 있었던 날 목록에 LEFT JOIN — 신규 0 인 날도 남긴다")
    show_rows(conn, FIRST_VISIT_FILLED_SQL)

    print("\n[5] ROW_NUMBER 로 고객별 첫 방문 행에만 1")
    show_rows(conn, ROW_NUMBER_TEMPLATE.format(where=""))

    print("\n[6] 날짜마다 상관 부질의로 COUNT(DISTINCT)")
    show_rows(conn, CORRELATED_SQL)
    same = (running_of(conn, FIRST_VISIT_FILLED_SQL)
            == running_of(conn, ROW_NUMBER_TEMPLATE.format(where=""))
            == running_of(conn, CORRELATED_SQL))
    print(f"    [4]·[5]·[6] 결과 같음: {same}")

    print("\n[7] 비회원 방문(customer_id NULL) 두 건을 넣으면")
    conn.executemany("INSERT INTO visit VALUES (?, ?, ?)",
                     [(13, "2026-12-02", None), (14, "2026-12-04", None)])
    print("[7-1] 상관 부질의 COUNT(DISTINCT)")
    show_rows(conn, CORRELATED_SQL)
    print("[7-2] ROW_NUMBER 첫 방문 표시 — NULL 을 거르지 않으면")
    show_rows(conn, ROW_NUMBER_TEMPLATE.format(where=""))
    print("[7-3] ROW_NUMBER 첫 방문 표시 — WHERE customer_id IS NOT NULL")
    show_rows(conn, ROW_NUMBER_TEMPLATE.format(where="WHERE customer_id IS NOT NULL"))
    conn.rollback()

    print("\n[8-1] 실행계획 — 첫 방문일 + LEFT JOIN")
    show_plan(conn, FIRST_VISIT_FILLED_SQL)
    print("[8-2] 실행계획 — ROW_NUMBER")
    show_plan(conn, ROW_NUMBER_TEMPLATE.format(where=""))
    print("[8-3] 실행계획 — 상관 부질의")
    show_plan(conn, CORRELATED_SQL)
    conn.close()

    print("\n[8-4] VDBE 명령 수 — 하루 방문 50건, 고객 풀 2,000명, visit_date 인덱스 있음 (시드 고정)")
    print(f"    {'날짜 수':>6} {'방문 행':>8} {'첫 방문일':>12} {'ROW_NUMBER':>12} {'상관 부질의':>14}  같음")
    for day_count in (30, 120, 480):
        big = build_large(day_count, 50, 2000)
        ops_first, res_first = count_vdbe(big, FIRST_VISIT_FILLED_SQL)
        ops_rn, res_rn = count_vdbe(big, ROW_NUMBER_TEMPLATE.format(where=""))
        ops_corr, res_corr = count_vdbe(big, CORRELATED_SQL)
        same = res_first == res_rn == res_corr
        print(f"    {day_count:>6,} {day_count * 50:>8,} {ops_first:>12,} {ops_rn:>12,} "
              f"{ops_corr:>14,}  {same}")
        big.close()

    print("\n[8-5] 실행계획 — 480일 표(visit_date 인덱스 있음)에서 다시 뽑으면")
    big = build_large(480, 50, 2000)
    print("    첫 방문일 + LEFT JOIN")
    show_plan(big, FIRST_VISIT_FILLED_SQL)
    print("    상관 부질의")
    show_plan(big, CORRELATED_SQL)
    big.close()


if __name__ == "__main__":
    main()
