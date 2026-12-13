"""이항 분포와 포아송 분포의 확률질량함수, 그리고 두 분포 사이의 거리."""

import math


def binomial_pmf(x: int, n: int, p: float) -> float:
    if x < 0 or x > n:
        return 0.0
    if p in (0.0, 1.0):
        return float(x == round(n * p))
    # n 이 수만이면 comb(n, x) 가 float 범위를 넘으므로 로그로 계산한다
    log_comb = math.lgamma(n + 1) - math.lgamma(x + 1) - math.lgamma(n - x + 1)
    return math.exp(log_comb + x * math.log(p) + (n - x) * math.log1p(-p))


def poisson_pmf(x: int, lam: float) -> float:
    if x < 0:
        return 0.0
    # lam**x / x! 를 그대로 계산하면 x 가 클 때 넘치므로 로그로 계산한다
    return math.exp(-lam + x * math.log(lam) - math.lgamma(x + 1)) if lam > 0 else float(x == 0)


def moments(pmf_values: list[float]) -> tuple[float, float]:
    """질량함수 값 목록에서 평균과 분산을 직접 합산한다 (공식을 믿지 않고 검산하려는 것)."""
    mean = sum(x * px for x, px in enumerate(pmf_values))
    var = sum((x - mean) ** 2 * px for x, px in enumerate(pmf_values))
    return mean, var


def total_variation(n: int, p: float) -> float:
    """Bin(n, p) 와 Poisson(np) 의 전변동 거리 = 질량 차이 절댓값 합의 절반."""
    lam = n * p
    # 평균에서 표준편차 40배 밖은 두 분포 모두 질량이 사실상 0 이라 거기서 끊는다
    upper = int(lam + 40 * math.sqrt(lam) + 40)
    diff = sum(abs(binomial_pmf(x, n, p) - poisson_pmf(x, lam)) for x in range(upper + 1))
    return diff / 2
