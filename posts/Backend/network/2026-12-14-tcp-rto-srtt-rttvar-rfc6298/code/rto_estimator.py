"""TCP 재전송 타임아웃(RTO) 계산 — RFC 6298 의 규칙을 그대로 옮겨 RTT 표본열에 돌린다.

네트워크는 쓰지 않는다. RTT 표본을 시드 고정 난수로 만들고, 표본이 그 시점의 RTO 보다
길면 "손실이 없는데 타이머가 먼저 울린 것"(헛 재전송)으로 센다.

1) RTT 가 일정할 때 RTTVAR 가 줄어드는 과정과 max(G, K*RTTVAR) 의 G
2) 지터와 드문 지연 급증이 섞인 표본열 — 계산 방식별 헛 재전송 횟수와 평균 RTO
3) RTT 가 0.1초에서 1.5초로 뛸 때 — Karn 알고리즘과 백오프 유지 여부
4) 연속 손실 시 지수 백오프 — n 번째 재전송까지 걸리는 시간
"""
import random
import statistics

INITIAL_RTO = 1.0      # (2.1) 첫 측정 전 RTO
MAX_RTO = 60.0         # (2.5) 상한을 두려면 60초 이상


class Rfc6298Estimator:
    """RFC 6298 2절. min_rto 를 None 으로 주면 (2.4)의 1초 올림을 끈다."""

    ALPHA = 1 / 8
    BETA = 1 / 4
    K = 4

    def __init__(self, granularity: float = 0.001, min_rto: float | None = 1.0) -> None:
        self.granularity = granularity
        self.min_rto = min_rto
        self.srtt = None
        self.rttvar = None

    def update(self, sample: float) -> None:
        if self.srtt is None:
            # (2.2) 첫 측정
            self.srtt = sample
            self.rttvar = sample / 2
        else:
            # (2.3) RTTVAR 를 먼저, 갱신 전 SRTT 로 계산한다
            self.rttvar = (1 - self.BETA) * self.rttvar + self.BETA * abs(self.srtt - sample)
            self.srtt = (1 - self.ALPHA) * self.srtt + self.ALPHA * sample

    def rto(self) -> float:
        if self.srtt is None:
            return INITIAL_RTO
        value = self.srtt + max(self.granularity, self.K * self.rttvar)
        if self.min_rto is not None:
            value = max(value, self.min_rto)
        return min(value, MAX_RTO)


class Rfc793Estimator:
    """RFC 793 3.7절의 예시 절차 — SRTT 의 배수. 편차 항이 없다."""

    def __init__(self, alpha: float = 0.9, beta: float = 2.0, lbound: float = 1.0) -> None:
        self.alpha = alpha
        self.beta = beta
        self.lbound = lbound
        self.srtt = None

    def update(self, sample: float) -> None:
        if self.srtt is None:
            self.srtt = sample
        else:
            self.srtt = self.alpha * self.srtt + (1 - self.alpha) * sample

    def rto(self) -> float:
        if self.srtt is None:
            return INITIAL_RTO
        return min(MAX_RTO, max(self.lbound, self.beta * self.srtt))


class FixedTimeout:
    def __init__(self, seconds: float) -> None:
        self.seconds = seconds

    def update(self, sample: float) -> None:
        pass

    def rto(self) -> float:
        return self.seconds


def run_segments(samples: list, estimator, karn: bool = True, keep_backoff: bool = True) -> dict:
    """세그먼트마다 ACK 가 sample 초 뒤에 온다. 손실은 없다.

    karn=True          재전송된 세그먼트에서는 RTT 표본을 뽑지 않는다 (3절)
    karn=False         마지막 재전송 시각부터 ACK 까지를 표본으로 쓴다 (모호한 측정)
    keep_backoff=True  (5.5)로 두 배 한 RTO 를 다음 유효 표본이 나올 때까지 유지한다
    """
    current_rto = estimator.rto()
    spurious_segments = 0
    retransmissions = 0
    used_rtos = []
    trace = []
    for sample in samples:
        used_rtos.append(current_rto)
        if sample <= current_rto:
            estimator.update(sample)
            trace.append((sample, current_rto, 0, "유효"))
            current_rto = estimator.rto()
            continue
        # 타이머가 ACK 보다 먼저 울렸다 — 울릴 때마다 재전송하고 RTO 를 두 배로 (5.4~5.6)
        spurious_segments += 1
        timer = current_rto
        last_retransmit_at = 0.0
        expiries = 0
        while last_retransmit_at + timer < sample:
            last_retransmit_at += timer
            timer = min(timer * 2, MAX_RTO)
            expiries += 1
        retransmissions += expiries
        if karn:
            trace.append((sample, current_rto, expiries, "버림"))
            current_rto = timer if keep_backoff else estimator.rto()
        else:
            ambiguous = sample - last_retransmit_at
            estimator.update(ambiguous)
            trace.append((sample, current_rto, expiries, f"{ambiguous:.3f}"))
            current_rto = estimator.rto()
    return {
        "spurious": spurious_segments,
        "retransmissions": retransmissions,
        "mean_rto": statistics.fmean(used_rtos),
        "median_rto": statistics.median(used_rtos),
        "trace": trace,
    }


def jittery_samples(count: int, seed: int) -> list:
    """중앙값 100ms 로그정규 지터에, 1% 확률로 3~8배 지연 급증을 섞는다."""
    rng = random.Random(seed)
    samples = []
    for _ in range(count):
        rtt = rng.lognormvariate(-2.302585, 0.25)   # exp(-2.302585) = 0.1초
        if rng.random() < 0.01:
            rtt *= rng.uniform(3, 8)
        samples.append(rtt)
    return samples


def main() -> None:
    print("[1] RTT 가 0.100초로 일정할 때 — SRTT, RTTVAR, 하한을 끈 RTO")
    fine = Rfc6298Estimator(granularity=0.001, min_rto=None)
    coarse = Rfc6298Estimator(granularity=0.100, min_rto=None)
    floored = Rfc6298Estimator(granularity=0.001, min_rto=1.0)
    print(f"    {'표본':>4} {'SRTT':>7} {'RTTVAR':>8} {'4*RTTVAR':>9} "
          f"{'RTO(G=1ms)':>11} {'RTO(G=100ms)':>13} {'RTO(1초 하한)':>13}")
    for index in range(1, 31):
        for estimator in (fine, coarse, floored):
            estimator.update(0.100)
        if index in (1, 2, 3, 5, 10, 15, 20, 30):
            print(f"    {index:>4} {fine.srtt:>7.3f} {fine.rttvar:>8.5f} {4 * fine.rttvar:>9.5f} "
                  f"{fine.rto():>11.4f} {coarse.rto():>13.4f} {floored.rto():>13.4f}")
    print()

    samples = jittery_samples(5000, seed=20261214)
    ordered = sorted(samples)
    print("[2] 지터 표본 5,000개 (손실 없음) — 계산 방식별 헛 재전송")
    print(f"    표본 분포: 중앙값 {statistics.median(samples):.3f}초, "
          f"p99 {ordered[int(len(ordered) * 0.99)]:.3f}초, 최대 {ordered[-1]:.3f}초")
    candidates = [
        ("고정 0.2초", lambda: FixedTimeout(0.2)),
        ("고정 1초", lambda: FixedTimeout(1.0)),
        ("RFC 793 (BETA=2, 하한 없음)", lambda: Rfc793Estimator(lbound=0.0)),
        ("RFC 793 (BETA=2, LBOUND 1초)", lambda: Rfc793Estimator(lbound=1.0)),
        ("RFC 6298 (하한 없음)", lambda: Rfc6298Estimator(min_rto=None)),
        ("RFC 6298 (하한 0.2초)", lambda: Rfc6298Estimator(min_rto=0.2)),
        ("RFC 6298 (하한 1초)", lambda: Rfc6298Estimator(min_rto=1.0)),
    ]
    print(f"    {'방식':<30} {'헛 재전송 세그먼트':>10} {'재전송 횟수':>8} {'평균 RTO':>9} {'중앙 RTO':>9}")
    for label, factory in candidates:
        result = run_segments(samples, factory())
        print(f"    {label:<30} {result['spurious']:>14} {result['retransmissions']:>11} "
              f"{result['mean_rto']:>9.3f} {result['median_rto']:>9.3f}")
    print()

    print("[3] RTT 가 0.1초(20개)에서 1.5초(200개)로 뛸 때 — RFC 6298, 하한 1초")
    jump = [0.1] * 20 + [1.5] * 200
    variants = [
        ("Karn + 백오프 유지 (RFC 6298)", True, True),
        ("Karn, 백오프는 버림", True, False),
        ("Karn 없음 (마지막 재전송부터 측정)", False, False),
    ]
    print(f"    {'타이머 관리':<34} {'헛 재전송 세그먼트':>10} {'재전송 횟수':>8} {'마지막 SRTT':>10}")
    traces = {}
    for label, karn, keep_backoff in variants:
        estimator = Rfc6298Estimator(min_rto=1.0)
        result = run_segments(jump, estimator, karn=karn, keep_backoff=keep_backoff)
        traces[label] = result["trace"]
        print(f"    {label:<34} {result['spurious']:>14} {result['retransmissions']:>11} "
              f"{estimator.srtt:>10.3f}")
    print()
    for label, _karn, _keep in (variants[0], variants[2]):
        print(f"[3-1] 뛴 직후 6개 세그먼트 — {label}")
        print(f"    {'RTT':>5} {'그때 RTO':>9} {'타이머 만료':>8}  표본")
        for sample, used_rto, expiries, note in traces[label][20:26]:
            print(f"    {sample:>5.1f} {used_rto:>9.3f} {expiries:>11}  {note}")
        print()

    print("[4] ACK 가 계속 안 올 때 — (5.5) RTO 를 두 배로, (2.5) 상한 60초")
    timer = 1.0
    elapsed = 0.0
    print(f"    {'재전송':>4} {'기다린 RTO':>9} {'첫 전송부터 누적':>12}")
    for attempt in range(1, 11):
        elapsed += timer
        print(f"    {attempt:>6} {timer:>10.0f} {elapsed:>16.0f}")
        timer = min(timer * 2, MAX_RTO)


if __name__ == "__main__":
    main()
