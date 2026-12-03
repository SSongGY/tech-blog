"""불편추정량 답안의 검산.

모집단 {2, 4, 9} 에서 크기 3 표본을 복원추출로 뽑는 경우의 수는 3^3 = 27 가지다.
27 가지를 전부 나열해 기댓값을 '정확히' 구하므로 시뮬레이션 오차가 없다.
"""
import itertools
import math
import random
from fractions import Fraction
from statistics import fmean

POPULATION = [2, 4, 9]
SAMPLE_SIZE = 3


def population_moments(values):
    mu = Fraction(sum(values), len(values))
    sigma2 = sum((Fraction(v) - mu) ** 2 for v in values) / len(values)
    return mu, sigma2


def sum_of_squares(sample):
    mean = Fraction(sum(sample), len(sample))
    return sum((Fraction(x) - mean) ** 2 for x in sample)


def exact_moments(estimator, samples, target):
    """모든 표본에 같은 확률(1/27)을 주고 기댓값·편향·분산·MSE를 계산한다."""
    values = [estimator(s) for s in samples]
    expected = sum(values, Fraction(0)) / len(values)
    variance = sum(((v - expected) ** 2 for v in values), Fraction(0)) / len(values)
    mse = sum(((v - target) ** 2 for v in values), Fraction(0)) / len(values)
    return expected, expected - target, variance, mse


def c4(n):
    # NIST e-Handbook 6.3.2 의 c4 를 감마함수로 쓴 꼴 — 정규모집단에서 E[s] = c4·σ
    return math.sqrt(2 / (n - 1)) * math.gamma(n / 2) / math.gamma((n - 1) / 2)


def main():
    mu, sigma2 = population_moments(POPULATION)
    n = SAMPLE_SIZE
    samples = list(itertools.product(POPULATION, repeat=n))
    print(f"모집단 {POPULATION}  μ = {mu}  σ² = {sigma2}  표본 크기 n = {n}")
    print(f"복원추출 표본의 경우의 수 = {len(samples)} (모두 같은 확률)\n")

    print("[1] 기댓값·편향·분산·MSE — 정확한 유리수")
    print(f"{'추정량':<22}{'E[추정량]':>10}{'편향':>10}{'분산':>12}{'MSE':>12}")
    rows = [
        ("표본평균 x̄ → μ", lambda s: Fraction(sum(s), n), mu),
        ("SS/(n−1) → σ²", lambda s: sum_of_squares(s) / (n - 1), sigma2),
        ("SS/n → σ²", lambda s: sum_of_squares(s) / n, sigma2),
        ("SS/(n+1) → σ²", lambda s: sum_of_squares(s) / (n + 1), sigma2),
    ]
    for label, estimator, target in rows:
        expected, bias, variance, mse = exact_moments(estimator, samples, target)
        check = "MSE = 분산 + 편향²" if mse == variance + bias ** 2 else "불일치"
        print(f"{label:<22}{str(expected):>10}{str(bias):>10}{str(variance):>12}{str(mse):>12}  {check}")

    print("\n[2] SS/n 의 편향이 −σ²/n 과 같은가")
    _, bias_n, _, _ = exact_moments(lambda s: sum_of_squares(s) / n, samples, sigma2)
    print(f"편향 = {bias_n}, −σ²/n = {-sigma2 / n}, 같음 = {bias_n == -sigma2 / n}")

    print("\n[3] S² 가 불편이어도 S = √S² 는 σ 를 과소추정한다")
    expected_s = fmean(math.sqrt(sum_of_squares(s) / (n - 1)) for s in samples)
    print(f"E[S] = {expected_s:.4f}  σ = {math.sqrt(sigma2):.4f}  E[S] < σ = {expected_s < math.sqrt(sigma2)}")

    print("\n[4] 정규모집단의 c4 (E[s] = c4·σ)")
    for size in (2, 5, 10, 30):
        print(f"n = {size:>2}  c4 = {c4(size):.4f}")
    rng = random.Random(20261203)
    sims = [rng.gauss(0, 1) for _ in range(10 * 200_000)]
    s_values = []
    for i in range(0, len(sims), 10):
        chunk = sims[i:i + 10]
        m = fmean(chunk)
        s_values.append(math.sqrt(sum((x - m) ** 2 for x in chunk) / 9))
    print(f"모의실험 n = 10, 20만 회, σ = 1  평균 s = {fmean(s_values):.4f}")


if __name__ == "__main__":
    main()
