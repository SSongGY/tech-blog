"""고정 크기 청킹과 콘텐츠 정의 청킹(Gear·FastCDC)을 같은 데이터에 돌려 비교한다.

0) FastCDC 논문 Algorithm 1 의 마스크 세 개 — 1 비트 수와 가장 높은 비트 위치
1) 마스크 13비트, 최소·최대 크기 없음 — 청크 크기가 지수 분포(식 3)를 따르는가
2) 원본 데이터의 청크 크기 분포 — 고정 / Gear(정규화 없음) / FastCDC(NC 2단계)
3) 고친 판에서 원본 청크를 얼마나 다시 쓰나 — 앞에 1바이트 삽입, 중간 덮어쓰기, 중간 삭제
"""
import hashlib
import math
import random
import statistics

# 논문 Algorithm 1 (FastCDC8KB) 의 값을 그대로 옮긴다
MASK_S = 0x0003590703530000  # 15개 '1' — 기대 크기 전, 자르기 어렵게
MASK_A = 0x0000D90303530000  # 13개 '1' — 정규화하지 않을 때
MASK_L = 0x0000D90003530000  # 11개 '1' — 기대 크기 뒤, 자르기 쉽게
MIN_SIZE = 2 * 1024
NORMAL_SIZE = 8 * 1024
MAX_SIZE = 64 * 1024
UINT64 = (1 << 64) - 1

DATA_SIZE = 2 * 1024 * 1024
BIG_DATA_SIZE = 32 * 1024 * 1024
EDIT_TRIALS = 30
DATA_SEED = 20261206
GEAR_SEED = 58


def make_gear_table(seed: int) -> list[int]:
    """바이트 값 256개 각각에 무작위 64비트 정수를 하나씩 대응시킨다."""
    rng = random.Random(seed)
    return [rng.getrandbits(64) for _ in range(256)]


GEAR = make_gear_table(GEAR_SEED)


def cut_point(src: bytes, start: int, mask_small: int, mask_large: int,
              min_size: int, normal_size: int, max_size: int) -> int:
    """src[start:] 에서 첫 청크의 길이를 돌려준다. 논문 Algorithm 1 과 같은 흐름이다."""
    n = len(src) - start
    if n <= min_size:
        return n
    if n >= max_size:
        n = max_size
    elif n <= normal_size:
        normal_size = n
    fp = 0
    i = min_size  # 최소 크기 앞은 해시조차 계산하지 않는다(cut-point skipping)
    gear = GEAR
    while i < normal_size:
        fp = ((fp << 1) + gear[src[start + i]]) & UINT64
        if not fp & mask_small:
            return i
        i += 1
    while i < n:
        fp = ((fp << 1) + gear[src[start + i]]) & UINT64
        if not fp & mask_large:
            return i
        i += 1
    return i


def chunk_cdc(src: bytes, mask_small: int, mask_large: int, min_size: int = MIN_SIZE,
              normal_size: int = NORMAL_SIZE, max_size: int = MAX_SIZE) -> list[bytes]:
    chunks = []
    pos = 0
    while pos < len(src):
        size = cut_point(src, pos, mask_small, mask_large, min_size, normal_size, max_size)
        chunks.append(src[pos:pos + size])
        pos += size
    return chunks


def chunk_fixed(src: bytes, size: int = NORMAL_SIZE) -> list[bytes]:
    return [src[i:i + size] for i in range(0, len(src), size)]


METHODS = {
    "고정 8KB": lambda d: chunk_fixed(d),
    "Gear(NC 없음)": lambda d: chunk_cdc(d, MASK_A, MASK_A),
    "FastCDC(NC-2)": lambda d: chunk_cdc(d, MASK_S, MASK_L),
}


def size_summary(chunks: list[bytes]) -> str:
    sizes = [len(c) for c in chunks[:-1]]  # 마지막 청크는 데이터 끝에서 잘린 것이라 뺀다
    below = sum(s < 4096 for s in sizes) / len(sizes) * 100
    above = sum(s > 16384 for s in sizes) / len(sizes) * 100
    return (f"{len(chunks):>4}개 | 평균 {statistics.mean(sizes):>7,.0f} | "
            f"표준편차 {statistics.pstdev(sizes):>6,.0f} | 최소 {min(sizes):>6,} | "
            f"최대 {max(sizes):>6,} | 4KB 미만 {below:4.1f}% | 16KB 초과 {above:4.1f}%")


def reuse(old_chunks: list[bytes], new_chunks: list[bytes]) -> str:
    """새 판의 바이트 가운데 원본에 이미 있던 청크(SHA-256 같음)로 덮이는 비율."""
    known = {hashlib.sha256(c).digest() for c in old_chunks}
    reused = [c for c in new_chunks if hashlib.sha256(c).digest() in known]
    reused_bytes = sum(len(c) for c in reused)
    total = sum(len(c) for c in new_chunks)
    return (f"청크 {len(new_chunks):>4}개 중 재사용 {len(reused):>4}개, 새 청크 "
            f"{len(new_chunks) - len(reused):>3}개 | 재사용 바이트 {reused_bytes / total * 100:6.2f}%")


def main() -> None:
    print("[0] 논문 Algorithm 1 의 마스크")
    for name, mask in [("MaskS", MASK_S), ("MaskA", MASK_A), ("MaskL", MASK_L)]:
        print(f"    {name} = 0x{mask:016X} | '1' 비트 {bin(mask).count('1'):>2}개"
              f" | 가장 낮은 1 비트 {(mask & -mask).bit_length() - 1:>2}번"
              f" | 가장 높은 1 비트 {mask.bit_length() - 1:>2}번")
    # MaskL 의 1 비트가 모두 MaskS 안에 있으면 MaskS 로 잘리는 자리는 MaskL 로도 잘린다
    print(f"    MaskL 의 1 비트가 전부 MaskS 에 있나: {MASK_L & ~MASK_S == 0}"
          f" (MaskS 에 없는 MaskL 비트: 0x{MASK_L & ~MASK_S:016X})")
    print(f"    MaskL 의 1 비트가 전부 MaskA 에 있나: {MASK_L & ~MASK_A == 0}")
    print()

    data = random.Random(DATA_SEED).randbytes(DATA_SIZE)
    print(f"데이터: 시드 {DATA_SEED} 의 무작위 바이트 {DATA_SIZE:,}바이트")
    print()

    big = random.Random(DATA_SEED + 1).randbytes(BIG_DATA_SIZE)
    print(f"[1] MaskA, 최소·최대 크기 없음 — 지수 분포 F(x) = 1 - e^(-x/8192) 와 비교"
          f" (별도 데이터 {BIG_DATA_SIZE:,}바이트)")
    pure = chunk_cdc(big, MASK_A, MASK_A, min_size=0, normal_size=0, max_size=len(big) + 1)
    sizes = [len(c) for c in pure[:-1]]
    print(f"    청크 {len(sizes)}개, 평균 {statistics.mean(sizes):,.0f}바이트")
    for x in [2048, 8192, 16384, 65536]:
        observed = sum(s <= x for s in sizes) / len(sizes) * 100
        expected = (1 - math.exp(-x / 8192)) * 100
        print(f"    {x:>6}바이트 이하: 관측 {observed:5.2f}% | 식 3 {expected:5.2f}%")
    print()

    print("[2] 원본의 청크 크기 분포 (최소 2KB · 기대 8KB · 최대 64KB)")
    base = {}
    for name, method in METHODS.items():
        base[name] = method(data)
        print(f"    {name:<14} {size_summary(base[name])}")
    print()

    middle = DATA_SIZE // 2
    versions = {
        "앞에 1바이트 삽입": b"\x00" + data,
        "중간 100바이트 덮어쓰기": data[:middle] + bytes(100) + data[middle + 100:],
        "중간 1KB 삭제": data[:middle] + data[middle + 1024:],
    }
    print("[3] 고친 판에서 원본 청크를 다시 쓰는 비율")
    for label, version in versions.items():
        print(f"  {label}")
        for name, method in METHODS.items():
            print(f"    {name:<14} {reuse(base[name], method(version))}")
    print()

    print(f"[4] 무작위 위치 {EDIT_TRIALS}곳에서 한 번씩 고쳤을 때 새로 생긴 청크 수의 분포")
    rng = random.Random(DATA_SEED + 2)
    edits = []
    for _ in range(EDIT_TRIALS):
        pos = rng.randrange(MAX_SIZE, DATA_SIZE - MAX_SIZE)
        edits.append(("1바이트 삽입", data[:pos] + b"\x00" + data[pos:]))
        edits.append(("1KB 삭제", data[:pos] + data[pos + 1024:]))
    for label in ["1바이트 삽입", "1KB 삭제"]:
        print(f"  {label}")
        for name in ["Gear(NC 없음)", "FastCDC(NC-2)"]:
            known = {hashlib.sha256(c).digest() for c in base[name]}
            new_counts = []
            for edit_label, version in edits:
                if edit_label != label:
                    continue
                chunks = METHODS[name](version)
                new_counts.append(sum(hashlib.sha256(c).digest() not in known for c in chunks))
            histogram = {k: new_counts.count(k) for k in sorted(set(new_counts))}
            print(f"    {name:<14} 새 청크 수별 횟수 {histogram} | 평균 {statistics.mean(new_counts):.2f}")
    print()


if __name__ == "__main__":
    main()
