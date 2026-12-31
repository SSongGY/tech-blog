"""성능 테스트 유형 5가지의 부하 모양을 같은 시스템 모형에 넣어 본다.

실제 서버에 부하를 건 것이 아니다. 1초 단위로 도착·처리·대기열을 세는 계산이다.
"""

from __future__ import annotations

import math
import random
import sys
from dataclasses import dataclass, field

from dbshow import print_rows

SEED = 20261231

WORKERS = 100            # 작업자 하나가 1초에 요청 1건을 처리한다
LEAK_EVERY = 50_000      # 이만큼 처리할 때마다 작업자 하나가 반환되지 않는다
QUEUE_LIMIT = 2_000      # 대기열이 이 길이를 넘으면 새 요청을 거절한다
BASE_RESPONSE = 0.05     # 대기가 없을 때의 응답 시간(초)

SLO_P95 = 1.0            # 합격 기준: 95 백분위 응답 시간 1초 이하
SLO_ERROR = 0.001        # 합격 기준: 거절 비율 0.1% 이하


def poisson(rng: random.Random, mean: float) -> int:
    """Knuth 방식. 표준 라이브러리에 포아송 표본 함수가 없어서 직접 뽑는다."""
    limit = math.exp(-mean)
    count = 0
    product = rng.random()
    while product > limit:
        count += 1
        product *= rng.random()
    return count


@dataclass
class Window:
    """구간 하나의 측정값."""

    arrived: int = 0
    rejected: int = 0
    processed: int = 0
    seconds: int = 0
    samples: list[tuple[float, int]] = field(default_factory=list)

    def percentile(self, ratio: float) -> float:
        total = sum(count for _, count in self.samples)
        if total == 0:
            return 0.0
        threshold = total * ratio
        seen = 0
        for response, count in sorted(self.samples):
            seen += count
            if seen >= threshold:
                return response
        return self.samples[-1][0]

    def mean(self) -> float:
        total = sum(count for _, count in self.samples)
        if total == 0:
            return 0.0
        return sum(response * count for response, count in self.samples) / total

    def maximum(self) -> float:
        return max((response for response, _ in self.samples), default=0.0)

    def error_rate(self) -> float:
        return self.rejected / self.arrived if self.arrived else 0.0

    def throughput(self) -> float:
        return self.processed / self.seconds if self.seconds else 0.0

    def passed(self) -> bool:
        return self.percentile(0.95) <= SLO_P95 and self.error_rate() <= SLO_ERROR


class System:
    def __init__(self, rng: random.Random) -> None:
        self.rng = rng
        self.backlog = 0
        self.total_processed = 0

    @property
    def live_workers(self) -> int:
        return max(1, WORKERS - self.total_processed // LEAK_EVERY)

    def run(self, rate: float, seconds: int) -> Window:
        """rate(초당 요청)로 seconds 초 동안 부하를 건다."""
        window = Window(seconds=seconds)
        for _ in range(seconds):
            capacity = self.live_workers
            arrivals = poisson(self.rng, rate)
            admitted = min(arrivals, QUEUE_LIMIT - self.backlog)
            window.arrived += arrivals
            window.rejected += arrivals - admitted
            if admitted:
                # 앞 초에서 넘어온 대기열을 다 비워야 이번 요청 차례가 온다
                response = BASE_RESPONSE + self.backlog / capacity
                window.samples.append((response, admitted))
            self.backlog += admitted
            processed = min(self.backlog, capacity)
            self.backlog -= processed
            self.total_processed += processed
            window.processed += processed
        return window

    def seconds_to_drain(self, rate: float, limit: int = 3_600) -> int:
        """부하를 rate 로 낮춘 뒤 대기열이 0이 될 때까지 걸린 초."""
        for elapsed in range(1, limit + 1):
            self.run(rate, 1)
            if self.backlog == 0:
                return elapsed
        return limit


def verdict(window: Window) -> str:
    return "합격" if window.passed() else "불합격"


def pct(value: float) -> str:
    return f"{value * 100:.2f}%"


def load_test() -> None:
    system = System(random.Random(SEED + 1))
    rows = []
    for name, rate in (("한산", 20), ("평상", 50), ("최대 예상", 70)):
        window = system.run(rate, 600)
        rows.append((name, rate, f"{window.throughput():.1f}",
                     f"{window.percentile(0.95):.2f}", pct(window.error_rate()), verdict(window)))
    print_rows(["수준", "초당 요청", "초당 처리", "p95(초)", "거절", "판정"], rows,
               label="1 부하 테스트 - 예상 범위 안의 세 수준, 10분씩")


def stress_test() -> None:
    system = System(random.Random(SEED + 2))
    rows = []
    for rate in (80, 100, 120, 140, 160):
        window = system.run(rate, 300)
        rows.append((rate, f"{window.throughput():.1f}", f"{window.percentile(0.95):.2f}",
                     pct(window.error_rate()), system.backlog))
    print_rows(["초당 요청", "초당 처리", "p95(초)", "거절", "끝날 때 대기열"], rows,
               label="2 스트레스 테스트 - 한계를 넘겨 5분씩 계단으로 올린다")
    drained = system.seconds_to_drain(50)
    after = system.run(50, 300)
    print_rows(["부하를 낮춘 뒤", "값"],
               [("대기열이 비기까지(초)", drained),
                ("그 뒤 5분의 p95(초)", f"{after.percentile(0.95):.2f}"),
                ("그 뒤 5분의 거절", pct(after.error_rate()))],
               label="2-1 초당 50으로 낮춘 뒤 회복하는가")


def spike_test() -> None:
    system = System(random.Random(SEED + 3))
    before = system.run(40, 300)
    during = system.run(250, 60)
    backlog_at_end = system.backlog
    drained = system.seconds_to_drain(40)
    after = system.run(40, 300)
    rows = []
    for name, rate, window in (("급증 전 5분", 40, before), ("급증 60초", 250, during),
                               ("회복 뒤 5분", 40, after)):
        rows.append((name, rate, f"{window.percentile(0.95):.2f}",
                     f"{window.maximum():.2f}", pct(window.error_rate())))
    print_rows(["구간", "초당 요청", "p95(초)", "최대(초)", "거절"], rows,
               label="3 스파이크 테스트 - 초당 40에서 250으로 60초 동안 뛴다")
    whole = Window()
    for window in (before, during, after):
        whole.samples.extend(window.samples)
    print_rows(["항목", "값"],
               [("급증이 끝난 순간의 대기열", backlog_at_end),
                ("대기열이 비기까지(초)", drained),
                ("세 구간 전체의 평균 응답(초)", f"{whole.mean():.2f}"),
                ("세 구간 전체의 최대 응답(초)", f"{whole.maximum():.2f}")],
               label="3-1 정상 상태로 돌아오는가, 평균은 무엇을 가리는가")


def endurance_test() -> None:
    system = System(random.Random(SEED + 4))
    rows = []
    for hour in range(1, 9):
        window = system.run(70, 3_600)
        rows.append((hour, system.live_workers, f"{window.throughput():.1f}",
                     f"{window.percentile(0.95):.2f}", pct(window.error_rate()), verdict(window)))
    print_rows(["시간째", "남은 작업자", "초당 처리", "p95(초)", "거절", "판정"], rows,
               label="4 내구성 테스트 - 최대 예상 부하 초당 70을 8시간 유지한다")


def capacity_test() -> None:
    rows = []
    supported = 0
    still_passing = True
    for rate in range(60, 105, 5):
        # 수준마다 새로 띄운 시스템에 건다. 앞 수준의 대기열이 넘어오면 값이 섞인다
        system = System(random.Random(SEED + 500 + rate))
        system.run(rate, 60)
        window = system.run(rate, 600)
        # 한 번 떨어진 뒤 더 높은 수준이 우연히 붙어도 용량으로 치지 않는다
        still_passing = still_passing and window.passed()
        if still_passing:
            supported = rate
        rows.append((rate, f"{window.throughput():.1f}", f"{window.percentile(0.95):.2f}",
                     f"{window.maximum():.2f}", pct(window.error_rate()), verdict(window)))
    print_rows(["초당 요청", "초당 처리", "p95(초)", "최대(초)", "거절", "판정"], rows,
               label="5 용량 테스트 - 기준을 지키는 가장 높은 부하를 찾는다")
    print(f"  기준을 지킨 가장 높은 부하: 초당 {supported}")
    print()


def main() -> None:
    print(f"Python {sys.version.split()[0]}  SEED={SEED}")
    print(f"작업자 {WORKERS}, 요청 {LEAK_EVERY:,}건마다 작업자 1 누수, 대기열 한도 {QUEUE_LIMIT:,}")
    print(f"합격 기준: p95 {SLO_P95}초 이하, 거절 {SLO_ERROR * 100:.1f}% 이하")
    print()
    load_test()
    stress_test()
    spike_test()
    endurance_test()
    capacity_test()


if __name__ == "__main__":
    main()
