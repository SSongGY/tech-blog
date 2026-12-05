"""변분 추론의 세 가지 사실을 가우시안 모형에서 직접 계산해 확인한다.

모형: z ~ N(0, 1),  x | z ~ N(z, 1),  관측 x = 2
     → 증거 p(x) = N(x; 0, 2),  사후분포 p(z | x) = N(x/2, 1/2) 가 닫힌 식으로 나온다.

[1] log p(x) = ELBO(q) + KL(q || p(z|x)) 가 어떤 q 에서든 성립한다
[2] ELBO 를 몬테카를로로 추정해도 [1] 의 닫힌 식 값에 모인다
[3] 상관된 2차원 사후분포를 평균장 q(z1)q(z2) 로 근사하면 분산을 작게 잡는다
[4] ELBO 기울기 — 재매개변수화 추정량과 점수 함수 추정량의 분산
"""
import math
import random

X_OBS = 2.0
POST_MEAN = X_OBS / 2          # 사후 평균
POST_VAR = 0.5                 # 사후 분산
LOG_2PI = math.log(2 * math.pi)


def log_normal(value: float, mean: float, var: float) -> float:
    return -0.5 * (LOG_2PI + math.log(var) + (value - mean) ** 2 / var)


def log_evidence() -> float:
    return log_normal(X_OBS, 0.0, 2.0)


def elbo_closed(mean: float, var: float) -> float:
    """E_q[log p(x|z)] + E_q[log p(z)] + H(q), q = N(mean, var)."""
    expected_lik = -0.5 * (LOG_2PI + (X_OBS - mean) ** 2 + var)
    expected_prior = -0.5 * (LOG_2PI + mean ** 2 + var)
    entropy = 0.5 * (LOG_2PI + 1 + math.log(var))
    return expected_lik + expected_prior + entropy


def kl_normal(mean_q: float, var_q: float, mean_p: float, var_p: float) -> float:
    return 0.5 * (math.log(var_p / var_q) + (var_q + (mean_q - mean_p) ** 2) / var_p - 1)


def log_joint(z: float) -> float:
    return log_normal(X_OBS, z, 1.0) + log_normal(z, 0.0, 1.0)


def elbo_monte_carlo(mean: float, var: float, sample_count: int, rng: random.Random) -> float:
    std = math.sqrt(var)
    total = 0.0
    for _ in range(sample_count):
        z = mean + std * rng.gauss(0.0, 1.0)
        total += log_joint(z) - log_normal(z, mean, var)
    return total / sample_count


def kl_diag_vs_full(var1: float, var2: float, rho: float) -> float:
    """KL( N(0, diag(var1, var2)) || N(0, [[1, rho], [rho, 1]]) )."""
    det_p = 1 - rho ** 2
    trace_term = (var1 + var2) / det_p          # tr(Σ_p⁻¹ Σ_q), 대각 q 라 교차항이 0
    return 0.5 * (trace_term - 2 + math.log(det_p) - math.log(var1 * var2))


def kl_full_vs_diag(var1: float, var2: float) -> float:
    """KL( N(0, [[1, rho], [rho, 1]]) || N(0, diag(var1, var2)) ), rho 는 tr 에 안 나온다."""
    rho = RHO
    trace_term = 1 / var1 + 1 / var2
    return 0.5 * (trace_term - 2 + math.log(var1 * var2) - math.log(1 - rho ** 2))


RHO = 0.9


def grid_argmin(func, low: float, high: float, steps: int) -> float:
    best_value, best_var = math.inf, low
    for i in range(steps + 1):
        var = low + (high - low) * i / steps
        value = func(var)
        if value < best_value:
            best_value, best_var = value, var
    return best_var


def main() -> None:
    print("모형: z ~ N(0,1), x|z ~ N(z,1), x =", X_OBS)
    print(f"log p(x) = {log_evidence():.6f}   사후분포 N({POST_MEAN}, {POST_VAR})")
    print()

    print("[1] log p(x) = ELBO + KL 확인 (닫힌 식)")
    print("    {:>5} {:>5} {:>11} {:>10} {:>11} {:>10}".format(
        "m", "s^2", "ELBO", "KL", "ELBO+KL", "차이"))
    for mean, var in [(0.0, 1.0), (1.0, 0.5), (1.5, 0.2), (-1.0, 2.0)]:
        elbo = elbo_closed(mean, var)
        kl = kl_normal(mean, var, POST_MEAN, POST_VAR)
        print("    {:>5} {:>5} {:>11.6f} {:>10.6f} {:>11.6f} {:>10.1e}".format(
            mean, var, elbo, kl, elbo + kl, elbo + kl - log_evidence()))
    print()

    print("[2] ELBO 몬테카를로 추정 (q = N(0, 1), 시드 20261205)")
    rng = random.Random(20261205)
    for sample_count in (10, 100, 1_000, 10_000, 100_000):
        estimate = elbo_monte_carlo(0.0, 1.0, sample_count, rng)
        print(f"    S = {sample_count:>7,}  추정 {estimate:>10.6f}  닫힌 식 {elbo_closed(0.0, 1.0):.6f}")
    print()

    print(f"[3] 상관계수 {RHO} 인 2차원 정규 사후분포를 대각 q 로 근사 (두 분산을 같게 두고 격자 탐색)")
    reverse_var = grid_argmin(lambda v: kl_diag_vs_full(v, v, RHO), 0.01, 3.0, 2990)
    forward_var = grid_argmin(lambda v: kl_full_vs_diag(v, v), 0.01, 3.0, 2990)
    print(f"    참 사후분포의 주변 분산            = 1.00")
    print(f"    KL(q||p) 최소 (변분 추론의 방향)   = {reverse_var:.2f}   (1 - rho^2 = {1 - RHO ** 2:.2f})")
    print(f"    KL(p||q) 최소 (반대 방향)          = {forward_var:.2f}")
    print()

    print("[4] dELBO/dm 추정량 — q = N(m, s^2), m = 0, s = 1, 표본 1개짜리 추정을 20,000 번")
    mean, std = 0.0, 1.0
    exact = X_OBS - 2 * mean                     # d/dm ELBO = (x - m) - m
    rng = random.Random(7)
    reparam, score = [], []
    for _ in range(20_000):
        eps = rng.gauss(0.0, 1.0)
        z = mean + std * eps
        # 재매개변수화: z = m + s*eps 를 m 으로 미분해 log p(x,z) 의 기울기를 그대로 쓴다
        reparam.append(X_OBS - 2 * z)
        # 점수 함수: (log p(x,z) - log q(z)) * d/dm log q(z)
        score.append((log_joint(z) - log_normal(z, mean, std ** 2)) * (z - mean) / std ** 2)
    for name, values in (("재매개변수화", reparam), ("점수 함수", score)):
        avg = sum(values) / len(values)
        var = sum((v - avg) ** 2 for v in values) / (len(values) - 1)
        print(f"    {name:<8} 평균 {avg:>7.4f} (정답 {exact})  분산 {var:>8.3f}")


if __name__ == "__main__":
    main()
