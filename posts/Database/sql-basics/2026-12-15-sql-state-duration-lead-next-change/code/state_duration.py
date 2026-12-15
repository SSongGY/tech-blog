"""상태 변경 이력으로 상태별 머문 시간 구하기 — LEAD 로 다음 변경 시각을 잡는다.

0) 데이터 — 티켓 상태 이력(ticket_status_log) 10행
1) LEAD 로 다음 변경 시각을 끌어와 구간을 만든다. 마지막 상태는 끝이 NULL 이다
1-1) PARTITION BY 를 빼면 — 다음 티켓의 첫 행이 끝 시각으로 붙는다
2) 상태별 합계 — 끝이 NULL 인 구간은 sum() 에서 조용히 빠진다
3) 끝을 기준 시각으로 막는다 — coalesce(LEAD(...), 기준 시각)
4) 같은 상태가 연달아 기록된 행 — 구간 수(진입 횟수)가 부푼다. LAG 로 접는다
5) 집계 기간 밖으로 삐져나간 구간 — max(시작, 기간 시작), min(끝, 기간 끝)으로 자른다
6) 파이썬 반복문으로 따로 계산한 값과 대조
7) 실행계획
"""
import sqlite3
from datetime import datetime

from dbshow import _render, print_dataset, print_environment

# 기준 시각(보고서를 뽑는 시각)과 집계 기간 [시작, 끝)
AS_OF = "2026-12-08 00:00"
PERIOD_START = "2026-12-01 00:00"
PERIOD_END = AS_OF

# (ticket_id, status, changed_at) — 상태가 바뀔 때마다 한 행
STATUS_LOG = [
    (1, "open", "2026-12-01 09:00"),
    (1, "in_progress", "2026-12-01 13:00"),
    (1, "in_progress", "2026-12-02 10:00"),  # 담당자만 바뀌어 같은 상태가 한 번 더 기록됐다
    (1, "resolved", "2026-12-03 09:00"),
    (2, "open", "2026-11-29 15:00"),         # 집계 기간 시작 전에 열렸다
    (2, "in_progress", "2026-12-02 09:00"),
    (2, "open", "2026-12-04 09:00"),         # 재오픈
    (2, "in_progress", "2026-12-05 09:00"),
    (3, "open", "2026-12-06 10:00"),
    (3, "open", "2026-12-06 18:00"),         # 우선순위만 바뀌었다
]

DDL = """
    CREATE TABLE ticket_status_log (
        ticket_id  INTEGER NOT NULL,
        status     TEXT    NOT NULL,
        changed_at TEXT    NOT NULL,   -- 'YYYY-MM-DD HH:MM'
        PRIMARY KEY (ticket_id, changed_at)
    );
"""

RAW_INTERVALS = """
    SELECT ticket_id, status, changed_at AS started_at,
           LEAD(changed_at) OVER (PARTITION BY ticket_id ORDER BY changed_at) AS ended_at
    FROM ticket_status_log
    ORDER BY ticket_id, changed_at
"""

NO_PARTITION = """
    SELECT ticket_id, status, changed_at AS started_at,
           LEAD(changed_at) OVER (ORDER BY ticket_id, changed_at) AS ended_at
    FROM ticket_status_log
    ORDER BY ticket_id, changed_at
"""

SUM_WITH_NULL_END = """
    WITH intervals AS (
        SELECT ticket_id, status, changed_at AS started_at,
               LEAD(changed_at) OVER (PARTITION BY ticket_id ORDER BY changed_at) AS ended_at
        FROM ticket_status_log
    )
    SELECT ticket_id, status, count(*) AS rows_in,
           count(ended_at) AS closed_rows,
           sum(unixepoch(ended_at) - unixepoch(started_at)) / 3600.0 AS hours
    FROM intervals
    GROUP BY ticket_id, status
    ORDER BY ticket_id, status
"""

CLOSED_BY_AS_OF = f"""
    WITH intervals AS (
        SELECT ticket_id, status, changed_at AS started_at,
               coalesce(LEAD(changed_at) OVER (PARTITION BY ticket_id ORDER BY changed_at),
                        '{AS_OF}') AS ended_at
        FROM ticket_status_log
    )
    SELECT ticket_id, status, count(*) AS visits,
           sum(unixepoch(ended_at) - unixepoch(started_at)) / 3600.0 AS hours
    FROM intervals
    GROUP BY ticket_id, status
    ORDER BY ticket_id, status
"""

COLLAPSED_ROWS = """
    SELECT ticket_id, status, changed_at,
           LAG(status) OVER (PARTITION BY ticket_id ORDER BY changed_at) AS prev_status,
           status IS NOT LAG(status) OVER (PARTITION BY ticket_id ORDER BY changed_at) AS keep_row
    FROM ticket_status_log
    ORDER BY ticket_id, changed_at
"""

NOT_EQUAL_FILTER = """
    WITH marked AS (
        SELECT ticket_id, status, changed_at,
               status != LAG(status) OVER (PARTITION BY ticket_id ORDER BY changed_at) AS is_change
        FROM ticket_status_log
    )
    SELECT ticket_id, status, changed_at FROM marked WHERE is_change
    ORDER BY ticket_id, changed_at
"""

# 접기 → 구간 만들기 → 기간으로 자르기. 접은 뒤에 LEAD 를 다시 돌려야 끝 시각이 맞는다
CLIPPED = f"""
    WITH marked AS (
        SELECT ticket_id, status, changed_at,
               status IS NOT LAG(status) OVER (PARTITION BY ticket_id ORDER BY changed_at)
                   AS is_change
        FROM ticket_status_log
    ),
    changes AS (
        SELECT ticket_id, status, changed_at FROM marked WHERE is_change
    ),
    intervals AS (
        SELECT ticket_id, status, changed_at AS started_at,
               coalesce(LEAD(changed_at) OVER (PARTITION BY ticket_id ORDER BY changed_at),
                        '{AS_OF}') AS ended_at
        FROM changes
    ),
    clipped AS (
        SELECT ticket_id, status,
               max(started_at, '{PERIOD_START}') AS clip_start,
               min(ended_at, '{PERIOD_END}') AS clip_end
        FROM intervals
        WHERE ended_at > '{PERIOD_START}' AND started_at < '{PERIOD_END}'
    )
    SELECT ticket_id, status, count(*) AS visits,
           sum(unixepoch(clip_end) - unixepoch(clip_start)) / 3600.0 AS hours
    FROM clipped
    GROUP BY ticket_id, status
    ORDER BY ticket_id, status
"""


def build_database() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.executescript(DDL)
    conn.executemany("INSERT INTO ticket_status_log VALUES (?, ?, ?)", STATUS_LOG)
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


def python_durations() -> dict:
    """SQL 과 독립적으로 같은 규칙을 반복문으로 계산한다: (ticket_id, status) -> [visits, hours]."""
    def parse(text: str) -> datetime:
        return datetime.strptime(text, "%Y-%m-%d %H:%M")

    period_start, period_end, as_of = parse(PERIOD_START), parse(PERIOD_END), parse(AS_OF)
    by_ticket = {}
    # 상태 이름이 아니라 시각 순서로 정렬해야 한다 — sorted(STATUS_LOG) 는 status 알파벳 순이 된다
    for ticket_id, status, changed_at in sorted(STATUS_LOG, key=lambda row: (row[0], row[2])):
        by_ticket.setdefault(ticket_id, []).append((parse(changed_at), status))

    result = {}
    for ticket_id, events in by_ticket.items():
        changes = []
        for when, status in events:
            if not changes or changes[-1][1] != status:
                changes.append((when, status))
        for index, (start, status) in enumerate(changes):
            end = changes[index + 1][0] if index + 1 < len(changes) else as_of
            clip_start, clip_end = max(start, period_start), min(end, period_end)
            if clip_end <= clip_start:
                continue
            entry = result.setdefault((ticket_id, status), [0, 0.0])
            entry[0] += 1
            entry[1] += (clip_end - clip_start).total_seconds() / 3600
    return result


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
    print(f"기준 시각 AS_OF = {AS_OF}, 집계 기간 = [{PERIOD_START}, {PERIOD_END})")
    print()
    print_dataset(conn)

    show(conn, "[1] LEAD 로 다음 변경 시각을 끝으로 붙인다", RAW_INTERVALS)
    show(conn, "[1-1] PARTITION BY 를 빼면 — 티켓 경계를 넘어 다음 티켓의 첫 시각이 붙는다",
         NO_PARTITION)
    show(conn, "[2] 상태별 합계 — 끝이 NULL 인 행은 sum() 에서 빠진다", SUM_WITH_NULL_END)
    show(conn, "[3] 끝을 기준 시각으로 막는다 — coalesce(LEAD(...), AS_OF)", CLOSED_BY_AS_OF)
    show(conn, "[4] 같은 상태 연속 기록 — 앞 행과 상태가 같으면 keep_row = 0", COLLAPSED_ROWS)
    show(conn, "[4-1] IS NOT 대신 != 로 거르면 — 남는 행 수 (IS NOT 은 8행)", NOT_EQUAL_FILTER)
    sql_rows = show(conn, "[5] 접기 + 기준 시각 + 집계 기간으로 자르기", CLIPPED)

    expected = python_durations()
    headers = ["ticket_id", "status", "visits(SQL)", "hours(SQL)", "visits(파이썬)",
               "hours(파이썬)", "일치"]
    table = []
    for ticket_id, status, visits, hours in sql_rows:
        py_visits, py_hours = expected.get((ticket_id, status), [0, 0.0])
        table.append([ticket_id, status, visits, hours, py_visits, py_hours,
                      visits == py_visits and abs(hours - py_hours) < 1e-9])
    print("[6] SQL 결과와 파이썬 반복문 계산 대조")
    for line in _render(headers, table, [True, False, True, True, True, True, False]):
        print("    " + line)
    print(f"    파이썬 쪽 (티켓, 상태) 조합 {len(expected)}개, SQL 쪽 {len(sql_rows)}개")
    print()

    print("[7] 실행계획 — [5] 질의")
    for line in plan_tree(conn, CLIPPED):
        print("    " + line)
    conn.close()


if __name__ == "__main__":
    main()
