"""빠진 번호 찾기 — 발급된 송장 번호에서 끊긴 자리를 범위로 뽑는다.

1) NOT EXISTS(n+1) 방식과 LEAD 방식이 같은 틈을 내는지
2) 첫 번호 앞·마지막 번호 뒤의 틈을 둘 다 놓치는 것과, 경계 행을 붙여 고친 결과
3) 재귀 CTE 로 전체 수열을 만들어 EXCEPT 로 빼는 방식과, 그 결과를 범위로 묶기
4) 접두사가 붙은 TEXT 번호('INV-0009')에서 산술이 조용히 틀리는 자리
5) 번호가 듬성듬성할 때 전체 수열 방식이 하는 일의 양 (VDBE 명령 수)
6) 세 방식의 실행계획
"""
import sqlite3

from dbshow import _render, print_dataset, print_environment

# 다음 번호가 없는 행이 틈의 시작 직전이다. 틈의 끝은 그보다 큰 번호 중 가장 작은 것 - 1
NOT_EXISTS_SQL = """
SELECT i.invoice_no + 1 AS gap_start,
       (SELECT MIN(n.invoice_no) FROM invoice n
         WHERE n.invoice_no > i.invoice_no) - 1 AS gap_end
FROM invoice i
WHERE NOT EXISTS (SELECT 1 FROM invoice x WHERE x.invoice_no = i.invoice_no + 1)
  AND i.invoice_no < (SELECT MAX(invoice_no) FROM invoice)
ORDER BY gap_start
"""

# 바로 다음 번호와의 차이가 1보다 크면 그 사이가 틈이다
LEAD_SQL = """
SELECT invoice_no + 1 AS gap_start, next_no - 1 AS gap_end
FROM (SELECT invoice_no,
             LEAD(invoice_no) OVER (ORDER BY invoice_no) AS next_no
      FROM invoice)
WHERE next_no - invoice_no > 1
ORDER BY gap_start
"""

# 발급 범위의 바로 바깥(시작 - 1, 끝 + 1)을 가짜 행으로 붙이면 양 끝 틈도 '사이'가 된다
LEAD_WITH_BOUNDS_SQL = """
WITH bounded AS (
    SELECT :first_no - 1 AS invoice_no
    UNION ALL SELECT invoice_no FROM invoice
    UNION ALL SELECT :last_no + 1
)
SELECT invoice_no + 1 AS gap_start, next_no - 1 AS gap_end
FROM (SELECT invoice_no,
             LEAD(invoice_no) OVER (ORDER BY invoice_no) AS next_no
      FROM bounded)
WHERE next_no - invoice_no > 1
ORDER BY gap_start
"""

SERIES_EXCEPT_SQL = """
WITH RECURSIVE seq(n) AS (
    SELECT :first_no
    UNION ALL SELECT n + 1 FROM seq WHERE n < :last_no
)
SELECT n AS missing_no FROM seq
EXCEPT
SELECT invoice_no FROM invoice
ORDER BY missing_no
"""

# 빠진 번호끼리 연속이면 '번호 - 행 번호' 가 같다 (연속 구간 찾기와 같은 묶음 키)
SERIES_TO_RANGES_SQL = """
WITH RECURSIVE seq(n) AS (
    SELECT :first_no
    UNION ALL SELECT n + 1 FROM seq WHERE n < :last_no
), missing AS (
    SELECT n FROM seq
    EXCEPT
    SELECT invoice_no FROM invoice
)
SELECT MIN(n) AS gap_start, MAX(n) AS gap_end, COUNT(*) AS missing_count
FROM (SELECT n, n - ROW_NUMBER() OVER (ORDER BY n) AS grp FROM missing)
GROUP BY grp
ORDER BY gap_start
"""

BOUNDS = {"first_no": 1, "last_no": 20}


def build_database():
    conn = sqlite3.connect(":memory:")
    conn.executescript(
        """
        CREATE TABLE invoice (
            invoice_id INTEGER PRIMARY KEY,
            invoice_no INTEGER NOT NULL UNIQUE,
            amount     INTEGER NOT NULL
        );
        INSERT INTO invoice(invoice_no, amount) VALUES
            (3, 1200), (4, 800), (5, 1500),
            (9, 700), (10, 2300), (11, 900), (12, 1100),
            (14, 600), (15, 1800), (16, 400), (17, 1300);
        """
    )
    return conn


def show(conn, sql, params=(), aligns=None):
    cur = conn.execute(sql, params)
    headers = [d[0] for d in cur.description]
    rows = [tuple("NULL" if v is None else v for v in r) for r in cur.fetchall()]
    for line in _render(headers, rows, aligns or [True] * len(headers)):
        print("  " + line)


def section_two_ways(conn):
    print("== 1) 두 방식이 같은 틈을 내는가 (발급 범위 1~20) ==")
    print("  [NOT EXISTS(n+1) 방식]")
    show(conn, NOT_EXISTS_SQL)
    print("  [LEAD 방식]")
    show(conn, LEAD_SQL)
    same = conn.execute(NOT_EXISTS_SQL).fetchall() == conn.execute(LEAD_SQL).fetchall()
    print("  두 결과가 같은가:", same)
    print()


def section_edges(conn):
    print("== 2) 양 끝의 틈 ==")
    print("  표에 있는 가장 작은 번호, 가장 큰 번호:",
          conn.execute("SELECT MIN(invoice_no), MAX(invoice_no) FROM invoice").fetchone())
    print("  [LEAD + 경계 행(0, 21)]")
    show(conn, LEAD_WITH_BOUNDS_SQL, BOUNDS)
    print()


def section_series(conn):
    print("== 3) 전체 수열에서 빼기 ==")
    print("  [재귀 CTE 1~20 EXCEPT 발급 번호]")
    missing = [r[0] for r in conn.execute(SERIES_EXCEPT_SQL, BOUNDS)]
    print("  빠진 번호:", missing, "→", len(missing), "개")
    print("  [번호 - 행 번호 로 묶어 범위로]")
    show(conn, SERIES_TO_RANGES_SQL, BOUNDS)
    same = (conn.execute(SERIES_TO_RANGES_SQL, BOUNDS).fetchall()
            == [r + (r[1] - r[0] + 1,) for r in
                conn.execute(LEAD_WITH_BOUNDS_SQL, BOUNDS).fetchall()])
    print("  LEAD + 경계 행 결과와 같은 범위인가:", same)
    print()


def section_text_code(conn):
    print("== 4) 번호가 'INV-0009' 같은 TEXT 라면 ==")
    conn.executescript(
        """
        CREATE TABLE invoice_text (invoice_code TEXT NOT NULL UNIQUE);
        INSERT INTO invoice_text
        SELECT printf('INV-%04d', invoice_no) FROM invoice;
        """
    )
    print("  [앞 세 행]")
    show(conn, "SELECT invoice_code, invoice_code + 0 AS as_number "
               "FROM invoice_text ORDER BY invoice_code LIMIT 3", aligns=[False, True])
    print("  [그대로 LEAD 차이를 구하면]")
    rows = conn.execute("""
        SELECT COUNT(*) FROM (
            SELECT invoice_code,
                   LEAD(invoice_code) OVER (ORDER BY invoice_code) AS next_code
            FROM invoice_text)
        WHERE next_code - invoice_code > 1
    """).fetchone()
    print("  찾은 틈:", rows[0], "개  (에러 없음)")
    print("  [숫자 부분을 잘라 정수로 바꾼 뒤]")
    show(conn, """
        SELECT no + 1 AS gap_start, next_no - 1 AS gap_end
        FROM (SELECT CAST(substr(invoice_code, 5) AS INTEGER) AS no,
                     LEAD(CAST(substr(invoice_code, 5) AS INTEGER))
                       OVER (ORDER BY invoice_code) AS next_no
              FROM invoice_text)
        WHERE next_no - no > 1
        ORDER BY gap_start
    """)
    print()


def count_steps(conn, sql, params=()):
    steps = [0]

    def tick():
        steps[0] += 1
        return 0

    conn.set_progress_handler(tick, 1)
    try:
        rows = conn.execute(sql, params).fetchall()
    finally:
        conn.set_progress_handler(None, 1)
    return steps[0], len(rows)


def section_sparse(conn):
    print("== 5) 번호가 듬성듬성할 때 (1,000건, 1~1,000,000 사이에 1,000 간격) ==")
    sparse = sqlite3.connect(":memory:")
    try:
        sparse.execute("CREATE TABLE invoice (invoice_no INTEGER NOT NULL UNIQUE)")
        sparse.executemany("INSERT INTO invoice VALUES (?)",
                           [(i * 1000,) for i in range(1, 1001)])
        params = {"first_no": 1, "last_no": 1_000_000}
        rows_out = []
        for name, sql in [("LEAD + 경계 행", LEAD_WITH_BOUNDS_SQL),
                          ("재귀 CTE 범위 묶기", SERIES_TO_RANGES_SQL)]:
            steps, n_rows = count_steps(sparse, sql, params)
            rows_out.append((name, n_rows, steps))
        for line in _render(["method", "gap_rows", "vdbe_steps"], rows_out,
                            [False, True, True]):
            print("  " + line)
    finally:
        sparse.close()
    print()


def print_plan(conn, sql, params=()):
    # sqlite3 CLI 와 같은 방식으로 (id, parent) 를 따라 트리를 그린다
    rows = conn.execute("EXPLAIN QUERY PLAN " + sql, params).fetchall()
    children = {}
    for node_id, parent_id, _, detail in rows:
        children.setdefault(parent_id, []).append((node_id, detail))

    def draw(parent_id, prefix):
        items = children.get(parent_id, [])
        for i, (node_id, detail) in enumerate(items):
            last = i == len(items) - 1
            print(prefix + ("`--" if last else "|--") + detail)
            draw(node_id, prefix + ("   " if last else "|  "))

    print("  QUERY PLAN")
    draw(0, "  ")


def section_plan(conn):
    print("== 6) 실행계획 ==")
    print("  [NOT EXISTS(n+1)]")
    print_plan(conn, NOT_EXISTS_SQL)
    print("  [LEAD]")
    print_plan(conn, LEAD_SQL)
    print("  [재귀 CTE EXCEPT]")
    print_plan(conn, SERIES_EXCEPT_SQL, BOUNDS)
    print()


def main():
    conn = build_database()
    try:
        print_environment()
        print_dataset(conn)
        section_two_ways(conn)
        section_edges(conn)
        section_series(conn)
        section_text_code(conn)
        section_sparse(conn)
        section_plan(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
