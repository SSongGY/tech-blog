"""동시에 열려 있던 세션의 최대치 — 구간을 시작 +1, 종료 -1 사건으로 풀어 누적 합을 낸다.

0) 데이터 — 세션 구간 표(session_log) 7행. 구간은 [시작, 종료) 반열린 구간
1) 구간 한 행을 사건 두 행으로 푼다 (UNION ALL)
2) 사건을 시각 순으로 누적 합 — 같은 시각이면 종료(-1)를 먼저 센다
3) 같은 시각의 순서를 바꾸면 최대치가 달라진다 (종료 먼저 / 시작 먼저 / 시각만 정렬)
4) 시각마다 한 줄로 묶고, 그 동시 수가 언제까지 이어졌는지 붙인다
5) 분 단위로 전부 세어 본 값과 대조, 그리고 구간끼리 자기 조인해서 센 값
6) 아직 안 끝난 세션(종료 NULL)을 그대로 풀면 누적 합이 -1 에서 시작한다
7) 큰 표에서 사건 누적 합과 자기 조인의 비용 (VDBE 명령 수, 인덱스 유무)
8) 실행계획
"""
import random
import sqlite3

from dbshow import _render, print_dataset, print_environment

# (session_id, started_at, ended_at) — 같은 날의 'HH:MM'. 종료 시각 자신은 구간에 넣지 않는다
SESSIONS = [
    (1, "09:00", "09:30"),
    (2, "09:10", "10:00"),
    (3, "09:20", "10:00"),
    (4, "09:30", "10:20"),
    (5, "10:00", "10:30"),
    (6, "10:05", "10:40"),
    (7, "10:20", "10:50"),
]

DDL = """
    CREATE TABLE session_log (
        session_id INTEGER PRIMARY KEY,
        started_at TEXT NOT NULL,
        ended_at   TEXT               -- NULL 이면 아직 열려 있음
    );
    CREATE TABLE big_session (
        session_id INTEGER PRIMARY KEY,
        start_min  INTEGER NOT NULL,   -- 기준 시각부터 흐른 분
        end_min    INTEGER NOT NULL
    );
"""

EVENT_CTE = """
    WITH event AS (
        SELECT started_at AS event_at, 1 AS delta FROM session_log
        UNION ALL
        SELECT ended_at, -1 FROM session_log
    )
"""

EVENT_ROWS = EVENT_CTE + """
    SELECT event_at, delta FROM event ORDER BY event_at, delta
"""

RUNNING_END_FIRST = EVENT_CTE + """
    SELECT event_at, delta,
           sum(delta) OVER (ORDER BY event_at, delta
                            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS open_count
    FROM event
    ORDER BY event_at, delta
"""

RUNNING_START_FIRST = EVENT_CTE + """
    SELECT event_at, delta,
           sum(delta) OVER (ORDER BY event_at, delta DESC
                            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS open_count
    FROM event
    ORDER BY event_at, delta DESC
"""

RUNNING_TIME_ONLY = EVENT_CTE + """
    SELECT event_at, delta,
           sum(delta) OVER (ORDER BY event_at) AS open_count
    FROM event
    ORDER BY event_at, delta
"""

PER_TIME = EVENT_CTE + """
    , net AS (
        SELECT event_at, sum(delta) AS net_delta
        FROM event
        GROUP BY event_at
    )
    SELECT event_at,
           net_delta,
           sum(net_delta) OVER (ORDER BY event_at) AS open_count,
           lead(event_at) OVER (ORDER BY event_at) AS until_at
    FROM net
    ORDER BY event_at
"""

SELF_JOIN_SMALL = """
    SELECT a.session_id, a.started_at, count(*) AS open_count
    FROM session_log a
    JOIN session_log b
      ON b.started_at <= a.started_at
     AND b.ended_at   >  a.started_at
    GROUP BY a.session_id
    ORDER BY a.started_at
"""

BIG_SWEEP = """
    WITH event AS (
        SELECT start_min AS event_at, 1 AS delta FROM big_session
        UNION ALL
        SELECT end_min, -1 FROM big_session
    ),
    net AS (
        SELECT event_at, sum(delta) AS net_delta FROM event GROUP BY event_at
    )
    SELECT max(open_count)
    FROM (SELECT sum(net_delta) OVER (ORDER BY event_at) AS open_count FROM net)
"""

BIG_SELF_JOIN = """
    SELECT max(open_count)
    FROM (
        SELECT count(*) AS open_count
        FROM big_session a
        JOIN big_session b
          ON b.start_min <= a.start_min
         AND b.end_min   >  a.start_min
        GROUP BY a.session_id
    )
"""

# 자기 조인이 만들어 내는 (a, b) 쌍의 수 — a 가 시작한 순간에 b 가 열려 있는 쌍
PAIR_COUNT = """
    SELECT count(*)
    FROM big_session a
    JOIN big_session b
      ON b.start_min <= a.start_min
     AND b.end_min   >  a.start_min
"""

PROGRESS_STEP = 100


def build_database() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.executescript(DDL)
    conn.executemany("INSERT INTO session_log VALUES (?, ?, ?)", SESSIONS)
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


def to_minute(clock: str) -> int:
    hour, minute = clock.split(":")
    return int(hour) * 60 + int(minute)


def brute_force_peak(sessions: list) -> tuple:
    """SQL 과 독립적으로, 1분마다 열려 있는 세션을 직접 센다. [시작, 종료) 기준."""
    best_count, best_minute = 0, None
    first = min(to_minute(start) for _sid, start, _end in sessions)
    last = max(to_minute(end) for _sid, _start, end in sessions)
    for minute in range(first, last + 1):
        count = sum(1 for _sid, start, end in sessions
                    if to_minute(start) <= minute < to_minute(end))
        if count > best_count:
            best_count, best_minute = count, minute
    return best_count, f"{best_minute // 60:02d}:{best_minute % 60:02d}"


def count_vdbe_steps(conn: sqlite3.Connection, sql: str) -> tuple:
    """질의 하나가 실행한 VDBE 명령 수를 PROGRESS_STEP 단위로 센다."""
    ticks = 0

    def on_progress() -> int:
        nonlocal ticks
        ticks += 1
        return 0

    conn.set_progress_handler(on_progress, PROGRESS_STEP)
    result = conn.execute(sql).fetchone()[0]
    conn.set_progress_handler(None, 0)
    return result, ticks * PROGRESS_STEP


def load_big_sessions(conn: sqlite3.Connection, session_count: int) -> None:
    """일주일(10,080분) 안에 길이 1~120분 세션을 흩뿌린다. 시드를 고정해 매번 같은 표가 된다."""
    rng = random.Random(42)
    rows = []
    for session_id in range(1, session_count + 1):
        start_min = rng.randrange(0, 7 * 24 * 60)
        rows.append((session_id, start_min, start_min + rng.randint(1, 120)))
    conn.execute("DELETE FROM big_session")
    conn.executemany("INSERT INTO big_session VALUES (?, ?, ?)", rows)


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

    show(conn, "[1] 구간 7행을 사건 14행으로 푼다 — 시작은 +1, 종료는 -1", EVENT_ROWS)

    end_first = show(conn, "[2] 누적 합 — 같은 시각이면 종료(-1)를 먼저 센다", RUNNING_END_FIRST)
    start_first = conn.execute(RUNNING_START_FIRST).fetchall()
    time_only = show(conn, "[3] 시각만으로 정렬하고 프레임을 적지 않으면 — 같은 시각 행이 같은 값을 받는다",
                     RUNNING_TIME_ONLY)

    print("[3-1] 같은 시각의 순서에 따른 최대치")
    summary = [
        ["ORDER BY event_at, delta (종료 먼저) + ROWS", max(row[2] for row in end_first)],
        ["ORDER BY event_at, delta DESC (시작 먼저) + ROWS", max(row[2] for row in start_first)],
        ["ORDER BY event_at (프레임 생략)", max(row[2] for row in time_only)],
    ]
    for line in _render(["정렬과 프레임", "최대 동시 수"], summary, [False, True]):
        print("    " + line)
    print()

    print("[3-2] 시작을 먼저 셀 때 4가 찍히는 행")
    over = [[event_at, delta, count] for event_at, delta, count in start_first if count == 4]
    for line in _render(["event_at", "delta", "open_count"], over, [False, True, True]):
        print("    " + line)
    print()

    per_time = show(conn, "[4] 시각마다 한 줄 — 순증감, 동시 수, 그 수가 이어진 끝 시각", PER_TIME)
    peak = max(row[2] for row in per_time)
    print(f"[4-1] 최대 동시 수 {peak} 인 구간")
    for event_at, _net, count, until_at in per_time:
        if count == peak:
            print(f"    {event_at} ~ {until_at}")
    print()

    brute_count, brute_at = brute_force_peak(SESSIONS)
    print(f"[5] 1분마다 직접 센 최대치 — {brute_count} (처음 닿은 시각 {brute_at}), "
          f"SQL 과 일치: {brute_count == peak}")
    print()

    show(conn, "[5-1] 자기 조인 — 세션이 시작한 순간마다 겹치는 세션을 센다", SELF_JOIN_SMALL)

    conn.execute("INSERT INTO session_log VALUES (8, '10:45', NULL)")
    show(conn, "[6] 종료가 NULL 인 세션 8을 넣고 [2]를 그대로 돌리면 — 앞 4행",
         RUNNING_END_FIRST + " LIMIT 4")
    open_filtered = EVENT_CTE.replace(
        "SELECT ended_at, -1 FROM session_log",
        "SELECT ended_at, -1 FROM session_log WHERE ended_at IS NOT NULL") + """
        SELECT min(open_count) AS lowest, max(open_count) AS highest
        FROM (SELECT sum(delta) OVER (ORDER BY event_at, delta
                  ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS open_count
              FROM event)
    """
    lowest_raw, highest_raw = conn.execute(
        "SELECT min(open_count), max(open_count) FROM (" + RUNNING_END_FIRST + ")").fetchone()
    lowest_ok, highest_ok = conn.execute(open_filtered).fetchone()
    print(f"[6-1] 누적 합의 최소·최대 — 그대로: {lowest_raw}·{highest_raw}, "
          f"종료 사건에 WHERE ended_at IS NOT NULL: {lowest_ok}·{highest_ok}")
    print()

    print("[7] 큰 표에서 두 방식의 VDBE 명령 수 (start_min 인덱스 유무)")
    table = []
    for session_count in (1000, 2000, 4000):
        load_big_sessions(conn, session_count)
        conn.execute("DROP INDEX IF EXISTS ix_big_session_start_min")
        sweep_peak, sweep_steps = count_vdbe_steps(conn, BIG_SWEEP)
        join_peak, join_steps = count_vdbe_steps(conn, BIG_SELF_JOIN)
        conn.execute("CREATE INDEX ix_big_session_start_min ON big_session (start_min)")
        indexed_peak, indexed_steps = count_vdbe_steps(conn, BIG_SELF_JOIN)
        pair_count = conn.execute(PAIR_COUNT).fetchone()[0]
        table.append([session_count, sweep_peak,
                      sweep_peak == join_peak == indexed_peak, pair_count,
                      sweep_steps, join_steps, indexed_steps,
                      f"{indexed_steps / sweep_steps:.2f}"])
    headers = ["세션 수", "최대 동시 수", "세 답 일치", "겹친 쌍",
               "사건 명령 수", "조인 명령 수", "조인+인덱스 명령 수", "조인+인덱스/사건"]
    for line in _render(headers, table, [True, True, False, True, True, True, True, True]):
        print("    " + line)
    print()

    print("[8] 실행계획 — 사건 누적 합 (큰 표)")
    for line in plan_tree(conn, BIG_SWEEP):
        print("    " + line)
    print()
    print("[8-1] 실행계획 — 자기 조인 (큰 표, start_min 인덱스 있음)")
    for line in plan_tree(conn, BIG_SELF_JOIN):
        print("    " + line)
    conn.close()


if __name__ == "__main__":
    main()
