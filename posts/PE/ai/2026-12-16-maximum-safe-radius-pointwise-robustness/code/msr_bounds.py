"""2차원 입력의 작은 ReLU 분류기에서 최대 안전 반경(MSR)의 상계·하계를 직접 구한다.

- 거리: L∞ (Wu 외 논문의 L_k 중 k = ∞)
- 상계 ①: 적대적 예제 탐색 (기울기 부호 방향으로 직선 탐색, FGSM 과 같은 방향)
- 상계 ②: τ-격자 전수 탐색으로 구한 FMSR (Wu 외 보조정리 3: MSR ≤ FMSR)
- 하계 ①: 립시츠 상수로 구한 인증 반경  g(α) / (ℏ_c + ℏ_c')
- 하계 ②: FMSR − ½·d(∞, τ) = FMSR − τ/2  (Wu 외 정리 1, 조건 (8) 이 성립할 때만)
- 비교 기준: 정사각형 둘레를 촘촘히 훑는 이분 탐색으로 구한 근사 참값
"""
import sys

W1 = [[4.0, -3.0], [-2.0, 5.0], [3.0, 3.0]]
B1 = [-0.5, -1.0, -2.0]
W2 = [[2.0, -1.5, 1.0], [-1.0, 2.0, 0.5]]
B2 = [0.3, 0.0]

ALPHA = (0.45, 0.35)  # 검사할 원본 입력
D = 0.5               # 탐색할 이웃 반경
LO, HI = 0.0, 1.0     # 입력 영역 D = [0, 1]^2


def logits(x):
    h = [max(0.0, sum(w * xi for w, xi in zip(row, x)) + b) for row, b in zip(W1, B1)]
    return [sum(w * hj for w, hj in zip(row, h)) + b for row, b in zip(W2, B2)]


def label(x):
    z = logits(x)
    return 0 if z[0] >= z[1] else 1


def margin(x, c):
    """Wu 외 정의 10 의 g(x, c): 클래스 c 점수와 다른 클래스 점수의 최소 차이."""
    z = logits(x)
    return min(z[c] - z[k] for k in range(len(z)) if k != c)


def lipschitz_constants():
    """L∞ 입력에 대한 클래스별 립시츠 상한. ReLU 는 1-립시츠이므로
    |z_c(x) - z_c(y)| <= sum_j |W2[c][j]| * ||W1[j]||_1 * ||x - y||_∞ 가 성립한다."""
    row_l1 = [sum(abs(w) for w in row) for row in W1]
    return [sum(abs(w) * r for w, r in zip(row, row_l1)) for row in W2]


def dist(a, b):
    return max(abs(ai - bi) for ai, bi in zip(a, b))


def grid_points(tau):
    n = round(D / tau)
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            p = (ALPHA[0] + i * tau, ALPHA[1] + j * tau)
            if LO <= p[0] <= HI and LO <= p[1] <= HI:
                yield p


def grid_msr(tau, c):
    best, best_p = None, None
    for p in grid_points(tau):
        if label(p) != c:
            r = dist(p, ALPHA)
            if best is None or r < best:
                best, best_p = r, p
    return best, best_p


def perimeter_hit(r, c, samples=20000):
    """L∞ 반경 r 인 정사각형 둘레에 분류가 바뀐 점이 있는지 본다.
    원본이 c 로 분류되고 분류 영역이 연속이므로, 반경을 0 에서 키울 때 처음 닿는 적대적 예제는 둘레 위에 있다."""
    per_side = samples // 4
    for s in range(per_side + 1):
        t = -r + 2 * r * s / per_side
        for p in ((ALPHA[0] + t, ALPHA[1] - r), (ALPHA[0] + t, ALPHA[1] + r),
                  (ALPHA[0] - r, ALPHA[1] + t), (ALPHA[0] + r, ALPHA[1] + t)):
            if LO <= p[0] <= HI and LO <= p[1] <= HI and label(p) != c:
                return p
    return None


def reference_msr(c, upper):
    """이분 탐색: lo 에서는 둘레에 적대적 예제가 없고 hi 에서는 있다."""
    lo, hi = 0.0, upper
    for _ in range(30):
        mid = (lo + hi) / 2
        if perimeter_hit(mid, c) is None:
            lo = mid
        else:
            hi = mid
    return hi, perimeter_hit(hi, c)


def attack_upper_bound(c, step=1e-4):
    """원본에서 마진을 가장 빨리 줄이는 부호 방향으로 걸어가며 처음 분류가 바뀌는 거리를 찾는다."""
    eps = 1e-6
    g0 = margin(ALPHA, c)
    grad = []
    for k in range(2):
        x = list(ALPHA)
        x[k] += eps
        grad.append((margin(x, c) - g0) / eps)
    direction = [-1.0 if gk > 0 else 1.0 for gk in grad]
    r = 0.0
    while r <= D:
        r += step
        p = (ALPHA[0] + r * direction[0], ALPHA[1] + r * direction[1])
        if not (LO <= p[0] <= HI and LO <= p[1] <= HI):
            return None, None, direction
        if label(p) != c:
            return r, p, direction
    return None, None, direction


def main():
    print(f"Python {sys.version.split()[0]}")
    c = label(ALPHA)
    z = logits(ALPHA)
    h = lipschitz_constants()
    g = margin(ALPHA, c)
    print(f"원본 입력 α = {ALPHA}, 점수 z = [{z[0]:.3f}, {z[1]:.3f}], 클래스 {c}, 마진 g(α) = {g:.3f}")
    print(f"립시츠 상한 ℏ_0 = {h[0]:.1f}, ℏ_1 = {h[1]:.1f}  (L∞ 기준)")
    print()

    ref, ref_p = reference_msr(c, D)
    print(f"[0] 근사 참값 (정사각형 둘레 표본 2만 점 + 이분 탐색 30회)  MSR ≈ {ref:.5f}"
          f"   가장 가까운 적대적 예제 ({ref_p[0]:.5f}, {ref_p[1]:.5f})")
    print()

    r_atk, p_atk, direction = attack_upper_bound(c)
    print("[1] 적대적 예제 탐색 — 상계만 준다")
    print(f"    방향 sign(-∇g) = ({direction[0]:+.0f}, {direction[1]:+.0f}), 처음 뒤집히는 거리 {r_atk:.5f}"
          f"  → MSR ≤ {r_atk:.5f}  (참값과의 차 {r_atk - ref:+.5f})")
    print()

    others = [k for k in range(len(z)) if k != c]
    r_lip = g / max(h[c] + h[k] for k in others)
    print("[2] 립시츠 인증 반경 — 하계")
    print(f"    g(α) / (ℏ_c + ℏ_c') = {g:.3f} / {h[c] + h[others[0]]:.1f} = {r_lip:.4f}  → MSR ≥ {r_lip:.4f}")
    print(f"    참값의 {r_lip / ref:.1%} — 보장은 되지만 상수가 느슨해 반경을 작게 잡는다")
    print()

    print("[3] τ-격자 이산화 — FMSR 과 정리 1 의 구간 [FMSR − τ/2, FMSR]")
    print("      τ    격자점   FMSR     하계      참값 포함   조건(8) 최솟값  τ 이하?")
    lip_sum = max(h[a] + h[b] for a in range(2) for b in range(2) if a != b)
    for tau in (0.1, 0.05, 0.02, 0.01):
        pts = list(grid_points(tau))
        fmsr, _ = grid_msr(tau, c)
        lower = fmsr - tau / 2
        need = min(2 * margin(p, label(p)) / lip_sum for p in pts)
        inside = "예" if lower <= ref <= fmsr else "아니오"
        holds = "예" if tau <= need else "아니오"
        print(f"   {tau:5.2f}  {len(pts):6d}  {fmsr:.4f}  {lower:.4f}   {inside:<6}   {need:.5f}      {holds}")
    print()

    print("[4] 조건(8)을 깨는 격자점 — τ = 0.05 에서 마진이 가장 작은 3점")
    pts = sorted(grid_points(0.05), key=lambda p: margin(p, label(p)))[:3]
    for p in pts:
        print(f"    ({p[0]:.2f}, {p[1]:.2f})  클래스 {label(p)}  마진 {margin(p, label(p)):.4f}"
              f"  → 필요한 τ ≤ {2 * margin(p, label(p)) / lip_sum:.5f}")


if __name__ == "__main__":
    main()
