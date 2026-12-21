"""정규식 역추적 폭발(ReDoS) — 파이썬 re 로 실패 시간을 입력 길이별로 잰다.

1) (a+)+$ 가 'aaa...a!' 에서 실패하는 데 걸리는 시간 — 글자 하나에 몇 배인가
2) 같은 문자열을 묶는 방법의 수 (합성 수) — 역추적이 시도할 수 있는 분할의 수
3) 원자 그룹 (?>a+)+$, 소유 수량자 (a++)+$, 재작성 a+$ 로 같은 입력을 돌리면
4) re.match 와 re.search 의 차이 — 재작성한 a+$ 도 search 에서는 시작 위치마다 다시 돈다
5) 실무에서 자주 보이는 모양 ^(\\w+\\s?)*$ 도 같은 폭발을 하는가
측정 시간은 환경에 따라 흔들린다. 비율과 증가 모양을 본다.
"""
import itertools
import platform
import re
import sys
import time

NESTED_LENGTHS = [20, 22, 24, 26, 28]
LINEAR_LENGTHS = [1_000_000, 2_000_000, 4_000_000]
SEARCH_LENGTHS = [2_000, 4_000, 8_000]


def measure_seconds(func, repeat=3):
    best = None
    for _ in range(repeat):
        started = time.perf_counter()
        func()
        elapsed = time.perf_counter() - started
        best = elapsed if best is None else min(best, elapsed)
    return best


def print_table(headers, rows):
    widths = [max(len(str(h)), *(len(str(r[i])) for r in rows))
              for i, h in enumerate(headers)]
    print("  " + " | ".join(str(h).rjust(w) for h, w in zip(headers, widths)))
    print("  " + "-+-".join("-" * w for w in widths))
    for row in rows:
        print("  " + " | ".join(str(v).rjust(w) for v, w in zip(row, widths)))


def section_nested():
    print("== 1) (a+)+$ 가 'a' * n + '!' 에서 실패하는 시간 (re.match, n<24 는 3회 중 최소, 그 위는 1회) ==")
    pattern = re.compile(r"(a+)+$")
    rows = []
    previous = None
    for length in NESTED_LENGTHS:
        text = "a" * length + "!"
        seconds = measure_seconds(lambda: pattern.match(text), repeat=1 if length >= 24 else 3)
        ratio = "-" if previous is None else f"{seconds / previous:.2f}"
        rows.append((length, f"{seconds:.4f}", ratio))
        previous = seconds
    print_table(["n", "seconds", "x_prev(+2)"], rows)
    print()


def count_compositions(length):
    # 길이 n 의 문자열을 비지 않은 조각으로 자르는 방법: 사이 n-1 칸마다 자를지 말지
    return sum(1 for _ in itertools.product((False, True), repeat=length - 1))


def section_compositions():
    print("== 2) 'a' * n 을 (a+) 조각으로 나누는 방법의 수 ==")
    rows = []
    for length in [1, 2, 3, 4, 10, 20]:
        count = count_compositions(length) if length <= 20 else None
        rows.append((length, count, 2 ** (length - 1)))
    print_table(["n", "enumerated", "2^(n-1)"], rows)
    splits = []
    for cuts in itertools.product((False, True), repeat=2):
        pieces, current = [], "a"
        for cut in cuts:
            if cut:
                pieces.append(current)
                current = "a"
            else:
                current += "a"
        pieces.append(current)
        splits.append("[" + "][".join(pieces) + "]")
    print("  n=3 의 분할:", ", ".join(splits))
    print()


def section_fixes():
    print("== 3) 같은 입력, 패턴을 바꾸면 (re.match) ==")
    print("  파이썬:", sys.version.split()[0])
    candidates = [
        ("(?>a+)+$", re.compile(r"(?>a+)+$")),
        ("(a++)+$", re.compile(r"(a++)+$")),
        ("a+$", re.compile(r"a+$")),
        # a+$ 와 a++$ 의 차이는 '되돌려 줄 수 있는가' 하나뿐이다
        ("a++$", re.compile(r"a++$")),
    ]
    rows = []
    for label, pattern in candidates:
        for length in LINEAR_LENGTHS:
            text = "a" * length + "!"
            seconds = measure_seconds(lambda: pattern.match(text))
            rows.append((label, length, f"{seconds:.4f}"))
    print_table(["pattern", "n", "seconds"], rows)
    samples = ["", "a", "aaa", "aaa!", "aaab", "a" * 12, "a" * 12 + "!"]
    outcomes = {
        source: [re.match(source, s) is not None for s in samples]
        for source in [r"(a+)+$", r"(?>a+)+$", r"(a++)+$", r"a+$"]
    }
    print("  짧은 입력 7개의 일치 여부:")
    for source, result in outcomes.items():
        print(f"    {source:10} {result}")
    print("  네 패턴의 결과가 모두 같은가:", len({tuple(v) for v in outcomes.values()}) == 1)
    print()


def section_search():
    print("== 4) 재작성한 a+$ 도 re.search 에서는 ==")
    pattern = re.compile(r"a+$")
    rows = []
    for length in SEARCH_LENGTHS:
        text = "a" * length + "!"
        match_s = measure_seconds(lambda: pattern.match(text))
        search_s = measure_seconds(lambda: pattern.search(text))
        rows.append((length, f"{match_s:.5f}", f"{search_s:.4f}"))
    print_table(["n", "match_s", "search_s"], rows)
    print()


def section_realistic():
    print("== 5) ^(\\w+\\s?)*$ 에 'a' * n + '!' 를 넣으면 (re.match, 측정 횟수는 1절과 같다) ==")
    pattern = re.compile(r"^(\w+\s?)*$")
    rows = []
    previous = None
    for length in NESTED_LENGTHS:
        text = "a" * length + "!"
        seconds = measure_seconds(lambda: pattern.match(text), repeat=1 if length >= 24 else 3)
        ratio = "-" if previous is None else f"{seconds / previous:.2f}"
        rows.append((length, f"{seconds:.4f}", ratio))
        previous = seconds
    print_table(["n", "seconds", "x_prev(+2)"], rows)
    words = "hello world " * 2000
    print("  정상 입력('hello world ' * 2000, 24,000자) 시간:",
          f"{measure_seconds(lambda: pattern.match(words)):.4f}")
    print()


def main():
    print("환경:", "Python", sys.version.split()[0], "/", platform.system(), platform.release())
    print()
    section_nested()
    section_compositions()
    section_fixes()
    section_search()
    section_realistic()


if __name__ == "__main__":
    main()
