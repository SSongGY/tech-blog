"""Xor 필터를 Graf·Lemire(2019) 3절대로 구현하고 블룸 필터와 나란히 잰다.

1) xor8 을 10만 키로 만든다 — 시도 횟수, 배열 크기, 원소당 비트, 비어 있는 칸
2) 오탐률을 100만 개 비회원 키로 잰다 — xor8, xor16
3) 블룸 필터 둘 — 같은 오탐률 목표(1/256)와 같은 원소당 비트(xor8 과 같은 크기)
4) 매핑 단계 성공률 — 집합 크기별, 상수 +32 를 뺐을 때
5) 다 만든 뒤 키를 더하면 — 다시 만들지 않으면 거짓 음성이 된다
"""
import math
import random

MASK64 = (1 << 64) - 1
MASK32 = (1 << 32) - 1

KEY_COUNT = 100_000
QUERY_COUNT = 1_000_000
SEED = 2019


def mix64(key, seed):
    """논문 Algorithm 5 — Murmur 마무리 함수에 시드를 더한 64비트 해시."""
    h = (key + seed) & MASK64
    h = ((h ^ (h >> 33)) * 0xFF51AFD7ED558CCD) & MASK64
    h = ((h ^ (h >> 33)) * 0xC4CEB9FE1A85EC53) & MASK64
    return h ^ (h >> 33)


def reduce32(value, size):
    """나머지 연산 대신 곱하고 32비트 밀기 — 논문 4절이 쓰는 범위 축소."""
    return ((value & MASK32) * size) >> 32


def rotl64(value, bits):
    return ((value << bits) | (value >> (64 - bits))) & MASK64


class XorFilter:
    def __init__(self, keys, fingerprint_bits=8, slack=32, max_attempts=100):
        self.bits = fingerprint_bits
        self.capacity = math.floor(1.23 * len(keys)) + slack
        # 표 1의 세 구간: [0, c/3), [c/3, 2c/3), [2c/3, c)
        self.cut1 = self.capacity // 3
        self.cut2 = 2 * self.capacity // 3
        self.attempts = 0
        for _ in range(max_attempts):
            self.attempts += 1
            self.seed = random.getrandbits(64)
            stack = self._map(keys)
            if stack is not None:
                break
        else:
            raise RuntimeError("매핑 단계가 계속 실패했다")
        self.table = [0] * self.capacity
        self.assigned = 0
        self._assign(stack)

    def _hashes(self, key):
        h = mix64(key, self.seed)
        # 64비트 해시 하나를 돌려 가며 세 조각의 32비트를 뽑는다 (구현 선택)
        return (
            reduce32(h, self.cut1),
            self.cut1 + reduce32(rotl64(h, 21), self.cut2 - self.cut1),
            self.cut2 + reduce32(rotl64(h, 42), self.capacity - self.cut2),
        )

    def _fingerprint(self, key):
        h = mix64(key, self.seed)
        return (h ^ (h >> 32)) & ((1 << self.bits) - 1)

    def _map(self, keys):
        """Algorithm 3. 칸마다 키 개수와 키의 XOR 를 들고 있으면 집합 없이 된다(3.2절)."""
        count = [0] * self.capacity
        key_xor = [0] * self.capacity
        for key in keys:
            for i in self._hashes(key):
                count[i] += 1
                key_xor[i] ^= key
        queue = [i for i in range(self.capacity) if count[i] == 1]
        stack = []
        while queue:
            i = queue.pop()
            if count[i] != 1:
                continue
            key = key_xor[i]  # 키가 하나뿐이면 XOR 가 곧 그 키다
            stack.append((key, i))
            for j in self._hashes(key):
                count[j] -= 1
                key_xor[j] ^= key
                if count[j] == 1:
                    queue.append(j)
        return stack if len(stack) == len(keys) else None

    def _assign(self, stack):
        """Algorithm 4. 스택을 거꾸로 꺼내며 세 칸의 XOR 가 지문이 되게 맞춘다."""
        for key, i in reversed(stack):
            h0, h1, h2 = self._hashes(key)
            self.table[i] = 0
            self.table[i] = (self._fingerprint(key) ^ self.table[h0]
                             ^ self.table[h1] ^ self.table[h2])
            self.assigned += 1

    def contains(self, key):
        """Algorithm 1."""
        h0, h1, h2 = self._hashes(key)
        return self._fingerprint(key) == self.table[h0] ^ self.table[h1] ^ self.table[h2]

    def bits_per_key(self, key_count):
        return self.capacity * self.bits / key_count


class BloomFilter:
    """64비트 해시 하나를 두 조각으로 나눠 g_i = h1 + i*h2 로 k개 자리를 만든다(논문 4.1절의 기준선)."""

    def __init__(self, keys, bit_count, hash_count, seed=7):
        self.bit_count = bit_count
        self.hash_count = hash_count
        self.seed = seed
        self.bits = bytearray((bit_count + 7) // 8)
        for key in keys:
            for pos in self._positions(key):
                self.bits[pos >> 3] |= 1 << (pos & 7)

    def _positions(self, key):
        h = mix64(key, self.seed)
        h1, h2 = h & MASK32, h >> 32
        return [((h1 + i * h2) & MASK32) * self.bit_count >> 32 for i in range(self.hash_count)]

    def contains(self, key):
        for pos in self._positions(key):
            if not self.bits[pos >> 3] & (1 << (pos & 7)):
                return False
        return True


def false_positive_rate(filter_, queries):
    hits = sum(1 for q in queries if filter_.contains(q))
    return hits, hits / len(queries)


def main():
    random.seed(SEED)
    keys = list({random.getrandbits(64) for _ in range(KEY_COUNT)})
    key_set = set(keys)
    queries = []
    while len(queries) < QUERY_COUNT:
        q = random.getrandbits(64)
        if q not in key_set:
            queries.append(q)
    print(f"키 {len(keys):,}개, 비회원 질의 {len(queries):,}개 (시드 {SEED})")

    print("\n[1] xor8 만들기")
    xor8 = XorFilter(keys, fingerprint_bits=8)
    print(f"    매핑 시도 횟수   {xor8.attempts}")
    print(f"    배열 크기 c      {xor8.capacity:,}  (floor(1.23 x {len(keys):,}) + 32)")
    print(f"    세 구간 경계     0 | {xor8.cut1:,} | {xor8.cut2:,} | {xor8.capacity:,}")
    print(f"    원소당 비트      {xor8.bits_per_key(len(keys)):.4f}")
    empty = xor8.capacity - xor8.assigned
    print(f"    값을 쓴 칸       {xor8.assigned:,}  /  쓰지 않은 칸 {empty:,} "
          f"({empty / xor8.capacity:.2%})")
    missing = sum(1 for k in keys if not xor8.contains(k))
    print(f"    회원 키를 못 찾은 수(거짓 음성) {missing}")

    print("\n[2] 오탐률 — 이론 1/2^k 와 비교")
    xor16 = XorFilter(keys, fingerprint_bits=16)
    for name, filt in (("xor8", xor8), ("xor16", xor16)):
        hits, rate = false_positive_rate(filt, queries)
        print(f"    {name:<6} 원소당 {filt.bits_per_key(len(keys)):6.3f}비트  오탐 {hits:>6,}건  "
              f"{rate:.6f}  (이론 {1 / 2 ** filt.bits:.6f})")

    print("\n[3] 블룸 필터 — 최적 k 로 맞춘 두 가지")
    target = 1 / 256
    bloom_bits_same_fpp = math.ceil(len(keys) * math.log2(1 / target) / math.log(2))
    xor8_total_bits = xor8.capacity * 8
    configs = (
        ("같은 오탐 목표 1/256", bloom_bits_same_fpp, round(math.log2(1 / target))),
        ("xor8 과 같은 비트 수", xor8_total_bits,
         round(xor8_total_bits / len(keys) * math.log(2))),
    )
    for label, bit_count, hash_count in configs:
        bloom = BloomFilter(keys, bit_count, hash_count)
        hits, rate = false_positive_rate(bloom, queries)
        per_key = bit_count / len(keys)
        theory = (1 - math.exp(-hash_count * len(keys) / bit_count)) ** hash_count
        print(f"    {label:<20} 원소당 {per_key:6.3f}비트  k={hash_count}  오탐 {hits:>6,}건  "
              f"{rate:.6f}  (이론 {theory:.6f})")

    print("\n[4] 매핑 단계 첫 시도 성공률 (c = floor(1.23|S|) + 상수)")
    print(f"    {'|S|':>7} {'시도':>6} {'+32 성공':>10} {'+0 성공':>10}")
    for size, trials in ((10, 1000), (100, 1000), (1000, 500), (10000, 100)):
        sample_keys = [random.getrandbits(64) for _ in range(size)]
        rates = []
        for slack in (32, 0):
            ok = 0
            for _ in range(trials):
                try:
                    f = XorFilter(sample_keys, slack=slack, max_attempts=1)
                    ok += 1
                except RuntimeError:
                    pass
            rates.append(ok / trials)
        print(f"    {size:>7,} {trials:>6} {rates[0]:>10.3f} {rates[1]:>10.3f}")

    print("\n[5] 다 만든 뒤 키 1,000개를 더했다고 치면 — 배열을 다시 만들지 않으면")
    new_keys = [q for q in queries[:1000]]
    found = sum(1 for k in new_keys if xor8.contains(k))
    print(f"    새 키 1,000개 중 '있다'고 답한 수 {found}  (나머지는 거짓 음성)")

    print("\n[6] xor8 오탐률이 이론보다 높은 것이 우연인가 — 해시 시드만 바꿔 다시 만든다")
    expected = len(queries) / 256
    spread = math.sqrt(len(queries) * (1 / 256) * (255 / 256))
    print(f"    기대값 {expected:,.0f}건, 표준편차 {spread:.0f}건")
    rates = []
    for trial in range(1, 9):
        rebuilt = XorFilter(keys, fingerprint_bits=8)
        hits, rate = false_positive_rate(rebuilt, queries)
        rates.append(hits)
        print(f"    {trial}회차  오탐 {hits:,}건  (기대값과 차 {(hits - expected) / spread:+.2f} 표준편차)")
    print(f"    8회 평균 {sum(rates) / len(rates):,.1f}건")


if __name__ == "__main__":
    main()
