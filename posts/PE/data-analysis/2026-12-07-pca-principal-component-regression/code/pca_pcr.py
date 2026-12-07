"""주성분 분석(PCA)과 주성분 회귀(PCR)를 표준 라이브러리만으로 계산해 검산한다.

1) NIST e-Handbook 6.5.5.2 수치 예제 재현 — 상관행렬, 고유값, 고유벡터, 인자 구조, 공통성, 인자 점수
2) 고유값의 합 = 변수 수(상관행렬의 대각합), 곱 = 행렬식
3) 몇 개를 남기나 — 고유값 > 1(Kaiser), 누적 설명 비율
4) 척도를 맞추지 않으면 — 단위만 바꾼 변수가 제1주성분을 차지한다
5) 주성분 회귀 — 공선성이 큰 두 변수에서 OLS 계수와 PCR 계수의 흩어짐(몬테카를로)
6) 주성분 회귀의 함정 — 반응을 설명하는 방향이 분산이 작은 주성분에 있으면 버려진다
"""
import math
import random
import statistics

WAFER_ROWS = [
    # NIST 6.5.5.2: 두께, 수평 변위, 수직 변위
    (7, 4, 3), (4, 1, 8), (6, 3, 5), (8, 6, 1), (8, 5, 7),
    (7, 2, 9), (5, 3, 3), (9, 5, 8), (7, 4, 5), (8, 2, 2),
]


# ---------- 행렬 도구 (작은 행렬만 다루므로 리스트로 충분하다) ----------

def transpose(matrix):
    return [list(col) for col in zip(*matrix)]


def matmul(left, right):
    right_t = transpose(right)
    return [[sum(a * b for a, b in zip(row, col)) for col in right_t] for row in left]


def standardize(rows):
    """열마다 평균 0, 표본표준편차 1 로 바꾼다. NIST 예제의 Z 와 같은 정의."""
    cols = transpose(rows)
    means = [statistics.fmean(col) for col in cols]
    sds = [statistics.stdev(col) for col in cols]
    z = [[(value - m) / s for value, m, s in zip(row, means, sds)] for row in rows]
    return z, means, sds


def covariance(rows):
    n = len(rows)
    cols = transpose(rows)
    means = [statistics.fmean(col) for col in cols]
    centered = [[v - m for v, m in zip(row, means)] for row in rows]
    p = len(cols)
    return [[sum(r[i] * r[j] for r in centered) / (n - 1) for j in range(p)] for i in range(p)]


def jacobi_eigen(sym, sweeps=100):
    """대칭행렬의 고유값·고유벡터. 비대각 원소를 회전으로 하나씩 0 으로 만든다."""
    p = len(sym)
    a = [row[:] for row in sym]
    v = [[1.0 if i == j else 0.0 for j in range(p)] for i in range(p)]
    for _ in range(sweeps):
        off = sum(a[i][j] ** 2 for i in range(p) for j in range(p) if i != j)
        if off < 1e-24:
            break
        for i in range(p):
            for j in range(i + 1, p):
                if abs(a[i][j]) < 1e-15:
                    continue
                theta = 0.5 * math.atan2(2 * a[i][j], a[j][j] - a[i][i])
                c, s = math.cos(theta), math.sin(theta)
                for k in range(p):
                    aki, akj = a[k][i], a[k][j]
                    a[k][i], a[k][j] = c * aki - s * akj, s * aki + c * akj
                for k in range(p):
                    aik, ajk = a[i][k], a[j][k]
                    a[i][k], a[j][k] = c * aik - s * ajk, s * aik + c * ajk
                for k in range(p):
                    vki, vkj = v[k][i], v[k][j]
                    v[k][i], v[k][j] = c * vki - s * vkj, s * vki + c * vkj
    values = [a[i][i] for i in range(p)]
    order = sorted(range(p), key=lambda i: -values[i])
    values = [values[i] for i in order]
    vectors = [[v[r][i] for i in order] for r in range(p)]
    # 고유벡터 부호는 정해져 있지 않다. 비교하기 쉽게 각 열의 첫 원소를 양수로 맞춘다
    for col in range(p):
        if vectors[0][col] < 0:
            for r in range(p):
                vectors[r][col] = -vectors[r][col]
    return values, vectors


def determinant3(m):
    return (m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1])
            - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
            + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]))


def solve(a, b):
    """가우스 소거로 a x = b 를 푼다."""
    n = len(a)
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda r: abs(m[r][col]))
        m[col], m[pivot] = m[pivot], m[col]
        for r in range(n):
            if r != col:
                factor = m[r][col] / m[col][col]
                m[r] = [x - factor * y for x, y in zip(m[r], m[col])]
    return [m[i][n] / m[i][i] for i in range(n)]


def fmt_row(values, width=7, digits=3):
    return " ".join(f"{v:{width}.{digits}f}" for v in values)


def print_matrix(title, matrix, digits=3):
    print(title)
    for row in matrix:
        print("    " + fmt_row(row, digits=digits))


# ---------- 1)~3) NIST 예제 ----------

def nist_example():
    z, _, _ = standardize(WAFER_ROWS)
    corr = covariance(z)                       # 표준화한 자료의 공분산 = 상관행렬
    values, vectors = jacobi_eigen(corr)
    p = len(values)

    print("[1] NIST 6.5.5.2 웨이퍼 자료 (10행 × 3변수) 재현")
    print_matrix("[1-1] 상관행렬 R", corr)
    print("[1-2] 고유값, 설명 비율, 누적 비율")
    cumulative = 0.0
    for k, lam in enumerate(values, start=1):
        cumulative += lam / p
        print(f"    PC{k}  λ={lam:6.3f}  비율={lam / p:5.3f}  누적={cumulative:5.3f}")
    print_matrix("[1-3] 고유벡터 V (열 = PC1, PC2, PC3)", vectors, digits=2)
    vtv = matmul(transpose(vectors), vectors)
    print(f"[1-4] V'V 의 대각 외 원소 최댓값 = {max(abs(vtv[i][j]) for i in range(p) for j in range(p) if i != j):.1e}")

    sqrt_l = [math.sqrt(lam) for lam in values]
    structure = [[vectors[r][c] * sqrt_l[c] for c in range(p)] for r in range(p)]
    print_matrix("[1-5] 인자 구조 S = V L^(1/2) (변수와 주성분의 상관)", structure, digits=2)
    communality = [sum(structure[r][c] ** 2 for c in range(2)) for r in range(p)]
    print("[1-6] 공통성 — 앞 두 주성분이 각 변수 분산을 설명하는 비율")
    print("    " + fmt_row(communality, digits=4))

    coeff = [[vectors[r][c] / sqrt_l[c] for c in range(p)] for r in range(p)]
    scores = matmul(z, coeff)
    print("[1-7] 인자 점수 F = Z B (B = V L^(-1/2)), 앞 3행과 10행")
    for index in (0, 1, 2, 9):
        print(f"    관측 {index + 1:>2}: " + fmt_row(scores[index], digits=2))
    print(f"[1-8] 인자 점수 열의 표본분산 = {fmt_row([statistics.variance(c) for c in transpose(scores)], digits=3)}")

    # NIST 표의 점수가 위와 일정 비율로 다르다. n 으로 나눈 표준편차로 표준화했는지 확인한다
    cols = transpose(WAFER_ROWS)
    means = [statistics.fmean(c) for c in cols]
    psds = [statistics.pstdev(c) for c in cols]
    z_pop = [[(v - m) / s for v, m, s in zip(row, means, psds)] for row in WAFER_ROWS]
    scores_pop = matmul(z_pop, coeff)
    print(f"[1-9] 모표준편차(÷n)로 표준화한 Z 의 인자 점수 — 비율 √(10/9) = {math.sqrt(10 / 9):.4f}")
    for index in (0, 1, 2, 9):
        print(f"    관측 {index + 1:>2}: " + fmt_row(scores_pop[index], digits=2))
    print()

    print("[2] 고유값 검산")
    print(f"    합 = {sum(values):.3f}  (상관행렬의 대각합 = 변수 수 {p})")
    print(f"    곱 = {values[0] * values[1] * values[2]:.3f}  |R| = {determinant3(corr):.3f}")
    print()

    print("[3] 몇 개를 남기나")
    print(f"    고유값 > 1 (Kaiser)      : {sum(1 for lam in values if lam > 1)}개")
    for target in (0.80, 0.90):
        cumulative, keep = 0.0, 0
        for lam in values:
            keep += 1
            cumulative += lam / p
            if cumulative >= target:
                break
        print(f"    누적 비율 {target:.0%} 이상     : {keep}개 (누적 {cumulative:.3f})")
    print()


# ---------- 4) 척도 ----------

def scale_effect():
    rescaled = [(t * 1000, h, v) for t, h, v in WAFER_ROWS]   # 두께만 단위를 1000배로
    print("[4] 두께 열만 1000배(단위 변경) 한 뒤")
    for label, matrix in (("공분산행렬 PCA", covariance(rescaled)),
                          ("상관행렬 PCA  ", covariance(standardize(rescaled)[0]))):
        values, vectors = jacobi_eigen(matrix)
        share = values[0] / sum(values)
        pc1 = [vectors[r][0] for r in range(3)]
        print(f"    {label}: PC1 비율={share:.4f}  PC1 계수={fmt_row(pc1, digits=3)}")
    print()


# ---------- 5)~6) 주성분 회귀 ----------

def make_sample(rng, n, beta, noise_x2):
    rows, ys = [], []
    for _ in range(n):
        x1 = rng.gauss(0, 1)
        x2 = x1 + rng.gauss(0, noise_x2)
        x3 = rng.gauss(0, 1)
        y = beta[0] * x1 + beta[1] * x2 + beta[2] * x3 + rng.gauss(0, 1)
        rows.append((x1, x2, x3))
        ys.append(y)
    return rows, ys


def fit_ols(rows, ys):
    xt = transpose(rows)
    y_mean = statistics.fmean(ys)
    means = [statistics.fmean(c) for c in xt]
    xc = [[v - m for v, m in zip(r, means)] for r in rows]
    yc = [y - y_mean for y in ys]
    xtx = matmul(transpose(xc), xc)
    xty = [sum(r[j] * y for r, y in zip(xc, yc)) for j in range(len(means))]
    return solve(xtx, xty)


def fit_pcr(rows, ys, keep):
    """표준화 → 상관행렬 고유분해 → 앞 keep 개 주성분에 회귀 → 원래 단위 계수로 되돌림."""
    z, _, sds = standardize(rows)
    values, vectors = jacobi_eigen(covariance(z))
    n = len(rows)
    y_mean = statistics.fmean(ys)
    yc = [y - y_mean for y in ys]
    p = len(sds)
    beta_std = [0.0] * p
    for c in range(keep):
        scores = [sum(zr[r] * vectors[r][c] for r in range(p)) for zr in z]
        # 주성분 점수끼리는 직교하므로 성분마다 따로 회귀해도 된다
        gamma = sum(s * y for s, y in zip(scores, yc)) / ((n - 1) * values[c])
        for r in range(p):
            beta_std[r] += vectors[r][c] * gamma
    return [b / s for b, s in zip(beta_std, sds)]


def r_squared(rows, ys, beta):
    y_mean = statistics.fmean(ys)
    means = [statistics.fmean(c) for c in transpose(rows)]
    pred = [sum(b * (v - m) for b, v, m in zip(beta, r, means)) + y_mean for r in rows]
    ss_res = sum((y - f) ** 2 for y, f in zip(ys, pred))
    ss_tot = sum((y - y_mean) ** 2 for y in ys)
    return 1 - ss_res / ss_tot


def monte_carlo(label, beta, reps=2000, n=50, noise_x2=0.1, seed=20261207):
    rng = random.Random(seed)
    results = {"OLS": [], "PCR k=2": []}
    r2 = {"OLS": [], "PCR k=2": []}
    eig_first = []
    for _ in range(reps):
        rows, ys = make_sample(rng, n, beta, noise_x2)
        b_ols = fit_ols(rows, ys)
        b_pcr = fit_pcr(rows, ys, keep=2)
        results["OLS"].append(b_ols)
        results["PCR k=2"].append(b_pcr)
        r2["OLS"].append(r_squared(rows, ys, b_ols))
        r2["PCR k=2"].append(r_squared(rows, ys, b_pcr))
        eig_first.append(jacobi_eigen(covariance(standardize(rows)[0]))[0])

    lam = [statistics.fmean(e[i] for e in eig_first) for i in range(3)]
    print(label)
    print(f"    참값 β = {beta}, 표본 {reps}회 × n={n}, x2 = x1 + N(0, {noise_x2}²)")
    print(f"    상관행렬 고유값 평균 = {fmt_row(lam, digits=3)}")
    print("    방법     |   b1 평균 (SD)    |   b2 평균 (SD)    |   b3 평균 (SD)    | R² 평균")
    for name, coefs in results.items():
        cells = []
        for j in range(3):
            col = [c[j] for c in coefs]
            cells.append(f"{statistics.fmean(col):6.3f} ({statistics.stdev(col):5.3f})")
        print(f"    {name:<8} | " + " | ".join(f"{cell:>17}" for cell in cells)
              + f" | {statistics.fmean(r2[name]):.3f}")
    print()


def main():
    nist_example()
    scale_effect()
    monte_carlo("[5] 주성분 회귀 — 반응이 x1 + x2 방향(분산이 큰 주성분)에 실린 경우", beta=(1.0, 1.0, 0.5))
    monte_carlo("[6] 주성분 회귀의 함정 — 반응이 x1 − x2 방향(분산이 작은 주성분)에 실린 경우", beta=(1.0, -1.0, 0.5))


if __name__ == "__main__":
    main()
