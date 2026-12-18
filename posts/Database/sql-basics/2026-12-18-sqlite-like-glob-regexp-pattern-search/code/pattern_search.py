"""LIKE·GLOB·REGEXP 가 대소문자·NULL·인덱스에서 어떻게 갈리는지 SQLite 로 확인한다."""

import re
import sqlite3

from dbshow import print_dataset, print_environment

CALL_LOG = []


def build_database():
    conn = sqlite3.connect(":memory:")
    conn.executescript(
        """
        CREATE TABLE member (
            member_id INTEGER PRIMARY KEY,
            email     TEXT
        );
        INSERT INTO member VALUES
            (1, 'kim@example.com'),
            (2, 'Kim.Lee@example.com'),
            (3, 'KIMCHI@shop.kr'),
            (4, 'park99@example.com'),
            (5, 'lee_2@example.com'),
            (6, 'ÄPFEL@obst.de'),
            (7, NULL);
        """
    )
    return conn


def ids(conn, sql):
    return [row[0] for row in conn.execute(sql)]


def print_plan(conn, sql):
    # sqlite3 CLI 가 그리는 것과 같은 트리를 (id, parent) 두 칸으로 만든다.
    rows = conn.execute("EXPLAIN QUERY PLAN " + sql).fetchall()
    children = {}
    for node_id, parent, _, detail in rows:
        children.setdefault(parent, []).append((node_id, detail))

    def walk(parent, prefix):
        kids = children.get(parent, [])
        for i, (node_id, detail) in enumerate(kids):
            last = i == len(kids) - 1
            print(prefix + ("`--" if last else "|--") + detail)
            walk(node_id, prefix + ("   " if last else "|  "))

    print("    QUERY PLAN")
    walk(0, "    ")


def regexp_naive(pattern, value):
    CALL_LOG.append((pattern, value))
    return re.search(pattern, value) is not None


def regexp_null_safe(pattern, value):
    CALL_LOG.append((pattern, value))
    if value is None:
        # 다른 비교 연산자처럼 NULL 을 돌려줘 WHERE 에서 걸러지게 한다
        return None
    return re.search(pattern, value) is not None


def main():
    conn = build_database()
    print_environment()
    print_dataset(conn)

    print("\n[1] 함수를 붙이기 전의 REGEXP")
    try:
        ids(conn, "SELECT member_id FROM member WHERE email REGEXP '^kim'")
    except sqlite3.OperationalError as exc:
        print("  에러:", exc)

    print("\n[2] 'kim' 으로 시작하는 행 — 세 연산자의 대소문자 규칙")
    print("  LIKE 'kim%'  :", ids(conn, "SELECT member_id FROM member WHERE email LIKE 'kim%'"))
    print("  GLOB 'kim*'  :", ids(conn, "SELECT member_id FROM member WHERE email GLOB 'kim*'"))
    print("  GLOB '[kK]im*':", ids(conn, "SELECT member_id FROM member WHERE email GLOB '[kK]im*'"))
    print("  'ÄPFEL@obst.de' LIKE 'äpfel%' :",
          conn.execute("SELECT 'ÄPFEL@obst.de' LIKE 'äpfel%'").fetchone()[0])

    print("\n[3] NULL 을 처리하지 않은 regexp() 를 붙이면")
    conn.create_function("regexp", 2, regexp_naive)
    try:
        ids(conn, "SELECT member_id FROM member WHERE email REGEXP '^kim'")
    except sqlite3.OperationalError as exc:
        print("  에러:", exc)
    print("  마지막 호출 인자 (pattern, value):", CALL_LOG[-1])

    print("\n[4] NULL 을 NULL 로 돌려주게 고친 뒤")
    conn.create_function("regexp", 2, regexp_null_safe, deterministic=True)
    CALL_LOG.clear()
    print("  REGEXP '^kim'      :",
          ids(conn, "SELECT member_id FROM member WHERE email REGEXP '^kim'"))
    print("  REGEXP '(?i)^kim'  :",
          ids(conn, "SELECT member_id FROM member WHERE email REGEXP '(?i)^kim'"))
    print("  REGEXP '[0-9]@'    :",
          ids(conn, "SELECT member_id FROM member WHERE email REGEXP '[0-9]@'"))
    print("  첫 호출 인자 (pattern, value):", CALL_LOG[0])
    print("  regexp() 호출 횟수 :", len(CALL_LOG), "(질의 3개 × 7행)")
    row = conn.execute(
        "SELECT NULL REGEXP 'a', 'abc' REGEXP 'b', 'abc' LIKE NULL"
    ).fetchone()
    print("  NULL REGEXP 'a', 'abc' REGEXP 'b', 'abc' LIKE NULL :", row)

    print("\n[5] 이메일 인덱스(BINARY) 하나만 있을 때의 실행계획")
    conn.execute("CREATE INDEX ix_member_email ON member (email)")
    for sql in (
        "SELECT member_id FROM member WHERE email LIKE 'kim%'",
        "SELECT member_id FROM member WHERE email GLOB 'kim*'",
        "SELECT member_id FROM member WHERE email GLOB '*kim*'",
        "SELECT member_id FROM member WHERE email REGEXP '^kim'",
    ):
        print("  " + sql)
        print_plan(conn, sql)

    print("\n[6] NOCASE 인덱스를 더한 뒤 LIKE")
    conn.execute(
        "CREATE INDEX ix_member_email_nocase ON member (email COLLATE NOCASE)"
    )
    sql = "SELECT member_id FROM member WHERE email LIKE 'kim%'"
    print("  " + sql)
    print_plan(conn, sql)
    print("  결과:", ids(conn, sql))

    print("\n[7] 인덱스를 타는 조건과 REGEXP 를 함께 쓰면")
    for sql in (
        "SELECT member_id FROM member WHERE email REGEXP '^K[^@]*[.][^@]*@'",
        "SELECT member_id FROM member"
        " WHERE email GLOB 'K*' AND email REGEXP '^K[^@]*[.][^@]*@'",
    ):
        CALL_LOG.clear()
        found = ids(conn, sql)
        print("  " + sql)
        print("    결과:", found, "· regexp() 호출", len(CALL_LOG), "번")

    print("\n[8] 함수를 붙이지 않은 다른 연결에서")
    other = sqlite3.connect(":memory:")
    try:
        other.execute("SELECT 'abc' REGEXP 'b'")
    except sqlite3.OperationalError as exc:
        print("  에러:", exc)
    other.close()

    conn.close()


if __name__ == "__main__":
    main()
