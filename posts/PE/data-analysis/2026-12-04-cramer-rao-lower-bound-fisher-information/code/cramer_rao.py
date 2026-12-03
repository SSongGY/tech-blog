"""크라메르-라오 하한 검산.

[1] 베르누이 p, n=4 — 16가지 표본을 전부 나열해 점수 함수의 평균 0, 피셔 정보의
    두 식(점수 제곱의 기댓값, 2계 도함수의 음의 기댓값)이 같음, 표본비율이 하한을
    정확히 달성함을 유리수로 확인한다.
[2] 베르누이에서 p² 의 불편추정량 — 불편이어도 하한에 닿지 못하는 경우.
[3] 정규 평균 — 표본평균과 표본중앙값을 모의실험으로 비교한다.
[4] 균등분포 U(0, θ) — 정칙 조건(지지집합이 θ 와 무관)이 깨지면 하한이 성립하지 않는다.

[1][2]와 [4]의 정확한 분산은 분수로, [3]과 [4]의 확인은 모의실험으로 한다.
"""

import platform
import random
import statistics
from fractions import Fraction
from itertools import product


def bernoulli_outcomes(n, p):
    """길이 n 의 0/1 표본 전부와 그 확률."""
    for xs in product((0, 1), repeat=n):
        k = sum(xs)
        yield xs, p ** k * (1 - p) ** (n - k)


def check_bernoulli(n, p):
    print(f"[1] 베르누이 p={p}, n={n} — 표본 {2 ** n}가지 전부 나열")
    mean_score = Fraction(0)
    score_sq = Fraction(0)
    neg_second = Fraction(0)
    var_phat = Fraction(0)
    linear = True
    for xs, prob in bernoulli_outcomes(n, p):
        k = sum(xs)
        # log L = k log p + (n-k) log(1-p)
        score = Fraction(k) / p - Fraction(n - k) / (1 - p)
        second = -Fraction(k) / p ** 2 - Fraction(n - k) / (1 - p) ** 2
        p_hat = Fraction(k, n)
        mean_score += prob * score
        score_sq += prob * score ** 2
        neg_second += prob * (-second)
        var_phat += prob * (p_hat - p) ** 2
        # 하한 달성 조건: 점수가 추정량의 일차식이어야 한다
        if score != n * (p_hat - p) / (p * (1 - p)):
            linear = False
    info_one = 1 / (p * (1 - p))
    bound = 1 / (n * info_one)
    print(f"  E[U]                 = {mean_score}")
    print(f"  E[U^2]               = {score_sq}")
    print(f"  -E[d2 logL / dp2]    = {neg_second}")
    print(f"  n * I1(p)            = {n * info_one}")
    print(f"  하한 1/(n I1)         = {bound}")
    print(f"  Var(p_hat)           = {var_phat}")
    print(f"  효율 = 하한/분산      = {bound / var_phat}")
    print(f"  U = n(p_hat - p)/(p(1-p)) 가 모든 표본에서 성립: {linear}")
    print()


def check_p_squared(n, p):
    print(f"[2] 베르누이에서 p^2 추정, p={p}, n={n}")
    # 표본에서 서로 다른 두 개를 골라 둘 다 1 일 비율 = K(K-1)/(n(n-1)), 불편이다
    mean_t = Fraction(0)
    second_t = Fraction(0)
    for xs, prob in bernoulli_outcomes(n, p):
        k = sum(xs)
        t = Fraction(k * (k - 1), n * (n - 1))
        mean_t += prob * t
        second_t += prob * t ** 2
    var_t = second_t - mean_t ** 2
    # psi(p) = p^2, psi'(p) = 2p
    bound = (2 * p) ** 2 * p * (1 - p) / n
    print(f"  E[T]       = {mean_t}  (p^2 = {p ** 2})")
    print(f"  Var(T)     = {var_t}  = {float(var_t):.6f}")
    print(f"  하한       = {bound}  = {float(bound):.6f}")
    print(f"  효율       = {float(bound / var_t):.4f}")
    print()


def check_normal(n, reps, rng):
    print(f"[3] 정규 N(0, 1) 평균, n={n}, 모의실험 {reps:,}회")
    means, medians = [], []
    for _ in range(reps):
        xs = [rng.gauss(0.0, 1.0) for _ in range(n)]
        means.append(sum(xs) / n)
        medians.append(statistics.median(xs))
    bound = 1 / n  # I1 = 1/sigma^2
    var_mean = statistics.pvariance(means, mu=0.0)
    var_median = statistics.pvariance(medians, mu=0.0)
    print(f"  하한 sigma^2/n          = {bound:.5f}")
    print(f"  Var(표본평균)  모의실험  = {var_mean:.5f}   효율 {bound / var_mean:.3f}")
    print(f"  Var(표본중앙값) 모의실험 = {var_median:.5f}   효율 {bound / var_median:.3f}")
    print(f"  평균 추정값: 표본평균 {statistics.fmean(means):+.4f}, 중앙값 {statistics.fmean(medians):+.4f}")
    print()


def check_uniform(n, reps, rng):
    print(f"[4] 균등 U(0, theta), theta=1, n={n}")
    # 지지집합 (0, theta) 가 theta 에 따라 움직인다 — 정칙 조건 위반
    theta = Fraction(1)
    exact_var = theta ** 2 / (n * (n + 2))  # T = (n+1)/n * max 의 분산
    # 지지집합 안에서 log L = -n log theta 이므로 점수는 표본과 무관한 상수 -n/theta 다
    score = -n / theta
    print(f"  점수 U = d/dtheta log L = -n/theta = {score}  (E[U] = 0 이 성립하지 않는다)")
    print(f"  E[U^2] = n^2/theta^2 = {score ** 2},  -E[d2 logL/dtheta2] = -n/theta^2 = {-n / theta ** 2}  (두 식이 갈린다)")
    print(f"  T = (n+1)/n * max(X) 의 정확한 분산 = theta^2/(n(n+2)) = {exact_var} = {float(exact_var):.5f}")
    print(f"  관측 하나의 E[u^2] = 1/theta^2 를 n 배 한 '하한' theta^2/n   = {theta ** 2 / n} = {float(theta ** 2 / n):.5f}")
    print(f"  전체 표본의 E[U^2] 로 넣은 '하한'           theta^2/n^2 = {1 / score ** 2} = {float(1 / score ** 2):.5f}")
    print(f"  T 의 분산이 두 '하한'보다 모두 작다: {exact_var < theta ** 2 / n and exact_var < 1 / score ** 2}")
    estimates = []
    for _ in range(reps):
        largest = max(rng.random() for _ in range(n))
        estimates.append((n + 1) / n * largest)
    print(f"  모의실험 {reps:,}회: 평균 {statistics.fmean(estimates):.4f}, 분산 {statistics.pvariance(estimates, mu=1.0):.5f}")
    print()


def main():
    rng = random.Random(20261204)
    print(f"환경: Python {platform.python_version()} (표준 라이브러리만 사용)")
    print()
    check_bernoulli(4, Fraction(3, 10))
    check_p_squared(4, Fraction(3, 10))
    check_normal(11, 40_000, rng)
    check_uniform(10, 100_000, rng)


if __name__ == "__main__":
    main()
