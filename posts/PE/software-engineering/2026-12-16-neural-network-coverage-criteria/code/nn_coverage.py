"""작은 신경망에서 신경망 커버리지 척도 5가지와 코드 커버리지를 직접 계산한다.

망 구조: 입력 2 → 은닉1 3 (ReLU) → 은닉2 2 (ReLU) → 출력 2
가중치는 손으로 정해 두었다. 독자가 같은 값을 손으로 검산할 수 있게 하려는 것이다.
"""
import random
import sys
from itertools import combinations

W1 = [[1.0, 1.0], [1.0, -1.0], [-1.0, 0.5]]
B1 = [0.0, 0.2, -0.3]
W2 = [[1.0, -1.0, 0.5], [-0.5, 1.0, 1.0]]
B2 = [-0.2, 0.15]
W3 = [[1.0, -1.0], [-1.0, 1.0]]
B3 = [0.0, 0.0]

HIDDEN = [("h1", 3), ("h2", 2)]  # 커버리지는 은닉층 뉴런 5개를 대상으로 센다


def dense(w, b, x):
    return [sum(wi * xi for wi, xi in zip(row, x)) + bi for row, bi in zip(w, b)]


def relu(u):
    return [max(0.0, v) for v in u]


def forward(x):
    """층마다 (사전 활성값 u, ReLU 출력 v)를 돌려준다. 분기 없는 직선 코드다."""
    u1 = dense(W1, B1, x)
    v1 = relu(u1)
    u2 = dense(W2, B2, v1)
    v2 = relu(u2)
    logits = dense(W3, B3, v2)
    return [(u1, v1), (u2, v2)], logits


def neurons():
    return [(layer, i) for layer, (_, size) in enumerate(HIDDEN) for i in range(size)]


def name(n):
    return f"{HIDDEN[n[0]][0]}[{n[1]}]"


# --- 척도 계산 ---------------------------------------------------------------

def neuron_coverage(traces, t=0.0):
    """DeepXplore 정의: 어떤 입력에서든 출력이 t 를 넘은 뉴런의 비율."""
    hit = {n for n in neurons() for tr in traces if tr[n[0]][1][n[1]] > t}
    return hit


def scaled_threshold_coverage(traces, t=0.75):
    """DeepXplore 실험(§7.1)처럼 입력마다 층 안에서 min-max 로 [0,1] 에 맞춘 뒤 t 와 비교한다."""
    hit = set()
    for tr in traces:
        for layer, (_, v) in enumerate(tr):
            lo, hi = min(v), max(v)
            if hi == lo:
                continue  # 층 출력이 전부 같으면 척도를 정할 수 없다
            for i, vi in enumerate(v):
                if (vi - lo) / (hi - lo) > t:
                    hit.add((layer, i))
    return hit


def sign(tr, n):
    # Sun 외 식 (3): 사전 활성값이 ReLU 출력과 같으면(u >= 0) +1, 아니면 -1
    return 1 if tr[n[0]][0][n[1]] >= 0 else -1


def sign_change_coverage(traces):
    return {n for n in neurons() if len({sign(tr, n) for tr in traces}) == 2}


def value_change_coverage(traces, d):
    hit = set()
    for n in neurons():
        values = [tr[n[0]][1][n[1]] for tr in traces]
        if max(values) - min(values) > d:
            hit.add(n)
    return hit


def ss_pairs():
    return [((0, i), (1, j)) for i in range(3) for j in range(2)]


def ss_coverage(traces, others_in="condition"):
    """부호-부호 커버리지. 입력 쌍 (x1, x2) 가 뉴런 쌍 (앞 층 i, 뒤 층 j) 을 덮는 조건:
    - 앞 뉴런 i 의 부호가 바뀐다
    - others_in == "condition": 앞 층의 나머지 뉴런 부호는 그대로 (Sun 외 정의 4)
      others_in == "decision" : 뒤 층의 나머지 뉴런 부호는 그대로 (CT-AI 실러버스 문구)
    - 뒤 뉴런 j 의 부호가 바뀐다
    """
    hit = set()
    for a, b in combinations(traces, 2):
        for cond, dec in ss_pairs():
            if sign(a, cond) == sign(b, cond) or sign(a, dec) == sign(b, dec):
                continue
            if others_in == "condition":
                rest = [(0, k) for k in range(3) if k != cond[1]]
            else:
                rest = [(1, k) for k in range(2) if k != dec[1]]
            if all(sign(a, r) == sign(b, r) for r in rest):
                hit.add((cond, dec))
    return hit


# --- 코드 커버리지: forward() 의 줄 커버리지를 sys.settrace 로 잰다 -------------

def line_coverage(inputs):
    funcs = [forward, dense, relu]
    codes = {f.__code__: f for f in funcs}
    executed = set()

    def tracer(frame, event, arg):
        if frame.f_code in codes:
            if event == "line":
                executed.add((frame.f_code.co_name, frame.f_lineno))
            return tracer
        return None

    sys.settrace(tracer)
    for x in inputs:
        forward(x)
    sys.settrace(None)

    import inspect
    total = set()
    for f in funcs:
        lines, start = inspect.getsourcelines(f)
        for off, text in enumerate(lines):
            s = text.strip()
            if off == 0 or not s or s.startswith(('"""', "#")):
                continue
            total.add((f.__code__.co_name, start + off))
    return len(executed & total), len(total)


def report(title, hit, universe):
    names = ", ".join(sorted(name(n) if isinstance(n[0], int) else f"{name(n[0])}->{name(n[1])}" for n in hit))
    print(f"  {title:<34} {len(hit)}/{len(universe)} = {len(hit) / len(universe):6.1%}   [{names}]")


def all_measures(traces, d=1.0):
    report("뉴런 커버리지 (t=0)", neuron_coverage(traces, 0.0), neurons())
    report("임계값 커버리지 (t=0.75, 원값)", neuron_coverage(traces, 0.75), neurons())
    report("임계값 커버리지 (t=0.75, 층별 min-max)", scaled_threshold_coverage(traces, 0.75), neurons())
    report("부호 변경 커버리지", sign_change_coverage(traces), neurons())
    report(f"값 변경 커버리지 (d={d})", value_change_coverage(traces, d), neurons())
    report("부호-부호 커버리지 (Sun 외 정의 4)", ss_coverage(traces, "condition"), ss_pairs())
    report("부호-부호 커버리지 (실러버스 문구)", ss_coverage(traces, "decision"), ss_pairs())


def main():
    print(f"Python {sys.version.split()[0]}")
    print("망: 입력 2 → h1 3 (ReLU) → h2 2 (ReLU) → 출력 2, 커버리지 대상 뉴런 5개, 부호-부호 뉴런 쌍 6개")
    print()

    # 사전 활성값이 정확히 0 이 되는 입력은 부호가 애매해지므로 피했다
    tests = [(0.6, 0.4), (-0.6, 0.4), (0.4, -0.6), (-0.4, -0.6)]
    print("[1] 손으로 고른 입력 4개의 활성값")
    print("     입력 x          u(h1)                    v(h1)               u(h2)           v(h2)        클래스")
    traces = []
    for x in tests:
        tr, logits = forward(x)
        traces.append(tr)
        (u1, v1), (u2, v2) = tr
        fmt = lambda xs: "[" + ", ".join(f"{v:5.2f}" for v in xs) + "]"
        cls = 0 if logits[0] >= logits[1] else 1
        print(f"  ({x[0]:5.2f},{x[1]:5.2f})  {fmt(u1)}  {fmt(v1)}  {fmt(u2)}  {fmt(v2)}  {cls}")
    print()

    print("[2] 코드 커버리지 (forward·dense·relu 의 실행 줄)")
    for k in (1, 4):
        run, total = line_coverage(tests[:k])
        print(f"  입력 {k}개: {run}/{total} 줄 = {run / total:.0%}")
    print()

    print("[3] 입력 1개만 넣었을 때")
    all_measures(traces[:1])
    print()
    print("[4] 입력 4개를 넣었을 때")
    all_measures(traces)
    print()

    print("[5] 무작위 입력을 늘려 갈 때 (x 는 [-1, 1]^2 에서 균등, seed=7)")
    rng = random.Random(7)
    pool = [forward((rng.uniform(-1, 1), rng.uniform(-1, 1)))[0] for _ in range(200)]
    print("   입력 수   뉴런(t=0)  임계(원값)  부호변경  값변경(d=1)  SS(정의4)")
    for k in (1, 2, 5, 10, 50, 200):
        tr = pool[:k]
        row = [
            len(neuron_coverage(tr, 0.0)) / 5,
            len(neuron_coverage(tr, 0.75)) / 5,
            len(sign_change_coverage(tr)) / 5,
            len(value_change_coverage(tr, 1.0)) / 5,
            len(ss_coverage(tr, "condition")) / 6,
        ]
        print(f"  {k:6d}   " + "  ".join(f"{v:9.0%}" for v in row))


if __name__ == "__main__":
    main()
