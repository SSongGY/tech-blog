"""부동소수 합계가 더하는 순서와 방법에 따라 어떻게 달라지는지 정확한 분수 합과 대조한다.

[1] 결합법칙이 깨지는 가장 작은 예
[2] 같은 세 수를 순서만 바꿔 더하면
[3] 크기가 제각각인 10만 개 — 순서·방법별 오차 (정답은 fractions.Fraction 합)
[4] 섞을 때마다 단순 합이 몇 가지 값을 내는가
[5] Kahan 이 놓치는 입력 — Neumaier 와 fsum
[6] 내장 sum() 과 SQLite sum()/total() 은 어느 쪽처럼 동작하는가
[7] 걸린 시간 (환경에 따라 흔들린다)
"""
import math
import random
import sqlite3
import sys
import time
import unicodedata
from fractions import Fraction


def pad(text: str, width: int) -> str:
    """한글은 화면에서 두 칸을 차지하므로 그만큼 덜 채운다."""
    shown = sum(2 if unicodedata.east_asian_width(ch) in "WF" else 1 for ch in text)
    return text + " " * max(width - shown, 0)


def rpad(text: str, width: int) -> str:
    shown = sum(2 if unicodedata.east_asian_width(ch) in "WF" else 1 for ch in text)
    return " " * max(width - shown, 0) + text


def naive_sum(values) -> float:
    total = 0.0
    for v in values:
        total += v
    return total


def pairwise_sum(values: list[float]) -> float:
    """반으로 나눠 더한다. 오차가 개수 n 이 아니라 log n 에 비례해 쌓인다."""
    if len(values) <= 8:
        return naive_sum(values)
    mid = len(values) // 2
    return pairwise_sum(values[:mid]) + pairwise_sum(values[mid:])


def kahan_sum(values) -> float:
    """Goldberg 1991 Theorem 8 의 Kahan 합. c 에 잃어버린 낮은 자리를 모아 다음 항에서 뺀다."""
    total = 0.0
    c = 0.0
    for v in values:
        y = v - c
        t = total + y
        c = (t - total) - y
        total = t
    return total


def neumaier_sum(values) -> float:
    """Kahan 을 고친 판. 새 항이 누적값보다 크면 누적값 쪽의 잃은 자리를 모은다."""
    total = 0.0
    c = 0.0
    for v in values:
        t = total + v
        if abs(total) >= abs(v):
            c += (total - t) + v
        else:
            c += (v - t) + total
        total = t
    return total + c


def exact_sum(values) -> Fraction:
    return sum((Fraction(v) for v in values), Fraction(0))


def rel_error(result: float, exact: Fraction) -> float:
    return abs(float((Fraction(result) - exact) / exact))


def make_values(count: int, rng: random.Random) -> list[float]:
    """부호와 자릿수가 섞인 값. 10^-6 ~ 10^6 사이를 고르게 오간다."""
    return [rng.choice((-1, 1)) * rng.random() * 10.0 ** rng.randint(-6, 6) for _ in range(count)]


METHODS = [
    ("단순 합(반복문)", naive_sum),
    ("쌍별 합", pairwise_sum),
    ("Kahan", kahan_sum),
    ("Neumaier", neumaier_sum),
    ("math.fsum", math.fsum),
    ("내장 sum()", sum),
]


def main() -> None:
    print("Python", sys.version.split()[0], "/ SQLite", sqlite3.sqlite_version)
    print("float 유효 자릿수(DBL_DIG) =", sys.float_info.dig, ", 엡실론 =", sys.float_info.epsilon)
    print()

    print("[1] 결합법칙")
    print("    (0.1 + 0.2) + 0.3 =", repr((0.1 + 0.2) + 0.3))
    print("    0.1 + (0.2 + 0.3) =", repr(0.1 + (0.2 + 0.3)))
    print()

    print("[2] 1e16, 1.0, -1e16 을 순서만 바꿔 단순 합")
    for order in ([1e16, 1.0, -1e16], [1e16, -1e16, 1.0], [1.0, 1e16, -1e16]):
        print(f"    {order!s:<26} -> {naive_sum(order)!r}")
    print("    정확한 합 =", exact_sum([1e16, 1.0, -1e16]))
    print()

    rng = random.Random(20261205)
    values = make_values(100_000, rng)
    exact = exact_sum(values)
    print("[3] 10만 개, 상대 오차 (정확한 합 =", f"{float(exact):.17g})")
    orders = [
        ("만든 순서", values),
        ("절댓값 오름차순", sorted(values, key=abs)),
        ("절댓값 내림차순", sorted(values, key=abs, reverse=True)),
    ]
    print("    " + pad("방법", 16) + "".join(rpad(name, 18) for name, _ in orders))
    for method_name, method in METHODS:
        cells = "".join(f"{rel_error(method(seq), exact):>18.3e}" for _, seq in orders)
        print("    " + pad(method_name, 16) + cells)
    print(f"    정확한 합을 float 하나로 반올림한 값의 오차 = {rel_error(float(exact), exact):.3e}")
    print(f"    math.fsum == float(정확한 합) : {math.fsum(values) == float(exact)}")
    print()

    print("[4] 같은 10만 개를 20번 섞어 단순 합")
    shuffled = list(values)
    results = set()
    for _ in range(20):
        rng.shuffle(shuffled)
        results.add(naive_sum(shuffled))
    print(f"    서로 다른 결과 {len(results)}가지, 최솟값 {min(results)!r}, 최댓값 {max(results)!r}")
    print(f"    fsum 은 섞어도 {math.fsum(shuffled)!r} (만든 순서와 같음: {math.fsum(shuffled) == math.fsum(values)})")
    print()

    print("[5] Kahan 이 놓치는 입력 [1.0, 1e100, 1.0, -1e100] (정확한 합 2)")
    tricky = [1.0, 1e100, 1.0, -1e100]
    for method_name, method in METHODS:
        print("    " + pad(method_name, 17) + repr(method(tricky)))
    print()

    print("[6] 0.1 을 10번 더하기와 SQLite")
    tenths = [0.1] * 10
    print(f"    단순 합 {naive_sum(tenths)!r} / 내장 sum() {sum(tenths)!r} / fsum {math.fsum(tenths)!r}")
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE measure (val REAL)")
    for label, data in (("0.1 x 10", tenths), ("1e16,1,-1e16", [1e16, 1.0, -1e16]),
                        ("1,1e100,1,-1e100", tricky)):
        conn.execute("DELETE FROM measure")
        conn.executemany("INSERT INTO measure VALUES (?)", [(v,) for v in data])
        sql_sum, sql_total = conn.execute("SELECT sum(val), total(val) FROM measure").fetchone()
        print(f"    SQLite {label:<17} sum() {sql_sum!r:<20} total() {sql_total!r}")
    conn.execute("DELETE FROM measure")
    conn.executemany("INSERT INTO measure VALUES (?)", [(v,) for v in values])
    sql_sum = conn.execute("SELECT sum(val) FROM measure").fetchone()[0]
    print(f"    SQLite 10만 개 sum() 상대 오차 {rel_error(sql_sum, exact):.3e}")
    conn.close()
    print()

    print("[7] 10만 개 1회 걸린 시간 (ms)")
    for method_name, method in METHODS:
        start = time.perf_counter()
        method(values)
        elapsed = (time.perf_counter() - start) * 1000
        print("    " + pad(method_name, 17) + f"{elapsed:8.2f}")


if __name__ == "__main__":
    main()
