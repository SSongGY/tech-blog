"""골롬-라이스(Rice) 부호를 직접 구현해 파라미터 k가 비트 수를 어떻게 바꾸는지 잰다.

1) RFC 9639 의 예제(파라미터 3, 접은 값 38 → 0b00001110)를 그대로 재현하고 되돌린다
2) 지그재그 접기 — 부호 있는 잔차를 음이 아닌 정수로 바꾼다
3) 기하분포 표본에서 k = 0..10 의 평균 비트 수를 재고 이론식 R_k 와 맞춘다
4) 최적 k 를 Kiely(2004) 식 (8)과 전수 탐색으로 각각 구하고, 식 (2) 범위 안인지 본다
5) k 를 잘못 골랐을 때의 비용과 엔트로피 대비 여분
6) 같은 표본을 LEB128 varint 로 부호화한 비트 수와 비교
7) 블록 중간에 크기가 바뀌는 잔차 — FLAC 식 분할 Rice 의 분할 차수별 총 비트 수
"""
import math
import random

SEED = 20261210
SAMPLE_COUNT = 50_000
MEANS = [0.5, 1.0, 1.618, 3.0, 10.0, 50.0, 200.0]
GOLDEN_RATIO = (1 + 5 ** 0.5) / 2


def fold(value: int) -> int:
    """RFC 9639: 양수는 두 배, 음수는 -2를 곱하고 1을 뺀다."""
    return 2 * value if value >= 0 else -2 * value - 1


def unfold(folded: int) -> int:
    return folded >> 1 if folded % 2 == 0 else ~(folded >> 1)


def rice_encode(value: int, k: int) -> str:
    """몫은 0을 몫만큼 쓰고 1로 끝내는 단항, 나머지는 하위 k비트."""
    quotient = value >> k
    remainder = format(value & ((1 << k) - 1), f"0{k}b") if k else ""
    return "0" * quotient + "1" + remainder


def rice_decode(bits: str, k: int) -> tuple[int, int]:
    """비트열 앞에서 부호어 하나를 읽어 (값, 읽은 비트 수)를 돌려준다."""
    quotient = bits.index("1")
    remainder = int(bits[quotient + 1:quotient + 1 + k] or "0", 2)
    return (quotient << k) | remainder, quotient + 1 + k


def rice_bits(value: int, k: int) -> int:
    return (value >> k) + 1 + k


def varint_bits(value: int) -> int:
    """LEB128: 7비트씩 끊어 바이트마다 이어짐 표시 1비트를 붙인다."""
    return 8 * max(1, math.ceil(value.bit_length() / 7))


def geometric_samples(rng: random.Random, mean: float, count: int) -> list[int]:
    alpha = mean / (mean + 1)       # P(j) = (1-α)α^j 의 평균이 α/(1-α)
    log_alpha = math.log(alpha)
    return [int(math.log(1.0 - rng.random()) / log_alpha) for _ in range(count)]


def theory_rate(mean: float, k: int) -> float:
    """Kiely 식 (7): R_k = k + 1 / (1 - α^(2^k))."""
    alpha = mean / (mean + 1)
    return k + 1 / (1 - alpha ** (2 ** k))


def kiely_optimal_k(mean: float) -> int:
    """Kiely 식 (8): max{0, 1 + floor(log2(log(φ-1) / log(μ/(μ+1))))}."""
    inner = math.log(GOLDEN_RATIO - 1) / math.log(mean / (mean + 1))
    return max(0, 1 + math.floor(math.log2(inner)))


def kiely_bounds(mean: float) -> tuple[int, int]:
    """Kiely 식 (2): 최적 k가 들어갈 범위."""
    k_min = max(0, math.floor(math.log2(2 / 3 * (mean + 1))))
    k_max = max(0, math.ceil(math.log2(mean))) if mean > 0 else 0
    return k_min, k_max


def entropy(mean: float) -> float:
    return (1 + mean) * math.log2(1 + mean) - mean * math.log2(mean)


def best_k(values: list[int], k_limit: int = 14) -> tuple[int, int]:
    """전수 탐색: 총 비트 수가 가장 작은 (k, 비트 수)."""
    return min(((k, sum(rice_bits(v, k) for v in values)) for k in range(k_limit + 1)),
               key=lambda pair: pair[1])


def main() -> None:
    print(f"Python {'.'.join(map(str, __import__('sys').version_info[:3]))}, seed {SEED}\n")

    print("[1] RFC 9639 예제 — 파라미터 3, 접은 값 38")
    code = rice_encode(38, 3)
    decoded, used = rice_decode(code + "1011", 3)   # 뒤에 다른 비트가 이어져도 경계를 안다
    print(f"    38 = 0b{38:b}, 몫 {38 >> 3}, 나머지 0b{38 & 7:03b}")
    print(f"    부호어 0b{code}  ({len(code)}비트) → 되읽은 값 {decoded}, 읽은 비트 {used}\n")

    print("[2] 지그재그 접기")
    print("    잔차  " + " ".join(f"{v:>3}" for v in range(-4, 5)))
    print("    접은값" + " ".join(f"{fold(v):>3}" for v in range(-4, 5)))
    roundtrip = all(unfold(fold(v)) == v for v in range(-1000, 1001))
    print(f"    -1000..1000 되돌리기 일치: {roundtrip}\n")

    rng = random.Random(SEED)
    samples_by_mean = {m: geometric_samples(rng, m, SAMPLE_COUNT) for m in MEANS}

    print("[3] 기하분포 표본의 k별 평균 비트 수 (실측 / 이론 R_k)")
    print("    평균μ  표본평균  " + "  ".join(f"k={k:<9}" for k in range(0, 9, 2)))
    for mean, values in samples_by_mean.items():
        cells = []
        for k in range(0, 9, 2):
            measured = sum(rice_bits(v, k) for v in values) / len(values)
            cells.append(f"{measured:5.2f}/{theory_rate(mean, k):5.2f}")
        print(f"    {mean:6.3f}  {sum(values) / len(values):7.3f}  " + "  ".join(cells))
    print()

    print("[4] 최적 k — 전수 탐색 vs Kiely 식 (8), 식 (2) 범위")
    print("    평균μ   전수k  식(8)k  범위[kmin,kmax]  비트/표본  엔트로피  여분")
    for mean, values in samples_by_mean.items():
        k_search, total = best_k(values)
        k_min, k_max = kiely_bounds(mean)
        rate = total / len(values)
        h = entropy(mean)
        print(f"    {mean:6.3f}  {k_search:5}  {kiely_optimal_k(mean):6}  "
              f"[{k_min}, {k_max}]{'':10}{rate:8.3f}  {h:8.3f}  {(rate - h) / h:6.1%}")
    print()

    print("[5] k를 잘못 골랐을 때 — μ=200 표본, 비트/표본")
    values = samples_by_mean[200.0]
    for k in (0, 2, 4, 6, 7, 8, 10, 12):
        rate = sum(rice_bits(v, k) for v in values) / len(values)
        longest = max(rice_bits(v, k) for v in values)
        print(f"    k={k:<2}  {rate:8.2f}  가장 긴 부호어 {longest:4}비트")
    print()

    print("[6] LEB128 varint 와 비교 — 비트/표본")
    print("    평균μ   Rice(최적k)  varint")
    for mean, values in samples_by_mean.items():
        _, total = best_k(values)
        varint_rate = sum(varint_bits(v) for v in values) / len(values)
        print(f"    {mean:6.3f}  {total / len(values):10.2f}  {varint_rate:7.2f}")
    print()

    # 7) 4096 표본 블록: 앞 3/4 는 조용한 구간(μ=3), 뒤 1/4 은 큰 구간(μ=400)
    block_rng = random.Random(SEED + 1)
    residuals = []
    for mean, count in ((3.0, 3072), (400.0, 1024)):
        for v in geometric_samples(block_rng, mean, count):
            residuals.append(v if block_rng.random() < 0.5 else -v - 1)
    folded = [fold(v) for v in residuals]
    print("[7] 분할 Rice — 4096 표본, 앞 3072개 μ=3 / 뒤 1024개 μ=400 (부호 있는 잔차를 접음)")
    print("    차수  분할 수  파라미터 비트  부호어 비트  합계     분할별 k")
    for order in range(0, 7):
        parts = 1 << order
        size = len(folded) >> order
        chosen = [best_k(folded[i * size:(i + 1) * size]) for i in range(parts)]
        payload = sum(bits for _, bits in chosen)
        header = 4 + 4 * parts         # 분할 차수 4비트 + 분할마다 4비트 파라미터
        ks = ",".join(str(k) for k, _ in chosen) if parts <= 8 else f"{parts}개"
        print(f"    {order:4}  {parts:6}  {header:12}  {payload:10}  {header + payload:7}  {ks}")


if __name__ == "__main__":
    main()
