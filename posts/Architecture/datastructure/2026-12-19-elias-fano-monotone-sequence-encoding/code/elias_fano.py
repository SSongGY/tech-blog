"""Elias-Fano 표현을 직접 구현해 공간·접근 비용을 Vigna(2012) 4절의 식과 맞춰 본다.

비트 배열은 한 원소에 비트 하나를 담는 bytearray 로 둔다. 속도가 아니라
"몇 비트를 쓰고 몇 비트를 읽는가"를 세는 것이 목적이라 이 편이 읽기 쉽다.
"""
import math
import random

SEED = 20261219


class EliasFano:
    def __init__(self, values: list[int], upper_bound: int, quantum: int = 0):
        self.n = len(values)
        self.u = upper_bound
        # 논문 식: ℓ = max{0, ⌊log(u/n)⌋}. u//n 의 비트 길이로 부동소수 오차 없이 바닥 로그를 구한다
        self.low_width = max(0, (self.u // self.n).bit_length() - 1)
        self.low_bits = bytearray()
        self.upper = bytearray()
        previous_high = 0
        for value in values:
            high = value >> self.low_width
            # 상위 비트는 직전 원소와의 차이를 단항(0 을 차이만큼, 끝에 1)으로 적는다
            self.upper.extend(b"\x00" * (high - previous_high))
            self.upper.append(1)
            previous_high = high
            for shift in range(self.low_width - 1, -1, -1):
                self.low_bits.append((value >> shift) & 1)
        self.quantum = quantum
        self.forward: list[int] = []
        self.skip: list[int] = []
        if quantum:
            self._build_pointers()

    def _build_pointers(self) -> None:
        ones = zeros = 0
        self.forward.append(0)
        self.skip.append(0)
        for position, bit in enumerate(self.upper):
            if bit:
                ones += 1
                if ones % self.quantum == 0:
                    self.forward.append(position + 1)
            else:
                zeros += 1
                if zeros % self.quantum == 0:
                    self.skip.append(position + 1)

    def bits(self) -> int:
        return len(self.upper) + len(self.low_bits)

    def pointer_bits(self) -> int:
        width = max(1, len(self.upper).bit_length())
        return (len(self.forward) + len(self.skip)) * width

    def _low(self, index: int) -> int:
        start = index * self.low_width
        value = 0
        for bit in self.low_bits[start:start + self.low_width]:
            value = (value << 1) | bit
        return value

    def get(self, index: int) -> tuple[int, int]:
        """index 번째 값과, 그 값을 찾느라 상위 배열에서 읽은 비트 수를 돌려준다."""
        if self.quantum:
            block = index // self.quantum
            position = self.forward[block]
            ones_to_pass = index - block * self.quantum
        else:
            position, ones_to_pass = 0, index
        scanned = 0
        while True:
            bit = self.upper[position]
            scanned += 1
            if bit:
                if ones_to_pass == 0:
                    break
                ones_to_pass -= 1
            position += 1
        # 논문: i 번의 단항 읽기 뒤 위치를 p 라 하면 상위 비트 값은 p − i
        high = position - index
        return (high << self.low_width) | self._low(index), scanned

    def next_geq(self, bound: int) -> tuple[int | None, int]:
        """bound 이상인 첫 값과 읽은 비트 수. 상위 비트 ⌊b/2^ℓ⌋ 개의 0 을 건너뛰고 시작한다."""
        zeros_to_pass = bound >> self.low_width
        if self.quantum:
            block = zeros_to_pass // self.quantum
            position = self.skip[block]
            remaining = zeros_to_pass - block * self.quantum
        else:
            position, remaining = 0, zeros_to_pass
        scanned = 0
        while remaining:
            if position >= len(self.upper):
                return None, scanned
            if self.upper[position] == 0:
                remaining -= 1
            position += 1
            scanned += 1
        index = position - zeros_to_pass  # 왼쪽에 있는 1 의 개수 = 앞선 원소 수
        while position < len(self.upper):
            scanned += 1
            if self.upper[position]:
                value = ((position - index) << self.low_width) | self._low(index)
                if value >= bound:
                    return value, scanned
                index += 1
            position += 1
        return None, scanned


def varint_size(number: int) -> int:
    return max(1, (number.bit_length() + 6) // 7)


def gap_varint_bits(values: list[int]) -> int:
    previous, total = 0, 0
    for value in values:
        total += varint_size(value - previous)
        previous = value
    return total * 8


def lower_bound_bits(n: int, u: int) -> float:
    # 논문의 정보이론 하한 ⌈log C(u+n, n)⌉. 조합 수가 커서 lgamma 로 계산한다
    return (math.lgamma(u + n + 1) - math.lgamma(n + 1) - math.lgamma(u + 1)) / math.log(2)


def bit_string(bits: bytearray) -> str:
    return "".join(str(bit) for bit in bits)


def part1_paper_example() -> None:
    print("[1] 논문 그림 1 재현 — 5, 8, 8, 15, 32, 상한 u=36")
    values = [5, 8, 8, 15, 32]
    encoder = EliasFano(values, 36)
    print(f"  하위 비트 수 ℓ = {encoder.low_width}")
    print(f"  상위 비트 값   = {[value >> encoder.low_width for value in values]}")
    lows = [bit_string(encoder.low_bits[i * 2:i * 2 + 2]) for i in range(len(values))]
    print(f"  하위 비트 배열 = {' '.join(lows)}")
    print(f"  상위 비트 배열 = {bit_string(encoder.upper)}")
    print(f"  전체 {encoder.bits()}비트 = 상위 {len(encoder.upper)} + 하위 {len(encoder.low_bits)}")
    print(f"  복원           = {[encoder.get(i)[0] for i in range(len(values))]}")


def random_sorted(rng: random.Random, n: int, u: int) -> list[int]:
    return sorted(rng.randint(0, u) for _ in range(n))


def part2_space(rng: random.Random) -> None:
    print("\n[2] 원소당 비트 — n=10,000, 상한 u 를 바꿔 가며 (균등 무작위)")
    print("   u/n  ℓ   실측EF  상한 2+⌈log(u/n)⌉  정보이론 하한  차분varint")
    n = 10_000
    for ratio in (1, 2, 3, 7, 16, 100, 1000, 65536):
        u = n * ratio
        values = random_sorted(rng, n, u)
        encoder = EliasFano(values, u)
        bound = 2 + math.ceil(math.log2(u / n))
        print(f"  {ratio:>5} {encoder.low_width:>2}  {encoder.bits() / n:7.3f}  {bound:>17}"
              f"  {lower_bound_bits(n, u) / n:13.3f}  {gap_varint_bits(values) / n:10.3f}")


def part3_distribution(rng: random.Random) -> None:
    print("\n[3] 간격 분포만 바꾸면 — n=10,000, u=10,000,000")
    n, u = 10_000, 10_000_000
    uniform = random_sorted(rng, n, u)
    clustered = []
    # 50개 묶음으로 몰아넣는다. 묶음 안 간격은 1~8 이고 묶음 사이는 멀다
    starts = sorted(rng.randint(0, u - 2_000) for _ in range(n // 50))
    for start in starts:
        value = start
        for _ in range(50):
            value += rng.randint(1, 8)
            clustered.append(value)
    clustered.sort()
    for label, values in (("균등", uniform), ("묶음", clustered)):
        encoder = EliasFano(values, u)
        print(f"  {label}: EF {encoder.bits() / n:6.3f}비트/원소 · 차분varint {gap_varint_bits(values) / n:6.3f}비트/원소")


def part4_access(rng: random.Random) -> None:
    print("\n[4] 무작위 접근 get(i) — 상위 배열에서 읽은 비트 수 (질의 2,000번 평균)")
    n, u = 100_000, 100_000 * 128
    values = random_sorted(rng, n, u)
    queries = [rng.randrange(n) for _ in range(2_000)]
    for quantum in (0, 1024, 256, 64):
        encoder = EliasFano(values, u, quantum)
        scanned = [encoder.get(i)[1] for i in queries]
        assert all(encoder.get(i)[0] == values[i] for i in queries[:200])
        label = "포인터 없음" if quantum == 0 else f"q={quantum}"
        overhead = encoder.pointer_bits() / n
        print(f"  {label:<10} 평균 {sum(scanned) / len(scanned):10.1f}비트 · 최대 {max(scanned):>7}"
              f" · 포인터 {overhead:5.3f}비트/원소 · 본체 {encoder.bits() / n:5.3f}비트/원소")
    # 차분 varint 는 i 번째 값을 알려면 앞의 모든 간격을 풀어야 한다
    prefix_bytes, previous, running = [], 0, 0
    for value in values:
        running += varint_size(value - previous)
        prefix_bytes.append(running)
        previous = value
    average = sum(prefix_bytes[i] for i in queries) / len(queries)
    print(f"  차분varint 처음부터 풀기: 평균 {average * 8:10.1f}비트")


def part5_next_geq(rng: random.Random) -> None:
    print("\n[5] next_geq(b) — b 이상인 첫 값 (질의 2,000번)")
    n, u = 100_000, 100_000 * 128
    values = random_sorted(rng, n, u)
    bounds = [rng.randint(0, u) for _ in range(2_000)]
    import bisect
    for quantum in (0, 256, 64):
        encoder = EliasFano(values, u, quantum)
        scanned, wrong = [], 0
        for bound in bounds:
            found, cost = encoder.next_geq(bound)
            position = bisect.bisect_left(values, bound)
            expected = values[position] if position < n else None
            wrong += found != expected
            scanned.append(cost)
        label = "포인터 없음" if quantum == 0 else f"q={quantum}"
        print(f"  {label:<10} 평균 {sum(scanned) / len(scanned):10.1f}비트 · 최대 {max(scanned):>7} · 오답 {wrong}")


def part6_strict_trick() -> None:
    print("\n[6] 순증가 열의 공간 절약법(xᵢ − i, 상한 u − n)과 건너뛰기")
    values = [5, 8, 9, 15, 32]
    shifted = [value - index for index, value in enumerate(values)]
    plain = EliasFano(values, 36)
    compact = EliasFano(shifted, 36 - len(values))
    print(f"  원래 값      {values} → {plain.bits()}비트")
    print(f"  xᵢ − i      {shifted} → {compact.bits()}비트")
    for bound in (9, 10, 16):
        correct, _ = plain.next_geq(bound)
        naive, _ = compact.next_geq(bound)
        index = shifted.index(naive) if naive is not None else None
        restored = None if index is None else naive + index
        print(f"  b={bound:>2}: 원래 표현 {correct} · 줄인 표현에 같은 b 로 건너뛰면 {restored}")

    rng = random.Random(SEED)
    n, u = 10_000, 10_000 * 16
    strict = sorted(rng.sample(range(u), n))
    shifted = [value - index for index, value in enumerate(strict)]
    print(f"  n=10,000 u=160,000: 원래 {EliasFano(strict, u).bits() / n:.3f}비트/원소"
          f" · 줄인 표현 {EliasFano(shifted, u - n).bits() / n:.3f}비트/원소")


def part7_dense() -> None:
    print("\n[7] 아주 촘촘한 열 — u 비트 비트맵과 비교 (u=100,000)")
    rng = random.Random(SEED)
    u = 100_000
    for n in (1_000, 20_000, 33_000, 50_000, 90_000):
        values = sorted(rng.sample(range(u), n))
        encoder = EliasFano(values, u)
        print(f"  n={n:>6}: EF {encoder.bits():>7}비트 · 비트맵 {u:>7}비트")


def main() -> None:
    rng = random.Random(SEED)
    part1_paper_example()
    part2_space(rng)
    part3_distribution(rng)
    part4_access(rng)
    part5_next_geq(rng)
    part6_strict_trick()
    part7_dense()


if __name__ == "__main__":
    main()
