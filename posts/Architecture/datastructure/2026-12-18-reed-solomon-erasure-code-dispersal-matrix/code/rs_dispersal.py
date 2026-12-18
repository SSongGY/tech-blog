"""Reed-Solomon 소거 부호 — 분산 행렬이 '어떤 m개를 잃어도' 복구되는지 전수로 확인한다.

근거: Plank, CS-96-332(1997 튜토리얼)와 Plank·Ding, CS-03-504(2003 정정 노트).
GF(2^w) 곱셈은 튜토리얼 그림 4의 로그 표 방식을 그대로 옮겼다.
"""

import itertools
import random

PRIM_POLY = {4: 0o23, 8: 0o435}  # 튜토리얼 그림 4의 prim_poly_4, prim_poly_8


class GaloisField:
    def __init__(self, w):
        self.w = w
        self.size = 1 << w
        self.log = [None] * self.size
        self.ilog = [None] * self.size
        b = 1
        for log in range(self.size - 1):
            self.log[b] = log
            self.ilog[log] = b
            b <<= 1
            if b & self.size:
                b ^= PRIM_POLY[w]

    def mul(self, a, b):
        if a == 0 or b == 0:
            return 0
        return self.ilog[(self.log[a] + self.log[b]) % (self.size - 1)]

    def div(self, a, b):
        if a == 0:
            return 0
        return self.ilog[(self.log[a] - self.log[b]) % (self.size - 1)]

    def power(self, a, e):
        result = 1
        for _ in range(e):
            result = self.mul(result, a)
        return result


def is_invertible(gf, matrix):
    """가우스 소거로 정칙인지 본다. 덧셈·뺄셈은 XOR 이다."""
    m = [row[:] for row in matrix]
    n = len(m)
    for col in range(n):
        pivot = next((r for r in range(col, n) if m[r][col]), None)
        if pivot is None:
            return False
        m[col], m[pivot] = m[pivot], m[col]
        inv = gf.div(1, m[col][col])
        m[col] = [gf.mul(x, inv) for x in m[col]]
        for r in range(n):
            if r != col and m[r][col]:
                factor = m[r][col]
                m[r] = [x ^ gf.mul(factor, y) for x, y in zip(m[r], m[col])]
    return True


def invert(gf, matrix):
    n = len(matrix)
    m = [row[:] + [int(i == j) for j in range(n)] for i, row in enumerate(matrix)]
    for col in range(n):
        pivot = next(r for r in range(col, n) if m[r][col])
        m[col], m[pivot] = m[pivot], m[col]
        inv = gf.div(1, m[col][col])
        m[col] = [gf.mul(x, inv) for x in m[col]]
        for r in range(n):
            if r != col and m[r][col]:
                factor = m[r][col]
                m[r] = [x ^ gf.mul(factor, y) for x, y in zip(m[r], m[col])]
    return [row[n:] for row in m]


def tutorial_matrix(gf, n, m):
    """1997 튜토리얼: 단위행렬 n행 아래에 m x n 방데르몽드 F 를 붙인다.

    F 의 원소는 f[i][j] = j^(i-1) (i = 1..m, j = 1..n) 형태로 넣었다.
    """
    identity = [[int(i == j) for j in range(n)] for i in range(n)]
    vander = [[gf.power(j, i) for j in range(1, n + 1)] for i in range(m)]
    return identity + vander


def corrected_matrix(gf, n, m):
    """2003 정정 노트 3절: (n+m) x n 방데르몽드 a[i][j] = i^j 를 열 연산으로 바꾼다."""
    a = [[gf.power(i, j) for j in range(n)] for i in range(n + m)]

    def col(j):
        return [row[j] for row in a]

    def set_col(j, values):
        for row, v in zip(a, values):
            row[j] = v

    for i in range(n):
        if a[i][i] == 0:  # 노트: i 번째 원소가 0 이면 오른쪽에서 0 아닌 열과 바꾼다
            k = next(k for k in range(i + 1, n) if a[i][k])
            ci, ck = col(i), col(k)
            set_col(i, ck)
            set_col(k, ci)
        inv = gf.div(1, a[i][i])
        if a[i][i] != 1:
            set_col(i, [gf.mul(inv, x) for x in col(i)])
        for j in range(n):
            if j != i and a[i][j]:
                factor = a[i][j]
                cj, ci = col(j), col(i)
                set_col(j, [x ^ gf.mul(factor, y) for x, y in zip(cj, ci)])
    return a


def count_bad_subsets(gf, matrix, n):
    total = bad = 0
    first_bad = None
    for keep in itertools.combinations(range(len(matrix)), n):
        total += 1
        if not is_invertible(gf, [matrix[r] for r in keep]):
            bad += 1
            if first_bad is None:
                first_bad = keep
    return total, bad, first_bad


def encode(gf, matrix, data_words):
    return [
        _dot(gf, row, data_words) for row in matrix
    ]


def _dot(gf, row, words):
    acc = 0
    for coef, word in zip(row, words):
        acc ^= gf.mul(coef, word)
    return acc


def main():
    gf4 = GaloisField(4)
    print("[1] GF(2^4) 로그 표 — 튜토리얼 표 1과 대조")
    print("  gflog [1..15] :", gf4.log[1:])
    print("  gfilog[0..14] :", gf4.ilog[:15])
    print("  3*7 =", gf4.mul(3, 7), " 13*10 =", gf4.mul(13, 10),
          " 13/10 =", gf4.div(13, 10), " 3/7 =", gf4.div(3, 7))

    print("\n[2] n=3, m=3, GF(2^4) — 두 행렬")
    for name, build in (("튜토리얼", tutorial_matrix), ("정정 노트", corrected_matrix)):
        mat = build(gf4, 3, 3)
        print(f"  {name} 행렬 A (6x3):")
        for idx, row in enumerate(mat):
            print(f"    장치 {idx}: {row}")

    print("\n[3] 장치 6개 중 3개만 남는 조합 전수 검사 — 남은 행렬이 정칙인가")
    for name, build in (("튜토리얼", tutorial_matrix), ("정정 노트", corrected_matrix)):
        total, bad, first = count_bad_subsets(gf4, build(gf4, 3, 3), 3)
        print(f"  {name:<6}: {total}가지 중 복구 불가 {bad}가지  첫 예: 남은 장치 {first}")

    print("\n[4] GF(2^8), n+m <= 16 인 모든 (n, m) — 복구 불가 조합이 있는가")
    gf8 = GaloisField(8)
    for name, build in (("튜토리얼", tutorial_matrix), ("정정 노트", corrected_matrix)):
        broken = []
        checked = 0
        for n in range(2, 12):
            for m in range(2, 7):
                if n + m > 16:
                    continue
                checked += 1
                _, bad, _ = count_bad_subsets(gf8, build(gf8, n, m), n)
                if bad:
                    broken.append((n, m, bad))
        print(f"  {name:<6}: (n, m) {checked}쌍 중 문제 있는 쌍 {len(broken)}개")
        for n, m, bad in broken[:4]:
            total = len(list(itertools.combinations(range(n + m), n)))
            print(f"      n={n:>2}, m={m}: {total}가지 중 {bad}가지 복구 불가")

    print("\n[5] 실제 데이터 — n=4, m=2, GF(2^8), 장치당 8바이트 (seed=11)")
    rng = random.Random(11)
    n, m = 4, 2
    mat = corrected_matrix(gf8, n, m)
    devices = [bytes(rng.randrange(256) for _ in range(8)) for _ in range(n)]
    stored = [bytearray(8) for _ in range(n + m)]
    for pos in range(8):
        words = encode(gf8, mat, [d[pos] for d in devices])
        for idx, word in enumerate(words):
            stored[idx][pos] = word
    ok = 0
    for lost in itertools.combinations(range(n + m), m):
        alive = [i for i in range(n + m) if i not in lost]
        inv = invert(gf8, [mat[i] for i in alive])
        recovered = [bytearray(8) for _ in range(n)]
        for pos in range(8):
            survivors = [stored[i][pos] for i in alive]
            for k in range(n):
                recovered[k][pos] = _dot(gf8, inv[k], survivors)
        ok += [bytes(r) for r in recovered] == devices
    total = len(list(itertools.combinations(range(n + m), m)))
    print(f"  장치 2개를 잃는 {total}가지 전부에서 원본 복구: {ok}/{total}")
    print("  데이터 장치 0:", devices[0].hex(), " 검사 장치 4:", bytes(stored[4]).hex())

    print("\n[6] 장치 2개 고장을 견디는 저장 비용 — 데이터 4개 분량 기준")
    print("  3중 복제     : 4 x 3 = 12 장치분 (저장 효율 33%)")
    print(f"  RS n=4, m=2  : 4 + 2 = {n + m} 장치분 (저장 효율 {n / (n + m):.0%})")


if __name__ == "__main__":
    main()
