"""GAN 가치 함수 검산 — Goodfellow et al. 2014 의 명제 1·정리 1 을 이산 분포로 직접 계산한다.

x 가 0~4 다섯 값만 갖는 세계를 둔다. 기댓값이 전부 유한 합이라 근사 없이 계산된다.

1) 명제 1: G 를 고정하면 V(D, G) 를 최대로 하는 D 는 p_data / (p_data + p_g)
2) 정리 1: C(G) = V(D*, G) = -log 4 + 2 * JSD(p_data || p_g), p_g = p_data 일 때 최소 -log 4
3) 생성자 손실 두 가지의 기울기 크기 — log(1 - D) 는 D 가 0 에 가까울 때 기울기가 사라진다
4) 알고리즘 1 을 표 형태 모수로 돌린다 — D 를 매번 최적으로 둘 때와 k 번만 갱신할 때
5) 한 최빈값에 몰린 p_g 의 C(G) — 목적 함수의 최적점이 아니다
"""
import math

P_DATA = [0.10, 0.40, 0.05, 0.40, 0.05]
P_G_START = [0.20, 0.20, 0.20, 0.20, 0.20]
LEARNING_RATE = 0.5
REPORT_STEPS = (0, 10, 100, 1000, 5000)


def value(d: list, p_data: list, p_g: list) -> float:
    """V(D, G) = E_data[log D(x)] + E_g[log(1 - D(x))] — 논문 식 (1) 을 x 공간에서 쓴 꼴."""
    return sum(pd * math.log(dx) + pg * math.log(1.0 - dx)
               for dx, pd, pg in zip(d, p_data, p_g) if pd + pg > 0)


def optimal_discriminator(p_data: list, p_g: list) -> list:
    """명제 1 의 닫힌 식. p_data + p_g = 0 인 점은 V 에 기여하지 않으므로 0.5 로 둔다."""
    return [pd / (pd + pg) if pd + pg > 0 else 0.5 for pd, pg in zip(p_data, p_g)]


def grid_search_discriminator(p_data: list, p_g: list, grid: int = 10000) -> list:
    """닫힌 식을 쓰지 않고, x 마다 D(x) 를 1/grid 간격으로 훑어 V 를 최대로 하는 값을 찾는다."""
    best = []
    for pd, pg in zip(p_data, p_g):
        candidates = [k / grid for k in range(1, grid)]
        best.append(max(candidates, key=lambda dx: pd * math.log(dx) + pg * math.log(1 - dx)))
    return best


def kl_divergence(p: list, q: list) -> float:
    return sum(px * math.log(px / qx) for px, qx in zip(p, q) if px > 0)


def js_divergence(p: list, q: list) -> float:
    mid = [(px + qx) / 2 for px, qx in zip(p, q)]
    return 0.5 * kl_divergence(p, mid) + 0.5 * kl_divergence(q, mid)


def softmax(theta: list) -> list:
    peak = max(theta)
    exps = [math.exp(t - peak) for t in theta]
    total = sum(exps)
    return [e / total for e in exps]


def sigmoid(a: float) -> float:
    return 1.0 / (1.0 + math.exp(-a))


def generator_step(theta: list, d: list) -> list:
    """p_g = softmax(theta) 로 두고 E_g[log(1 - D)] 를 theta 에 대해 한 걸음 내린다."""
    p_g = softmax(theta)
    loss_terms = [math.log(1.0 - dx) for dx in d]
    mean_loss = sum(pg * term for pg, term in zip(p_g, loss_terms))
    return [t - LEARNING_RATE * pg * (term - mean_loss)
            for t, pg, term in zip(theta, p_g, loss_terms)]


def discriminator_step(logits: list, p_g: list) -> list:
    """D = sigmoid(logit) 로 두고 V 를 logit 에 대해 한 걸음 올린다."""
    return [a + LEARNING_RATE * (pd * (1 - sigmoid(a)) - pg * sigmoid(a))
            for a, pd, pg in zip(logits, P_DATA, p_g)]


def train(discriminator_steps: int) -> dict:
    """discriminator_steps = 0 이면 매 반복마다 D 를 명제 1 의 최적값으로 둔다."""
    theta = [math.log(p) for p in P_G_START]
    logits = [0.0] * len(P_DATA)
    history = {}
    for step in range(max(REPORT_STEPS) + 1):
        p_g = softmax(theta)
        if discriminator_steps == 0:
            d = optimal_discriminator(P_DATA, p_g)
        else:
            for _ in range(discriminator_steps):
                logits = discriminator_step(logits, p_g)
            d = [sigmoid(a) for a in logits]
        if step in REPORT_STEPS:
            history[step] = (js_divergence(P_DATA, p_g), max(abs(dx - 0.5) for dx in d))
        theta = generator_step(theta, d)
    return history


def fmt(values: list, digits: int = 4) -> str:
    return "[" + ", ".join(f"{v:.{digits}f}" for v in values) + "]"


def main() -> None:
    print(f"p_data = {fmt(P_DATA, 2)}")
    print(f"-log 4 = {-math.log(4):.6f}")
    print()

    print("[1] 명제 1 — G 고정 시 최적 판별자")
    p_g = [0.30, 0.10, 0.30, 0.10, 0.20]
    closed = optimal_discriminator(P_DATA, p_g)
    searched = grid_search_discriminator(P_DATA, p_g)
    print(f"    p_g                    = {fmt(p_g, 2)}")
    print(f"    p_data/(p_data+p_g)    = {fmt(closed)}")
    print(f"    격자 탐색으로 찾은 D   = {fmt(searched)}")
    print(f"    V(닫힌 식 D)           = {value(closed, P_DATA, p_g):.6f}")
    print(f"    V(격자 D)              = {value(searched, P_DATA, p_g):.6f}")
    for label, shift in (("전부 +0.05", 0.05), ("전부 -0.05", -0.05)):
        moved = [min(max(dx + shift, 1e-6), 1 - 1e-6) for dx in closed]
        print(f"    V(닫힌 식 D 를 {label}) = {value(moved, P_DATA, p_g):.6f}")
    print()

    print("[2] 정리 1 — C(G) = V(D*, G) 와 -log 4 + 2*JSD 대조")
    cases = [
        ("p_g = p_data", P_DATA),
        ("균등", P_G_START),
        ("[1]의 p_g", p_g),
        ("겹치지 않음", [0.0, 0.0, 1.0, 0.0, 0.0]),
    ]
    print(f"    {'p_g':<14} {'C(G)':>10} {'-log4+2JSD':>11} {'JSD':>9}  D*")
    for label, case in cases:
        if label == "겹치지 않음":
            data = [0.5, 0.5, 0.0, 0.0, 0.0]
        else:
            data = P_DATA
        d_star = optimal_discriminator(data, case)
        # log(0) 을 피하려고 D* 가 0 또는 1 인 점은 극한값(기여 0)으로 처리한다
        c_value = sum((pd * math.log(dx) if pd > 0 else 0.0)
                      + (pg * math.log(1 - dx) if pg > 0 else 0.0)
                      for dx, pd, pg in zip(d_star, data, case))
        jsd = js_divergence(data, case)
        print(f"    {label:<14} {c_value:>10.6f} {-math.log(4) + 2 * jsd:>11.6f} {jsd:>9.6f}  {fmt(d_star, 3)}")
    print(f"    JSD 의 상한 log 2 = {math.log(2):.6f} (두 분포가 겹치지 않을 때)")
    print()

    print("[3] 생성자 손실의 기울기 — 판별자 출력 D = sigmoid(a) 의 로짓 a 에 대한 미분 크기")
    print(f"    {'D(G(z))':>8} {'|d/da log(1-D)| = D':>21} {'|d/da log D| = 1-D':>20}")
    for d_fake in (0.001, 0.01, 0.1, 0.5, 0.9):
        print(f"    {d_fake:>8} {d_fake:>21.3f} {1 - d_fake:>20.3f}")
    print()

    print("[4] 알고리즘 1 을 표 형태 모수로 — JSD(p_data || p_g) 와 max|D - 1/2|")
    runs = [("D 매번 최적", 0), ("k = 1", 1), ("k = 5", 5)]
    results = {label: train(k) for label, k in runs}
    header = "    " + f"{'반복':>6}" + "".join(f"  {label + ' JSD':>16} {'max|D-.5|':>10}"
                                               for label, _k in runs)
    print(header)
    for step in REPORT_STEPS:
        row = f"    {step:>6}"
        for label, _k in runs:
            jsd, gap = results[label][step]
            row += f"  {jsd:>16.2e} {gap:>10.4f}"
        print(row)
    print()

    print("[5] 최빈값 하나에 몰린 생성자 — 데이터는 두 봉우리(x=1, x=3)")
    collapsed = [0.0, 1.0, 0.0, 0.0, 0.0]
    two_peaks = [0.0, 0.5, 0.0, 0.5, 0.0]
    jsd = js_divergence(two_peaks, collapsed)
    print(f"    p_data = {fmt(two_peaks, 1)}, p_g = {fmt(collapsed, 1)}")
    print(f"    JSD = {jsd:.6f}, C(G) = {-math.log(4) + 2 * jsd:.6f} (최소 {-math.log(4):.6f})")
    d_star = optimal_discriminator(two_peaks, collapsed)
    print(f"    이때 D* = {fmt(d_star, 3)}")


if __name__ == "__main__":
    main()
