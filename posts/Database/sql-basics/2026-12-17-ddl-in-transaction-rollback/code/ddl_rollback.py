"""트랜잭션 안의 DDL 이 ROLLBACK 으로 되돌아가는지 SQLite 에서 확인한다."""

import sqlite3

from dbshow import print_dataset, print_environment


def list_objects(conn):
    rows = conn.execute(
        "SELECT type, name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY name"
    ).fetchall()
    return [f"{kind}:{name}" for kind, name in rows]


def column_names(conn, table):
    return [row[1] for row in conn.execute(f"PRAGMA table_info({table})")]


def build_database():
    # isolation_level=None 으로 파이썬이 BEGIN 을 끼워 넣지 않게 한다.
    # 그래야 트랜잭션 경계를 우리가 쓴 SQL 로만 정한다.
    conn = sqlite3.connect(":memory:", isolation_level=None)
    conn.executescript(
        """
        CREATE TABLE product (
            product_id INTEGER PRIMARY KEY,
            name       TEXT NOT NULL,
            price      INTEGER NOT NULL
        );
        INSERT INTO product VALUES (1, '키보드', 30000), (2, '마우스', 15000);
        """
    )
    return conn


def main():
    conn = build_database()
    print_environment()
    print_dataset(conn)

    print("\n[1] CREATE TABLE 후 ROLLBACK")
    conn.execute("BEGIN")
    conn.execute("CREATE TABLE memo (memo_id INTEGER PRIMARY KEY, body TEXT)")
    print("  트랜잭션 안   :", list_objects(conn))
    conn.execute("ROLLBACK")
    print("  ROLLBACK 뒤   :", list_objects(conn))

    print("\n[2] ALTER TABLE ADD COLUMN 후 ROLLBACK")
    conn.execute("BEGIN")
    conn.execute("ALTER TABLE product ADD COLUMN stock INTEGER DEFAULT 0")
    print("  트랜잭션 안   :", column_names(conn, "product"))
    conn.execute("ROLLBACK")
    print("  ROLLBACK 뒤   :", column_names(conn, "product"))

    print("\n[3] DROP TABLE 후 ROLLBACK")
    conn.execute("BEGIN")
    conn.execute("DROP TABLE product")
    print("  트랜잭션 안   :", list_objects(conn))
    conn.execute("ROLLBACK")
    print("  ROLLBACK 뒤   :", list_objects(conn))
    print("  행 수         :", conn.execute("SELECT COUNT(*) FROM product").fetchone()[0])

    print("\n[4] DDL 과 DML 을 섞어 한 트랜잭션으로 묶은 뒤 ROLLBACK")
    conn.execute("BEGIN")
    conn.execute("CREATE TABLE price_log (product_id INTEGER, old_price INTEGER)")
    conn.execute("INSERT INTO price_log SELECT product_id, price FROM product")
    conn.execute("UPDATE product SET price = price * 2")
    print("  트랜잭션 안   :", list_objects(conn),
          conn.execute("SELECT SUM(price) FROM product").fetchone())
    conn.execute("ROLLBACK")
    print("  ROLLBACK 뒤   :", list_objects(conn),
          conn.execute("SELECT SUM(price) FROM product").fetchone())

    print("\n[5] COMMIT 하면 DDL 도 남는다")
    conn.execute("BEGIN")
    conn.execute("CREATE TABLE memo (memo_id INTEGER PRIMARY KEY, body TEXT)")
    conn.execute("COMMIT")
    print("  COMMIT 뒤     :", list_objects(conn))

    print("\n[6] 다른 연결에서 보이는 시점 (파일 DB)")
    import os
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "ddl.db")
        writer = sqlite3.connect(path, isolation_level=None)
        reader = sqlite3.connect(path, isolation_level=None)
        writer.execute("BEGIN")
        writer.execute("CREATE TABLE t (x INTEGER)")
        print("  쓰는 쪽 COMMIT 전, 읽는 쪽 :", reader.execute(
            "SELECT name FROM sqlite_master WHERE name = 't'").fetchall())
        writer.execute("COMMIT")
        print("  쓰는 쪽 COMMIT 후, 읽는 쪽 :", reader.execute(
            "SELECT name FROM sqlite_master WHERE name = 't'").fetchall())
        writer.close()
        reader.close()


if __name__ == "__main__":
    main()
