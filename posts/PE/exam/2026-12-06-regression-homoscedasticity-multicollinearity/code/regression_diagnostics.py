"""회귀모형의 두 가지 진단 — 오차의 등분산성과 다중공선성.

표준 라이브러리만으로 최소제곱 추정, Breusch-Pagan(Koenker 판) 검정,
White 의 HC0 표준오차, 가중최소제곱, VIF, 상태지수, 릿지를 계산하고
몬테카를로 반복으로 각 진단이 무엇을 잡아내는지 확인한다.
"""
import math
import random
import sys

SEED = 20261206
REPEATS = 2000


def solve_inverse(matrix):
    """Gauss-Jordan 소거로 역행렬을 구한다.

    피벗이 0 에 가까우면 X'X 가 특이행렬이라는 뜻이므로 예외를 낸다.
    완전공선성일 때 최소제곱 해가 하나로 정해지지 않는 이유가 이것이다.
    """
    size = len(matrix)
    work = [row[:] + [1.0 if i == j else 0.0 for j in range(size)]
            for i, row in enumerate(matrix)]
    for col in range(size):
        pivot_row = max(range(col, size), key=lambda r: abs(work[r][col]))
        if abs(work[pivot_row][col]) < 1e-10:
            raise ArithmeticError(f"피벗 {work[pivot_row][col]:.2e} — X'X 가 특이행렬")
        work[col], work[pivot_row] = work[pivot_row], work[col]
        pivot = work[col][col]
        work[col] = [value / pivot for value in work[col]]
        for row in range(size):
            if row != col:
                factor = work[row][col]
                work[row] = [a - factor * b for a, b in zip(work[row], work[col])]
    return [row[size:] for row in work]


def cross(design, weights=None):
    """X'WX 를 만든다. weights 가 없으면 W = I."""
    cols = len(design[0])
    weights = weights or [1.0] * len(design)
    return [[sum(w * row[i] * row[j] for row, w in zip(design, weights))
             for j in range(cols)] for i in range(cols)]


def fit(design, target, weights=None):
    """(가중)최소제곱 계수, 잔차, (X'WX)^-1 을 돌려준다."""
    weights = weights or [1.0] * len(design)
    inverse = solve_inverse(cross(design, weights))
    xty = [sum(w * row[i] * y for row, y, w in zip(design, target, weights))
           for i in range(len(design[0]))]
    beta = [sum(inverse[i][j] * xty[j] for j in range(len(xty))) for i in range(len(xty))]
    resid = [y - sum(b * x for b, x in zip(beta, row)) for row, y in zip(design, target)]
    return beta, resid, inverse


def ols_se(design, resid, inverse):
    """고전적 표준오차 — 오차분산이 하나(s²)라고 가정한다."""
    s2 = sum(e * e for e in resid) / (len(design) - len(design[0]))
    return [math.sqrt(s2 * inverse[i][i]) for i in range(len(inverse))]


def hc0_se(design, resid, inverse):
    """White(1980) HC0 — 관측마다 e_i² 를 그 자리의 분산 추정치로 쓴다."""
    meat = cross(design, [e * e for e in resid])
    size = len(inverse)
    left = [[sum(inverse[i][k] * meat[k][j] for k in range(size)) for j in range(size)]
            for i in range(size)]
    return [math.sqrt(sum(left[i][k] * inverse[k][i] for k in range(size)))
            for i in range(size)]


def r_squared(target, resid):
    mean = sum(target) / len(target)
    total = sum((y - mean) ** 2 for y in target)
    return 1 - sum(e * e for e in resid) / total


def breusch_pagan(design, resid):
    """Koenker 판 BP 검정: e² 를 설명변수에 회귀한 R² 에 n 을 곱한다.

    설명변수가 오차의 크기를 설명하지 못하면 R² 가 0 근처에 머문다.
    자유도 1(설명변수 하나)일 때 카이제곱 꼬리확률은 erfc(√(LM/2)) 다.
    """
    squared = [e * e for e in resid]
    _, aux_resid, _ = fit(design, squared)
    lm = len(design) * r_squared(squared, aux_resid)
    return lm, math.erfc(math.sqrt(lm / 2))


def mean_sd(values):
    mean = sum(values) / len(values)
    return mean, math.sqrt(sum((v - mean) ** 2 for v in values) / (len(values) - 1))


def part_homoscedasticity(rng):
    print("=" * 72)
    print("[1] 오차의 등분산성 — y = 2 + 3x + e,  x ~ U(1, 10),  n = 200")
    print("=" * 72)
    xs = [1 + 9 * rng.random() for _ in range(200)]
    design = [[1.0, x] for x in xs]
    cases = {
        "등분산 sd=3": lambda x: 3.0,
        "이분산 sd=0.6x": lambda x: 0.6 * x,
    }
    for label, sd_of in cases.items():
        ys = [2 + 3 * x + rng.gauss(0, sd_of(x)) for x in xs]
        beta, resid, _ = fit(design, ys)
        print(f"\n--- {label} : 표본 1개 ---")
        print(f"  추정식 y = {beta[0]:.3f} + {beta[1]:.3f} x")
        print("  x 구간별 잔차 표준편차 (잔차도의 나팔 모양을 숫자로 본 것)")
        for low, high in ((1, 4), (4, 7), (7, 10.01)):
            part = [e for x, e in zip(xs, resid) if low <= x < high]
            print(f"    x in [{low:>2}, {min(high, 10):>2}) : n={len(part):>3}, sd={mean_sd(part)[1]:6.3f}")
        lm, p_value = breusch_pagan(design, resid)
        print(f"  Breusch-Pagan(Koenker) LM = {lm:7.3f}, df = 1, p = {p_value:.2e}")

    print(f"\n--- 몬테카를로 {REPEATS}회 (x 고정, 오차만 다시 뽑음) — 참 기울기 3 ---")
    print("  사례           | 방법 | 기울기 평균 | 실제 SD | 보고 SE 평균 | 95% 구간 포함률")
    for label, sd_of in cases.items():
        hits = {"OLS": 0, "HC0": 0, "WLS": 0}
        slopes = {"OLS": [], "WLS": []}
        reported = {"OLS": [], "HC0": [], "WLS": []}
        for _ in range(REPEATS):
            ys = [2 + 3 * x + rng.gauss(0, sd_of(x)) for x in xs]
            beta, resid, inverse = fit(design, ys)
            se_ols = ols_se(design, resid, inverse)[1]
            se_hc0 = hc0_se(design, resid, inverse)[1]
            # 가중치는 오차분산의 역수에 비례하게 1/x² 로 둔다 (분산 구조를 안다고 가정)
            w_beta, w_resid, w_inverse = fit(design, ys, [1 / (x * x) for x in xs])
            w_s2 = sum(e * e / (x * x) for e, x in zip(w_resid, xs)) / (len(xs) - 2)
            se_wls = math.sqrt(w_s2 * w_inverse[1][1])
            slopes["OLS"].append(beta[1])
            slopes["WLS"].append(w_beta[1])
            for name, slope, se in (("OLS", beta[1], se_ols), ("HC0", beta[1], se_hc0),
                                    ("WLS", w_beta[1], se_wls)):
                reported[name].append(se)
                hits[name] += abs(slope - 3) <= 1.96 * se
        for name in ("OLS", "HC0", "WLS"):
            mean, sd = mean_sd(slopes["WLS" if name == "WLS" else "OLS"])
            print(f"  {label:<14} | {name} | {mean:11.4f} | {sd:7.4f} | "
                  f"{sum(reported[name]) / REPEATS:12.4f} | {hits[name] / REPEATS:8.1%}")


def correlation(a, b):
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    sab = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    return sab / math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b))


def ridge_slopes(x1, x2, ys, k):
    """중심화한 뒤 (X'X + kI)^-1 X'y. 절편은 벌점에서 뺀다."""
    m1, m2, my = sum(x1) / len(x1), sum(x2) / len(x2), sum(ys) / len(ys)
    design = [[a - m1, b - m2] for a, b in zip(x1, x2)]
    xtx = cross(design)
    xtx[0][0] += k
    xtx[1][1] += k
    inverse = solve_inverse(xtx)
    xty = [sum(row[i] * (y - my) for row, y in zip(design, ys)) for i in range(2)]
    return [sum(inverse[i][j] * xty[j] for j in range(2)) for i in range(2)]


def part_multicollinearity(rng):
    print("\n" + "=" * 72)
    print("[2] 다중공선성 — y = 1 + 2·x1 + 2·x2 + e,  e ~ N(0, 1),  n = 50")
    print("    x2 = rho·x1 + √(1−rho²)·z  로 두 설명변수의 상관을 조절한다")
    print("=" * 72)
    n = 50
    print("\n  rho  | 표본 r | VIF(보조회귀) | VIF(상관역행렬) | 상태지수 | σ/√S11 | ×√VIF  | 이론 SE(b1)")
    designs = {}
    for rho in (0.0, 0.9, 0.99):
        x1 = [rng.gauss(0, 1) for _ in range(n)]
        x2 = [rho * a + math.sqrt(1 - rho * rho) * rng.gauss(0, 1) for a in x1]
        designs[rho] = (x1, x2)
        r = correlation(x1, x2)
        # VIF 정의: x1 을 나머지 설명변수(x2)에 회귀한 R² 로 1/(1-R²)
        _, aux_resid, _ = fit([[1.0, b] for b in x2], x1)
        vif_aux = 1 / (1 - r_squared(x1, aux_resid))
        vif_corr = solve_inverse([[1.0, r], [r, 1.0]])[0][0]
        cond_index = math.sqrt((1 + abs(r)) / (1 - abs(r)))
        design = [[1.0, a, b] for a, b in zip(x1, x2)]
        inverse = solve_inverse(cross(design))
        m1 = sum(x1) / n
        base_se = 1 / math.sqrt(sum((a - m1) ** 2 for a in x1))
        print(f"  {rho:<4} | {r:6.3f} | {vif_aux:13.2f} | {vif_corr:15.2f} | {cond_index:8.2f} | "
              f"{base_se:6.4f} | {base_se * math.sqrt(vif_aux):6.4f} | {math.sqrt(inverse[1][1]):.4f}")

    print(f"\n  몬테카를로 {REPEATS}회 (설명변수 고정, 오차만 다시 뽑음) — 참값 b1 = 2, b1+b2 = 4")
    print("  rho  | b1 평균 | b1 SD  | b1<0 비율 | b1+b2 SD | 예측 SD (1,1) | 예측 SD (1,-1)")
    for rho, (x1, x2) in designs.items():
        design = [[1.0, a, b] for a, b in zip(x1, x2)]
        b1s, sums, pred_in, pred_out = [], [], [], []
        for _ in range(REPEATS):
            ys = [1 + 2 * a + 2 * b + rng.gauss(0, 1) for a, b in zip(x1, x2)]
            beta, _, _ = fit(design, ys)
            b1s.append(beta[1])
            sums.append(beta[1] + beta[2])
            pred_in.append(beta[0] + beta[1] + beta[2])
            pred_out.append(beta[0] + beta[1] - beta[2])
        mean_b1, sd_b1 = mean_sd(b1s)
        negative = sum(b < 0 for b in b1s) / REPEATS
        print(f"  {rho:<4} | {mean_b1:7.3f} | {sd_b1:6.3f} | {negative:9.1%} | {mean_sd(sums)[1]:8.3f} | "
              f"{mean_sd(pred_in)[1]:13.3f} | {mean_sd(pred_out)[1]:14.3f}")

    print("\n  rho = 0.99 에서 대응 방법 비교 (몬테카를로 같은 횟수)")
    print("  방법               | b1 평균 | b1 SD  | b1+b2 평균 | b1+b2 SD")
    x1, x2 = designs[0.99]
    design = [[1.0, a, b] for a, b in zip(x1, x2)]
    results = {"OLS (그대로)": ([], []), "릿지 k=5": ([], []), "x2 제거 (단순회귀)": ([], [])}
    for _ in range(REPEATS):
        ys = [1 + 2 * a + 2 * b + rng.gauss(0, 1) for a, b in zip(x1, x2)]
        beta, _, _ = fit(design, ys)
        results["OLS (그대로)"][0].append(beta[1])
        results["OLS (그대로)"][1].append(beta[1] + beta[2])
        ridge = ridge_slopes(x1, x2, ys, 5.0)
        results["릿지 k=5"][0].append(ridge[0])
        results["릿지 k=5"][1].append(ridge[0] + ridge[1])
        simple, _, _ = fit([[1.0, a] for a in x1], ys)
        results["x2 제거 (단순회귀)"][0].append(simple[1])
        results["x2 제거 (단순회귀)"][1].append(simple[1])
    for label, (b1s, sums) in results.items():
        m1, s1 = mean_sd(b1s)
        ms, ss = mean_sd(sums)
        print(f"  {label:<18} | {m1:7.3f} | {s1:6.3f} | {ms:10.3f} | {ss:8.3f}")

    print("\n  완전공선성 — x2 = 2·x1 이면")
    x1 = designs[0.0][0]
    try:
        fit([[1.0, a, 2 * a] for a in x1], [1 + 2 * a for a in x1])
    except ArithmeticError as error:
        print(f"    최소제곱 해 없음: {error}")


def main():
    print(f"Python {sys.version.split()[0]}, seed = {SEED}, 반복 = {REPEATS}")
    rng = random.Random(SEED)
    part_homoscedasticity(rng)
    part_multicollinearity(rng)


if __name__ == "__main__":
    main()
