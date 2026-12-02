"""실루엣 계수 검산 — 1차원 점 7개를 네 가지로 나눠 s(i)와 평균을 계산한다.

거리는 절댓값 차이를 쓴다. 손으로 따라 계산할 수 있어야 하므로 분수로 계산하고
소수는 출력할 때만 만든다.
"""

import platform
from fractions import Fraction

POINTS = [1, 2, 3, 5, 8, 9, 10]

# 군집 번호는 POINTS 와 같은 순서다
PARTITIONS = [
    ("가", "k=2, 5를 왼쪽 군집에", [0, 0, 0, 0, 1, 1, 1]),
    ("나", "k=2, 5를 오른쪽 군집에", [0, 0, 0, 1, 1, 1, 1]),
    ("다", "k=3, 5를 혼자 둔다", [0, 0, 0, 1, 2, 2, 2]),
    ("라", "k=4, 왼쪽을 한 번 더 쪼갠다", [0, 0, 1, 2, 3, 3, 3]),
]


def mean_distance(point, others):
    return Fraction(sum(abs(point - other) for other in others), len(others))


def silhouette_values(points, labels):
    """점마다 (a, b, s)를 돌려준다. 혼자인 군집은 a가 없으므로 s = 0 으로 둔다."""
    clusters = {}
    for point, label in zip(points, labels):
        clusters.setdefault(label, []).append(point)

    rows = []
    for index, (point, label) in enumerate(zip(points, labels)):
        own_others = [p for j, p in enumerate(points) if labels[j] == label and j != index]
        b = min(mean_distance(point, members) for other, members in clusters.items() if other != label)
        if not own_others:
            rows.append((point, label, None, b, Fraction(0)))
            continue
        a = mean_distance(point, own_others)
        rows.append((point, label, a, b, (b - a) / max(a, b)))
    return rows


def show(value):
    return "    -" if value is None else f"{float(value):5.2f}"


def main():
    print(f"환경: Python {platform.python_version()}")
    print(f"데이터(1차원): {POINTS}   거리: |x - y|")
    print()

    summary = []
    for name, description, labels in PARTITIONS:
        rows = silhouette_values(POINTS, labels)
        average = sum(row[4] for row in rows) / len(rows)
        summary.append((name, description, len(set(labels)), average))

        print(f"[분할 {name}] {description}")
        print("    점  군집   a(i)   b(i)   s(i)")
        for point, label, a, b, s in rows:
            print(f"  {point:4d}  {label:4d}  {show(a)}  {show(b)}  {float(s):5.2f}")
        print(f"  평균 실루엣 = {float(average):.4f}")
        print()

    print("분할별 평균 실루엣")
    for name, description, k, average in summary:
        print(f"  {name}  k={k}  {float(average):.4f}  {description}")
    best = max(summary, key=lambda item: item[3])
    print(f"가장 큰 값: 분할 {best[0]} (k={best[2]})")


if __name__ == "__main__":
    main()
