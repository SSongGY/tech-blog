"""Adler-32 를 RFC 1950 정의대로 구현하고, 짧은 입력에서 약한 이유를 CRC-32 와 비교한다.

1) RFC 1950 2.2절 정의를 그대로 옮긴 구현이 zlib.adler32 와 같은 값을 내는지
2) 길이 n 바이트일 때 s1·s2 가 가질 수 있는 최댓값 — 모듈러 65521 에 닿는가
3) 무작위 입력 10만 개의 검사값이 몇 번 겹치는가 (Adler-32 vs CRC-32)
4) 128바이트 입력의 s1 이 실제로 어느 구간에 몰리는가 (RFC 3309 1절의 설명)
5) 큰 버퍼에서 zlib.adler32 와 zlib.crc32 의 속도
"""
import random
import statistics
import sys
import time
import zlib

MOD_ADLER = 65521  # 65536 보다 작은 가장 큰 소수
SEED = 20261209
SAMPLE_COUNT = 100_000
LENGTHS = [4, 8, 16, 32, 64, 128, 256, 1024]


def adler32_reference(data: bytes) -> int:
    """RFC 1950 2.2절: s1 은 바이트의 합, s2 는 s1 값들의 합, 둘 다 mod 65521."""
    s1, s2 = 1, 0
    for byte in data:
        s1 = (s1 + byte) % MOD_ADLER
        s2 = (s2 + s1) % MOD_ADLER
    return (s2 << 16) | s1


def check_reference(rng: random.Random) -> None:
    print("[1] RFC 1950 구현과 zlib.adler32 비교")
    samples = [b"", b"a", b"Wikipedia"] + [rng.randbytes(rng.randint(1, 20_000))
                                           for _ in range(200)]
    mismatch = sum(adler32_reference(s) != zlib.adler32(s) for s in samples)
    print(f"    입력 {len(samples)}개 중 불일치 {mismatch}개")
    print(f"    adler32(b'Wikipedia') = 0x{zlib.adler32(b'Wikipedia'):08x}")
    print()


def show_bounds() -> None:
    print("[2] 길이 n 바이트에서 모듈러 전 s1·s2 의 최댓값 (모든 바이트가 0xFF)")
    print("    n     | max s1    | s1 넘침 | max s2        | s2 넘침 | 가능한 값 수 상한")
    for n in LENGTHS:
        max_s1 = 1 + 255 * n
        max_s2 = n + 255 * n * (n + 1) // 2
        count_s1 = min(max_s1 + 1, MOD_ADLER)
        count_s2 = min(max_s2 + 1, MOD_ADLER)
        print(f"    {n:5d} | {max_s1:9,d} | {'예' if max_s1 >= MOD_ADLER else '아니오':5s} |"
              f" {max_s2:13,d} | {'예' if max_s2 >= MOD_ADLER else '아니오':5s} |"
              f" {count_s1 * count_s2:>16,d}")
    print(f"    (참고: 2^32 = {2**32:,d})")
    print()


def count_collisions(rng: random.Random) -> None:
    print(f"[3] 길이별 무작위 입력 {SAMPLE_COUNT:,d}개의 검사값 겹침 (표본 수 − 서로 다른 값 수)")
    expected = SAMPLE_COUNT * (SAMPLE_COUNT - 1) / 2 / 2**32
    print(f"    고르게 퍼진 32비트 값이라면 기대 겹침 ≈ {expected:.2f}")
    print("    n     | Adler-32 서로 다른 값 | Adler 겹침 | CRC-32 겹침")
    for n in LENGTHS:
        messages = [rng.randbytes(n) for _ in range(SAMPLE_COUNT)]
        adler_distinct = len({zlib.adler32(m) for m in messages})
        crc_distinct = len({zlib.crc32(m) for m in messages})
        print(f"    {n:5d} | {adler_distinct:21,d} | {SAMPLE_COUNT - adler_distinct:10,d} |"
              f" {SAMPLE_COUNT - crc_distinct:11,d}")
    print()


def show_s1_spread(rng: random.Random) -> None:
    n = 128
    s1_values = [zlib.adler32(rng.randbytes(n)) & 0xFFFF for _ in range(SAMPLE_COUNT)]
    print(f"[4] 길이 {n} 입력 {SAMPLE_COUNT:,d}개의 s1 분포 (s1 이 가질 수 있는 범위 1..{1 + 255 * n:,d})")
    print(f"    최솟값 {min(s1_values):,d} · 최댓값 {max(s1_values):,d}"
          f" · 평균 {statistics.fmean(s1_values):,.1f} · 표준편차 {statistics.pstdev(s1_values):,.1f}")
    distinct = len(set(s1_values))
    print(f"    서로 다른 s1 값 {distinct:,d}개 (65,521 중 {distinct / MOD_ADLER:.1%})")
    # 바이트가 0..255 균등이면 분산은 (256^2 - 1) / 12, 합의 표준편차는 sqrt(n * 분산)
    print(f"    이론 표준편차 sqrt({n} x 5461.25) = {(n * (256**2 - 1) / 12) ** 0.5:,.1f}")
    print()


def time_checksums() -> None:
    size = 64 * 1024 * 1024
    buffer = random.Random(SEED).randbytes(size)
    print(f"[5] {size // (1024 * 1024)} MiB 버퍼, 5회 중 가장 빠른 시간")
    for name, func in (("adler32", zlib.adler32), ("crc32", zlib.crc32)):
        best = min(_elapsed(func, buffer) for _ in range(5))
        print(f"    {name:8s} {best * 1000:8.2f} ms · {size / best / 1e9:6.2f} GB/s")
    print()


def _elapsed(func, buffer: bytes) -> float:
    start = time.perf_counter()
    func(buffer)
    return time.perf_counter() - start


def main() -> None:
    print(f"Python {sys.version.split()[0]} · zlib {zlib.ZLIB_RUNTIME_VERSION}\n")
    rng = random.Random(SEED)
    check_reference(rng)
    show_bounds()
    count_collisions(rng)
    show_s1_spread(rng)
    time_checksums()


if __name__ == "__main__":
    main()
