"""겹치거나 맞닿는 예약 구간을 하나로 합친다.

1) 흔한 시도 — 바로 앞 행의 끝(LAG)과 비교해 끊는다
2) 고친 방법 — 앞선 모든 행의 끝 중 최댓값(누적 MAX)과 비교해 끊는다
3) 맞닿은 구간(끝 = 시작)을 합칠지 말지 — 부등호 하나로 갈린다
4) 첫 행의 NULL 을 처리하지 않으면 첫 묶음이 쪼개진다
5) 프레임에 자기 행을 넣으면 전부 한 덩어리가 된다
6) 점유 시간 — 예약 길이를 그냥 더하면 겹친 시간을 두 번 센다
7) 실행계획
8) 행 수를 늘려 VDBE 명령 수를 센다 — 창 함수 vs 상관 부질의
"""
import random
import sqlite3

from dbshow import print_dataset, print_environment


def build_database():
    conn = sqlite3.connect(":memory:")
    conn.executescript(
        """
        CREATE TABLE booking (
            booking_id INTEGER PRIMARY KEY,
            room_id    TEXT NOT NULL,
            start_ts   TEXT NOT NULL,   -- 'HH:MM'
            end_ts     TEXT NOT NULL,   -- 끝 시각은 구간에 들지 않는다 (반열린 구간)
            CHECK (start_ts < end_ts)
        );
        CREATE INDEX idx_booking_room_start ON booking (room_id, start_ts, booking_id);
        INSERT INTO booking VALUES
            (1, 'A', '09:00', '12:00'),   -- 오전 전체를 잡은 긴 예약
            (2, 'A', '09:30', '10:00'),   -- 1번 안에 들어간다
            (3, 'A', '10:30', '11:00'),   -- 1번 안에 들어가지만 2번과는 떨어져 있다
            (4, 'A', '12:00', '12:30'),   -- 1번 끝에 맞닿는다
            (5, 'A', '13:00', '14:00'),
            (6, 'B', '09:00', '10:00'),
            (7, 'B', '09:50', '10:20'),   -- 6번과 10분 겹친다
            (8, 'B', '11:00', '11:30');
        """
    )
    return conn


def show_rows(conn, sql):
    cursor = conn.execute(sql)
    print("   ", tuple(d[0] for d in cursor.description))
    for row in cursor:
        print("   ", row)


def show_plan(conn, sql):
    """sqlite3 CLI 가 그리는 것과 같은 모양의 트리로 EXPLAIN QUERY PLAN 을 찍는다."""
    rows = conn.execute("EXPLAIN QUERY PLAN " + sql).fetchall()
    children = {}
    for node_id, parent, _, detail in rows:
        children.setdefault(parent, []).append((node_id, detail))

    def walk(parent, prefix):
        nodes = children.get(parent, [])
        for i, (node_id, detail) in enumerate(nodes):
            last = i == len(nodes) - 1
            print("    " + prefix + ("`--" if last else "|--") + detail)
            walk(node_id, prefix + ("   " if last else "|  "))

    print("    QUERY PLAN")
    walk(0, "")


# 묶음 번호를 붙인 뒤 묶음마다 MIN(start)·MAX(end) 를 낸다. 끊는 조건만 바꿔 끼운다.
MERGE_TEMPLATE = """
    WITH flagged AS (
        SELECT room_id, booking_id, start_ts, end_ts,
               {prev_end} AS prev_end
        FROM booking
    ), grouped AS (
        SELECT *,
               SUM({new_group}) OVER (PARTITION BY room_id ORDER BY start_ts, booking_id
                                      ROWS UNBOUNDED PRECEDING) AS grp
        FROM flagged
    )
    SELECT room_id, grp, MIN(start_ts) AS merged_start, MAX(end_ts) AS merged_end,
           GROUP_CONCAT(booking_id) AS bookings
    FROM grouped
    GROUP BY room_id, grp
    ORDER BY room_id, merged_start
"""

PREV_LAG = "LAG(end_ts) OVER (PARTITION BY room_id ORDER BY start_ts, booking_id)"
PREV_RUNNING_MAX = """MAX(end_ts) OVER (PARTITION BY room_id ORDER BY start_ts, booking_id
                                  ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING)"""
PREV_WITH_SELF = """MAX(end_ts) OVER (PARTITION BY room_id ORDER BY start_ts, booking_id)"""

FLAG_MERGE_TOUCHING = "CASE WHEN prev_end IS NULL OR start_ts > prev_end THEN 1 ELSE 0 END"
FLAG_KEEP_TOUCHING = "CASE WHEN prev_end IS NULL OR start_ts >= prev_end THEN 1 ELSE 0 END"
FLAG_NO_NULL_CHECK = "start_ts > prev_end"

SQL_LAG = MERGE_TEMPLATE.format(prev_end=PREV_LAG, new_group=FLAG_MERGE_TOUCHING)
SQL_MAX = MERGE_TEMPLATE.format(prev_end=PREV_RUNNING_MAX, new_group=FLAG_MERGE_TOUCHING)
SQL_MAX_KEEP = MERGE_TEMPLATE.format(prev_end=PREV_RUNNING_MAX, new_group=FLAG_KEEP_TOUCHING)
SQL_MAX_NO_NULL = MERGE_TEMPLATE.format(prev_end=PREV_RUNNING_MAX, new_group=FLAG_NO_NULL_CHECK)
SQL_MAX_SELF = MERGE_TEMPLATE.format(prev_end=PREV_WITH_SELF, new_group=FLAG_MERGE_TOUCHING)

# 같은 일을 창 함수 없이: 앞선 예약들의 끝 최댓값을 상관 부질의로 구한다
PREV_SUBQUERY = """(SELECT MAX(p.end_ts) FROM booking p
                    WHERE p.room_id = booking.room_id
                      AND (p.start_ts, p.booking_id) < (booking.start_ts, booking.booking_id))"""
SQL_SUBQUERY = MERGE_TEMPLATE.format(prev_end=PREV_SUBQUERY, new_group=FLAG_MERGE_TOUCHING)

SQL_FLAGS_DETAIL = """
    SELECT room_id, booking_id, start_ts, end_ts,
           LAG(end_ts) OVER w AS lag_end,
           MAX(end_ts) OVER (w ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS max_end
    FROM booking
    WINDOW w AS (PARTITION BY room_id ORDER BY start_ts, booking_id)
    ORDER BY room_id, start_ts, booking_id
"""

MINUTES = "((CAST(substr({c}, 1, 2) AS INTEGER) * 60) + CAST(substr({c}, 4, 2) AS INTEGER))"


def occupied_minutes_sql(merged_sql):
    end_m = MINUTES.format(c="merged_end")
    start_m = MINUTES.format(c="merged_start")
    return f"""
        SELECT room_id, SUM({end_m} - {start_m}) AS occupied_min
        FROM ({merged_sql}) GROUP BY room_id ORDER BY room_id
    """


SQL_NAIVE_MINUTES = f"""
    SELECT room_id, SUM({MINUTES.format(c="end_ts")} - {MINUTES.format(c="start_ts")}) AS booked_min
    FROM booking GROUP BY room_id ORDER BY room_id
"""


def build_large(room_count, per_room, seed=7):
    """방마다 예약을 per_room 개 넣는다. 시작은 앞 예약 근처라 겹침이 섞인다."""
    rng = random.Random(seed)
    conn = sqlite3.connect(":memory:")
    conn.execute("""CREATE TABLE booking (booking_id INTEGER PRIMARY KEY, room_id TEXT NOT NULL,
                    start_ts TEXT NOT NULL, end_ts TEXT NOT NULL)""")
    conn.execute("CREATE INDEX idx_booking_room_start ON booking (room_id, start_ts, booking_id)")
    rows = []
    for r in range(room_count):
        minute = 0
        for _ in range(per_room):
            minute += rng.randint(0, 6)
            length = rng.randint(1, 20)
            # 분을 0 채운 6자리 문자열로 둬서 문자열 비교가 시간 순서와 같게 한다
            rows.append((f"R{r:03d}", f"{minute:06d}", f"{minute + length:06d}"))
    conn.executemany("INSERT INTO booking (room_id, start_ts, end_ts) VALUES (?, ?, ?)", rows)
    conn.commit()
    return conn


def count_vdbe(conn, sql):
    counter = [0]

    def tick():
        counter[0] += 1
        return 0

    conn.set_progress_handler(tick, 1)
    result = conn.execute(sql).fetchall()
    conn.set_progress_handler(None, 0)
    return counter[0], result


def main():
    conn = build_database()
    print_environment()
    print_dataset(conn)

    print("[0] 행마다 비교 대상 — 바로 앞 끝(LAG) vs 앞선 행들의 끝 최댓값")
    show_rows(conn, SQL_FLAGS_DETAIL)

    print("\n[1] 흔한 시도 — LAG(end_ts) 와 비교해 끊는다")
    show_rows(conn, SQL_LAG)

    print("\n[2] 고친 방법 — 앞선 행들의 MAX(end_ts) 와 비교해 끊는다 (맞닿으면 합친다)")
    show_rows(conn, SQL_MAX)

    print("\n[3] 같은 방법, 맞닿은 구간은 따로 둔다 (start_ts >= prev_end 면 끊는다)")
    show_rows(conn, SQL_MAX_KEEP)

    print("\n[4] 첫 행의 NULL 을 처리하지 않으면 — SUM(start_ts > prev_end)")
    show_rows(conn, SQL_MAX_NO_NULL)

    print("\n[5] 프레임에 자기 행을 넣으면 — MAX(end_ts) OVER (... ORDER BY ...) 기본 프레임")
    show_rows(conn, SQL_MAX_SELF)

    print("\n[6-1] 예약 길이를 그냥 더한 분")
    show_rows(conn, SQL_NAIVE_MINUTES)
    print("[6-2] 합친 구간의 길이를 더한 분 (실제 점유 시간)")
    show_rows(conn, occupied_minutes_sql(SQL_MAX))

    print("\n[7-1] 실행계획 — 창 함수")
    show_plan(conn, SQL_MAX)
    print("[7-2] 실행계획 — 상관 부질의")
    show_plan(conn, SQL_SUBQUERY)
    conn.close()

    print("\n[8] 방 10개 x 방당 예약 수 — VDBE 명령 수")
    print(f"    {'예약 수':>8} {'창 함수':>14} {'상관 부질의':>16}  결과 일치  합친 구간 수")
    for per_room in (200, 800, 3200):
        big = build_large(10, per_room)
        window_ops, window_rows = count_vdbe(big, SQL_MAX)
        sub_ops, sub_rows = count_vdbe(big, SQL_SUBQUERY)
        print(f"    {10 * per_room:>8,} {window_ops:>14,} {sub_ops:>16,}  "
              f"{str(window_rows == sub_rows):>8}  {len(window_rows):>10,}")
        big.close()


if __name__ == "__main__":
    main()
