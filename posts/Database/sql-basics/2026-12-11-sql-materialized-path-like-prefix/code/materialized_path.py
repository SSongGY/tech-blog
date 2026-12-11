"""계층을 경로 문자열(materialized path)로 저장하고 하위 전체를 접두사로 고른다.

0) 데이터 — 상품 분류 14개. parent_id(부모 id)와 path('/1/2/5/')를 함께 둔다
1) 하위 전체: 재귀 CTE(parent_id) vs LIKE 접두사(path) — 같은 행이 나오는지
2) 구분자를 빼고 저장하면 '1%' 가 10번 분류까지 잡는다
3) 깊이·조상 — 경로 문자열만으로 계산한다
4) 실행계획: LIKE / GLOB / 범위 조건 / case_sensitive_like / NOCASE 색인 + LIKE / 바인딩 변수
5) 큰 트리(5갈래, 3,906개)에서 VDBE 명령 수 — 재귀 CTE, LIKE, GLOB, 범위
6) 서브트리 옮기기 — 경로 UPDATE 가 고치는 행 수
"""
import sqlite3

from dbshow import print_dataset, print_environment

CATEGORY_ROWS = [
    # (category_id, parent_id, name)
    (1, None, "전자제품"),
    (2, 1, "컴퓨터"),
    (3, 2, "노트북"),
    (4, 2, "데스크톱"),
    (5, 2, "주변기기"),
    (6, 5, "키보드"),
    (7, 5, "마우스"),
    (8, 1, "휴대폰"),
    (9, 8, "케이스"),
    (10, None, "도서"),
    (11, 10, "IT"),
    (12, 11, "데이터베이스"),
    (13, 10, "소설"),
    (14, None, "생활"),
]

DDL = """
    CREATE TABLE category (
        category_id INTEGER PRIMARY KEY,
        parent_id   INTEGER REFERENCES category(category_id),
        name        TEXT NOT NULL,
        path        TEXT NOT NULL UNIQUE
    );
    CREATE INDEX idx_category_parent ON category(parent_id);
"""

SUBTREE_BY_CTE = """
    WITH RECURSIVE sub(category_id) AS (
        SELECT category_id FROM category WHERE category_id = 2
        UNION ALL
        SELECT c.category_id FROM category c JOIN sub s ON c.parent_id = s.category_id
    )
    SELECT category_id FROM sub ORDER BY category_id
"""

SUBTREE_BY_LIKE = """
    SELECT category_id FROM category
    WHERE path LIKE '/1/2/%' ORDER BY category_id
"""


def path_of(rows_by_id: dict, category_id: int) -> str:
    """부모를 따라 올라가 '/1/2/5/' 형태의 경로를 만든다."""
    parts = []
    current = category_id
    while current is not None:
        parts.append(str(current))
        current = rows_by_id[current][1]
    return "/" + "/".join(reversed(parts)) + "/"


def build_database() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.executescript(DDL)
    rows_by_id = {row[0]: row for row in CATEGORY_ROWS}
    conn.executemany(
        "INSERT INTO category VALUES (?, ?, ?, ?)",
        [(cid, pid, name, path_of(rows_by_id, cid)) for cid, pid, name in CATEGORY_ROWS],
    )
    return conn


def show(conn: sqlite3.Connection, title: str, sql: str, params=()) -> None:
    cursor = conn.execute(sql, params)
    rows = cursor.fetchall()
    print(title)
    print("    " + str(tuple(col[0] for col in cursor.description)))
    for row in rows:
        print("    " + str(row))
    print()


def plan_tree(conn: sqlite3.Connection, sql: str, params=()) -> list:
    """EXPLAIN QUERY PLAN 의 (id, parent) 로 sqlite3 CLI 와 같은 트리를 그린다."""
    rows = conn.execute("EXPLAIN QUERY PLAN " + sql, params).fetchall()
    children = {}
    for node_id, parent, _notused, detail in rows:
        children.setdefault(parent, []).append((node_id, detail))
    lines = ["QUERY PLAN"]

    def walk(parent: int, prefix: str) -> None:
        kids = children.get(parent, [])
        for index, (node_id, detail) in enumerate(kids):
            last = index == len(kids) - 1
            lines.append(prefix + ("`--" if last else "|--") + detail)
            walk(node_id, prefix + ("   " if last else "|  "))

    walk(0, "")
    return lines


def show_plan(conn: sqlite3.Connection, title: str, sql: str, params=()) -> None:
    print(title)
    print("    " + sql.strip())
    for line in plan_tree(conn, sql, params):
        print("    " + line)
    print()


def count_vdbe_steps(conn: sqlite3.Connection, sql: str, params=()) -> tuple:
    steps = 0

    def tick() -> int:
        nonlocal steps
        steps += 1
        return 0

    conn.set_progress_handler(tick, 1)
    try:
        rows = conn.execute(sql, params).fetchall()
    finally:
        conn.set_progress_handler(None, 1)
    return len(rows), steps


def build_big_tree(conn: sqlite3.Connection) -> None:
    """5갈래 트리를 깊이 6까지(1 + 5 + ... + 5^5 = 3,906개) 만든다. 난수는 쓰지 않는다."""
    conn.execute("""
        CREATE TABLE big_category (
            category_id INTEGER PRIMARY KEY,
            parent_id   INTEGER,
            path        TEXT NOT NULL UNIQUE
        )""")
    conn.execute("CREATE INDEX idx_big_parent ON big_category(parent_id)")
    rows = [(1, None, "/1/")]
    paths = {1: "/1/"}
    next_id = 2
    level = [1]
    for _depth in range(5):
        new_level = []
        for parent in level:
            for _ in range(5):
                paths[next_id] = paths[parent] + f"{next_id}/"
                rows.append((next_id, parent, paths[next_id]))
                new_level.append(next_id)
                next_id += 1
        level = new_level
    conn.executemany("INSERT INTO big_category VALUES (?, ?, ?)", rows)
    conn.execute("ANALYZE")


def main() -> None:
    conn = build_database()
    print_environment()
    print_dataset(conn)

    cte_ids = [row[0] for row in conn.execute(SUBTREE_BY_CTE)]
    like_ids = [row[0] for row in conn.execute(SUBTREE_BY_LIKE)]
    print("[1] 컴퓨터(2) 아래 전체 — 재귀 CTE vs LIKE '/1/2/%'")
    print(f"    재귀 CTE : {cte_ids}")
    print(f"    LIKE     : {like_ids}")
    print(f"    같은가   : {cte_ids == like_ids}")
    print()

    conn.execute("CREATE TABLE category_no_slash AS "
                 "SELECT category_id, trim(path, '/') AS path FROM category")
    show(conn, "[2] 구분자 없이 저장한 경로에서 전자제품(1) 아래를 '1%' 로 찾으면",
         "SELECT category_id, path FROM category_no_slash WHERE path LIKE '1%' "
         "ORDER BY category_id")
    show(conn, "[2-1] 끝에 구분자를 붙인 '1/%' 로 찾으면 (자기 자신은 빠진다)",
         "SELECT category_id, path FROM category_no_slash WHERE path LIKE '1/%' "
         "ORDER BY category_id")
    show(conn, "[2-2] 앞뒤에 구분자를 둔 경로에서 '/1/%' 로 찾으면",
         "SELECT category_id, path FROM category WHERE path LIKE '/1/%' "
         "ORDER BY category_id")

    show(conn, "[3] 깊이 = 경로 속 '/' 개수 - 1",
         "SELECT category_id, name, path, "
         "length(path) - length(replace(path, '/', '')) - 1 AS depth "
         "FROM category WHERE path LIKE '/1/%' ORDER BY path")
    show(conn, "[3-1] 마우스(7)의 조상 — 내 경로가 조상 경로로 시작한다",
         "SELECT a.category_id, a.name, a.path FROM category a, category me "
         "WHERE me.category_id = 7 AND me.path LIKE a.path || '%' "
         "AND a.category_id <> me.category_id ORDER BY length(a.path)")

    build_big_tree(conn)
    like_sql = "SELECT category_id FROM big_category WHERE path LIKE '/1/2/%'"
    glob_sql = "SELECT category_id FROM big_category WHERE path GLOB '/1/2/*'"
    range_sql = ("SELECT category_id FROM big_category "
                 "WHERE path >= '/1/2/' AND path < '/1/20'")
    cte_sql = """
        WITH RECURSIVE sub(category_id) AS (
            SELECT 2
            UNION ALL
            SELECT b.category_id FROM big_category b
            JOIN sub s ON b.parent_id = s.category_id
        )
        SELECT category_id FROM sub"""

    show_plan(conn, "[4] LIKE — 기본 설정, path 의 UNIQUE 색인(BINARY)만 있을 때", like_sql)
    show_plan(conn, "[4-1] GLOB — 같은 BINARY 색인", glob_sql)
    show_plan(conn, "[4-2] 범위 조건 — '/' 다음 글자 '0' 을 상한으로", range_sql)
    conn.execute("PRAGMA case_sensitive_like = ON")
    show_plan(conn, "[4-3] PRAGMA case_sensitive_like = ON 뒤의 LIKE", like_sql)
    conn.execute("PRAGMA case_sensitive_like = OFF")
    conn.execute("CREATE INDEX idx_big_path_nocase ON big_category(path COLLATE NOCASE)")
    show_plan(conn, "[4-4] path COLLATE NOCASE 색인을 더 만든 뒤의 LIKE", like_sql)
    show_plan(conn, "[4-5] 같은 상태에서 LIKE + 바인딩 변수", "SELECT category_id FROM big_category "
              "WHERE path LIKE ?", ("/1/2/%",))
    show_plan(conn, "[4-6] 같은 상태에서 GLOB", glob_sql)
    show_plan(conn, "[4-7] 재귀 CTE", cte_sql)

    print("[5] 큰 트리(3,906개)에서 노드 2 아래 전체 — 행 수와 VDBE 명령 수")
    conn.execute("DROP INDEX idx_big_path_nocase")
    rows, steps_like_scan = count_vdbe_steps(conn, like_sql)
    print(f"    LIKE (NOCASE 색인 없음, SCAN) : {rows:5d}행 {steps_like_scan:8,d}")
    conn.execute("CREATE INDEX idx_big_path_nocase ON big_category(path COLLATE NOCASE)")
    for label, sql in (("LIKE (NOCASE 색인)            ", like_sql),
                       ("GLOB                          ", glob_sql),
                       ("범위 조건                     ", range_sql),
                       ("재귀 CTE (parent_id 색인)     ", cte_sql)):
        rows, steps = count_vdbe_steps(conn, sql)
        print(f"    {label} : {rows:5d}행 {steps:8,d}")
    print()

    before = conn.execute("SELECT path FROM category WHERE category_id = 5").fetchone()[0]
    conn.commit()
    cursor = conn.execute(
        "UPDATE category SET path = '/1/8/' || substr(path, length('/1/2/') + 1) "
        "WHERE path LIKE '/1/2/5/%'")
    conn.execute("UPDATE category SET parent_id = 8 WHERE category_id = 5")
    print("[6] 주변기기(5)를 컴퓨터(2) 아래에서 휴대폰(8) 아래로 옮긴다")
    print(f"    경로를 고친 행 수: {cursor.rowcount}  (5 자신과 그 아래)")
    print(f"    5의 경로: {before} -> "
          f"{conn.execute('SELECT path FROM category WHERE category_id = 5').fetchone()[0]}")
    conn.commit()
    show(conn, "[6-1] 옮긴 뒤 휴대폰(8) 아래 전체",
         "SELECT category_id, name, path FROM category WHERE path LIKE '/1/8/%' "
         "ORDER BY path")
    conn.close()


if __name__ == "__main__":
    main()
