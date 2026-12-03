"""Myers(1986) O(ND) diff 를 논문 그림 2 그대로 구현하고 difflib·git 과 대조한다.

1) 논문 예제 A=abcabba, B=cbabac — D 와 편집 스크립트
2) 무작위 짧은 문자열 2,000쌍 — Myers D 가 동적 계획법(LCS) 최솟값과 같은지
3) 같은 2,000쌍에서 difflib SequenceMatcher 가 낸 편집 수가 최소보다 큰 경우
4) difflib 자동 정크 휴리스틱 — 200줄 이상에서 흔한 줄이 정크가 될 때
5) 일의 양 — 바꾼 줄 수 D 를 늘리며 Myers 가 훑은 대각선 수와 뱀 길이를 센다
6) 같은 파일을 git diff --no-index 의 myers·minimal·patience·histogram 으로
"""
import difflib
import os
import random
import subprocess
import sys
import tempfile

PAPER_A = "abcabba"
PAPER_B = "cbabac"


def myers_trace(a, b, counter=None):
    """논문 그림 2의 탐욕 알고리즘. D 마다 V 사본을 남겨 경로를 되짚을 수 있게 한다.

    V[k] 는 대각선 k(= x - y)에서 가장 멀리 간 D-경로 끝의 x 다.
    counter 를 주면 (대각선 계산 횟수, 뱀에서 전진한 칸 수)를 센다.
    """
    n, m = len(a), len(b)
    max_d = n + m
    v = {1: 0}
    trace = []
    for d in range(max_d + 1):
        trace.append(dict(v))
        for k in range(-d, d + 1, 2):
            # 위(k+1)에서 내려오면 삽입, 왼쪽(k-1)에서 오면 삭제. 더 멀리 간 쪽을 고른다
            if k == -d or (k != d and v[k - 1] < v[k + 1]):
                x = v[k + 1]
            else:
                x = v[k - 1] + 1
            y = x - k
            if counter is not None:
                counter[0] += 1
            while x < n and y < m and a[x] == b[y]:
                x, y = x + 1, y + 1
                if counter is not None:
                    counter[1] += 1
            v[k] = x
            if x >= n and y >= m:
                return d, trace
    raise AssertionError("D 가 N+M 을 넘을 수 없다")


def myers_script(a, b):
    """trace 를 끝에서부터 되짚어 ('=', '-', '+') 편집 목록을 만든다."""
    d, trace = myers_trace(a, b)
    x, y = len(a), len(b)
    edits = []
    for depth in range(d, 0, -1):
        v = trace[depth]
        k = x - y
        if k == -depth or (k != depth and v[k - 1] < v[k + 1]):
            prev_k = k + 1
        else:
            prev_k = k - 1
        prev_x = v[prev_k]
        prev_y = prev_x - prev_k
        while x > prev_x and y > prev_y:
            edits.append(("=", a[x - 1]))
            x, y = x - 1, y - 1
        if x == prev_x:
            edits.append(("+", b[y - 1]))
        else:
            edits.append(("-", a[x - 1]))
        x, y = prev_x, prev_y
    while x > 0 and y > 0:
        edits.append(("=", a[x - 1]))
        x, y = x - 1, y - 1
    edits.reverse()
    return d, edits


def lcs_length(a, b):
    """검산용 O(NM) 동적 계획법."""
    prev = [0] * (len(b) + 1)
    for ch in a:
        cur = [0]
        for j, other in enumerate(b, 1):
            cur.append(prev[j - 1] + 1 if ch == other else max(prev[j], cur[j - 1]))
        prev = cur
    return prev[-1]


def difflib_cost(a, b, autojunk=True):
    """get_opcodes 를 삽입·삭제 개수로 환산한다. replace 는 지운 것 + 넣은 것."""
    matcher = difflib.SequenceMatcher(None, a, b, autojunk=autojunk)
    cost = 0
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag != "equal":
            cost += (i2 - i1) + (j2 - j1)
    return cost


def render(edits):
    return " ".join(f"{op}{ch}" for op, ch in edits)


def git_counts(a_lines, b_lines, algorithms):
    """git diff --no-index --numstat 으로 알고리즘별 (추가, 삭제) 줄 수를 얻는다."""
    result = {}
    with tempfile.TemporaryDirectory() as work_dir:
        path_a = os.path.join(work_dir, "a.txt")
        path_b = os.path.join(work_dir, "b.txt")
        with open(path_a, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(a_lines) + "\n")
        with open(path_b, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(b_lines) + "\n")
        for algorithm in algorithms:
            proc = subprocess.run(
                ["git", "diff", "--no-index", "--numstat",
                 f"--diff-algorithm={algorithm}", path_a, path_b],
                capture_output=True, text=True)
            added, deleted = proc.stdout.split()[:2]
            result[algorithm] = (int(added), int(deleted))
    return result


def mutate(lines, edit_count, rng, pool):
    """무작위 위치에 삭제·삽입을 edit_count 번 가한다."""
    out = list(lines)
    for _ in range(edit_count):
        if out and rng.random() < 0.5:
            del out[rng.randrange(len(out))]
        else:
            out.insert(rng.randrange(len(out) + 1), pool(rng))
    return out


def main():
    git_version = subprocess.run(["git", "--version"], capture_output=True, text=True).stdout.strip()
    print(f"Python {sys.version.split()[0]} · {git_version}\n")

    print(f"[1] 논문 예제 A={PAPER_A} (N={len(PAPER_A)}), B={PAPER_B} (M={len(PAPER_B)})")
    d, edits = myers_script(PAPER_A, PAPER_B)
    common = "".join(ch for op, ch in edits if op == "=")
    print(f"    D = {d}, 공통 부분열 = {common} (길이 {len(common)}), N+M-2L = "
          f"{len(PAPER_A) + len(PAPER_B) - 2 * len(common)}")
    print(f"    편집 스크립트: {render(edits)}")
    print(f"    difflib 편집 수 = {difflib_cost(PAPER_A, PAPER_B)}")

    rng = random.Random(1986)
    pairs = []
    for _ in range(2000):
        a = "".join(rng.choice("abc") for _ in range(rng.randint(4, 12)))
        b = "".join(rng.choice("abc") for _ in range(rng.randint(4, 12)))
        pairs.append((a, b))

    print("\n[2] 무작위 2,000쌍 (글자 a·b·c, 길이 4~12, 시드 1986) — Myers D 와 DP 최솟값")
    mismatch = sum(1 for a, b in pairs
                   if myers_trace(a, b)[0] != len(a) + len(b) - 2 * lcs_length(a, b))
    print(f"    D 가 N+M-2·LCS 와 다른 쌍: {mismatch}")

    print("\n[3] 같은 2,000쌍 — difflib 편집 수 - 최소 편집 수")
    excess_hist = {}
    worst = None
    for a, b in pairs:
        excess = difflib_cost(a, b) - myers_trace(a, b)[0]
        excess_hist[excess] = excess_hist.get(excess, 0) + 1
        if excess > 0:
            key = (len(a) + len(b), -excess, a, b)
            if worst is None or key < worst:
                worst = key
    for excess in sorted(excess_hist):
        print(f"    초과 {excess}: {excess_hist[excess]:>5}쌍")
    _, neg_excess, a, b = worst
    print(f"    초과가 있는 가장 짧은 쌍: A={a}, B={b}")
    d, edits = myers_script(a, b)
    print(f"      Myers  D={d}: {render(edits)}")
    matcher = difflib.SequenceMatcher(None, a, b)
    print(f"      difflib {difflib_cost(a, b)}: "
          + " ".join(f"{t}({a[i1:i2]}→{b[j1:j2]})" if t != "equal" else f"equal({a[i1:i2]})"
                     for t, i1, i2, j1, j2 in matcher.get_opcodes()))
    print(f"      difflib 가 처음 고른 가장 긴 연속 일치 블록: {matcher.find_longest_match()}")

    print("\n[4-1] 자동 정크 — 300줄 파일, 빈 줄이 매 5줄마다(20%), 가운데 3줄을 고침")
    lines_a = []
    for i in range(300):
        lines_a.append("" if i % 5 == 4 else f"line {i}")
    lines_b = list(lines_a)
    for i in (150, 151, 152):
        lines_b[i] = lines_b[i] + " changed"
    myers_d = myers_trace(lines_a, lines_b)[0]
    print(f"    Myers D = {myers_d}")
    for autojunk in (True, False):
        matcher = difflib.SequenceMatcher(None, lines_a, lines_b, autojunk=autojunk)
        print(f"    difflib autojunk={autojunk!s:<5}: 편집 수 {difflib_cost(lines_a, lines_b, autojunk):>3}, "
              f"정크로 본 줄 {sorted(matcher.bpopular)!r}")
    print("\n[4-2] 자동 정크 — 줄 종류가 5가지뿐인 300줄 파일, 삭제·삽입 3번 (시드 3)")
    kinds = ["{", "}", "", "return x;", "x++;"]
    rng_junk = random.Random(3)
    few_a = [rng_junk.choice(kinds) for _ in range(300)]
    few_b = mutate(few_a, 3, rng_junk, lambda r: r.choice(kinds))
    print(f"    Myers D = {myers_trace(few_a, few_b)[0]}  (A {len(few_a)}줄, B {len(few_b)}줄)")
    for autojunk in (True, False):
        matcher = difflib.SequenceMatcher(None, few_a, few_b, autojunk=autojunk)
        print(f"    difflib autojunk={autojunk!s:<5}: 편집 수 {difflib_cost(few_a, few_b, autojunk):>3}, "
              f"정크로 본 줄 {sorted(matcher.bpopular)!r}")

    print("\n[5] 일의 양 — N=2,000줄(서로 다른 줄), 삭제·삽입 e번 (시드 7)")
    print(f"    {'e':>5} {'D':>6} {'대각선 계산':>12} {'뱀 전진 칸':>10} {'(D+1)(D+2)/2':>14} {'N·M':>12}")
    base = [f"row {i}" for i in range(2000)]
    rng = random.Random(7)
    counter_new = iter(range(10**9))
    for edit_count in (1, 10, 100, 500):
        changed = mutate(base, edit_count, rng, lambda r: f"new {next(counter_new)}")
        counter = [0, 0]
        d, _ = myers_trace(base, changed, counter)
        print(f"    {edit_count:>5} {d:>6} {counter[0]:>12,} {counter[1]:>10,} "
              f"{(d + 1) * (d + 2) // 2:>14,} {len(base) * len(changed):>12,}")

    print("\n[6] git diff --no-index --numstat — 추가+삭제 줄 수")
    algorithms = ["myers", "minimal", "patience", "histogram"]
    print(f"    {'경우':<28} {'우리 Myers D':>12} " + " ".join(f"{a:>10}" for a in algorithms))
    cases = []
    cases.append(("논문 예제(글자 한 줄씩)", list(PAPER_A), list(PAPER_B)))
    cases.append(("[3]의 가장 짧은 쌍", list(worst[2]), list(worst[3])))
    cases.append(("[4-1] 빈 줄 20%", lines_a, lines_b))
    cases.append(("[4-2] 줄 종류 5가지", few_a, few_b))
    rng = random.Random(11)
    noisy_a = [rng.choice(["{", "}", "", "return x;", "x++;"]) for _ in range(3000)]
    noisy_b = mutate(noisy_a, 400, rng, lambda r: r.choice(["{", "}", "", "return x;", "x++;"]))
    cases.append(("흔한 줄 5종 3,000줄, 400번 고침", noisy_a, noisy_b))
    for label, a_lines, b_lines in cases:
        ours = myers_trace(a_lines, b_lines)[0]
        counts = git_counts(a_lines, b_lines, algorithms)
        print(f"    {label:<28} {ours:>12} " + " ".join(f"{sum(counts[a]):>10}" for a in algorithms))


if __name__ == "__main__":
    main()
