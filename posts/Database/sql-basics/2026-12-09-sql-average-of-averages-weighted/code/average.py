"""지점별 평균을 다시 평균하면 전체 평균이 아닌 이유를 SQLite 로 확인한다.

0) 데이터 — 지점 3곳의 주문 14건. 주문 수가 2·8·4건으로 다르고, 취소 주문 1건은 금액이 NULL
1) 지점별 AVG·COUNT
2) 전체 평균 세 가지 — 원본 AVG, 지점 평균의 AVG, 지점 평균을 주문 수로 가중
   2-1) 가중치를 COUNT(*) 로 잡으면 NULL 행이 무게에 섞인다
3) AVG 는 NULL 을 빼고 나눈다 — SUM/COUNT(*) 와 COALESCE 로 0 취급한 값과 비교
4) 정수끼리 SUM/COUNT 하면 소수가 버려진다. AVG 는 정수 컬럼에도 실수를 돌려준다
5) 요약표에 평균만 남기면 전체 평균을 되살릴 수 없다 — 합계와 건수를 함께 남긴다
"""
import sqlite3

from dbshow import print_dataset, print_environment

ORDER_ROWS = [
    # (store, amount) — amount 는 원 단위 정수, 취소 주문은 NULL
    ("강남점", 50000),
    ("강남점", 70000),
    ("마포점", 10000),
    ("마포점", 12000),
    ("마포점", 8000),
    ("마포점", 9000),
    ("마포점", 11000),
    ("마포점", 10000),
    ("마포점", None),   # 결제 전에 취소된 주문
    ("마포점", 10000),
    ("수원점", 20000),
    ("수원점", 22000),
    ("수원점", 18000),
    ("수원점", 20000),
]

DDL = """
    CREATE TABLE shop_order (
        order_id INTEGER PRIMARY KEY,
        store    TEXT    NOT NULL,
        amount   INTEGER
    );
"""


def build_database() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.executescript(DDL)
    conn.executemany("INSERT INTO shop_order (store, amount) VALUES (?, ?)", ORDER_ROWS)
    return conn


def show(conn: sqlite3.Connection, title: str, sql: str) -> None:
    cursor = conn.execute(sql)
    rows = cursor.fetchall()
    print(title)
    print("    " + str(tuple(col[0] for col in cursor.description)))
    for row in rows:
        print("    " + str(row))
    print()


def main() -> None:
    conn = build_database()
    print_environment()
    print_dataset(conn)

    show(conn, "[1] 지점별 평균과 건수",
         """SELECT store, COUNT(*) AS rows_all, COUNT(amount) AS paid,
                   SUM(amount) AS total, AVG(amount) AS avg_amount
            FROM shop_order GROUP BY store ORDER BY store""")

    show(conn, "[2] 전체 평균 세 가지",
         """WITH per_store AS (
                SELECT store, AVG(amount) AS avg_amount, COUNT(amount) AS paid
                FROM shop_order GROUP BY store
            )
            SELECT (SELECT AVG(amount) FROM shop_order) AS avg_of_rows,
                   AVG(avg_amount)                      AS avg_of_avgs,
                   SUM(avg_amount * paid) / SUM(paid)   AS weighted_avg
            FROM per_store""")

    show(conn, "[2-1] 가중치를 COUNT(*) 로 잡으면 — 취소 주문이 무게에 들어간다",
         """WITH per_store AS (
                SELECT store, AVG(amount) AS avg_amount,
                       COUNT(*) AS rows_all, COUNT(amount) AS paid
                FROM shop_order GROUP BY store
            )
            SELECT SUM(avg_amount * rows_all) / SUM(rows_all) AS weight_rows_all,
                   SUM(avg_amount * paid) / SUM(paid)         AS weight_paid
            FROM per_store""")

    show(conn, "[3] NULL 을 어떻게 보느냐에 따라 갈리는 평균",
         """SELECT AVG(amount)              AS avg_skip_null,
                   SUM(amount) * 1.0 / COUNT(*) AS sum_over_all_rows,
                   AVG(COALESCE(amount, 0)) AS avg_null_as_zero
            FROM shop_order""")

    show(conn, "[4] 정수 나눗셈과 AVG 의 반환 타입",
         """SELECT SUM(amount) / COUNT(amount)         AS int_div,
                   typeof(SUM(amount) / COUNT(amount)) AS int_div_type,
                   AVG(amount)                         AS avg_amount,
                   typeof(AVG(amount))                 AS avg_type,
                   AVG(amount) FILTER (WHERE store = '없는점') AS avg_empty
            FROM shop_order""")

    # 하루치 집계를 요약표로 남겨 두고, 나중에 요약표만 보고 전체를 다시 묶는 상황
    conn.executescript("""
        CREATE TABLE store_summary_avg_only AS
            SELECT store, AVG(amount) AS avg_amount
            FROM shop_order GROUP BY store;
        CREATE TABLE store_summary AS
            SELECT store, SUM(amount) AS total, COUNT(amount) AS paid
            FROM shop_order GROUP BY store;
    """)
    show(conn, "[5-1] 평균만 남긴 요약표에서 다시 묶기",
         "SELECT AVG(avg_amount) AS rebuilt FROM store_summary_avg_only")
    show(conn, "[5-2] 합계와 건수를 남긴 요약표에서 다시 묶기",
         """SELECT SUM(total) AS total, SUM(paid) AS paid,
                   SUM(total) * 1.0 / SUM(paid) AS rebuilt
            FROM store_summary""")

    conn.close()


if __name__ == "__main__":
    main()
