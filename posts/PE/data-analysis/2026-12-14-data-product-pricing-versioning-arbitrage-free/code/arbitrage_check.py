"""데이터 상품 가격표에 차익거래가 끼어드는지 계산으로 확인한다.

세 가지 가격표를 본다.
  [1] 분산(잡음) 기반 질의 가격 — Pei 서베이 §3.2.4 의 $5/$100 예
  [2] 정밀도 t = 1/분산 의 함수로 쓴 가격 세 가지 — 어느 모양이 안전한가
  [3] API 호출 패키지 가격 — 작은 패키지 여러 개가 큰 패키지보다 싼가
"""
from fractions import Fraction
from itertools import product
from math import sqrt


def averaged_variance(variances):
    # 독립 잡음 답을 역분산 가중 평균하면 분산은 1 / Σ(1/v_i) 가 된다
    return 1 / sum(Fraction(1) / v for v in variances)


def part1():
    print("[1] 분산 기반 질의 가격표 — 분산 10 은 $5, 분산 1 은 $100")
    menu = {Fraction(10): 5, Fraction(1): 100}
    target = Fraction(1)
    best = None
    # 분산 10 짜리를 a 개, 분산 1 짜리를 b 개 사서 목표 분산 이하를 만드는 가장 싼 조합
    for a, b in product(range(0, 21), range(0, 3)):
        if a + b == 0:
            continue
        var = averaged_variance([Fraction(10)] * a + [Fraction(1)] * b)
        cost = a * menu[Fraction(10)] + b * menu[Fraction(1)]
        if var <= target and (best is None or cost < best[0]):
            best = (cost, a, b, var)
    cost, a, b, var = best
    print(f"  분산 1 을 직접 사면        : ${menu[target]}")
    print(f"  가장 싼 조합               : 분산10 x {a} + 분산1 x {b} → 평균 분산 {var}, ${cost}")
    print(f"  차익                       : ${menu[target] - cost}")


def is_subadditive(price, points):
    """정밀도 t1, t2 를 따로 사서 합치는 것이 t1+t2 를 한 번에 사는 것보다 싸면 위반."""
    worst = None
    for t1 in points:
        for t2 in points:
            whole = price(t1 + t2)
            parts = price(t1) + price(t2)
            if parts < whole - 1e-9:
                gap = whole - parts
                if worst is None or gap > worst[0]:
                    worst = (gap, t1, t2, whole, parts)
    return worst


def part2():
    print("\n[2] 정밀도 t = 1/분산 의 가격 함수 — t=1 의 값을 $100 으로 맞춤")
    points = [k / 10 for k in range(1, 21)]  # t = 0.1 ~ 2.0
    candidates = {
        "100·t²  (정밀도 제곱)": lambda t: 100 * t * t,
        "100·t   (정밀도 비례)": lambda t: 100 * t,
        "100·√t  (정밀도 제곱근)": lambda t: 100 * sqrt(t),
    }
    for name, price in candidates.items():
        worst = is_subadditive(price, points)
        ten_small = 10 * price(0.1)
        line = f"  {name:<20} t=0.1 가격 ${price(0.1):7.2f}  10개 합 ${ten_small:7.2f}  t=1 가격 ${price(1):6.2f}"
        if worst:
            gap, t1, t2, whole, parts = worst
            print(line + f"  → 차익 가능 (예: t={t1}+{t2} 따로 ${parts:.2f} < 한 번에 ${whole:.2f})")
        else:
            print(line + "  → 차익 없음 (조사한 t 범위에서 단조·준가법)")


def part3():
    print("\n[3] API 호출 패키지 가격표")
    menus = {
        "가격표 A": {1_000: 10, 10_000: 120, 100_000: 900},
        "가격표 B": {1_000: 10, 10_000: 90, 100_000: 700},
    }
    for label, menu in menus.items():
        sizes = sorted(menu)
        print(f"  {label}: " + ", ".join(f"{s:,}회 ${p}" for s, p in menu.items()))
        for big in sizes:
            # 더 작은 패키지만으로 big 이상을 채우는 가장 싼 비용 (작은 문제라 동적계획으로 충분)
            smaller = [s for s in sizes if s < big]
            if not smaller:
                continue
            unit = smaller[0]
            need = big // unit
            dp = [0] + [None] * need
            for k in range(1, need + 1):
                for s in smaller:
                    q = s // unit
                    if q <= k and dp[k - q] is not None:
                        c = dp[k - q] + menu[s]
                        if dp[k] is None or c < dp[k]:
                            dp[k] = c
            verdict = "차익 가능" if dp[need] < menu[big] else "차익 없음"
            print(f"    {big:>7,}회: 직접 ${menu[big]:>4}  작은 패키지 조합 최소 ${dp[need]:>4}  → {verdict}")


if __name__ == "__main__":
    part1()
    part2()
    part3()
