"""Twitter Snowflake(snowflake-2010 태그)의 IdWorker.nextId 를 파이썬으로 그대로 옮겨 돌린다.

실제 시계 대신 가짜 시계를 써서 결과가 매번 같다.

1) 비트 배치 — ID 하나를 시각·데이터센터·작업자·순번으로 쪼갠다
2) 41비트 시각이 다 차는 날, Discord 배치(2015 기준)와 비교
3) 1ms 안에 5,000개 요청 — 4,096개에서 순번이 다 차고 다음 ms 를 기다린다
4) 시계가 5ms 거꾸로 가면 — 예외로 거부한다
5) 작업자 ID 가 겹치면 — 같은 ID 가 나온다
6) 두 서버 시계가 3ms 어긋나면 — ID 순서와 실제 생성 순서가 얼마나 어긋나나
7) 한산할 때는 순번이 늘 0 — ID % 2^k 로 샤딩하면 한쪽에 몰린다
8) 2^53 을 넘는 정수 — 배정밀도 실수로 읽으면 끝자리가 바뀐다
"""
import threading
from datetime import datetime, timedelta, timezone

TWEPOCH = 1288834974657           # IdWorker.scala 의 twepoch (밀리초)
DISCORD_EPOCH = 1420070400000     # Discord 문서의 기준 시각 (2015-01-01)
WORKER_ID_BITS = 5
DATACENTER_ID_BITS = 5
SEQUENCE_BITS = 12
WORKER_ID_SHIFT = SEQUENCE_BITS
DATACENTER_ID_SHIFT = SEQUENCE_BITS + WORKER_ID_BITS
TIMESTAMP_LEFT_SHIFT = SEQUENCE_BITS + WORKER_ID_BITS + DATACENTER_ID_BITS
SEQUENCE_MASK = -1 ^ (-1 << SEQUENCE_BITS)
TIMESTAMP_BITS = 63 - TIMESTAMP_LEFT_SHIFT   # 부호 비트를 뺀 나머지


class InvalidSystemClock(Exception):
    pass


class FakeClock:
    """now_ms() 를 spin_reads 번 읽을 때마다 1ms 흐른다. 기다리는 동안 몇 번 읽었는지 센다."""

    def __init__(self, start_ms: int, spin_reads: int = 1_000_000) -> None:
        self.current_ms = start_ms
        self.spin_reads = spin_reads
        self.reads_since_tick = 0
        self.total_reads = 0

    def now_ms(self) -> int:
        self.total_reads += 1
        self.reads_since_tick += 1
        if self.reads_since_tick > self.spin_reads:
            self.current_ms += 1
            self.reads_since_tick = 0
        return self.current_ms

    def set(self, value_ms: int) -> None:
        self.current_ms = value_ms
        self.reads_since_tick = 0


class IdWorker:
    def __init__(self, worker_id: int, datacenter_id: int, clock: FakeClock) -> None:
        self.worker_id = worker_id
        self.datacenter_id = datacenter_id
        self.clock = clock
        self.sequence = 0
        self.last_timestamp = -1
        self._lock = threading.Lock()   # 원본의 synchronized

    def next_id(self) -> int:
        with self._lock:
            timestamp = self.clock.now_ms()
            if timestamp < self.last_timestamp:
                raise InvalidSystemClock(
                    "Clock moved backwards.  Refusing to generate id for "
                    f"{self.last_timestamp - timestamp} milliseconds")
            if self.last_timestamp == timestamp:
                self.sequence = (self.sequence + 1) & SEQUENCE_MASK
                if self.sequence == 0:
                    timestamp = self._til_next_millis(self.last_timestamp)
            else:
                self.sequence = 0
            self.last_timestamp = timestamp
            return (((timestamp - TWEPOCH) << TIMESTAMP_LEFT_SHIFT)
                    | (self.datacenter_id << DATACENTER_ID_SHIFT)
                    | (self.worker_id << WORKER_ID_SHIFT)
                    | self.sequence)

    def _til_next_millis(self, last_timestamp: int) -> int:
        timestamp = self.clock.now_ms()
        while timestamp <= last_timestamp:
            timestamp = self.clock.now_ms()
        return timestamp


def split_id(snowflake: int) -> dict[str, int]:
    return {
        "timestamp": (snowflake >> TIMESTAMP_LEFT_SHIFT) + TWEPOCH,
        "datacenter": (snowflake >> DATACENTER_ID_SHIFT) & ((1 << DATACENTER_ID_BITS) - 1),
        "worker": (snowflake >> WORKER_ID_SHIFT) & ((1 << WORKER_ID_BITS) - 1),
        "sequence": snowflake & SEQUENCE_MASK,
    }


def utc(ms: int) -> str:
    moment = datetime(1970, 1, 1, tzinfo=timezone.utc) + timedelta(milliseconds=ms)
    return moment.strftime("%Y-%m-%d %H:%M:%S.") + f"{moment.microsecond // 1000:03d} UTC"


# 2026-12-08 10:00:00 UTC
START_MS = int(datetime(2026, 12, 8, 10, 0, tzinfo=timezone.utc).timestamp() * 1000)


def show_layout() -> None:
    clock = FakeClock(START_MS)
    worker = IdWorker(worker_id=7, datacenter_id=3, clock=clock)
    worker.next_id()
    snowflake = worker.next_id()           # 같은 ms 두 번째라 순번 1
    bits = format(snowflake, "064b")
    print("[1] 비트 배치 — 데이터센터 3, 작업자 7, 같은 ms 의 두 번째 ID")
    print(f"    ID (10진) {snowflake}")
    print(f"    부호|시각 {TIMESTAMP_BITS}비트|DC 5|작업자 5|순번 12")
    print(f"    {bits[0]}|{bits[1:42]}|{bits[42:47]}|{bits[47:52]}|{bits[52:]}")
    parts = split_id(snowflake)
    print(f"    쪼개기 {parts}")
    print(f"    시각 = {utc(parts['timestamp'])}")
    print(f"    비트 폭 합계 {TIMESTAMP_BITS}+{DATACENTER_ID_BITS}+{WORKER_ID_BITS}"
          f"+{SEQUENCE_BITS} = {TIMESTAMP_BITS + DATACENTER_ID_BITS + WORKER_ID_BITS + SEQUENCE_BITS}")
    print(f"    시프트 순번 {WORKER_ID_SHIFT} / DC {DATACENTER_ID_SHIFT} / 시각 {TIMESTAMP_LEFT_SHIFT}")
    print()


def show_lifetime() -> None:
    span_ms = 1 << TIMESTAMP_BITS
    years = span_ms / 1000 / 86400 / 365.25
    print("[2] 시각 칸이 다 차는 때 (부호 있는 64비트 정수 안에 머무는 한계)")
    print(f"    2^{TIMESTAMP_BITS} ms = {span_ms:,} ms ≈ {years:.1f}년")
    print(f"    Twitter 기준 시각 {utc(TWEPOCH)} → 끝 {utc(TWEPOCH + span_ms)}")
    print(f"    Discord 기준 시각 {utc(DISCORD_EPOCH)} → 부호 비트까지 쓰면 2^42 ms,"
          f" 부호 있는 64비트로는 {utc(DISCORD_EPOCH + span_ms)} 에 음수가 된다")
    print()


def show_burst() -> None:
    # 처음 4,096개는 시계가 멈춘 채 같은 ms 안에서 받는다
    clock = FakeClock(START_MS, spin_reads=10**9)
    worker = IdWorker(worker_id=1, datacenter_id=1, clock=clock)
    ids = []
    for _ in range(4096):
        ids.append(worker.next_id())
    clock.spin_reads = 1000
    clock.set(clock.current_ms)            # 지금부터 1,000번 읽으면 1ms 흐른다
    reads_before = clock.total_reads
    ids.append(worker.next_id())           # 4,097번째 — 여기서 다음 ms 를 기다린다
    reads_for_4097 = clock.total_reads - reads_before
    for _ in range(5000 - 4097):
        ids.append(worker.next_id())
    per_ms: dict[int, int] = {}
    for snowflake in ids:
        ms = split_id(snowflake)["timestamp"]
        per_ms[ms] = per_ms.get(ms, 0) + 1
    print("[3] 1ms 안에 5,000개 요청")
    for ms, count in per_ms.items():
        print(f"    {utc(ms)}  {count}개")
    print(f"    4,097번째 요청 하나가 시계를 읽은 횟수(다음 ms 를 기다림): {reads_for_4097:,}"
          f" — 가짜 시계는 1,000번 읽으면 1ms 흐른다")
    print(f"    모두 서로 다름 {len(set(ids)) == len(ids)}, 오름차순 {ids == sorted(ids)}")
    seq_4096 = split_id(ids[4096])
    print(f"    4,097번째 ID 의 순번 {seq_4096['sequence']}, 시각 {utc(seq_4096['timestamp'])}")
    print()


def show_clock_backwards() -> None:
    clock = FakeClock(START_MS)
    worker = IdWorker(worker_id=1, datacenter_id=1, clock=clock)
    worker.next_id()
    clock.set(START_MS + 10)
    worker.next_id()
    clock.set(START_MS + 5)                # NTP 가 시계를 5ms 되돌렸다
    print("[4] 시계가 5ms 거꾸로 가면")
    try:
        worker.next_id()
    except InvalidSystemClock as error:
        print(f"    InvalidSystemClock: {error}")
    clock.set(START_MS + 10)
    same_ms = split_id(worker.next_id())
    print(f"    시계가 마지막 시각(+10ms)으로 돌아오자 다시 발급 — 순번 {same_ms['sequence']}")
    print()


def show_duplicate_worker() -> None:
    clock = FakeClock(START_MS)
    first = IdWorker(worker_id=4, datacenter_id=2, clock=clock)
    second = IdWorker(worker_id=4, datacenter_id=2, clock=clock)   # 설정 실수로 같은 번호
    issued_first, issued_second = [], []
    for step in range(100):
        clock.set(START_MS + step // 10)   # 1ms 에 서버마다 10개씩
        issued_first.append(first.next_id())
        issued_second.append(second.next_id())
    duplicates = set(issued_first) & set(issued_second)
    print("[5] 두 서버가 같은 (DC, 작업자) 번호를 쓰면")
    print(f"    각 100개 발급, 겹친 ID {len(duplicates)}개")
    print()


def show_skew() -> None:
    clock_a = FakeClock(START_MS)
    clock_b = FakeClock(START_MS - 3)      # 서버 B 의 시계가 3ms 늦다
    worker_a = IdWorker(worker_id=1, datacenter_id=1, clock=clock_a)
    worker_b = IdWorker(worker_id=2, datacenter_id=1, clock=clock_b)
    issued = []                            # (실제 생성 순서, ID)
    order = 0
    for real_ms in range(20):
        clock_a.set(START_MS + real_ms)
        clock_b.set(START_MS - 3 + real_ms)
        for worker in (worker_a, worker_b):
            issued.append((order, worker.next_id()))
            order += 1
    by_id = sorted(issued, key=lambda pair: pair[1])
    max_back = max(index - pos for pos, (index, _) in enumerate(by_id))
    inversions = sum(1 for i in range(len(issued)) for j in range(i + 1, len(issued))
                     if issued[i][1] > issued[j][1])
    worst_ms = max(
        (split_id(issued[i][1])["timestamp"] - split_id(issued[j][1])["timestamp"])
        for i in range(len(issued)) for j in range(i + 1, len(issued))
        if issued[i][1] > issued[j][1])
    print("[6] 서버 B 시계가 3ms 늦을 때 — 실제 1ms 마다 A·B 가 하나씩, 20ms 동안 40개")
    print(f"    ID 로 정렬했을 때 순서가 뒤집힌 쌍 {inversions}개 / 전체 {40 * 39 // 2}쌍")
    print(f"    ID 순서상 가장 많이 앞당겨진 거리 {max_back}칸, 뒤집힌 쌍의 ID 속 시각 차 최대 {worst_ms}ms")
    print()


def show_sharding() -> None:
    clock = FakeClock(START_MS)
    worker = IdWorker(worker_id=5, datacenter_id=1, clock=clock)
    shards = [0] * 8
    for step in range(1000):
        clock.set(START_MS + step * 7)     # 7ms 마다 하나 — 같은 ms 에 두 번 오지 않는다
        shards[worker.next_id() % 8] += 1
    busy = [0] * 8
    clock.set(START_MS + 100_000)
    for step in range(1000):
        clock.set(START_MS + 100_000 + step // 4)   # 1ms 에 4개씩
        busy[worker.next_id() % 8] += 1
    print("[7] ID % 8 로 샤드를 고르면")
    print(f"    한산할 때(같은 ms 에 1개) 샤드별 건수 {shards}")
    print(f"    붐빌 때(같은 ms 에 4개)  샤드별 건수 {busy}")
    print()


def show_float_precision() -> None:
    clock = FakeClock(START_MS)
    worker = IdWorker(worker_id=31, datacenter_id=31, clock=clock)
    same_ms_ids = [worker.next_id() for _ in range(6)]   # 같은 ms 에서 순번 0~5
    print("[8] 2^53 을 넘는 ID 를 배정밀도 실수로 읽으면")
    print(f"    2^53 = {2**53}")
    for snowflake in (same_ms_ids[0], same_ms_ids[5]):
        as_double = int(float(snowflake))
        print(f"    순번 {split_id(snowflake)['sequence']}: 원래 {snowflake}"
              f" → float 왕복 {as_double} (차이 {as_double - snowflake})")
    print()


def main() -> None:
    show_layout()
    show_lifetime()
    show_burst()
    show_clock_backwards()
    show_duplicate_worker()
    show_skew()
    show_sharding()
    show_float_precision()


if __name__ == "__main__":
    main()
