"""Raft 리더 선출 — 선거 타임아웃의 무작위 폭에 따라 분할 투표와 리더 부재 시간이 어떻게 바뀌는가.

Raft 논문(확장판) 5.2절의 선출 규칙을 가짜 시계 이벤트 시뮬레이션으로 옮겼다.
- 서버 5대, 과반 3표. 리더(0번)가 하트비트를 한꺼번에 보낸 직후 하트비트 주기 안 임의 시각에 죽는다(9.3절 실험 방식)
- 팔로워는 하트비트를 받은 시각부터 [최소, 최대] 균등 분포에서 뽑은 타임아웃을 기다린다
- 타임아웃이 지나면 임기를 1 올리고 자기에게 투표한 뒤 RequestVote 를 보낸다
- 한 임기에 한 표, 먼저 온 후보에게 준다. 표를 주면 자기 타이머를 다시 건다(그림 2 팔로워 규칙)
- 과반을 받은 순간 리더가 된 것으로 보고, 리더가 죽은 시각부터 그때까지를 리더 부재 시간으로 잰다
논문 실험과 다른 점: 로그 길이 차이(투표 거부)를 넣지 않았고, 메시지 한 방향 지연은 4~8ms 균등 분포로 두었다.
"""
import heapq
import random
import statistics
import sys

SERVERS = 5
MAJORITY = SERVERS // 2 + 1
DELAY_MS = (4.0, 8.0)
GIVE_UP_MS = 10_000.0
SEED = 20261215

RANDOMNESS_CASES = [(150, 150), (150, 151), (150, 155), (150, 175), (150, 200), (150, 300)]
SCALE_CASES = [(12, 24), (25, 50), (50, 100), (100, 200), (150, 300)]
TRIALS = 1000


def run_trial(rng: random.Random, low: float, high: float) -> tuple:
    """한 번 선출을 흉내 낸다. (리더 부재 시간 ms 또는 None, 후보가 나선 임기 수)를 돌려준다."""
    heartbeat_interval = low / 2
    crash_at = rng.uniform(0.0, heartbeat_interval)
    alive = range(1, SERVERS)
    term = {node: 1 for node in alive}
    voted_for = {node: None for node in alive}
    role = {node: "follower" for node in alive}
    votes = {node: 0 for node in alive}
    timer_epoch = {node: 0 for node in alive}
    election_terms = set()
    events = []
    sequence = 0

    def push(when: float, kind: str, node: int, payload: tuple) -> None:
        nonlocal sequence
        sequence += 1
        heapq.heappush(events, (when, sequence, kind, node, payload))

    def reset_timer(node: int, now: float) -> None:
        timer_epoch[node] += 1
        push(now + rng.uniform(low, high), "timeout", node, (timer_epoch[node],))

    def send(now: float, src: int, dst: int, message: tuple) -> None:
        if dst == 0:
            return                                   # 죽은 리더에게 간 메시지는 사라진다
        push(now + rng.uniform(*DELAY_MS), "message", dst, (src,) + message)

    # 시각 0: 리더가 하트비트를 한꺼번에 보낸다. 받은 시각부터 각자 타이머가 돈다
    for node in alive:
        reset_timer(node, rng.uniform(*DELAY_MS))

    while events:
        now, _seq, kind, node, payload = heapq.heappop(events)
        if now - crash_at > GIVE_UP_MS:
            return None, len(election_terms)

        if kind == "timeout":
            if payload[0] != timer_epoch[node] or role[node] == "leader":
                continue                             # 다시 건 타이머가 있으면 옛 타이머는 무시
            term[node] += 1
            role[node] = "candidate"
            voted_for[node] = node
            votes[node] = 1
            election_terms.add(term[node])
            reset_timer(node, now)                   # 후보도 선거마다 타임아웃을 새로 뽑는다
            for peer in range(SERVERS):
                if peer != node:
                    send(now, node, peer, ("request_vote", term[node]))
            continue

        src, message, message_term = payload[0], payload[1], payload[2]
        if message_term > term[node]:                # 더 높은 임기를 보면 팔로워로 돌아간다
            term[node] = message_term
            role[node] = "follower"
            voted_for[node] = None
        if message == "request_vote":
            granted = message_term == term[node] and voted_for[node] in (None, src)
            if granted:
                voted_for[node] = src
                reset_timer(node, now)
            send(now, node, src, ("vote", term[node], granted))
        elif message == "vote":
            granted = payload[3]
            if role[node] == "candidate" and message_term == term[node] and granted:
                votes[node] += 1
                if votes[node] >= MAJORITY:
                    return now - crash_at, len(election_terms)
    return None, len(election_terms)


def percentile(values: list, fraction: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(fraction * len(ordered)))]


def report(title: str, cases: list) -> None:
    print(title)
    print("    타임아웃(ms)  시행  10초 넘김  중앙값(ms)  95%(ms)  최대(ms)  분할 투표 1회 이상  평균 선거 수")
    for low, high in cases:
        rng = random.Random(f"{SEED}-{low}-{high}")
        trials = 100 if low == high else TRIALS
        downtimes, elections, gave_up = [], [], 0
        for _ in range(trials):
            downtime, election_count = run_trial(rng, low, high)
            elections.append(election_count)
            if downtime is None:
                gave_up += 1
            else:
                downtimes.append(downtime)
        split = sum(1 for count in elections if count > 1)
        if downtimes:
            median = f"{statistics.median(downtimes):>10.1f}"
            p95 = f"{percentile(downtimes, 0.95):>7.1f}"
            worst = f"{max(downtimes):>8.1f}"
        else:
            median, p95, worst = f"{'-':>10}", f"{'-':>7}", f"{'-':>8}"
        label = f"{low}-{high}"
        print(f"    {label:>12}  {trials:>4}  {gave_up:>8}  {median}  {p95}  {worst}"
              f"  {split:>8} ({split / trials:6.1%})  {statistics.mean(elections):>10.2f}")
    print()


def first_gap_report(cases: list) -> None:
    """첫 선거에서 가장 먼저 깨는 팔로워와 두 번째로 깨는 팔로워의 시각 차이.

    차이가 RequestVote 한 방향 지연보다 짧으면, 첫 후보의 요청이 닿기 전에 둘째도 후보가 된다.
    """
    print("[3] 첫 타이머와 둘째 타이머의 간격 — 메시지 한 방향 지연(4~8ms)과 견준다")
    print("    타임아웃(ms)  간격 중앙값(ms)  간격 > 4ms  간격 > 8ms")
    for low, high in cases:
        rng = random.Random(f"{SEED}-gap-{low}-{high}")
        gaps = []
        for _ in range(TRIALS):
            expiries = sorted(rng.uniform(*DELAY_MS) + rng.uniform(low, high)
                              for _node in range(1, SERVERS))
            gaps.append(expiries[1] - expiries[0])
        over_min = sum(1 for gap in gaps if gap > DELAY_MS[0]) / len(gaps)
        over_max = sum(1 for gap in gaps if gap > DELAY_MS[1]) / len(gaps)
        label = f"{low}-{high}"
        print(f"    {label:>12}  {statistics.median(gaps):>14.2f}  {over_min:>9.1%}  {over_max:>9.1%}")
    print()


def main() -> None:
    print(f"Python {sys.version.split()[0]} / seed {SEED} / 서버 {SERVERS}대, 과반 {MAJORITY}"
          f" / 한 방향 지연 {DELAY_MS[0]:.0f}~{DELAY_MS[1]:.0f}ms")
    print("하트비트 주기 = 최소 타임아웃의 절반, 리더는 마지막 하트비트 뒤 그 주기 안 임의 시각에 죽는다")
    print()
    report("[1] 무작위 폭을 바꾼다 (논문 그림 16 위쪽과 같은 구간)", RANDOMNESS_CASES)
    report("[2] 최소 타임아웃을 줄인다 (논문 그림 16 아래쪽과 같은 구간)", SCALE_CASES)
    first_gap_report(RANDOMNESS_CASES)


if __name__ == "__main__":
    main()
