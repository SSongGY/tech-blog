"""랑데부 해싱(HRW)을 RFC 8584 와 Thaler·Ravishankar(1998)의 Wrand 로 구현해 잰다.

1) 노드 10대에 키 10만 개 — 부하 분포
2) 노드 하나를 뺄 때 — 옮겨지는 키와, 그 키를 받는 노드
3) 노드 하나를 더할 때 — 새 노드로 가는 키
4) 조회 비용 — 노드 수에 비례 (해시 링의 이진 탐색과 비교)
5) 주소가 최상위 비트만 다른 두 노드 — 논문 정리 8의 동률
6) 가중치를 곱하는 방식과 -1/ln(u) 방식 — 용량 1:2 노드의 실제 몫
7) 약한 가중 함수 — crc32(key) XOR 주소
"""
import bisect
import hashlib
import ipaddress
import math
import statistics
import time
import zlib

KEY_COUNT = 100_000
KEYS = [f"obj-{i}" for i in range(KEY_COUNT)]
MASK_31 = 0x7FFF_FFFF


def digest31(key: str) -> int:
    """RFC 8584 3.2절: CRC-32 를 구하고 최상위 비트를 버린 31비트 요약."""
    return zlib.crc32(key.encode()) & MASK_31


def wrand(server_addr: int, key_digest: int) -> int:
    """논문 식 (16) / RFC 8584 3.2절. BSD rand 를 두 번 돌린 것과 같다."""
    seeded = (1103515245 * server_addr + 12345) & MASK_31
    return (1103515245 * (seeded ^ key_digest) + 12345) & MASK_31


def addr(text: str) -> int:
    return int(ipaddress.IPv4Address(text))


def hrw_owner(nodes: list[int], key_digest: int) -> int:
    # 동률이면 주소가 작은 쪽 (RFC 8584 3.2절)
    return max(nodes, key=lambda s: (wrand(s, key_digest), -s))


def assign(nodes: list[int], digests: list[int]) -> list[int]:
    return [hrw_owner(nodes, d) for d in digests]


def load_stats(owners: list[int], nodes: list[int]) -> tuple[float, float, float]:
    counts = [owners.count(n) for n in nodes]
    mean = len(owners) / len(nodes)
    return max(counts) / mean, min(counts) / mean, statistics.pstdev(counts) / mean


def name(node: int) -> str:
    return str(ipaddress.IPv4Address(node))


def md5_64(text: str) -> int:
    return int.from_bytes(hashlib.md5(text.encode()).digest()[:8], "big")


class HashRing:
    """비교용 해시 링. 노드마다 점 vnode_count 개, 시계 방향 첫 점이 주인."""

    def __init__(self, nodes: list[int], vnode_count: int) -> None:
        points = sorted(
            (md5_64(f"{name(n)}#{v}"), n) for n in nodes for v in range(vnode_count)
        )
        self.positions = [p for p, _ in points]
        self.owners = [n for _, n in points]

    def route(self, key: str) -> int:
        i = bisect.bisect_right(self.positions, md5_64(key))
        return self.owners[i % len(self.owners)]


def section(title: str) -> None:
    print()
    print(title)


def main() -> None:
    digests = [digest31(k) for k in KEYS]
    nodes = [addr(f"10.0.0.{i}") for i in range(1, 11)]

    section("[0] 키 obj-42 의 노드별 가중치 (노드 4대) — 도식의 숫자")
    d42 = digest31("obj-42")
    print(f"    D(obj-42) = {d42:,}")
    four = [addr(f"10.0.0.{i}") for i in range(1, 5)]
    for rank, n in enumerate(sorted(four, key=lambda s: -wrand(s, d42)), 1):
        print(f"    {rank}위 {name(n):<10} Wrand = {wrand(n, d42):>13,}")

    section("[1] 노드 10대, 키 100,000개 — HRW 부하")
    owners = assign(nodes, digests)
    for n in nodes:
        print(f"    {name(n):<10} {owners.count(n):>6,}")
    top, bottom, cv = load_stats(owners, nodes)
    print(f"    최대/평균 {top:.3f}  최소/평균 {bottom:.3f}  변동계수 {cv:.4f}")

    section("[2] 10.0.0.3 을 뺄 때")
    removed = addr("10.0.0.3")
    rest = [n for n in nodes if n != removed]
    owners_after = assign(rest, digests)
    moved = [(a, b) for a, b in zip(owners, owners_after) if a != b]
    from_removed = sum(1 for a, _ in moved if a == removed)
    print(f"    옮겨진 키 {len(moved):,} ({len(moved) / KEY_COUNT:.2%})")
    print(f"    그중 빠진 노드의 키 {from_removed:,}  다른 노드끼리 이동 {len(moved) - from_removed:,}")
    receivers = {}
    for _, b in moved:
        receivers[b] = receivers.get(b, 0) + 1
    print("    받은 노드별 키 수:")
    for n in rest:
        print(f"      {name(n):<10} {receivers.get(n, 0):>5,}")
    share = [receivers.get(n, 0) / len(moved) for n in rest]
    print(f"    가장 많이 받은 노드 몫 {max(share):.2%}  가장 적게 받은 노드 몫 {min(share):.2%}")

    section("[3] 10.0.0.11 을 더할 때")
    added = addr("10.0.0.11")
    owners_plus = assign(nodes + [added], digests)
    moved_plus = [(a, b) for a, b in zip(owners, owners_plus) if a != b]
    to_new = sum(1 for _, b in moved_plus if b == added)
    print(f"    옮겨진 키 {len(moved_plus):,} ({len(moved_plus) / KEY_COUNT:.2%}), 이상값 1/11 = {1 / 11:.2%}")
    print(f"    그중 새 노드로 {to_new:,}  다른 노드끼리 이동 {len(moved_plus) - to_new:,}")

    section("[4] 조회 1건당 가중치 계산 수와 시간 — 키 2,000개 평균")
    sample = KEYS[:2000]
    sample_digests = digests[:2000]
    print(f"    {'노드 수':>6} {'HRW 계산':>9} {'HRW µs':>9} {'링(점100) µs':>13}")
    for node_count in (10, 100, 1000):
        many = [addr("10.0.0.0") + i for i in range(1, node_count + 1)]
        ring = HashRing(many, 100)
        start = time.perf_counter()
        for d in sample_digests:
            hrw_owner(many, d)
        hrw_us = (time.perf_counter() - start) / len(sample) * 1e6
        start = time.perf_counter()
        for k in sample:
            ring.route(k)
        ring_us = (time.perf_counter() - start) / len(sample) * 1e6
        print(f"    {node_count:>6} {node_count:>9} {hrw_us:>9.1f} {ring_us:>13.2f}")

    section("[5] 최상위 비트만 다른 두 주소 — 10.0.0.5 와 138.0.0.5")
    a, b = addr("10.0.0.5"), addr("138.0.0.5")
    print(f"    10.0.0.5  = 0x{a:08X}, 138.0.0.5 = 0x{b:08X}, 하위 31비트 같음: {(a & MASK_31) == (b & MASK_31)}")
    ties = sum(1 for d in digests if wrand(a, d) == wrand(b, d))
    print(f"    두 주소의 가중치가 같은 키: {ties:,} / {KEY_COUNT:,}")
    pair_nodes = [addr(f"10.0.0.{i}") for i in range(1, 11)] + [b]
    pair_owners = assign(pair_nodes, digests)
    print(f"    11대에 넣으면 138.0.0.5 가 맡는 키: {pair_owners.count(b):,}")

    section("[6] 용량 1:2 인 두 노드 — 가중치에 용량을 곱하면")
    small, big = addr("10.0.0.1"), addr("10.0.0.2")
    capacity = {small: 1.0, big: 2.0}

    def uniform(server: int, d: int) -> float:
        return (wrand(server, d) + 1) / (MASK_31 + 2)   # (0, 1) 열린 구간

    def multiply_owner(d: int) -> int:
        return max((small, big), key=lambda s: capacity[s] * uniform(s, d))

    def log_owner(d: int) -> int:
        return max((small, big), key=lambda s: -capacity[s] / math.log(uniform(s, d)))

    mult_big = sum(1 for d in digests if multiply_owner(d) == big)
    log_big = sum(1 for d in digests if log_owner(d) == big)
    print(f"    목표: 용량 2 노드가 2/3 = {2 / 3:.2%}")
    print(f"    용량 × u            : {mult_big / KEY_COUNT:.2%}")
    print(f"    용량 / (-ln u)      : {log_big / KEY_COUNT:.2%}")

    section("[7] 약한 가중 함수 — crc32(key) XOR 주소 를 가중치로 쓰면")
    weak_owners = [max(nodes, key=lambda s: d ^ s) for d in digests]
    for n in nodes:
        print(f"    {name(n):<10} {weak_owners.count(n):>6,}")


if __name__ == "__main__":
    main()
