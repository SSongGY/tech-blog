"""누진 요금 — 구간 표와 조인해 구간마다 사용량을 잘라 곱한다.

0) 데이터 — 구간 표(rate_band) 3행, 고객별 사용량(meter_usage) 7행
1) 흔한 오답: 사용량이 속한 구간 하나를 BETWEEN 으로 찾아 전체에 그 단가를 곱한다
2) 정답: 사용량이 하한을 넘는 구간마다 min(사용량, 상한) - 하한 만큼을 잘라 곱한다
3) 마지막 구간의 NULL 상한을 COALESCE 없이 두면 — 스칼라 min() 이 NULL 을 돌려준다
4) 사용량 0 인 고객 — 내부 조인이면 행이 사라진다, LEFT JOIN 으로 0원을 남긴다
5) 고객별 오답 대 정답 금액, 그리고 파이썬으로 따로 계산한 값과 대조
6) 실행계획
"""
import sqlite3

from dbshow import _render, print_dataset, print_environment

# (band_no, lower_qty, upper_qty, unit_price) — 구간은 (하한, 상한] 반열린 구간. 마지막 상한은 없음(NULL)
RATE_BANDS = [
    (1, 0, 200, 100),
    (2, 200, 400, 200),
    (3, 400, None, 300),
]

# (customer_id, used_qty)
USAGES = [
    (1, 0),
    (2, 150),
    (3, 200),
    (4, 201),
    (5, 350),
    (6, 400),
    (7, 650),
]

DDL = """
    CREATE TABLE rate_band (
        band_no    INTEGER PRIMARY KEY,
        lower_qty  INTEGER NOT NULL,
        upper_qty  INTEGER,            -- NULL 이면 상한 없음
        unit_price INTEGER NOT NULL
    );
    CREATE TABLE meter_usage (
        customer_id INTEGER PRIMARY KEY,
        used_qty    INTEGER NOT NULL
    );
"""

WRONG_SINGLE_BAND = """
    SELECT u.customer_id, u.used_qty, b.band_no, u.used_qty * b.unit_price AS amount
    FROM meter_usage u
    JOIN rate_band b ON u.used_qty BETWEEN b.lower_qty AND b.upper_qty
    ORDER BY u.customer_id, b.band_no
"""

SPLIT_ROWS = """
    SELECT u.customer_id, u.used_qty, b.band_no,
           min(u.used_qty, coalesce(b.upper_qty, u.used_qty)) - b.lower_qty AS band_qty,
           b.unit_price,
           (min(u.used_qty, coalesce(b.upper_qty, u.used_qty)) - b.lower_qty)
               * b.unit_price AS band_amount
    FROM meter_usage u
    JOIN rate_band b ON u.used_qty > b.lower_qty
    WHERE u.customer_id IN (5, 7)
    ORDER BY u.customer_id, b.band_no
"""

SPLIT_TOTAL_INNER = """
    SELECT u.customer_id, u.used_qty,
           sum((min(u.used_qty, coalesce(b.upper_qty, u.used_qty)) - b.lower_qty)
               * b.unit_price) AS amount
    FROM meter_usage u
    JOIN rate_band b ON u.used_qty > b.lower_qty
    GROUP BY u.customer_id
    ORDER BY u.customer_id
"""

NO_COALESCE_ROWS = """
    SELECT u.customer_id, b.band_no, b.upper_qty,
           min(u.used_qty, b.upper_qty) AS capped,
           (min(u.used_qty, b.upper_qty) - b.lower_qty) * b.unit_price AS band_amount
    FROM meter_usage u
    JOIN rate_band b ON u.used_qty > b.lower_qty
    WHERE u.customer_id = 7
    ORDER BY b.band_no
"""

NO_COALESCE_TOTAL = """
    SELECT u.customer_id,
           sum((min(u.used_qty, b.upper_qty) - b.lower_qty) * b.unit_price) AS amount
    FROM meter_usage u
    JOIN rate_band b ON u.used_qty > b.lower_qty
    WHERE u.customer_id = 7
    GROUP BY u.customer_id
"""

SPLIT_TOTAL_LEFT = """
    SELECT u.customer_id, u.used_qty,
           coalesce(sum((min(u.used_qty, coalesce(b.upper_qty, u.used_qty)) - b.lower_qty)
                        * b.unit_price), 0) AS amount
    FROM meter_usage u
    LEFT JOIN rate_band b ON u.used_qty > b.lower_qty
    GROUP BY u.customer_id
    ORDER BY u.customer_id
"""


def build_database() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.executescript(DDL)
    conn.executemany("INSERT INTO rate_band VALUES (?, ?, ?, ?)", RATE_BANDS)
    conn.executemany("INSERT INTO meter_usage VALUES (?, ?)", USAGES)
    return conn


def show(conn: sqlite3.Connection, title: str, sql: str) -> list:
    cursor = conn.execute(sql)
    rows = cursor.fetchall()
    headers = [col[0] for col in cursor.description]
    print(title)
    printable = [["NULL" if value is None else value for value in row] for row in rows]
    aligns = [isinstance(rows[0][i], (int, float)) if rows else False for i in range(len(headers))]
    for line in _render(headers, printable, aligns):
        print("    " + line)
    print(f"    ({len(rows)}행)")
    print()
    return rows


def python_amount(used_qty: int) -> int:
    """SQL 과 독립적으로 같은 규칙을 반복문으로 계산한다."""
    total = 0
    for _band_no, lower_qty, upper_qty, unit_price in RATE_BANDS:
        if used_qty <= lower_qty:
            break
        top = used_qty if upper_qty is None else min(used_qty, upper_qty)
        total += (top - lower_qty) * unit_price
    return total


def plan_tree(conn: sqlite3.Connection, sql: str) -> list:
    """EXPLAIN QUERY PLAN 의 (id, parent) 로 sqlite3 CLI 와 같은 트리를 그린다."""
    rows = conn.execute("EXPLAIN QUERY PLAN " + sql).fetchall()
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


def main() -> None:
    conn = build_database()
    print_environment()
    print_dataset(conn)

    show(conn, "[1] 오답 — 사용량이 속한 구간을 BETWEEN 으로 찾아 전체에 그 단가를 곱한다",
         WRONG_SINGLE_BAND)

    show(conn, "[2] 정답의 중간 결과 — 고객 5(350), 7(650)이 구간마다 몇씩 잘리는가", SPLIT_ROWS)
    inner_rows = show(conn, "[2-1] 정답 — 구간별 금액을 고객마다 더한다 (내부 조인)",
                      SPLIT_TOTAL_INNER)

    show(conn, "[3] COALESCE 없이 min(used_qty, upper_qty) 를 쓰면 — 고객 7", NO_COALESCE_ROWS)
    show(conn, "[3-1] 그 상태로 합계를 내면 — 고객 7", NO_COALESCE_TOTAL)

    left_rows = show(conn, "[4] 사용량 0 인 고객까지 남긴다 (LEFT JOIN + coalesce(sum, 0))",
                     SPLIT_TOTAL_LEFT)
    print(f"[4-1] 행 수 — 내부 조인 {len(inner_rows)}행, LEFT JOIN {len(left_rows)}행")
    print()

    wrong = {}
    for customer_id, _used, _band, amount in conn.execute(WRONG_SINGLE_BAND):
        wrong.setdefault(customer_id, []).append(amount)
    headers = ["customer_id", "used_qty", "오답(BETWEEN)", "정답(SQL)", "정답(파이썬)", "일치"]
    table = []
    for customer_id, used_qty, amount in left_rows:
        wrong_text = "/".join(str(value) for value in wrong.get(customer_id, [])) or "행 없음"
        expected = python_amount(used_qty)
        table.append([customer_id, used_qty, wrong_text, amount, expected, amount == expected])
    print("[5] 고객별 금액 — 오답, SQL 정답, 파이썬 반복문 계산")
    for line in _render(headers, table, [True, True, True, True, True, False]):
        print("    " + line)
    print()

    print("[6] 실행계획 — 정답 질의 (LEFT JOIN)")
    for line in plan_tree(conn, SPLIT_TOTAL_LEFT):
        print("    " + line)
    conn.close()


if __name__ == "__main__":
    main()
