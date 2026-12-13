"""이항 분포와 포아송 분포를 같은 숫자 위에 놓고 비교한다."""

import math
import platform
import random

from distributions import binomial_pmf, moments, poisson_pmf, total_variation


def section(title: str) -> None:
    print()
    print(f"[{title}]")


print(f"Python {platform.python_version()}")

section("1. NIST 예제 재현 — Bin(200, 0.025) 와 Poisson(5)")
n, p = 200, 0.025
lam = n * p
print(f"{'x':>3} {'이항':>10} {'포아송':>10} {'차이':>10}")
for x in range(11):
    b, q = binomial_pmf(x, n, p), poisson_pmf(x, lam)
    print(f"{x:>3} {b:>10.7f} {q:>10.7f} {q - b:>+10.7f}")

section("2. 평균·분산을 질량함수에서 직접 합산")
bin_mean, bin_var = moments([binomial_pmf(x, n, p) for x in range(n + 1)])
poi_mean, poi_var = moments([poisson_pmf(x, lam) for x in range(201)])
print(f"이항   Bin(200, 0.025): 평균 {bin_mean:.4f}  분산 {bin_var:.4f}  (공식 np={n*p:.4f}, np(1-p)={n*p*(1-p):.4f})")
print(f"포아송 Poisson(5)     : 평균 {poi_mean:.4f}  분산 {poi_var:.4f}  (공식 λ={lam:.4f})")

section("3. 평균 np=5 를 고정하고 n 을 늘릴 때 — 전변동 거리")
print(f"{'n':>6} {'p':>8} {'이항 분산':>10} {'전변동 거리':>12}")
for n_trials in (10, 20, 50, 100, 1000, 10000):
    prob = 5 / n_trials
    print(f"{n_trials:>6} {prob:>8.4f} {n_trials*prob*(1-prob):>10.4f} {total_variation(n_trials, prob):>12.6f}")

section("4. p 가 크면 근사가 깨진다 — n=100")
for prob in (0.01, 0.05, 0.1, 0.3, 0.5):
    print(f"p={prob:<5} np={100*prob:>5.1f}  전변동 거리 {total_variation(100, prob):.6f}")

section("5. 프레임 비트 오류 — 1500바이트(12000비트), 비트 오류율 1e-5")
bits, ber = 12000, 1e-5
for k in range(4):
    print(f"오류 {k}비트: 이항 {binomial_pmf(k, bits, ber):.8f}  포아송 {poisson_pmf(k, bits*ber):.8f}")
print(f"프레임 오류율 P(X>=1): 이항 {1 - binomial_pmf(0, bits, ber):.8f}  포아송 {1 - math.exp(-bits*ber):.8f}")

section("6. 초당 평균 3건 요청 — 1초 동안 k건을 넘을 확률")
rate = 3.0
cum = 0.0
for k in range(11):
    cum += poisson_pmf(k, rate)
    marker = "  <- 1% 미만이 되는 첫 k" if 1 - cum < 0.01 and 1 - (cum - poisson_pmf(k, rate)) >= 0.01 else ""
    print(f"k={k:>2}  P(N<=k)={cum:.6f}  P(N>k)={1 - cum:.6f}{marker}")

section("7. 복제본 3개, 각 장애 확률 0.01 — 과반 상실 P(X>=2)")
exact = sum(binomial_pmf(k, 3, 0.01) for k in (2, 3))
approx = 1 - poisson_pmf(0, 0.03) - poisson_pmf(1, 0.03)
print(f"이항 {exact:.8f}  포아송 {approx:.8f}  상대 오차 {(approx - exact) / exact:+.2%}")

section("8. 1초를 n칸으로 쪼갠 베르누이 시행 — λ=3 일 때 P(N=0)")
for slots in (10, 100, 1000, 100000):
    print(f"n={slots:>6}  (1-3/n)^n = {(1 - rate/slots) ** slots:.8f}")
print(f"극한 e^-3        = {math.exp(-rate):.8f}")

section("9. 패킷 1000개를 확률 0.01로 표본 추출 — 20000회 모의 실험")
rng = random.Random(2330)
counts = [sum(rng.random() < 0.01 for _ in range(1000)) for _ in range(20000)]
emp_mean = sum(counts) / len(counts)
emp_var = sum((c - emp_mean) ** 2 for c in counts) / (len(counts) - 1)
print(f"관측 평균 {emp_mean:.4f}  관측 분산 {emp_var:.4f}  (이항 np=10.0000, np(1-p)=9.9000)")
for k in (5, 10, 15):
    print(f"P(X={k:>2}) 관측 {counts.count(k)/len(counts):.4f}  이항 {binomial_pmf(k, 1000, 0.01):.4f}  포아송 {poisson_pmf(k, 10):.4f}")
