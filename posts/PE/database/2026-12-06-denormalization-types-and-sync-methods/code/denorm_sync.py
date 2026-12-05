"""중복 컬럼 반정규화의 비용과 동기화 방안 3가지를 SQLite로 비교한다.

orders.customer_name 은 customer.name 을 복사한 중복 컬럼이다.
- 조회: 조인이 사라지는가 (실행계획)
- 갱신: 고객 이름 하나를 바꿀 때 몇 행을 고쳐야 하는가 (changes 수)
- 동기화: 응용 로직·트리거·배치가 각각 언제 어긋남을 남기는가 (불일치 건수)
"""
import sqlite3

from dbshow import print_dataset, print_environment

MISMATCH_SQL = """
SELECT COUNT(*) FROM orders o JOIN customer c ON c.customer_id = o.customer_id
WHERE o.customer_name <> c.name
"""


def build_database() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.executescript(
        """
        CREATE TABLE customer (
            customer_id INTEGER PRIMARY KEY,
            name        TEXT NOT NULL
        );
        CREATE TABLE orders (
            order_id      INTEGER PRIMARY KEY,
            customer_id   INTEGER NOT NULL REFERENCES customer(customer_id),
            customer_name TEXT NOT NULL,   -- 반정규화: customer.name 의 사본
            amount        INTEGER NOT NULL
        );
        CREATE INDEX ix_orders_customer ON orders(customer_id);
        INSERT INTO customer VALUES (1, '가나상사'), (2, '다라유통'), (3, '마바물산');
        """
    )
    # 고객 1에 주문을 몰아 둔다 — 이름 하나를 바꿀 때 사본이 몇 행인지가 갱신 비용이다
    rows = [(1, '가나상사', 1000 + i) for i in range(1000)]
    rows += [(2, '다라유통', 500), (2, '다라유통', 700), (2, '다라유통', 900)]
    rows += [(3, '마바물산', 300), (3, '마바물산', 400)]
    conn.executemany(
        "INSERT INTO orders (customer_id, customer_name, amount) VALUES (?, ?, ?)", rows
    )
    conn.commit()
    return conn


def print_plan(conn: sqlite3.Connection, sql: str) -> None:
    """sqlite3 CLI 가 그리는 트리 모양 그대로 찍는다."""
    rows = conn.execute("EXPLAIN QUERY PLAN " + sql).fetchall()
    children: dict[int, list[tuple[int, str]]] = {}
    for node_id, parent_id, _, detail in rows:
        children.setdefault(parent_id, []).append((node_id, detail))

    def walk(parent_id: int, prefix: str) -> None:
        nodes = children.get(parent_id, [])
        for index, (node_id, detail) in enumerate(nodes):
            last = index == len(nodes) - 1
            print(prefix + ("`--" if last else "|--") + detail)
            walk(node_id, prefix + ("   " if last else "|  "))

    print("QUERY PLAN")
    walk(0, "")


def mismatch(conn: sqlite3.Connection) -> int:
    return conn.execute(MISMATCH_SQL).fetchone()[0]


def rename_by_app(conn: sqlite3.Connection, customer_id: int, name: str) -> int:
    """응용 로직: 원본과 사본을 한 트랜잭션에서 같이 고친다."""
    before = conn.total_changes
    with conn:
        conn.execute("UPDATE customer SET name = ? WHERE customer_id = ?", (name, customer_id))
        conn.execute("UPDATE orders SET customer_name = ? WHERE customer_id = ?", (name, customer_id))
    return conn.total_changes - before


def rename_by_admin_tool(conn: sqlite3.Connection, customer_id: int, name: str) -> int:
    """다른 갱신 경로: 사본이 있는 줄 모르는 관리 도구가 원본만 고친다."""
    before = conn.total_changes
    with conn:
        conn.execute("UPDATE customer SET name = ? WHERE customer_id = ?", (name, customer_id))
    return conn.total_changes - before


def main() -> None:
    conn = build_database()
    print_environment()
    print_dataset(conn, max_rows=4)

    print("\n== 1. 조회: 조인 vs 중복 컬럼 ==")
    print("-- 정규화 상태: 고객 이름을 얻으려면 조인한다")
    print_plan(conn, "SELECT o.order_id, c.name, o.amount FROM orders o "
                     "JOIN customer c ON c.customer_id = o.customer_id WHERE o.amount >= 900")
    print("-- 반정규화 상태: 주문 테이블만 읽는다")
    print_plan(conn, "SELECT order_id, customer_name, amount FROM orders WHERE amount >= 900")

    print("\n== 2. 갱신 비용: 고객 1의 이름을 바꿀 때 고치는 행 수 ==")
    print("정규화 상태라면 customer 1행이면 끝난다")
    print(f"반정규화 + 응용 로직: {rename_by_app(conn, 1, '가나상사(주)')}행 변경")
    print(f"불일치 건수: {mismatch(conn)}")

    print("\n== 3. 동기화 방안 A — 응용 로직 ==")
    print(f"관리 도구가 고객 2 이름 변경: {rename_by_admin_tool(conn, 2, '다라유통(주)')}행 변경")
    print(f"불일치 건수: {mismatch(conn)}  <- 사본을 고치는 경로가 하나 빠졌다")

    print("\n== 4. 동기화 방안 B — 트리거 ==")
    conn.execute(
        """
        CREATE TRIGGER trg_customer_name_sync AFTER UPDATE OF name ON customer
        BEGIN
            UPDATE orders SET customer_name = NEW.name WHERE customer_id = NEW.customer_id;
        END
        """
    )
    print(f"트리거 생성 직후 불일치 건수: {mismatch(conn)}  <- 이미 어긋난 행은 고치지 않는다")
    print(f"관리 도구가 고객 3 이름 변경: {rename_by_admin_tool(conn, 3, '마바물산(주)')}행 변경")
    print(f"불일치 건수: {mismatch(conn)}  <- 고객 3은 트리거가 맞췄고, 고객 2는 그대로다")
    conn.execute("DROP TRIGGER trg_customer_name_sync")

    print("\n== 5. 동기화 방안 C — 배치 ==")
    batch_sql = """
        UPDATE orders SET customer_name =
            (SELECT c.name FROM customer c WHERE c.customer_id = orders.customer_id)
        WHERE customer_name <>
            (SELECT c.name FROM customer c WHERE c.customer_id = orders.customer_id)
    """
    print(f"관리 도구가 고객 3 이름 변경: {rename_by_admin_tool(conn, 3, '마바물산')}행 변경")
    print(f"배치 전 불일치 건수: {mismatch(conn)}  <- 다음 배치까지 어긋난 채로 조회된다")
    with conn:
        fixed = conn.execute(batch_sql).rowcount
    print(f"배치 실행: {fixed}행 보정")
    print(f"배치 후 불일치 건수: {mismatch(conn)}")

    print("\n== 6. 최종 상태 ==")
    for row in conn.execute(
        "SELECT c.customer_id, c.name, o.customer_name, COUNT(*) "
        "FROM customer c JOIN orders o ON o.customer_id = c.customer_id "
        "GROUP BY c.customer_id, o.customer_name ORDER BY c.customer_id"
    ):
        print(row)


if __name__ == "__main__":
    main()
