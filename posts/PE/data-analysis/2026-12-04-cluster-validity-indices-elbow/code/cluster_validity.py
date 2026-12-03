"""군집 타당성 지표 세 가지와 엘보 기법을 같은 데이터에서 계산해 비교한다.

표준 라이브러리만 쓴다. 식은 scikit-learn 1.9.1 사용자 안내서(2.3.11.5~2.3.11.7)의
정의를 그대로 옮겼다. 거리는 유클리드 거리다.

데이터는 세 가지다.
  가. 볼록한 군집 3개      — 세 지표와 엘보가 같은 k를 가리키는가
  나. 균등 난수(군집 없음)  — 구조가 없어도 엘보처럼 보이는 꺾임이 생기는가
  다. 동심원 고리 2개       — 정답 분할보다 k-평균 분할에 점수를 더 주는가
"""

import math
import platform
import random


# ---------- 데이터 ----------

def make_blobs(rng):
    centers = [(0.0, 0.0), (6.0, 0.0), (3.0, 5.0)]
    points, labels = [], []
    for label, (cx, cy) in enumerate(centers):
        for _ in range(50):
            points.append((rng.gauss(cx, 0.8), rng.gauss(cy, 0.8)))
            labels.append(label)
    return points, labels


def make_uniform(rng):
    return [(rng.uniform(0, 10), rng.uniform(0, 10)) for _ in range(150)]


def make_rings(rng):
    points, labels = [], []
    for label, radius in enumerate((1.0, 4.0)):
        for _ in range(100):
            angle = rng.uniform(0, 2 * math.pi)
            r = radius + rng.gauss(0, 0.15)
            points.append((r * math.cos(angle), r * math.sin(angle)))
            labels.append(label)
    return points, labels


# ---------- k-평균 ----------

def squared(p, q):
    return (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2


def centroid(members):
    return (sum(p[0] for p in members) / len(members),
            sum(p[1] for p in members) / len(members))


def kmeans_once(points, k, rng):
    # k-means++ 초기화: 이미 고른 중심에서 먼 점일수록 다음 중심으로 뽑힐 확률이 크다
    centers = [rng.choice(points)]
    while len(centers) < k:
        weights = [min(squared(p, c) for c in centers) for p in points]
        centers.append(rng.choices(points, weights=weights)[0])
    labels = None
    for _ in range(100):
        new_labels = [min(range(k), key=lambda j: squared(p, centers[j])) for p in points]
        if new_labels == labels:
            break
        labels = new_labels
        for j in range(k):
            members = [p for p, l in zip(points, labels) if l == j]
            if members:
                centers[j] = centroid(members)
    return labels


def kmeans(points, k, rng, restarts=10):
    # 초기값에 따라 국소해에 빠지므로 여러 번 돌려 WSS가 가장 작은 결과를 쓴다
    best = min((kmeans_once(points, k, rng) for _ in range(restarts)),
               key=lambda labels: wss(points, labels))
    return best


# ---------- 지표 ----------

def clusters_of(points, labels):
    groups = {}
    for p, l in zip(points, labels):
        groups.setdefault(l, []).append(p)
    return groups


def wss(points, labels):
    """군집 내 제곱합 = tr(W_k). k-평균의 inertia 와 같다."""
    return sum(squared(p, centroid(members))
               for members in clusters_of(points, labels).values() for p in members)


def silhouette(points, labels):
    groups = clusters_of(points, labels)
    total = 0.0
    for i, (p, own) in enumerate(zip(points, labels)):
        same = [q for j, q in enumerate(points) if labels[j] == own and j != i]
        if not same:
            continue  # 혼자인 군집의 s(i)는 0
        a = sum(math.dist(p, q) for q in same) / len(same)
        b = min(sum(math.dist(p, q) for q in members) / len(members)
                for label, members in groups.items() if label != own)
        total += (b - a) / max(a, b)
    return total / len(points)


def davies_bouldin(points, labels):
    groups = list(clusters_of(points, labels).values())
    centers = [centroid(m) for m in groups]
    spread = [sum(math.dist(p, c) for p in m) / len(m) for m, c in zip(groups, centers)]
    k = len(groups)
    return sum(max((spread[i] + spread[j]) / math.dist(centers[i], centers[j])
                   for j in range(k) if j != i) for i in range(k)) / k


def calinski_harabasz(points, labels):
    groups = list(clusters_of(points, labels).values())
    k, n = len(groups), len(points)
    overall = centroid(points)
    between = sum(len(m) * squared(centroid(m), overall) for m in groups)  # tr(B_k)
    within = wss(points, labels)                                            # tr(W_k)
    return (between / within) * (n - k) / (k - 1)


# ---------- 실행 ----------

def scan_k(name, points, rng):
    print(f"[{name}] n={len(points)}")
    print("   k        WSS   WSS(k)/WSS(k-1)   실루엣    DB      CH")
    previous = None
    for k in range(1, 7):
        labels = [0] * len(points) if k == 1 else kmeans(points, k, rng)
        w = wss(points, labels)
        ratio = "        -" if previous is None else f"{w / previous:9.3f}"
        if k == 1:
            print(f"  {k:2d}  {w:9.1f}         {ratio}       -       -        -")
        else:
            print(f"  {k:2d}  {w:9.1f}         {ratio}   {silhouette(points, labels):6.3f}"
                  f"  {davies_bouldin(points, labels):6.3f}  {calinski_harabasz(points, labels):7.1f}")
        previous = w
    print()


def compare_labels(name, points, candidates):
    print(f"[{name}] 같은 점, 다른 분할 (k=2)")
    print("  분할                 실루엣    DB      CH")
    for title, labels in candidates:
        print(f"  {title:<16}  {silhouette(points, labels):6.3f}  "
              f"{davies_bouldin(points, labels):6.3f}  {calinski_harabasz(points, labels):7.1f}")
    print()


def main():
    rng = random.Random(20261204)
    print(f"환경: Python {platform.python_version()} (표준 라이브러리만 사용)")
    print("지표 방향: 실루엣 클수록 좋음 / DB 작을수록 좋음 / CH 클수록 좋음 / WSS는 k가 늘면 항상 준다")
    print()

    blobs, _ = make_blobs(rng)
    scan_k("가. 볼록한 군집 3개", blobs, rng)

    uniform = make_uniform(rng)
    scan_k("나. 균등 난수 — 군집 없음", uniform, rng)

    rings, ring_labels = make_rings(rng)
    km_labels = kmeans(rings, 2, rng)
    agree = sum(1 for a, b in zip(ring_labels, km_labels) if a == b)
    agree = max(agree, len(rings) - agree)  # 군집 번호는 바뀌어도 같은 분할이다
    compare_labels("다. 동심원 고리 2개", rings,
                   [("정답(안쪽/바깥쪽)", ring_labels), ("k-평균 k=2", km_labels)])
    print(f"  k-평균 분할이 정답 분할과 일치하는 점: {agree}/{len(rings)}")


if __name__ == "__main__":
    main()
