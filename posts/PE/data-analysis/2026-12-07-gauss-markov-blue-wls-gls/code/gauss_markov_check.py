"""가우스-마르코프 정리 검산.

기울기 추정량을 전부 "가중치 벡터 c 로 y 를 더한 것(c'y)"으로 표현한다.
선형 불편 조건은 sum(c) = 0, sum(c*x) = 1 이고, 분산은 c' Σ c 로 정확히 계산된다.
몬테카를로는 그 이론값이 실제로 맞는지 확인하는 용도다.
"""
import math
import platform
import random
import statistics
import sys

SEED = 20261207
N = 50
REPS = 5000
BETA0, BETA1 = 2.0, 3.0


def ols_weights(x):
    x_bar = statistics.fmean(x)
    sxx = sum((xi - x_bar) ** 2 for xi in x)
    return [(xi - x_bar) / sxx for xi in x]


def solve_2x2(a, b):
    det = a[0][0] * a[1][1] - a[0][1] * a[1][0]
    return [[a[1][1] / det, -a[0][1] / det], [-a[1][0] / det, a[0][0] / det]], b


def gls_weights(x, sigma_inv):
    """(X'Σ⁻¹X)⁻¹ X'Σ⁻¹ 의 기울기 행. sigma_inv 는 (i, j) -> 값 함수."""
    n = len(x)
    cols = [[1.0] * n, x]
    # Σ⁻¹X 를 먼저 구해 두면 X'Σ⁻¹X 와 X'Σ⁻¹ 가 같이 나온다
    w = [[sum(sigma_inv(i, j) * col[j] for j in range(n)) for i in range(n)] for col in cols]
    xtwx = [[sum(cols[a][i] * w[b][i] for i in range(n)) for b in range(2)] for a in range(2)]
    inv, _ = solve_2x2(xtwx, None)
    return [inv[1][0] * w[0][i] + inv[1][1] * w[1][i] for i in range(n)]


def grouped_weights(x, frac=0.2):
    """양 끝 그룹 평균의 차로 기울기를 잡는 추정량 — 선형이고 불편하지만 OLS 가 아니다."""
    order = sorted(range(len(x)), key=lambda i: x[i])
    k = int(len(x) * frac)
    lo, hi = order[:k], order[-k:]
    gap = statistics.fmean(x[i] for i in hi) - statistics.fmean(x[i] for i in lo)
    c = [0.0] * len(x)
    for i in lo:
        c[i] = -1.0 / (k * gap)
    for i in hi:
        c[i] = 1.0 / (k * gap)
    return c


def theory_var(c, cov):
    n = len(c)
    return sum(c[i] * cov(i, j) * c[j] for i in range(n) for j in range(n))


def simulate(x, weights, draw_errors, rng):
    est = {name: [] for name in weights}
    for _ in range(REPS):
        e = draw_errors(rng)
        y = [BETA0 + BETA1 * xi + ei for xi, ei in zip(x, e)]
        for name, c in weights.items():
            est[name].append(sum(ci * yi for ci, yi in zip(c, y)))
    return est


def report(title, x, weights, cov, draw_errors, rng):
    print(f"\n--- {title} ---")
    print(f"  {'추정량':<10} | sum(c)  | sum(c*x) | 이론 SD | 모의 평균 | 모의 SD | OLS 대비 분산비")
    ols_var = theory_var(weights["OLS"], cov)
    est = simulate(x, weights, draw_errors, rng)
    for name, c in weights.items():
        tv = theory_var(c, cov)
        print(f"  {name:<10} | {sum(c):+.1e} | {sum(ci * xi for ci, xi in zip(c, x)):8.5f} |"
              f" {math.sqrt(tv):7.4f} | {statistics.fmean(est[name]):9.4f} |"
              f" {statistics.stdev(est[name]):7.4f} | {tv / ols_var:6.3f}")
    return est


def main():
    rng = random.Random(SEED)
    print(f"Python {sys.version.split()[0]} · {platform.system()} · 반복 {REPS}회 · n = {N}")
    print(f"모형: y = {BETA0} + {BETA1}·x + e, 기울기 추정량 = c'y")

    # 설명변수는 한 번 뽑아 고정한다 — 정리의 전제(X 고정)
    x = [round(rng.uniform(1, 10), 3) for _ in range(N)]
    c_ols = ols_weights(x)
    c_grp = grouped_weights(x)

    # [1] 등분산·무상관: OLS 가 최소
    sd = 3.0
    homo = lambda i, j: sd * sd if i == j else 0.0
    report("[1] 등분산·무상관 정규 오차 (sd = 3)", x,
           {"OLS": c_ols, "WLS 1/x²": gls_weights(x, lambda i, j: 1 / x[i] ** 2 if i == j else 0.0),
            "양끝그룹": c_grp},
           homo, lambda r: [r.gauss(0, sd) for _ in range(N)], rng)

    # [2] 정규가 아니어도 같다 — 정리는 분산 구조만 쓴다
    report("[2] 등분산·무상관 비정규 오차 (지수분포 - 3, sd = 3)", x,
           {"OLS": c_ols, "양끝그룹": c_grp},
           homo, lambda r: [r.expovariate(1 / sd) - sd for _ in range(N)], rng)

    # [3] 분해 확인: c = c_ols + d 이면 Var = Var(OLS) + σ² d'd
    d = [g - o for g, o in zip(c_grp, c_ols)]
    print("\n--- [3] 분해 Var(c'y) = Var(OLS) + σ²·d'd (d = c_양끝 - c_OLS) ---")
    print(f"  sum(d) = {sum(d):+.1e}, sum(d*x) = {sum(di * xi for di, xi in zip(d, x)):+.1e}"
          f", d·c_OLS = {sum(di * oi for di, oi in zip(d, c_ols)):+.1e}")
    print(f"  Var(OLS) + σ²d'd = {theory_var(c_ols, homo) + sd * sd * sum(di * di for di in d):.6f}")
    print(f"  Var(양끝그룹)    = {theory_var(c_grp, homo):.6f}")

    # [4] 이분산: sd = 0.6x. 참 분산에 반비례하는 WLS 가 최소
    hetero = lambda i, j: (0.6 * x[i]) ** 2 if i == j else 0.0
    c_wls = gls_weights(x, lambda i, j: 1 / hetero(i, i) if i == j else 0.0)
    est = report("[4] 이분산 오차 (sd = 0.6x)", x, {"OLS": c_ols, "WLS 1/x²": c_wls, "양끝그룹": c_grp},
                 hetero, lambda r: [r.gauss(0, 0.6 * xi) for xi in x], rng)

    # [5] 자기상관 AR(1): Σ⁻¹ 이 삼중대각이라 바로 쓸 수 있다
    rho, s = 0.8, 2.0
    ar_cov = lambda i, j: s * s / (1 - rho * rho) * rho ** abs(i - j)

    def ar_inv(i, j):
        if i == j:
            return (1.0 if i in (0, N - 1) else 1 + rho * rho) / (s * s)
        return -rho / (s * s) if abs(i - j) == 1 else 0.0

    def draw_ar(r):
        e = [r.gauss(0, s / math.sqrt(1 - rho * rho))]
        for _ in range(N - 1):
            e.append(rho * e[-1] + r.gauss(0, s))
        return e

    est = report(f"[5] 자기상관 AR(1) 오차 (rho = {rho}, 혁신 sd = {s})", x,
                 {"OLS": c_ols, "GLS": gls_weights(x, ar_inv), "양끝그룹": c_grp},
                 ar_cov, draw_ar, rng)

    # OLS 가 스스로 보고하는 표준오차(σ² 하나를 가정)가 얼마나 틀리는가
    naive = math.sqrt(statistics.fmean(ar_cov(i, i) for i in range(N)) * sum(c * c for c in c_ols))
    print(f"  OLS 공식 SE(σ²I 가정) = {naive:.4f}  vs  실제 SD = {statistics.stdev(est['OLS']):.4f}")


if __name__ == "__main__":
    main()
