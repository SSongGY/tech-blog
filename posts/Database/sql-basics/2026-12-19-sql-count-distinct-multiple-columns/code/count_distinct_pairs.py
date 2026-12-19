"""여러 컬럼 조합의 고유 개수를 세는 방법들을 같은 데이터에 돌려 답이 갈리는 자리를 본다."""
import sqlite3

from dbshow import print_dataset, print_environment

VISITS = [
    # (store_code, customer_code) — 같은 조합이 여러 번 나오는 것이 방문 기록의 보통 모습이다
    ("A1", "C01"), ("A1", "C01"), ("A1", "C02"),
    ("B2", "C01"), ("B2", "C03"), ("B2", "C03"),
    # 구분자 없이 이으면 둘 다 'A123' 이 된다
    ("A1", "23"), ("A12", "3"),
    # 데이터 안에 구분자 '|' 가 들어 있으면 구분자를 넣어도 'K|1|2' 로 같아진다
    ("K|1", "2"), ("K", "1|2"),
    # 비회원 방문 — 고객 코드가 비어 있다
    ("A1", None), ("A1", None), ("B2", None),
]

QUERIES = [
    ("[1] DISTINCT 부질의",
     "SELECT COUNT(*) FROM (SELECT DISTINCT store_code, customer_code FROM visit)"),
    ("[2] GROUP BY 부질의",
     "SELECT COUNT(*) FROM (SELECT 1 FROM visit GROUP BY store_code, customer_code)"),
    ("[3] 구분자 없이 ||",
     "SELECT COUNT(DISTINCT store_code || customer_code) FROM visit"),
    ("[4] 구분자 '|' 를 넣어 ||",
     "SELECT COUNT(DISTINCT store_code || '|' || customer_code) FROM visit"),
    ("[5] json_array 로 묶기",
     "SELECT COUNT(DISTINCT json_array(store_code, customer_code)) FROM visit"),
]


def build_database() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.execute(
        "CREATE TABLE visit ("
        " visit_id INTEGER PRIMARY KEY,"
        " store_code TEXT NOT NULL,"
        " customer_code TEXT)"
    )
    conn.executemany(
        "INSERT INTO visit (store_code, customer_code) VALUES (?, ?)", VISITS
    )
    return conn


def print_plan(conn: sqlite3.Connection, sql: str) -> None:
    """EXPLAIN QUERY PLAN 의 (id, parent) 로 sqlite3 CLI 와 같은 트리를 그린다."""
    rows = conn.execute("EXPLAIN QUERY PLAN " + sql).fetchall()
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


def main() -> None:
    conn = build_database()
    print_environment()
    print_dataset(conn, max_rows=20)

    print("\n== 인자 두 개짜리 COUNT(DISTINCT) ==")
    for sql in (
        "SELECT COUNT(DISTINCT store_code, customer_code) FROM visit",
        "SELECT COUNT(DISTINCT (store_code, customer_code)) FROM visit",
    ):
        try:
            print(sql, "->", conn.execute(sql).fetchone()[0])
        except sqlite3.Error as error:
            print(sql)
            print(f"  에러: {type(error).__name__}: {error}")

    print("\n== 같은 질문, 다섯 가지 답 ==")
    for label, sql in QUERIES:
        print(f"{conn.execute(sql).fetchone()[0]:>3}  {label}")

    print("\n== 실제 조합 목록 (DISTINCT) ==")
    for row in conn.execute(
        "SELECT DISTINCT store_code, customer_code FROM visit ORDER BY 1, 2"
    ):
        print("  ", row)

    print("\n== 이어 붙인 키가 겹친 것 ==")
    for row in conn.execute(
        "SELECT store_code || customer_code AS joined_key, COUNT(DISTINCT store_code) "
        "FROM visit WHERE customer_code IS NOT NULL "
        "GROUP BY joined_key HAVING COUNT(DISTINCT store_code) > 1"
    ):
        print("  구분자 없음 :", row)
    for row in conn.execute(
        "SELECT store_code || '|' || customer_code AS joined_key, COUNT(DISTINCT store_code) "
        "FROM visit WHERE customer_code IS NOT NULL "
        "GROUP BY joined_key HAVING COUNT(DISTINCT store_code) > 1"
    ):
        print("  구분자 '|'  :", row)

    print("\n== NULL 이 든 행에서 각 식의 값 ==")
    for row in conn.execute(
        "SELECT store_code, customer_code, store_code || '|' || customer_code,"
        " json_array(store_code, customer_code) "
        "FROM visit WHERE customer_code IS NULL LIMIT 1"
    ):
        print("  ", row)

    print("\n== 정수 1 과 실수 1.0 — DISTINCT 와 json_array 가 갈린다 ==")
    conn.execute("CREATE TEMP TABLE reading (sensor_id INTEGER, value)")
    conn.executemany("INSERT INTO reading VALUES (?, ?)", [(7, 1), (7, 1.0)])
    print("  행      :", conn.execute("SELECT sensor_id, value, typeof(value) FROM reading").fetchall())
    print("  DISTINCT:", conn.execute(
        "SELECT COUNT(*) FROM (SELECT DISTINCT sensor_id, value FROM reading)").fetchone()[0])
    print("  json    :", conn.execute(
        "SELECT COUNT(DISTINCT json_array(sensor_id, value)) FROM reading").fetchone()[0])
    print("  키 값   :", conn.execute(
        "SELECT json_array(sensor_id, value) FROM reading").fetchall())

    print("\n== 실행계획: 인덱스 없음 ==")
    print_plan(conn, QUERIES[0][1])
    print()
    print_plan(conn, QUERIES[3][1])

    conn.execute("CREATE INDEX idx_visit_store_customer ON visit (store_code, customer_code)")
    print("\n== 실행계획: (store_code, customer_code) 인덱스 ==")
    print_plan(conn, QUERIES[0][1])
    print()
    print_plan(conn, QUERIES[1][1])
    print()
    print_plan(conn, QUERIES[3][1])

    print("\n== 매장별 고객 수는 컬럼이 하나라 그대로 된다 ==")
    for row in conn.execute(
        "SELECT store_code, COUNT(DISTINCT customer_code), COUNT(*) "
        "FROM visit GROUP BY store_code ORDER BY store_code"
    ):
        print("  ", row)
    conn.close()


if __name__ == "__main__":
    main()
