"""머클 트리를 RFC 6962 정의대로 구현하고, 복제본 비교에 드는 해시 수를 센다.

1) RFC 6962 2.1.3절 예제(잎 7개)의 포함 증명 경로를 그대로 재현한다
2) 포함 증명 검증 — 경로만으로 루트를 다시 계산한다, 값 하나를 바꾸면 실패한다
3) 경로 길이 — 잎 수 n 에 따라 ceil(log2 n)
4) 복제본 두 개(키 1만 개)에서 값이 다른 키 k 개를 찾는 데 비교한 해시 수
5) 키 하나를 끼워 넣으면 — 위치로 자르는 트리는 뒤쪽 잎이 전부 밀린다
6) 키 범위를 고정한 버킷 트리로 같은 일을 하면
7) 잎·내부 노드 접두 바이트(0x00·0x01)를 빼면 다른 목록이 같은 루트를 갖는다
"""
import hashlib
import math
import random

LEAF_PREFIX = b"\x00"
NODE_PREFIX = b"\x01"


def sha256(data: bytes) -> bytes:
    return hashlib.sha256(data).digest()


def split_point(n: int) -> int:
    """n 보다 작은 가장 큰 2의 거듭제곱 (RFC 6962 2.1절의 k)."""
    k = 1
    while k * 2 < n:
        k *= 2
    return k


def mth(entries: list[bytes]) -> bytes:
    n = len(entries)
    if n == 0:
        return sha256(b"")
    if n == 1:
        return sha256(LEAF_PREFIX + entries[0])
    k = split_point(n)
    return sha256(NODE_PREFIX + mth(entries[:k]) + mth(entries[k:]))


def audit_path(m: int, entries: list[bytes]) -> list[bytes]:
    """RFC 6962 2.1.1절 PATH(m, D[n]) 를 그대로 옮긴 것."""
    n = len(entries)
    if n == 1:
        return []
    k = split_point(n)
    if m < k:
        return audit_path(m, entries[:k]) + [mth(entries[k:])]
    return audit_path(m - k, entries[k:]) + [mth(entries[:k])]


def verify_inclusion(index: int, size: int, entry: bytes, path: list[bytes], root: bytes) -> bool:
    """경로를 아래에서 위로 쓰면서 루트를 다시 만든다. 형제가 왼쪽인지 오른쪽인지는 index·size 로 정해진다."""
    def rebuild(m: int, n: int, path_left: list[bytes]) -> bytes:
        if n == 1:
            return sha256(LEAF_PREFIX + entry)
        k = split_point(n)
        sibling = path_left[-1]
        if m < k:
            return sha256(NODE_PREFIX + rebuild(m, k, path_left[:-1]) + sibling)
        return sha256(NODE_PREFIX + sibling + rebuild(m - k, n - k, path_left[:-1]))
    if len(path) != path_length(index, size):
        return False
    return rebuild(index, size, path) == root


def path_length(m: int, n: int) -> int:
    length = 0
    while n > 1:
        k = split_point(n)
        if m < k:
            n = k
        else:
            m, n = m - k, n - k
        length += 1
    return length


# ---------- 1)~2) RFC 예제 ----------

def rfc_example():
    entries = [f"d{i}".encode() for i in range(7)]
    # RFC 6962 2.1.3절 그림의 이름표: 잎 a~f 와 j(=d6), 내부 g h i k l
    labels = {}
    for name, index in zip("abcdef", range(6)):
        labels[mth([entries[index]])] = name
    labels[mth([entries[6]])] = "j"
    labels[mth(entries[0:2])] = "g"
    labels[mth(entries[2:4])] = "h"
    labels[mth(entries[4:6])] = "i"
    labels[mth(entries[0:4])] = "k"
    labels[mth(entries[4:7])] = "l"

    print("[1] RFC 6962 2.1.3절 예제 — 잎 7개의 포함 증명 경로")
    for index in (0, 3, 4, 6):
        path = audit_path(index, entries)
        print(f"    d{index}: [{', '.join(labels[h] for h in path)}]")
    root = mth(entries)
    print(f"    루트 = {root.hex()[:16]}…")
    print()

    print("[2] 포함 증명 검증")
    path = audit_path(3, entries)
    print(f"    d3 와 경로 3개로 루트 재계산      → {verify_inclusion(3, 7, b'd3', path, root)}")
    print(f"    값을 d3x 로 바꿔 같은 경로로       → {verify_inclusion(3, 7, b'd3x', path, root)}")
    print(f"    d3 를 위치 2 라고 주장하면         → {verify_inclusion(2, 7, b'd3', path, root)}")
    print()


def path_lengths():
    print("[3] 포함 증명 경로 길이 (잎 위치별 최솟값~최댓값) vs ceil(log2 n)")
    for n in (7, 8, 1000, 10_000, 1_000_000):
        lengths = {path_length(m, n) for m in (0, n // 3, n // 2, n - 1)}
        print(f"    n={n:>9,} : {min(lengths)}~{max(lengths)}개, ceil(log2 n) = {math.ceil(math.log2(n))}")
    print()


# ---------- 4)~6) 복제본 비교 ----------

class Node:
    __slots__ = ("digest", "left", "right", "lo", "hi")

    def __init__(self, digest, left=None, right=None, lo=0, hi=0):
        self.digest, self.left, self.right, self.lo, self.hi = digest, left, right, lo, hi


def build_tree(leaves: list[bytes], lo: int = 0) -> Node:
    """잎 해시 목록에서 RFC 6962 와 같은 모양의 트리를 만든다. 비교할 때 내부 노드가 필요해 노드를 남긴다."""
    n = len(leaves)
    if n == 1:
        return Node(leaves[0], lo=lo, hi=lo + 1)
    k = split_point(n)
    left = build_tree(leaves[:k], lo)
    right = build_tree(leaves[k:], lo + k)
    return Node(sha256(NODE_PREFIX + left.digest + right.digest), left, right, lo, lo + n)


def compare(a: Node, b: Node, stats: dict, out: list) -> None:
    """두 트리를 루트부터 내려가며 비교한다. 같은 노드면 그 아래는 보지 않는다."""
    stats["hashes"] += 1
    if a.digest == b.digest:
        return
    if a.left is None or b.left is None or (a.hi - a.lo) != (b.hi - b.lo):
        out.append((a.lo, a.hi))
        return
    compare(a.left, b.left, stats, out)
    compare(a.right, b.right, stats, out)


def leaf_hash(key: str, value: str) -> bytes:
    return sha256(LEAF_PREFIX + key.encode() + b"=" + value.encode())


def make_replica(rng: random.Random, n: int) -> dict[str, str]:
    return {f"user:{i:06d}": f"v{rng.randrange(10**9)}" for i in range(n)}


def positional_tree(replica: dict[str, str]) -> Node:
    keys = sorted(replica)
    return build_tree([leaf_hash(k, replica[k]) for k in keys])


def diff_by_tree(a: dict[str, str], b: dict[str, str], tree_fn) -> tuple[int, int]:
    stats = {"hashes": 0}
    ranges: list = []
    compare(tree_fn(a), tree_fn(b), stats, ranges)
    leaves_flagged = sum(hi - lo for lo, hi in ranges)
    return stats["hashes"], leaves_flagged


def anti_entropy():
    n = 10_000
    print(f"[4] 복제본 두 개(키 {n:,}개)에서 값이 다른 키 찾기 — 위치로 자르는 RFC 모양 트리")
    print("      다른 키 |   비교한 해시 | 다르다고 짚은 잎 | 전수 비교(잎 해시)")
    for k in (0, 1, 10, 100, 1000):
        rng = random.Random(7)
        a = make_replica(rng, n)
        b = dict(a)
        for key in rng.sample(sorted(a), k):
            b[key] = a[key] + "*"
        hashes, flagged = diff_by_tree(a, b, positional_tree)
        print(f"    {k:>8,} | {hashes:>13,} | {flagged:>16,} | {n:>10,}")
    print()

    rng = random.Random(7)
    a = make_replica(rng, n)
    b = dict(a)
    b["user:000000a"] = "new"            # 정렬하면 두 번째 자리에 끼어든다
    del b["user:009999"]                # 잎 수를 같게 맞춰 트리 모양을 같게 한다
    hashes, flagged = diff_by_tree(a, b, positional_tree)
    print("[5] 앞쪽에 키 하나를 끼우고 맨 끝 키 하나를 지우면 (실제로 다른 키 2개)")
    print(f"    위치 트리   : 비교한 해시 {hashes:,} · 다르다고 짚은 잎 {flagged:,}")

    buckets = 1024

    def bucket_tree(replica: dict[str, str]) -> Node:
        # 키의 해시로 버킷을 고정한다. 키가 늘거나 줄어도 다른 버킷의 잎은 그대로다
        contents: list[list[str]] = [[] for _ in range(buckets)]
        for key in sorted(replica):
            slot = int.from_bytes(sha256(key.encode())[:4], "big") % buckets
            contents[slot].append(key + "=" + replica[key])
        return build_tree([sha256(LEAF_PREFIX + "\n".join(c).encode()) for c in contents])

    hashes_b, flagged_b = diff_by_tree(a, b, bucket_tree)
    print(f"    버킷 트리   : 비교한 해시 {hashes_b:,} · 다르다고 짚은 버킷 {flagged_b:,} (버킷 {buckets}개, 버킷당 평균 키 {n / buckets:.1f}개)")
    print()

    print(f"[6] 버킷 트리로 [4]를 다시 — 다른 키 k 개")
    print("      다른 키 |   비교한 해시 | 다르다고 짚은 버킷 | 그 버킷의 키(전송 대상)")
    for k in (1, 10, 100, 1000):
        rng = random.Random(7)
        a = make_replica(rng, n)
        b = dict(a)
        for key in rng.sample(sorted(a), k):
            b[key] = a[key] + "*"
        stats = {"hashes": 0}
        ranges: list = []
        compare(bucket_tree(a), bucket_tree(b), stats, ranges)
        flagged_slots = {lo for lo, _ in ranges}
        keys_in = sum(1 for key in a
                      if int.from_bytes(sha256(key.encode())[:4], "big") % buckets in flagged_slots)
        print(f"    {k:>8,} | {stats['hashes']:>13,} | {len(flagged_slots):>18,} | {keys_in:>8,}")
    print()


# ---------- 7) 접두 바이트 ----------

def domain_separation():
    def mth_plain(entries: list[bytes]) -> bytes:
        n = len(entries)
        if n == 1:
            return sha256(entries[0])
        k = split_point(n)
        return sha256(mth_plain(entries[:k]) + mth_plain(entries[k:]))

    four = [b"alice", b"bob", b"carol", b"dave"]
    # 내부 노드 바로 아래 두 해시를 이어 붙인 64바이트를 '데이터' 로 내민다
    forged = [sha256(b"alice") + sha256(b"bob"), sha256(b"carol") + sha256(b"dave")]
    forged_rfc = [mth([b"alice"]) + mth([b"bob"]), mth([b"carol"]) + mth([b"dave"])]

    print("[7] 잎 4개 목록과, 그 아래층 해시를 이어 붙인 잎 2개 목록의 루트")
    print(f"    접두 없음 : 4개 {mth_plain(four).hex()[:16]}… / 2개 {mth_plain(forged).hex()[:16]}… → 같은가 {mth_plain(four) == mth_plain(forged)}")
    print(f"    RFC 6962  : 4개 {mth(four).hex()[:16]}… / 2개 {mth(forged_rfc).hex()[:16]}… → 같은가 {mth(four) == mth(forged_rfc)}")


def main():
    rfc_example()
    path_lengths()
    anti_entropy()
    domain_separation()


if __name__ == "__main__":
    main()
