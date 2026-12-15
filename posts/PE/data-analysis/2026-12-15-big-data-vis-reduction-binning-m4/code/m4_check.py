"""빅데이터 시각화의 데이터 축소 — imMens 데이터 큐브 분해 계산과 M4 집계 검산.

1) imMens 5.2절: 5차원 큐브(구간 b개씩)를 3차원 투영 4개로 나누면 레코드 수가 얼마나 주는가
2) 시계열 10만 건을 SQLite 에 넣고, 화소 열(w)마다 묶는 다섯 가지 축소 질의를 돌린다
   - PAA(그림 4a): 열마다 min(t), avg(v)
   - 첫 행 표본: 열마다 min(t) 인 행
   - 무작위 표본: 4·w 행
   - MinMax(그림 6a): 열마다 최솟값·최댓값 행
   - M4(그림 7a): 열마다 최솟값·최댓값·첫·마지막 행
3) 원본과 축소본을 같은 규칙으로 w × h 화소에 그려 어긋난 화소 수를 센다
4) 원본에 넣어 둔 튀는 값 3개가 축소본 그림에 남는지 본다
"""
import random
import sqlite3
import sys
import unicodedata

SEED = 20261215
N_POINTS = 100_000
HEIGHT = 100
WIDTHS = [100, 200, 400]

M4_SQL = """
    SELECT t, v FROM series JOIN (
        SELECT round(:w * (t - :t1) / (:t2 - :t1)) AS k,
               min(v) AS v_min, max(v) AS v_max, min(t) AS t_min, max(t) AS t_max
        FROM series GROUP BY k
    ) AS qa
    ON k = round(:w * (t - :t1) / (:t2 - :t1))
       AND (v = v_min OR v = v_max OR t = t_min OR t = t_max)
    ORDER BY t
"""

MINMAX_SQL = """
    SELECT t, v FROM series JOIN (
        SELECT round(:w * (t - :t1) / (:t2 - :t1)) AS k, min(v) AS v_min, max(v) AS v_max
        FROM series GROUP BY k
    ) AS qa
    ON k = round(:w * (t - :t1) / (:t2 - :t1)) AND (v = v_min OR v = v_max)
    ORDER BY t
"""

PAA_SQL = """
    SELECT min(t), avg(v) FROM series
    GROUP BY round(:w * (t - :t1) / (:t2 - :t1))
    ORDER BY 1
"""

FIRST_SQL = """
    SELECT t, v FROM series JOIN (
        SELECT round(:w * (t - :t1) / (:t2 - :t1)) AS k, min(t) AS t_min
        FROM series GROUP BY k
    ) AS qa
    ON k = round(:w * (t - :t1) / (:t2 - :t1)) AND t = t_min
    ORDER BY t
"""


def make_series(rng: random.Random) -> list:
    """랜덤 워크 + 데이터가 없는 공백 구간 + 한 점짜리 튀는 값 3개."""
    rows = []
    value = 0.0
    t = 0.0
    while len(rows) < N_POINTS:
        t += rng.expovariate(1.0)               # 측정 간격이 고르지 않다
        if 30_000 <= t < 34_000:                 # 센서가 꺼져 있던 구간
            continue
        value += rng.gauss(0.0, 1.0)
        rows.append([t, value])
    for index in (12_345, 55_555, 88_888):       # 한 점만 튀는 값
        rows[index][1] += 400.0
    return [tuple(row) for row in rows]


def raster(points: list, w: int, h: int, t1: float, t2: float, v1: float, v2: float) -> set:
    """M4 논문 식 (1)의 fx, fy 로 옮긴 뒤 반올림한 화소 끝점을 브레즌햄 선으로 잇는다."""
    def to_pixel(t: float, v: float) -> tuple:
        return round(w * (t - t1) / (t2 - t1)), round(h * (v - v1) / (v2 - v1))

    pixels = set()
    previous = None
    for t, v in points:
        current = to_pixel(t, v)
        if previous is None:
            pixels.add(current)
        else:
            pixels.update(line(previous, current))
        previous = current
    return pixels


def line(start: tuple, end: tuple) -> list:
    """정수 브레즌햄 — 끊김 없는 선(M4 논문의 보조정리 1)."""
    x0, y0 = start
    x1, y1 = end
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    out = []
    while True:
        out.append((x0, y0))
        if x0 == x1 and y0 == y1:
            return out
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def pad(text: str, width: int) -> str:
    """한글은 두 칸을 차지하므로 화면 폭으로 맞춘다."""
    shown = sum(2 if unicodedata.east_asian_width(ch) in "WF" else 1 for ch in text)
    return text + " " * max(width - shown, 0)


def main() -> None:
    print(f"Python {sys.version.split()[0]} / SQLite {sqlite3.sqlite_version} / seed {SEED}")
    print()

    print("[1] imMens 5.2절 — 5차원 큐브를 3차원 투영 4개로 나누면")
    for bins in (20, 50, 100):
        full = bins ** 5
        split = 4 * bins ** 3
        print(f"    b = {bins:>3}: b^5 = {full:>14,}   4·b^3 = {split:>10,}   비율 {full / split:>10,.1f}배")
    print()

    rng = random.Random(SEED)
    series = make_series(rng)
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE series (t REAL PRIMARY KEY, v REAL NOT NULL)")
    conn.executemany("INSERT INTO series VALUES (?, ?)", series)
    t1, t2, v1, v2 = conn.execute("SELECT min(t), max(t), min(v), max(v) FROM series").fetchone()
    print(f"[2] 시계열 {len(series):,}건 · t {t1:.1f} ~ {t2:.1f} · v {v1:.1f} ~ {v2:.1f}")
    print("    t 30,000 ~ 34,000 은 데이터 없음, 튀는 값 3개(+400)")
    print()

    spike_pixels = []
    for index in (12_345, 55_555, 88_888):
        t, v = series[index]
        spike_pixels.append((t, v))

    for w in WIDTHS:
        params = {"w": w, "t1": t1, "t2": t2}
        truth = raster(series, w, HEIGHT, t1, t2, v1, v2)
        reductions = {
            "PAA(avg)": conn.execute(PAA_SQL, params).fetchall(),
            "첫 행 표본": conn.execute(FIRST_SQL, params).fetchall(),
            "무작위 4w행": sorted(random.Random(SEED + w).sample(series, 4 * w)),
            "MinMax": conn.execute(MINMAX_SQL, params).fetchall(),
            "M4": conn.execute(M4_SQL, params).fetchall(),
        }
        groups = conn.execute(
            "SELECT count(DISTINCT round(:w * (t - :t1) / (:t2 - :t1))) FROM series", params
        ).fetchone()[0]
        print(f"[3] w = {w}, h = {HEIGHT} — 원본 화소 {len(truth):,}개, 비지 않은 화소 열 {groups}개")
        print("    방법          행 수   축소율    빠진 화소  더해진 화소  튀는 값 3개 중 보인 수")
        for name, points in reductions.items():
            drawn = raster(points, w, HEIGHT, t1, t2, v1, v2)
            missing = len(truth - drawn)
            extra = len(drawn - truth)
            seen = 0
            for t, v in spike_pixels:
                top = (round(w * (t - t1) / (t2 - t1)), round(HEIGHT * (v - v1) / (v2 - v1)))
                seen += top in drawn
            ratio = len(series) / len(points)
            print(f"    {pad(name, 11)} {len(points):>6,}  {ratio:>6.1f}배  {missing:>9,}  {extra:>11,}  {seen:>3}")
        print()

    conn.close()


if __name__ == "__main__":
    main()
