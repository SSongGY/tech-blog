"""φ 누적 장애 감지기(Hayashibara 외 2004)를 가짜 시계로 돌려 고정 타임아웃과 비교한다.

1) 정규 분포 CDF — 정확한 값(erfc) 대 Akka 의 로지스틱 근사
2) φ 임계값 Φ 를 '같은 효과의 타임아웃'으로 되돌리기 — 평균·표준편차가 다른 두 망에서
3) 세 가지 망(조용함 / 조용하지만 가끔 1개 유실 / 지터 큼 + 유실)에서
   감지기별 오판(살아 있는데 의심한 횟수)과 장애 감지 시간
4) 하트비트 1개 유실 직후 φ 가 얼마나 치솟는가 — 허용 정지(acceptable pause)의 효과

시간 단위는 밀리초. 난수는 시드를 고정한다(random.Random(20041)).
"""
import functools
import math
import random
from collections import deque

HEARTBEAT_MS = 100.0
WINDOW = 1000          # 논문 실험의 창 크기(1,000 표본)
HEARTBEATS = 20_000    # 약 33분
BASE_DELAY_MS = 20.0


def normal_cdf(x: float, mean: float, std: float) -> float:
    return 0.5 * math.erfc(-(x - mean) / (std * math.sqrt(2.0)))


def akka_cdf(x: float, mean: float, std: float) -> float:
    """Akka PhiAccrualFailureDetector 의 로지스틱 근사."""
    y = (x - mean) / std
    return 1.0 / (1.0 + math.exp(-y * (1.5976 + 0.070566 * y * y)))


def upper_tail(x: float, mean: float, std: float) -> float:
    """P_later = 1 - F(x). 1 - cdf 로 빼면 꼬리에서 자릿수가 사라지므로 erfc 로 바로 구한다."""
    return 0.5 * math.erfc((x - mean) / (std * math.sqrt(2.0)))


@functools.lru_cache(maxsize=None)
def z_for_phi(phi: float) -> float:
    """P(Z > z) = 10^-phi 가 되는 z 를 이분법으로 찾는다(표준 정규)."""
    target = 10.0 ** -phi
    low, high = -10.0, 40.0
    for _ in range(200):
        mid = (low + high) / 2
        if 0.5 * math.erfc(mid / math.sqrt(2.0)) > target:
            low = mid
        else:
            high = mid
    return (low + high) / 2


class IntervalWindow:
    """최근 WINDOW 개의 도착 간격과 그 합·제곱합(논문 IV-B-1 의 방식)."""

    def __init__(self) -> None:
        self.samples = deque()
        self.total = 0.0
        self.square_total = 0.0

    def add(self, interval: float) -> None:
        self.samples.append(interval)
        self.total += interval
        self.square_total += interval * interval
        if len(self.samples) > WINDOW:
            old = self.samples.popleft()
            self.total -= old
            self.square_total -= old * old

    def mean(self) -> float:
        return self.total / len(self.samples)

    def std(self) -> float:
        n = len(self.samples)
        return math.sqrt(max(0.0, self.square_total / n - self.mean() ** 2))


def equivalent_timeout(kind: str, window: IntervalWindow, param: float, pause: float = 0.0) -> float:
    """감지기가 '의심'으로 넘어가는 경과 시간(마지막 도착 이후). φ 는 경과 시간에 대해 단조 증가한다."""
    if kind == "fixed":
        return param
    if kind == "phi":
        return window.mean() + pause + z_for_phi(param) * window.std()
    if kind == "exp":
        # Cassandra: PHI_FACTOR * t / mean > 임계값  →  t > 임계값 * ln(10) * mean
        return param * math.log(10.0) * window.mean()
    raise ValueError(kind)


def heartbeat_arrivals(rng: random.Random, jitter_ms: float, loss: float) -> list:
    arrivals = []
    last = 0.0
    for i in range(HEARTBEATS):
        if rng.random() < loss:
            continue
        sent = i * HEARTBEAT_MS
        arrival = max(last + 0.1, sent + BASE_DELAY_MS + rng.gauss(0.0, jitter_ms))
        arrivals.append((sent, arrival))
        last = arrival
    return arrivals


DETECTORS = [
    ("고정 150ms", "fixed", 150.0, 0.0),
    ("고정 250ms", "fixed", 250.0, 0.0),
    ("고정 500ms", "fixed", 500.0, 0.0),
    ("φ Φ=1", "phi", 1.0, 0.0),
    ("φ Φ=3", "phi", 3.0, 0.0),
    ("φ Φ=8", "phi", 8.0, 0.0),
    ("φ Φ=8 + 정지 200ms", "phi", 8.0, 200.0),
    ("지수(Cassandra) Φ=8", "exp", 8.0, 0.0),
]


def evaluate(arrivals: list) -> list:
    """창이 찬 뒤부터 매 간격마다 '그 간격이 끝나기 전에 의심했는가'를 센다."""
    window = IntervalWindow()
    mistakes = {name: 0 for name, *_ in DETECTORS}
    judged = 0
    for (_, prev), (_, cur) in zip(arrivals, arrivals[1:]):
        if len(window.samples) >= WINDOW:
            judged += 1
            gap = cur - prev
            for name, kind, param, pause in DETECTORS:
                if gap > equivalent_timeout(kind, window, param, pause):
                    mistakes[name] += 1
        window.add(cur - prev)
    # 마지막 하트비트를 보낸 직후 프로세스가 죽었다고 본다(논문 실험 2의 최악 가정)
    crash_at, last_arrival = arrivals[-1]
    rows = []
    for name, kind, param, pause in DETECTORS:
        timeout = equivalent_timeout(kind, window, param, pause)
        rows.append((name, mistakes[name], judged, timeout, last_arrival + timeout - crash_at))
    return rows, window


def main() -> None:
    print("== 1. 정규 CDF — 정확한 값 대 Akka 로지스틱 근사 (평균 0, 표준편차 1) ==")
    for y in (0.0, 1.0, 2.0, 3.0, 3.16, 4.0):
        exact = normal_cdf(y, 0.0, 1.0)
        approx = akka_cdf(y, 0.0, 1.0)
        print(f"    y={y:4.2f}  정확 {exact:.6f}  근사 {approx:.6f}  차이 {abs(exact - approx):.6f}")
    worst = max((abs(normal_cdf(y / 1000, 0.0, 1.0) - akka_cdf(y / 1000, 0.0, 1.0)), y / 1000)
                for y in range(0, 8001))
    print(f"    y 를 0~8 에서 0.001 간격으로 훑은 최대 차이: {worst[0]:.6f} (y={worst[1]:.3f})")
    print()

    print("== 2. Φ 를 같은 효과의 타임아웃으로 — 타임아웃 = 평균 + z(Φ) x 표준편차 ==")
    for phi in (1, 2, 3, 8, 12):
        print(f"    Φ={phi:2d}  P_later = 10^-{phi}  z = {z_for_phi(phi):.3f}  "
              f"평균 100·표준편차 2 -> {100 + z_for_phi(phi) * 2:6.1f}ms   "
              f"평균 100·표준편차 30 -> {100 + z_for_phi(phi) * 30:6.1f}ms")
    print()

    scenarios = [
        ("A. 조용한 망 (지터 2ms, 유실 0)", 2.0, 0.0),
        ("B. 조용하지만 1% 유실 (지터 2ms)", 2.0, 0.01),
        ("C. 지터 큰 망 (지터 30ms, 유실 1%)", 30.0, 0.01),
    ]
    for label, jitter, loss in scenarios:
        rng = random.Random(20041)
        arrivals = heartbeat_arrivals(rng, jitter, loss)
        rows, window = evaluate(arrivals)
        print(f"== 3. {label} — 받은 하트비트 {len(arrivals):,}개 ==")
        print(f"    마지막 창: 평균 간격 {window.mean():.1f}ms, 표준편차 {window.std():.1f}ms")
        for name, mistakes, judged, timeout, detect in rows:
            print(f"    {name:<20} 오판 {mistakes:5d} / {judged:,}간격   "
                  f"의심 시작 {timeout:7.1f}ms   감지 시간 {detect:7.1f}ms")
        print()

    print("== 4. 조용한 망에서 하트비트 1개가 빠진 순간 — 경과 시간별 φ ==")
    window = IntervalWindow()
    rng = random.Random(20041)
    for _ in range(WINDOW):
        window.add(HEARTBEAT_MS + rng.gauss(0.0, 2.0))
    mean, std = window.mean(), window.std()
    print(f"    창: 평균 {mean:.1f}ms, 표준편차 {std:.2f}ms")
    for elapsed in (100, 105, 110, 115, 120, 150, 200):
        later = upper_tail(elapsed, mean, std)
        later_pause = upper_tail(elapsed, mean + 200.0, std)
        phi = f"{-math.log10(later):10.2f}" if later > 0 else "    무한대 (P_later 가 double 범위 밖)"
        phi_pause = -math.log10(later_pause) + 0.0  # -0.0 을 0.0 으로
        print(f"    경과 {elapsed:3d}ms  φ = {phi}   / 허용 정지 200ms 를 평균에 더하면 φ = {phi_pause:.2f}")


if __name__ == "__main__":
    main()
