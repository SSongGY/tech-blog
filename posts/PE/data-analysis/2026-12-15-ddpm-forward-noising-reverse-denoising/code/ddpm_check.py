"""DDPM(Ho et al. 2020)의 순방향·역방향 식을 1차원에서 직접 계산해 확인한다.

신경망은 학습하지 않는다. 데이터 분포를 정규분포 N(m, s^2)로 두면 최적의 잡음 예측기
eps*(x_t, t) = E[eps | x_t] 가 닫힌 식으로 나오므로, 논문의 알고리즘 2(표본 추출)를
그 예측기로 그대로 돌려 볼 수 있다.
"""

import math
import platform
import random

T = 1000
BETA_1 = 1e-4
BETA_T = 0.02
SEED = 20261215


def linear_schedule():
    """논문 4절의 선형 분산 스케줄. 인덱스 0은 비워 두고 1..T를 쓴다."""
    betas = [0.0] + [BETA_1 + (BETA_T - BETA_1) * i / (T - 1) for i in range(T)]
    alphas = [1.0 - b for b in betas]
    alpha_bars = [1.0] * (T + 1)
    for t in range(1, T + 1):
        alpha_bars[t] = alpha_bars[t - 1] * alphas[t]
    return betas, alphas, alpha_bars


def posterior_variance(betas, alpha_bars, t):
    """식 (7)의 beta_tilde_t."""
    return (1.0 - alpha_bars[t - 1]) / (1.0 - alpha_bars[t]) * betas[t]


def show_schedule(betas, alpha_bars):
    print("[1] 분산 스케줄과 누적곱 (T=1000, beta 1e-4 -> 0.02 선형)")
    print(f"{'t':>6} {'beta_t':>10} {'abar_t':>12} {'sqrt(abar)':>11} {'1-abar':>10} {'SNR':>12}")
    for t in (1, 100, 250, 500, 750, 1000):
        abar = alpha_bars[t]
        print(
            f"{t:>6} {betas[t]:>10.6f} {abar:>12.6e} {math.sqrt(abar):>11.6f} "
            f"{1 - abar:>10.6f} {abar / (1 - abar):>12.4e}"
        )
    print()


def check_closed_form(betas, alpha_bars, rng):
    print("[2] 식 (2)를 t번 반복한 결과와 식 (4)의 닫힌 식 비교 (x_0 = 0.8, 표본 5000개)")
    x0 = 0.8
    n = 5000
    checkpoints = (100, 500, 1000)
    xs = [x0] * n
    print(f"{'t':>6} {'표본 평균':>10} {'식(4) 평균':>11} {'표본 분산':>10} {'식(4) 분산':>11}")
    for t in range(1, T + 1):
        scale = math.sqrt(1.0 - betas[t])
        noise = math.sqrt(betas[t])
        xs = [scale * x + noise * rng.gauss(0.0, 1.0) for x in xs]
        if t in checkpoints:
            mean = sum(xs) / n
            var = sum((x - mean) ** 2 for x in xs) / (n - 1)
            print(
                f"{t:>6} {mean:>10.4f} {math.sqrt(alpha_bars[t]) * x0:>11.4f} "
                f"{var:>10.4f} {1 - alpha_bars[t]:>11.4f}"
            )
    print()


def show_prior_gap(alpha_bars):
    print("[3] L_T = KL( q(x_T | x_0) || N(0, 1) ), 차원당 비트")
    abar = alpha_bars[T]
    for x0 in (1.0, 0.5, 0.0):
        mu2 = abar * x0 * x0
        var = 1.0 - abar
        nats = 0.5 * (var + mu2 - 1.0 - math.log(var))
        print(f"    x_0 = {x0:>3.1f}   KL = {nats / math.log(2):.3e} bits")
    print()


def show_posterior_variance(betas, alpha_bars):
    print("[4] 역방향 분산의 두 선택: beta_t 와 식 (7)의 beta_tilde_t")
    print(f"{'t':>6} {'beta_t':>12} {'beta_tilde_t':>14} {'비율':>8}")
    for t in (1, 2, 10, 100, 500, 1000):
        tilde = posterior_variance(betas, alpha_bars, t)
        print(f"{t:>6} {betas[t]:>12.6e} {tilde:>14.6e} {tilde / betas[t]:>8.4f}")
    print()


def marginal_variance(alpha_bars, t, std):
    """x_0 ~ N(m, std^2) 일 때 q(x_t)의 분산."""
    return alpha_bars[t] * std * std + 1.0 - alpha_bars[t]


def optimal_eps(x_t, t, alpha_bars, mean, std):
    """x_0 ~ N(mean, std^2) 일 때 E[eps | x_t]. 정규분포의 조건부 기댓값이다."""
    abar = alpha_bars[t]
    return math.sqrt(1.0 - abar) * (x_t - math.sqrt(abar) * mean) / marginal_variance(alpha_bars, t, std)


def check_training_loss(alpha_bars, rng):
    print("[5] 식 (14) 잡음 예측 손실: 최적 예측기와 '늘 0'을 내는 예측기 (x_0 ~ N(0.5, 0.2^2), 표본 20만 개)")
    mean, std = 0.5, 0.2
    n = 200_000
    print(f"{'t':>6} {'최적 예측기':>12} {'닫힌 식':>10} {'늘 0':>8}")
    for t in (10, 100, 500, 1000):
        abar = alpha_bars[t]
        loss_opt = 0.0
        loss_zero = 0.0
        for _ in range(n):
            x0 = rng.gauss(mean, std)
            eps = rng.gauss(0.0, 1.0)
            x_t = math.sqrt(abar) * x0 + math.sqrt(1.0 - abar) * eps
            loss_opt += (eps - optimal_eps(x_t, t, alpha_bars, mean, std)) ** 2
            loss_zero += eps * eps
        closed = abar * std * std / marginal_variance(alpha_bars, t, std)
        print(f"{t:>6} {loss_opt / n:>12.4f} {closed:>10.4f} {loss_zero / n:>8.4f}")
    print()


def reverse_moments(betas, alphas, alpha_bars, mean, std, use_tilde):
    """알고리즘 2를 최적 예측기로 돌릴 때 평균·분산이 어떻게 흘러가는지 정확히 계산한다.

    예측기가 x_t의 1차식이라 한 걸음이 x_{t-1} = a x_t + b + sigma z 꼴이 되고,
    평균과 분산만 추적하면 표본 없이도 분포가 정해진다.
    """
    cur_mean, cur_var = 0.0, 1.0
    worst = 0.0
    for t in range(T, 0, -1):
        v_t = marginal_variance(alpha_bars, t, std)
        a = (1.0 - betas[t] / v_t) / math.sqrt(alphas[t])
        b = betas[t] * math.sqrt(alpha_bars[t]) * mean / (v_t * math.sqrt(alphas[t]))
        sigma2 = posterior_variance(betas, alpha_bars, t) if use_tilde else betas[t]
        if t == 1:
            sigma2 = 0.0  # 알고리즘 2의 3행: t = 1 이면 z = 0
        cur_mean = a * cur_mean + b
        cur_var = a * a * cur_var + sigma2
        if t > 1:
            worst = max(worst, abs(cur_var - marginal_variance(alpha_bars, t - 1, std)))
    return cur_mean, cur_var, worst


def check_reverse(betas, alphas, alpha_bars):
    print("[6] 알고리즘 2를 최적 예측기로 돌린 결과 (평균·분산의 정확한 점화식, 데이터 평균 0.5)")
    print(f"{'데이터 표준편차':>10} {'sigma_t^2':>13} {'x_0 평균':>9} {'x_0 분산':>10} {'목표 분산':>9} {'중간 분산 최대 오차':>14}")
    for std in (1.0, 0.2, 0.0):
        for use_tilde in (False, True):
            m, v, worst = reverse_moments(betas, alphas, alpha_bars, 0.5, std, use_tilde)
            label = "beta_tilde_t" if use_tilde else "beta_t"
            print(f"{std:>14.1f} {label:>13} {m:>10.4f} {v:>11.6f} {std * std:>11.4f} {worst:>18.3e}")
    print()


def sample_reverse(betas, alphas, alpha_bars, rng):
    print("[7] 알고리즘 2를 표본 4000개로 실제로 돌린 결과 (x_0 ~ N(0.5, 0.2^2), sigma_t^2 = beta_t)")
    mean, std = 0.5, 0.2
    n = 4000
    xs = [rng.gauss(0.0, 1.0) for _ in range(n)]
    calls = 0
    for t in range(T, 0, -1):
        coef = betas[t] / math.sqrt(1.0 - alpha_bars[t])
        inv = 1.0 / math.sqrt(alphas[t])
        sigma = math.sqrt(betas[t]) if t > 1 else 0.0
        xs = [
            inv * (x - coef * optimal_eps(x, t, alpha_bars, mean, std)) + sigma * rng.gauss(0.0, 1.0)
            for x in xs
        ]
        calls += 1
    got_mean = sum(xs) / n
    got_var = sum((x - got_mean) ** 2 for x in xs) / (n - 1)
    print(f"    시작 x_T ~ N(0, 1)  ->  x_0 표본 평균 {got_mean:.4f} (목표 0.5), 표본 분산 {got_var:.4f} (목표 0.0400)")
    print(f"    표본 하나에 예측기 호출 {calls}회")
    print()


def main():
    rng = random.Random(SEED)
    print(f"환경: Python {platform.python_version()}, 표준 라이브러리만 사용, 난수 시드 {SEED}")
    print()
    betas, alphas, alpha_bars = linear_schedule()
    show_schedule(betas, alpha_bars)
    check_closed_form(betas, alpha_bars, rng)
    show_prior_gap(alpha_bars)
    show_posterior_variance(betas, alpha_bars)
    check_training_loss(alpha_bars, rng)
    check_reverse(betas, alphas, alpha_bars)
    sample_reverse(betas, alphas, alpha_bars, rng)


if __name__ == "__main__":
    main()
