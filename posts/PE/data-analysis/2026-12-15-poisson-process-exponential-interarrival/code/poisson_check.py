"""포아송 과정의 세 가지 정의가 같은 과정을 가리키는지 모의실험으로 확인한다.

도착 간격을 지수 분포에서 뽑아 과정을 만들고(정의 1), 구간별 도착 수가 포아송 분포와
독립·정상 증분을 따르는지(정의 2) 센다. 이어서 M/M/1 대기행렬과 RFC 2330의
포아송 표본 추출에 같은 과정을 넣어 본다.
"""

import math
import platform
import random
from collections import deque

RATE = 3.0  # 단위 시간당 평균 도착 수 lambda
HORIZON = 100_000  # 관측한 단위 시간 수
SEED = 20261215


def exponential(rng, rate):
    """RFC 2330 11.1.3 절의 식 E = -log(U) / lambda."""
    return -math.log(1.0 - rng.random()) / rate


def poisson_pmf(mean, n):
    return mean**n * math.exp(-mean) / math.factorial(n)


def arrival_epochs(rng, rate, horizon):
    epochs = []
    t = exponential(rng, rate)
    while t < horizon:
        epochs.append(t)
        t += exponential(rng, rate)
    return epochs


def counts_per_unit(epochs, horizon):
    counts = [0] * horizon
    for t in epochs:
        counts[int(t)] += 1
    return counts


def mean_var(values):
    n = len(values)
    mean = sum(values) / n
    var = sum((v - mean) ** 2 for v in values) / (n - 1)
    return mean, var


def correlation(xs, ys):
    mx, vx = mean_var(xs)
    my, vy = mean_var(ys)
    cov = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / (len(xs) - 1)
    return cov / math.sqrt(vx * vy)


def check_counts(epochs):
    print(f"[1] 간격을 지수 분포로 뽑은 과정의 단위 구간별 도착 수 (lambda = {RATE:g}, 구간 {HORIZON:,}개)")
    counts = counts_per_unit(epochs, HORIZON)
    mean, var = mean_var(counts)
    print(f"    도착 {len(epochs):,}건, 구간당 평균 {mean:.4f}, 분산 {var:.4f}  (포아송이면 둘 다 {RATE:g})")
    print(f"{'n':>5} {'관측 비율':>10} {'포아송 PMF':>11}")
    for n in range(0, 9):
        observed = sum(1 for c in counts if c == n) / HORIZON
        print(f"{n:>5} {observed:>10.4f} {poisson_pmf(RATE, n):>11.4f}")
    corr = correlation(counts[:-1], counts[1:])
    print(f"    이웃한 두 구간 도착 수의 상관계수 {corr:+.4f}  (독립 증분이면 0)")
    first_half, _ = mean_var(counts[: HORIZON // 2])
    second_half, _ = mean_var(counts[HORIZON // 2 :])
    print(f"    앞 절반 평균 {first_half:.4f}, 뒤 절반 평균 {second_half:.4f}  (정상 증분이면 같다)")
    print()
    return counts


def check_intervals(epochs, counts):
    print("[2] 도착 간격의 분포와 '도착 0건' 사건")
    gaps = [epochs[0]] + [b - a for a, b in zip(epochs, epochs[1:])]
    mean, var = mean_var(gaps)
    print(f"    간격 평균 {mean:.4f} (1/lambda = {1 / RATE:.4f}), 분산 {var:.4f} (1/lambda^2 = {1 / RATE**2:.4f})")
    print(f"{'t':>6} {'간격 > t 비율':>13} {'exp(-lambda t)':>15}")
    for t in (0.1, 0.5, 1.0):
        frac = sum(1 for g in gaps if g > t) / len(gaps)
        print(f"{t:>6.1f} {frac:>13.4f} {math.exp(-RATE * t):>15.4f}")
    zero = sum(1 for c in counts if c == 0) / len(counts)
    print(f"    길이 1인 구간에 도착이 0건인 비율 {zero:.4f}  = 간격이 1을 넘을 확률과 같은 값")
    print()
    return gaps


def check_memoryless(gaps, rng):
    print("[3] 무기억성: 이미 s 만큼 기다렸을 때 t 를 더 기다릴 확률 (s = 0.5, t = 0.3)")
    s, t = 0.5, 0.3
    uniform_gaps = [rng.uniform(0.0, 2.0 / RATE) for _ in range(len(gaps))]
    print(f"{'간격 분포':>12} {'P(X > t)':>10} {'P(X > s+t | X > s)':>20}")
    for label, data in (("지수", gaps), ("균등(0, 2/3)", uniform_gaps)):
        plain = sum(1 for g in data if g > t) / len(data)
        waited = [g for g in data if g > s]
        cond = sum(1 for g in waited if g > s + t) / len(waited)
        print(f"{label:>12} {plain:>10.4f} {cond:>20.4f}")
    print()


def check_erlang(gaps):
    print("[4] 다섯 번째 도착 시각 S_5 (얼랑 분포)와 도착 수의 관계 {S_n <= t} = {N(t) >= n}")
    n = 5
    sums = [sum(gaps[i : i + n]) for i in range(0, len(gaps) - n + 1, n)]
    mean, var = mean_var(sums)
    print(f"    S_5 평균 {mean:.4f} (n/lambda = {n / RATE:.4f}), 분산 {var:.4f} (n/lambda^2 = {n / RATE**2:.4f})")
    print(f"{'t':>6} {'S_5 <= t 비율':>14} {'P(N(t) >= 5)':>14}")
    for t in (1.0, 2.0, 3.0):
        frac = sum(1 for v in sums if v <= t) / len(sums)
        tail = 1.0 - sum(poisson_pmf(RATE * t, i) for i in range(n))
        print(f"{t:>6.1f} {frac:>14.4f} {tail:>14.4f}")
    print()


def check_merge_split(rng):
    print("[5] 합치기와 나누기")
    first = arrival_epochs(rng, 1.0, HORIZON)
    second = arrival_epochs(rng, 2.0, HORIZON)
    merged = sorted(first + second)
    gaps = [b - a for a, b in zip(merged, merged[1:])]
    mean, var = mean_var(gaps)
    print(f"    rate 1 과 rate 2 를 합친 과정: 간격 평균 {mean:.4f} (1/3 = {1 / 3:.4f}), 분산 {var:.4f} (1/9 = {1 / 9:.4f})")

    source = arrival_epochs(rng, RATE, HORIZON)
    part_a = [0] * HORIZON
    part_b = [0] * HORIZON
    for t in source:
        if rng.random() < 0.25:
            part_a[int(t)] += 1
        else:
            part_b[int(t)] += 1
    mean_a, var_a = mean_var(part_a)
    mean_b, var_b = mean_var(part_b)
    print(f"    rate 3 을 확률 0.25 로 나눈 과정 A: 평균 {mean_a:.4f}, 분산 {var_a:.4f} (p lambda = 0.75)")
    print(f"    나머지 과정 B                    : 평균 {mean_b:.4f}, 분산 {var_b:.4f} ((1-p) lambda = 2.25)")
    print(f"    같은 구간의 A 와 B 도착 수 상관계수 {correlation(part_a, part_b):+.4f}  (독립이면 0)")
    print()


def simulate_queue(rng, next_gap, service_rate, customers):
    """서버 하나, 도착 순서대로 처리. 시스템 안 고객 수별 체류 시간과 고객별 체류 시간을 잰다."""
    clock = 0.0
    next_arrival = next_gap()
    next_departure = math.inf
    in_system = deque()
    time_in_state = {}
    total_sojourn = 0.0
    served = 0
    while served < customers:
        event = min(next_arrival, next_departure)
        state = len(in_system)
        time_in_state[state] = time_in_state.get(state, 0.0) + event - clock
        clock = event
        if next_arrival <= next_departure:
            in_system.append(clock)
            next_arrival = clock + next_gap()
            if len(in_system) == 1:
                next_departure = clock + exponential(rng, service_rate)
        else:
            total_sojourn += clock - in_system.popleft()
            served += 1
            next_departure = clock + exponential(rng, service_rate) if in_system else math.inf
    mean_number = sum(k * v for k, v in time_in_state.items()) / clock
    probabilities = [time_in_state.get(k, 0.0) / clock for k in range(4)]
    return mean_number, total_sojourn / served, probabilities


def check_queue(rng):
    arrival_rate, service_rate = 3.0, 4.0
    rho = arrival_rate / service_rate
    customers = 400_000
    print(f"[6] 대기행렬: lambda = {arrival_rate:g}, mu = {service_rate:g}, rho = {rho:g}, 고객 {customers:,}명")
    mm1 = simulate_queue(rng, lambda: exponential(rng, arrival_rate), service_rate, customers)
    dm1 = simulate_queue(rng, lambda: 1.0 / arrival_rate, service_rate, customers)
    print(f"{'':>22} {'M/M/1 모의':>10} {'M/M/1 식':>9} {'D/M/1 모의':>10}")
    print(f"{'시스템 안 평균 고객 수':>16} {mm1[0]:>10.4f} {rho / (1 - rho):>9.4f} {dm1[0]:>10.4f}")
    print(f"{'평균 체류 시간':>19} {mm1[1]:>10.4f} {1 / (service_rate - arrival_rate):>9.4f} {dm1[1]:>10.4f}")
    for k in range(4):
        label = f"고객 {k}명인 시간 비율"
        print(f"{label:>17} {mm1[2][k]:>10.4f} {(1 - rho) * rho**k:>9.4f} {dm1[2][k]:>10.4f}")
    print()


def check_sampling(rng):
    print("[7] 주기 10 중 2 동안만 1 인 신호의 시간 평균(참값 0.2000)을 표본으로 추정")

    def signal(t):
        return 1.0 if (t % 10.0) < 2.0 else 0.0

    samples = 20_000
    rows = []
    for label, period, phase in (("주기 10, 시작 1", 10.0, 1.0), ("주기 10, 시작 5", 10.0, 5.0), ("주기 5,  시작 1", 5.0, 1.0)):
        value = sum(signal(phase + period * i) for i in range(samples)) / samples
        rows.append((label, value))
    t = 0.0
    total = 0.0
    for _ in range(samples):
        t += exponential(rng, 1.0 / 10.0)
        total += signal(t)
    rows.append(("포아송, 평균 간격 10", total / samples))
    for label, value in rows:
        print(f"    {label:<18} 추정값 {value:.4f}")
    print()


def main():
    rng = random.Random(SEED)
    print(f"환경: Python {platform.python_version()}, 표준 라이브러리만 사용, 난수 시드 {SEED}")
    print()
    epochs = arrival_epochs(rng, RATE, HORIZON)
    counts = check_counts(epochs)
    gaps = check_intervals(epochs, counts)
    check_memoryless(gaps, rng)
    check_erlang(gaps)
    check_merge_split(rng)
    check_queue(rng)
    check_sampling(rng)


if __name__ == "__main__":
    main()
