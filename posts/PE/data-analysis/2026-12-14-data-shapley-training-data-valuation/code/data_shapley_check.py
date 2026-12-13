"""Data Shapley 를 작은 1-NN 분류 예제로 직접 계산해 본다.

- 정확한 값은 모든 부분집합을 돌아 분수(Fraction)로 구한다 — 공리 검사를 근사 오차 없이 하려고
- TMC-Shapley(절단 몬테카를로)는 순열 표본으로 같은 값을 근사한다
- 마지막에 같은 데이터를 복제했을 때 몫이 어떻게 바뀌는지 본다
"""
from fractions import Fraction
from itertools import combinations
from math import comb
import random

SEED = 20261214

# 1차원 학습 데이터: (이름, x, 라벨). 경계는 x=5 근처다
TRAIN = [
    ("p1", 1.0, 0),
    ("p2", 2.0, 0),
    ("p3", 8.0, 1),
    ("p4", 9.0, 1),
    ("p5", 6.0, 0),  # 경계 오른쪽인데 라벨이 0 — 잘못 붙은 라벨 역할
]

# 시험 데이터 두 묶음. 가법성 검사를 위해 나눠 둔다
TEST_A = [(0.5, 0), (1.5, 0), (2.5, 0), (3.5, 0), (4.5, 0)]
TEST_B = [(5.5, 1), (6.5, 1), (7.5, 1), (8.5, 1), (9.5, 1)]
TEST_ALL = TEST_A + TEST_B


def predict_1nn(train, x):
    # 거리가 같으면 x 가 작은 점을 쓴다. 목록 순서로 고르면 V(S) 가 집합이 아니라
    # 나열 순서에 따라 달라져 섀플리 값의 전제(집합 함수)가 깨진다
    best = min(train, key=lambda p: (abs(p[1] - x), p[1]))
    return best[2]


def accuracy(test):
    """성능 점수 V(S). 빈 학습 집합은 아무것도 맞히지 못한 것으로 0 을 준다."""
    def v(subset):
        if not subset:
            return Fraction(0)
        hits = sum(1 for x, y in test if predict_1nn(subset, x) == y)
        return Fraction(hits, len(test))
    return v


def exact_shapley(players, v):
    # φ_i = (1/n) Σ_{S ⊆ D\{i}} [V(S∪{i}) − V(S)] / C(n−1, |S|)
    n = len(players)
    values = {}
    for i, p in enumerate(players):
        others = players[:i] + players[i + 1:]
        total = Fraction(0)
        for size in range(n):
            for subset in combinations(others, size):
                gain = v(list(subset) + [p]) - v(list(subset))
                total += gain / comb(n - 1, size)
        values[p[0]] = total / n
    return values


def tmc_shapley(players, v, permutations, tolerance, rng):
    """Ghorbani·Zou Algorithm 1 의 절단 몬테카를로 근사."""
    full = float(v(players))
    est = {p[0]: 0.0 for p in players}
    evaluated = 0
    for t in range(1, permutations + 1):
        order = players[:]
        rng.shuffle(order)
        prev = float(v([]))
        prefix = []
        for p in order:
            prefix.append(p)
            if abs(full - prev) < tolerance:
                cur = prev  # 이미 전체 성능에 닿았으면 나머지는 기여 0 으로 둔다
            else:
                cur = float(v(prefix))
                evaluated += 1
            est[p[0]] = (t - 1) / t * est[p[0]] + (cur - prev) / t
            prev = cur
    return est, evaluated


def fmt(values):
    return "  ".join(f"{k}={str(val):>6}" for k, val in values.items())


def fmtf(values):
    return "  ".join(f"{k}={val:+.4f}" for k, val in values.items())


def main():
    v_all = accuracy(TEST_ALL)
    print("[0] 데이터")
    print("  학습:", ", ".join(f"{n}(x={x}, y={y})" for n, x, y in TRAIN))
    print("  시험 A:", TEST_A)
    print("  시험 B:", TEST_B)
    print(f"  V(전체) = {v_all(TRAIN)}   V(∅) = {v_all([])}")

    print("\n[1] 정확한 Data Shapley (부분집합 2^5 = 32개 전부)")
    phi = exact_shapley(TRAIN, v_all)
    print(" ", fmt(phi))
    print("  소수:", fmtf({k: float(x) for k, x in phi.items()}))
    print("  가치 순위:", " > ".join(sorted(phi, key=phi.get, reverse=True)))
    # 비교용 leave-one-out: 전체에서 그 점 하나만 뺐을 때 성능이 얼마나 떨어지는가
    loo = {p[0]: v_all(TRAIN) - v_all([q for q in TRAIN if q is not p]) for p in TRAIN}
    print("  leave-one-out:", fmt(loo))

    print("\n[2] 공리 검사")
    total = sum(phi.values())
    print(f"  균형    Σφ = {total}  /  V(D) − V(∅) = {v_all(TRAIN) - v_all([])}  → {total == v_all(TRAIN) - v_all([])}")
    phi_a = exact_shapley(TRAIN, accuracy(TEST_A))
    phi_b = exact_shapley(TRAIN, accuracy(TEST_B))
    # 정확도는 평균이므로 V_all = (V_A + V_B)/2. 가법성이면 φ_all = (φ_A + φ_B)/2
    additive = all(phi[k] == (phi_a[k] + phi_b[k]) / 2 for k in phi)
    print(f"  가법성  φ(시험A)  {fmt(phi_a)}")
    print(f"          φ(시험B)  {fmt(phi_b)}")
    print(f"          φ(전체) == (φ(A)+φ(B))/2 → {additive}")

    dup = TRAIN + [("p1c", 1.0, 0)]
    phi_dup = exact_shapley(dup, v_all)
    print(f"  대칭성  p1 과 같은 점 p1c 를 넣으면  φ(p1)={phi_dup['p1']}  φ(p1c)={phi_dup['p1c']}  → {phi_dup['p1'] == phi_dup['p1c']}")

    # 영 원소: 시험 B 만 보면 왼쪽 점 p1·p2 는 어떤 부분집합에서도 정답 수를 바꾸지 않는가
    v_b = accuracy(TEST_B)
    def never_helps(name):
        p = next(q for q in TRAIN if q[0] == name)
        others = [q for q in TRAIN if q[0] != name]
        return all(v_b(list(s) + [p]) == v_b(list(s))
                   for k in range(len(others) + 1) for s in combinations(others, k))
    for name in ("p1", "p2"):
        print(f"  영 원소  시험B 에서 {name} 의 한계 기여가 항상 0 → {never_helps(name)}   φ={phi_b[name]}")

    print("\n[3] TMC-Shapley 근사 — 정확한 값과의 최대 오차")
    exact_f = {k: float(x) for k, x in phi.items()}
    for perms in (10, 100, 1000, 5000):
        for tol in (0.0, 0.05):
            est, evals = tmc_shapley(TRAIN, v_all, perms, tol, random.Random(SEED))
            err = max(abs(est[k] - exact_f[k]) for k in est)
            print(f"  순열 {perms:>5}  허용오차 {tol:<4}  V 평가 {evals:>6}회  최대오차 {err:.4f}")
    est, _ = tmc_shapley(TRAIN, v_all, 5000, 0.0, random.Random(SEED))
    print("  순열 5000 추정:", fmtf(est))

    print("\n[4] 복제로 몫을 키우는 문제")
    # Agarwal 등의 예: 두 판매자가 같은 정보를 갖고, 둘 중 하나만 있어도 성능이 1
    def v_same(subset):
        return Fraction(1) if subset else Fraction(0)
    sellers = [("A", 0, 0), ("B", 0, 0)]
    print("  복제 전:", fmt(exact_shapley(sellers, v_same)))
    copied = exact_shapley([("A", 0, 0), ("A'", 0, 0), ("B", 0, 0)], v_same)
    print("  A 가 사본 A' 를 하나 더 낸 뒤:", fmt(copied), f"  → A 몫 합계 {copied['A'] + copied[chr(65) + chr(39)]}")

    print(f"  1-NN 예제에서 p1 을 복제: 복제 전 φ(p1)={phi['p1']}  복제 후 φ(p1)+φ(p1c)={phi_dup['p1'] + phi_dup['p1c']}")
    others_before = {k: phi[k] for k in phi if k != "p1"}
    others_after = {k: phi_dup[k] for k in phi if k != "p1"}
    print("    다른 점 복제 전:", fmt(others_before))
    print("    다른 점 복제 후:", fmt(others_after))
    print(f"    Σφ 복제 후 = {sum(phi_dup.values())}  (V(D) 는 그대로 {v_all(dup)})")


if __name__ == "__main__":
    main()
