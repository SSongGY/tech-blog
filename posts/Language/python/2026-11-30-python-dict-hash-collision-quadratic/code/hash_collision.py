"""파이썬 dict/set 에 해시가 같은 키를 몰아 넣으면 삽입이 제곱 시간이 된다.

1) sys.hash_info — 정수 해시의 법(modulus)과 문자열 해시 알고리즘
2) 정수 해시 규칙 — n 을 2**61-1 로 나눈 나머지라서 배수는 전부 해시 0 이다
3) __eq__ 호출 횟수를 센다 — 같은 해시 키 n 개를 넣으면 n(n-1)/2 번 비교한다
4) 정수 키 실측 — 평범한 정수 vs 2**61-1 의 배수
5) 문자열 해시 — 프로세스마다 시드가 바뀐다 (PYTHONHASHSEED 로 고정/해제)
6) 같은 값을 문자열 키로 넣으면
"""
import os
import subprocess
import sys
import time

MODULUS = sys.hash_info.modulus


class CountingKey:
    """해시는 정해 준 값을 돌려주고, __eq__ 가 불린 횟수를 센다."""

    eq_calls = 0

    def __init__(self, value, hash_value):
        self.value = value
        self.hash_value = hash_value

    def __hash__(self):
        return self.hash_value

    def __eq__(self, other):
        CountingKey.eq_calls += 1
        return self.value == other.value


def count_eq_calls(n, same_hash):
    CountingKey.eq_calls = 0
    table = {}
    for i in range(n):
        table[CountingKey(i, 0 if same_hash else i)] = i
    return CountingKey.eq_calls


def best_time(build, repeat=3):
    """환경 잡음을 줄이려고 세 번 재서 가장 짧은 시간을 쓴다."""
    best = float("inf")
    for _ in range(repeat):
        start = time.perf_counter()
        build()
        best = min(best, time.perf_counter() - start)
    return best


def string_hash_in_child(seed):
    env = dict(os.environ)
    env.pop("PYTHONHASHSEED", None)
    if seed is not None:
        env["PYTHONHASHSEED"] = seed
    out = subprocess.run(
        [sys.executable, "-c", "print(hash('order-1001'), hash(1001))"],
        env=env, capture_output=True, text=True, check=True,
    )
    return out.stdout.strip()


def main():
    print(f"Python {sys.version.split()[0]}")

    print("\n[1] sys.hash_info")
    info = sys.hash_info
    for field in ("width", "modulus", "algorithm", "hash_bits", "seed_bits", "cutoff"):
        print(f"    {field:<10} {getattr(info, field)}")
    print(f"    modulus == 2**61 - 1 : {MODULUS == 2**61 - 1}")

    print("\n[2] 정수 해시 — n mod (2**61-1), 단 -1 은 -2 로 바뀐다")
    for label, value in (("1", 1), ("M", MODULUS), ("2*M", 2 * MODULUS),
                         ("M+1", MODULUS + 1), ("12345*M", 12345 * MODULUS),
                         ("-1", -1), ("-2", -2)):
        print(f"    hash({label:<8}) = {hash(value)}")

    print("\n[3] dict 에 키 n 개를 넣는 동안 __eq__ 가 불린 횟수")
    print(f"    {'n':>6} {'해시 모두 다름':>14} {'해시 모두 0':>14} {'n(n-1)/2':>14}")
    for n in (500, 1000, 2000, 4000):
        print(f"    {n:>6,} {count_eq_calls(n, False):>14,} {count_eq_calls(n, True):>14,} "
              f"{n * (n - 1) // 2:>14,}")

    print("\n[4] set(정수 n 개) 만드는 시간 — 세 번 중 최솟값, 초")
    print(f"    {'n':>7} {'0..n-1':>10} {'M 의 배수':>12} {'배율':>8}")
    for n in (2_000, 4_000, 8_000, 16_000, 32_000):
        plain = list(range(n))
        crafted = [k * MODULUS for k in range(1, n + 1)]
        assert len({hash(v) for v in crafted}) == 1
        t_plain = best_time(lambda: set(plain))
        t_crafted = best_time(lambda: set(crafted))
        print(f"    {n:>7,} {t_plain:>10.5f} {t_crafted:>12.4f} {t_crafted / t_plain:>8,.0f}")

    print("\n[5] 자식 프로세스에서 hash('order-1001'), hash(1001)")
    for label, seed in (("시드 지정 없음 #1", None), ("시드 지정 없음 #2", None),
                        ("PYTHONHASHSEED=0 #1", "0"), ("PYTHONHASHSEED=0 #2", "0"),
                        ("PYTHONHASHSEED=1", "1")):
        print(f"    {label:<20} {string_hash_in_child(seed)}")

    print("\n[6] 같은 값 32,000 개를 str 로 바꿔 넣으면")
    crafted = [k * MODULUS for k in range(1, 32_001)]
    as_text = [str(v) for v in crafted]
    print(f"    서로 다른 해시 수  {len({hash(v) for v in as_text}):,}")
    print(f"    set 만드는 시간    {best_time(lambda: set(as_text)):.5f} 초")


if __name__ == "__main__":
    main()
