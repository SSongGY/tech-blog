"""확장성 해싱(EH)과 선형 해싱(LH)을 같은 키로 돌려 비교한다.

1) 교재 예제 재현 — Ramakrishnan·Gehrke 11장 슬라이드의 EH(20 삽입)와 LH(43·37·29·22·66·34·50 삽입)
2) 고르게 퍼진 해시값 20,000개 — 페이지 수, 공간 이용률, 조회당 읽는 페이지
3) 같은 해시값이 몰릴 때 — 같은 값 40개를 섞어 넣는다
4) LH 분할 기준 — '넘칠 때마다' 대 '적재율 0.8 초과' 대 '적재율 0.9 초과'

해시값은 키 자신(h(k) = k)으로 두고, 고른 분포는 곱셈 해시로 만든다. 난수는 쓰지 않는다.
"""

CAPACITY = 4          # 버킷(주 페이지·오버플로 페이지) 하나에 들어가는 항목 수
MAX_GLOBAL_DEPTH = 16  # EH 디렉터리 상한 — 넘으면 오버플로 페이지로 받는다


def pages_for(count: int) -> int:
    """항목 count 개를 담는 데 필요한 페이지 수(주 페이지 1 + 오버플로)."""
    return max(1, -(-count // CAPACITY))


class ExtendibleHash:
    def __init__(self, global_depth: int = 1) -> None:
        self.global_depth = global_depth
        self.buckets = []           # 각 버킷: {"depth": d, "keys": [...]}
        self.directory = []
        for i in range(2 ** global_depth):
            self.buckets.append({"depth": global_depth, "keys": []})
            self.directory.append(i)
        self.doublings = 0
        self.splits = 0

    def slot(self, hash_value: int) -> int:
        return hash_value & ((1 << self.global_depth) - 1)  # 하위 비트를 쓴다(R&G 슬라이드 방식)

    def insert(self, hash_value: int) -> None:
        while True:
            bucket = self.buckets[self.directory[self.slot(hash_value)]]
            if len(bucket["keys"]) < CAPACITY:
                bucket["keys"].append(hash_value)
                return
            if bucket["depth"] == self.global_depth:
                if self.global_depth == MAX_GLOBAL_DEPTH:
                    bucket["keys"].append(hash_value)   # 더 나눌 비트가 없다 → 오버플로 페이지
                    return
                self.directory = self.directory + self.directory  # 복사해 이어 붙이면 2배
                self.global_depth += 1
                self.doublings += 1
            self._split(self.directory[self.slot(hash_value)])

    def _split(self, bucket_no: int) -> None:
        bucket = self.buckets[bucket_no]
        bit = 1 << bucket["depth"]
        bucket["depth"] += 1
        image = {"depth": bucket["depth"], "keys": [k for k in bucket["keys"] if k & bit]}
        bucket["keys"] = [k for k in bucket["keys"] if not k & bit]
        self.buckets.append(image)
        image_no = len(self.buckets) - 1
        for i in range(len(self.directory)):
            if self.directory[i] == bucket_no and i & bit:
                self.directory[i] = image_no
        self.splits += 1

    def lookup_pages(self, hash_value: int) -> int:
        """디렉터리 1쪽 + 버킷 체인에서 그 키가 나올 때까지 읽은 페이지."""
        keys = self.buckets[self.directory[self.slot(hash_value)]]["keys"]
        return 1 + keys.index(hash_value) // CAPACITY + 1

    def stats(self) -> dict:
        primary = len(self.buckets)
        overflow = sum(pages_for(len(b["keys"])) - 1 for b in self.buckets)
        entries = sum(len(b["keys"]) for b in self.buckets)
        return {"주 페이지": primary, "오버플로": overflow, "디렉터리 칸": len(self.directory),
                "빈 버킷": sum(1 for b in self.buckets if not b["keys"]),
                "이용률": entries / ((primary + overflow) * CAPACITY),
                "최장 체인": max(pages_for(len(b["keys"])) for b in self.buckets)}


class LinearHash:
    def __init__(self, initial_buckets: int = 4, trigger: str = "overflow", load: float = 0.8):
        self.n0 = initial_buckets
        self.level = 0
        self.next = 0
        self.buckets = [[] for _ in range(initial_buckets)]
        self.trigger = trigger
        self.load = load
        self.splits = 0
        self.count = 0

    def address(self, hash_value: int) -> int:
        bucket_no = hash_value % (self.n0 * 2 ** self.level)            # h_Level
        if bucket_no < self.next:
            bucket_no = hash_value % (self.n0 * 2 ** (self.level + 1))  # 이미 나뉜 버킷 → h_Level+1
        return bucket_no

    def insert(self, hash_value: int) -> list:
        bucket = self.buckets[self.address(hash_value)]
        overflowed = len(bucket) % CAPACITY == 0 and len(bucket) > 0  # 주 페이지·마지막 오버플로가 찼다
        bucket.append(hash_value)
        self.count += 1
        events = []
        if self.trigger == "overflow":
            if overflowed:
                events.append(self._split())
        else:
            # 적재율 = 항목 수 / (주 페이지 수 x 용량)
            while self.count / (len(self.buckets) * CAPACITY) > self.load:
                events.append(self._split())
        return events

    def _split(self) -> str:
        old = self.buckets[self.next]
        modulus = self.n0 * 2 ** (self.level + 1)
        self.buckets.append([])
        image_no = len(self.buckets) - 1
        self.buckets[self.next] = [k for k in old if k % modulus == self.next]
        self.buckets[image_no] = [k for k in old if k % modulus != self.next]
        message = f"버킷 {self.next} 분할 → {self.next}·{image_no}"
        self.next += 1
        self.splits += 1
        if self.next == self.n0 * 2 ** self.level:
            self.level += 1
            self.next = 0
            message += f", 라운드 끝: Level {self.level}, Next 0"
        return message

    def lookup_pages(self, hash_value: int) -> int:
        bucket = self.buckets[self.address(hash_value)]
        return bucket.index(hash_value) // CAPACITY + 1

    def stats(self) -> dict:
        primary = len(self.buckets)
        overflow = sum(pages_for(len(b)) - 1 for b in self.buckets)
        entries = sum(len(b) for b in self.buckets)
        return {"주 페이지": primary, "오버플로": overflow, "디렉터리 칸": 0,
                "빈 버킷": sum(1 for b in self.buckets if not b),
                "이용률": entries / ((primary + overflow) * CAPACITY),
                "최장 체인": max(pages_for(len(b)) for b in self.buckets)}


def show_lh(table: LinearHash) -> None:
    for no, keys in enumerate(table.buckets):
        primary, overflow = keys[:CAPACITY], keys[CAPACITY:]
        tail = f"  | 오버플로 {overflow}" if overflow else ""
        print(f"    버킷 {no} ({no:03b}): {primary}{tail}")


def average_lookup(table, keys: list) -> float:
    return sum(table.lookup_pages(k) for k in keys) / len(keys)


def print_stats(label: str, table, keys: list) -> None:
    s = table.stats()
    print(f"    {label:<22} 주 페이지 {s['주 페이지']:6,d}  오버플로 {s['오버플로']:5,d}  "
          f"디렉터리 {s['디렉터리 칸']:6,d}  빈 버킷 {s['빈 버킷']:5,d}  "
          f"이용률 {s['이용률']:.3f}  최장 체인 {s['최장 체인']:2d}  "
          f"조회 평균 {average_lookup(table, keys):.3f}쪽")


def uniform_keys(count: int) -> list:
    # 32비트 곱셈 해시(Knuth 상수)로 0..count-1 을 흩는다
    return [(k * 2654435761) % 2 ** 32 for k in range(count)]


def main() -> None:
    print("== 1. 교재 예제 재현 (R&G 11장, 버킷 용량 4) ==")
    eh = ExtendibleHash(global_depth=2)
    for k in [4, 12, 32, 16, 1, 5, 21, 13, 10, 15, 7, 19]:
        eh.insert(k)
    eh.insert(20)
    print(f"  EH: 20 삽입 뒤 전역 깊이 {eh.global_depth}, 디렉터리 {len(eh.directory)}칸, "
          f"2배 {eh.doublings}회, 분할 {eh.splits}회")
    for no, b in enumerate(eh.buckets):
        slots = [f"{i:03b}" for i, target in enumerate(eh.directory) if target == no]
        print(f"    버킷 {no}: 지역 깊이 {b['depth']}, 키 {b['keys']}, 가리키는 칸 {slots}")
    print()

    lh = LinearHash(initial_buckets=4)
    for k in [32, 44, 36, 9, 25, 5, 14, 18, 10, 30, 31, 35, 7, 11]:
        lh.insert(k)
    for k in [43, 37, 29, 22, 66, 34, 50]:
        target = lh.address(k)
        events = lh.insert(k)
        note = "; ".join(events) if events else "분할 없음"
        print(f"  LH: insert {k:2d} -> 버킷 {target}  ({note})  Level {lh.level}, Next {lh.next}")
    print("  LH 최종 상태:")
    show_lh(lh)
    print()

    keys = uniform_keys(20_000)
    print("== 2. 고르게 퍼진 해시값 20,000개 (용량 4) ==")
    eh = ExtendibleHash(global_depth=2)
    lh = LinearHash(initial_buckets=4)
    for k in keys:
        eh.insert(k)
        lh.insert(k)
    print_stats("EH", eh, keys)
    print_stats("LH (넘칠 때마다 분할)", lh, keys)
    print("    * EH 조회는 디렉터리 1쪽을 포함한다. 디렉터리가 메모리에 있으면 1쪽 적다")
    print()

    print("== 3. 같은 해시값 40개를 섞는다 (고른 키 19,960 + 해시값 7 x 40) ==")
    skewed = uniform_keys(19_960)
    for i in range(40):
        skewed.insert(i * 499, 7)
    eh = ExtendibleHash(global_depth=2)
    lh = LinearHash(initial_buckets=4)
    for k in skewed:
        eh.insert(k)
        lh.insert(k)
    print_stats("EH", eh, skewed)
    print_stats("LH (넘칠 때마다 분할)", lh, skewed)
    print(f"    EH 전역 깊이 {eh.global_depth} (상한 {MAX_GLOBAL_DEPTH}), 2배 {eh.doublings}회")
    eh_bucket = eh.buckets[eh.directory[eh.slot(7)]]
    lh_bucket = lh.buckets[lh.address(7)]
    print(f"    해시값 7 이 든 버킷 — EH: 항목 {len(eh_bucket['keys'])}개, 지역 깊이 {eh_bucket['depth']}, "
          f"{pages_for(len(eh_bucket['keys']))}쪽 / LH: 항목 {len(lh_bucket)}개, {pages_for(len(lh_bucket))}쪽")
    print(f"    해시값 7 을 전부 읽으려면 — EH 디렉터리 1 + {pages_for(len(eh_bucket['keys']))}쪽, "
          f"LH {pages_for(len(lh_bucket))}쪽")
    print()

    print("== 4. LH 분할 기준 (고른 키 20,000개) ==")
    for label, table in (("넘칠 때마다", LinearHash(4, "overflow")),
                         ("적재율 > 0.8", LinearHash(4, "load", 0.8)),
                         ("적재율 > 0.9", LinearHash(4, "load", 0.9))):
        for k in keys:
            table.insert(k)
        print_stats(label, table, keys)


if __name__ == "__main__":
    main()
