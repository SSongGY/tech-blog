"""방향이 없는 쌍 (A,B) 와 (B,A) 를 같은 것으로 보고 중복을 다룬다.

0) 데이터 — 친구 관계 표. 같은 관계가 양쪽 방향으로, 또는 같은 방향으로 두 번 들어 있다
1) DISTINCT 그대로 — 방향이 다른 행은 서로 다른 행으로 남는다
2) min·max 로 정규화한 뒤 DISTINCT — 방향 없는 관계 수
3) 자기 조인 — 양쪽 방향이 모두 들어 있는 쌍을 찾는다
4) 사람별 친구 수 — user_a 로만 세면 틀린다
5) 정규화 키마다 한 행만 남기고 지운다
6) 다시 못 들어오게 막는 두 방법 — CHECK(a<b) + 기본키, 식 UNIQUE 인덱스
7) 실행계획
8) NULL 이 섞이면 min·max 정규화가 사람 하나를 지운다
"""
import sqlite3

from dbshow import print_dataset, print_environment

FRIEND_ROWS = [
    # (user_a, user_b, since)
    (1, 2, "2026-01-05"),
    (2, 1, "2026-01-05"),   # 1-2 를 반대 방향으로 한 번 더
    (1, 3, "2026-02-10"),
    (2, 3, "2026-03-01"),
    (3, 2, "2026-03-02"),   # 2-3 반대 방향, 날짜도 하루 다르다
    (2, 3, "2026-03-01"),   # 2-3 같은 방향으로 완전히 같은 행
    (4, 1, "2026-04-20"),
    (3, 3, "2026-05-01"),   # 자기 자신과의 쌍
]

DDL = """
    CREATE TABLE friend (
        user_a INTEGER NOT NULL,
        user_b INTEGER NOT NULL,
        since  TEXT    NOT NULL
    );
"""


def build_database() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.executescript(DDL)
    conn.executemany("INSERT INTO friend VALUES (?, ?, ?)", FRIEND_ROWS)
    return conn


def show(conn: sqlite3.Connection, title: str, sql: str, params: tuple = ()) -> list[tuple]:
    cursor = conn.execute(sql, params)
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

    show(conn, "[1] SELECT DISTINCT user_a, user_b — 방향이 다르면 다른 행",
         "SELECT DISTINCT user_a, user_b FROM friend ORDER BY 1, 2")

    show(conn, "[2] min·max 로 정규화한 뒤 DISTINCT",
         """SELECT DISTINCT min(user_a, user_b) AS lo, max(user_a, user_b) AS hi
            FROM friend ORDER BY lo, hi""")

    show(conn, "[2-1] 행 수 비교",
         """SELECT (SELECT COUNT(*) FROM friend) AS all_rows,
                   (SELECT COUNT(*) FROM (SELECT DISTINCT user_a, user_b FROM friend)) AS distinct_rows,
                   (SELECT COUNT(*) FROM (SELECT DISTINCT min(user_a, user_b), max(user_a, user_b)
                                          FROM friend)) AS undirected_pairs""")

    show(conn, "[2-2] 정규화 키마다 몇 행이 들어 있나",
         """SELECT min(user_a, user_b) AS lo, max(user_a, user_b) AS hi, COUNT(*) AS n,
                   group_concat(user_a || '->' || user_b, ', ') AS stored_as
            FROM friend GROUP BY lo, hi HAVING COUNT(*) > 1 ORDER BY lo, hi""")

    show(conn, "[3] 자기 조인 — 반대 방향 행이 함께 있는 쌍 (f.user_a < f.user_b 쪽만)",
         """SELECT DISTINCT f.user_a, f.user_b
            FROM friend AS f
            JOIN friend AS r ON r.user_a = f.user_b AND r.user_b = f.user_a
            WHERE f.user_a < f.user_b
            ORDER BY 1, 2""")

    show(conn, "[4-1] 사람별 친구 수 — user_a 로만 세기 (틀림)",
         "SELECT user_a AS person, COUNT(DISTINCT user_b) AS friends FROM friend GROUP BY user_a ORDER BY 1")

    show(conn, "[4-2] 사람별 친구 수 — 정규화한 쌍을 양쪽으로 펼쳐 세기",
         """WITH pair AS (
                SELECT DISTINCT min(user_a, user_b) AS lo, max(user_a, user_b) AS hi
                FROM friend WHERE user_a <> user_b
            ),
            side AS (
                SELECT lo AS person, hi AS other FROM pair
                UNION ALL
                SELECT hi, lo FROM pair
            )
            SELECT person, COUNT(*) AS friends, group_concat(other, ',') AS who
            FROM side GROUP BY person ORDER BY person""")

    dedup_sql = """
        DELETE FROM friend
        WHERE rowid NOT IN (
            SELECT MIN(rowid) FROM friend
            GROUP BY min(user_a, user_b), max(user_a, user_b)
        )
    """
    deleted = conn.execute(dedup_sql).rowcount
    print(f"[5] 정규화 키마다 rowid 가 가장 작은 행만 남기고 지움 — {deleted}행 삭제")
    print()
    show(conn, "[5-1] 남은 행", "SELECT rowid, user_a, user_b, since FROM friend ORDER BY rowid")

    # 6) 다시 못 들어오게 막기
    conn.executescript("""
        CREATE TABLE friend_strict (
            user_a INTEGER NOT NULL,
            user_b INTEGER NOT NULL,
            since  TEXT    NOT NULL,
            PRIMARY KEY (user_a, user_b),
            CHECK (user_a < user_b)
        );
        CREATE TABLE friend_loose (
            user_a INTEGER NOT NULL,
            user_b INTEGER NOT NULL,
            since  TEXT    NOT NULL
        );
        CREATE UNIQUE INDEX friend_loose_pair
            ON friend_loose (min(user_a, user_b), max(user_a, user_b));
    """)
    print("[6] 다시 못 들어오게 막기")
    attempts = [
        ("friend_strict", (1, 2), "정방향"),
        ("friend_strict", (2, 1), "반대 방향 그대로"),
        ("friend_strict", (3, 3), "자기 자신"),
        ("friend_loose", (1, 2), "정방향"),
        ("friend_loose", (2, 1), "반대 방향 그대로"),
        ("friend_loose", (3, 3), "자기 자신"),
    ]
    for table, (a, b), label in attempts:
        try:
            conn.execute(f"INSERT INTO {table} VALUES (?, ?, '2026-12-07')", (a, b))
            result = "들어감"
        except sqlite3.IntegrityError as error:
            result = f"IntegrityError: {error}"
        print(f"    {table:<13} ({a},{b}) {label:<10} → {result}")
    print()

    # CHECK 표에는 넣기 전에 정규화해서 넣는다
    conn.execute("""INSERT INTO friend_strict (user_a, user_b, since)
                    VALUES (min(?1, ?2), max(?1, ?2), '2026-12-07')""", (4, 2))
    show(conn, "[6-1] friend_strict 에 (4,2) 를 min·max 로 바꿔 넣은 뒤",
         "SELECT user_a, user_b FROM friend_strict ORDER BY 1, 2")

    show_plan(conn, "[7-1] 실행계획 — 정규화 DISTINCT (friend, 인덱스 없음)",
              "SELECT DISTINCT min(user_a, user_b), max(user_a, user_b) FROM friend")
    show_plan(conn, "[7-2] 실행계획 — 자기 조인 (friend, 인덱스 없음)",
              """SELECT f.user_a, f.user_b FROM friend AS f
                 JOIN friend AS r ON r.user_a = f.user_b AND r.user_b = f.user_a""")
    show_plan(conn, "[7-3] 실행계획 — 식 인덱스가 있는 friend_loose 에서 같은 식으로 찾기",
              """SELECT * FROM friend_loose
                 WHERE min(user_a, user_b) = 1 AND max(user_a, user_b) = 2""")
    show_plan(conn, "[7-4] 실행계획 — 인자 순서만 바꿔 min(user_b, user_a) 로 쓰면",
              """SELECT * FROM friend_loose
                 WHERE min(user_b, user_a) = 1 AND max(user_b, user_a) = 2""")

    # 8) NULL
    conn.executescript("""
        CREATE TABLE friend_null (user_a INTEGER, user_b INTEGER);
        INSERT INTO friend_null VALUES (5, NULL), (NULL, 6), (5, 6);
    """)
    show(conn, "[8] NULL 이 섞인 행을 min·max 로 정규화",
         """SELECT user_a, user_b, min(user_a, user_b) AS lo, max(user_a, user_b) AS hi
            FROM friend_null""")
    show(conn, "[8-1] 그 상태로 DISTINCT",
         "SELECT DISTINCT min(user_a, user_b) AS lo, max(user_a, user_b) AS hi FROM friend_null")


if __name__ == "__main__":
    main()
