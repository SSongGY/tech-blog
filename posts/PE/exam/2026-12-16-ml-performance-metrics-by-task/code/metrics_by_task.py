"""머신러닝 성능지표를 과업 유형(분류·회귀·군집)별로 계산한다.

지표 하나만 보면 같은 점수인 두 모델이, 다른 지표에서는 갈린다는 것을
작은 예제로 보이려는 스크립트다. 표준 라이브러리만 쓴다.
"""

import math
from itertools import combinations


def print_rows(title, rows):
    print(f"[{title}]")
    for name, values in rows:
        print(f"  {name:<10} " + "  ".join(values))
    print()


# ---------- 분류 ----------

def confusion(y_true, y_pred):
    tp = sum(1 for t, p in zip(y_true, y_pred) if t == 1 and p == 1)
    fp = sum(1 for t, p in zip(y_true, y_pred) if t == 0 and p == 1)
    fn = sum(1 for t, p in zip(y_true, y_pred) if t == 1 and p == 0)
    tn = sum(1 for t, p in zip(y_true, y_pred) if t == 0 and p == 0)
    return tp, fp, fn, tn


def log_loss(y_true, scores):
    total = 0.0
    for t, s in zip(y_true, scores):
        total += -(t * math.log(s) + (1 - t) * math.log(1 - s))
    return total / len(y_true)


def roc_auc(y_true, scores):
    # 양성·음성 한 쌍씩 비교해 양성 점수가 높으면 1, 같으면 0.5 (Mann-Whitney U 와 같은 값)
    pos = [s for t, s in zip(y_true, scores) if t == 1]
    neg = [s for t, s in zip(y_true, scores) if t == 0]
    wins = sum(1.0 if p > n else 0.5 if p == n else 0.0 for p in pos for n in neg)
    return wins / (len(pos) * len(neg))


def classification_demo():
    y_true = [1, 1, 1, 0, 0, 0, 0, 0]
    models = {
        "모델 P": [0.90, 0.80, 0.40, 0.30, 0.20, 0.10, 0.60, 0.10],
        "모델 Q": [0.55, 0.55, 0.45, 0.45, 0.45, 0.45, 0.55, 0.45],
    }
    print(f"실제 레이블   {y_true}")
    for name, scores in models.items():
        print(f"{name} 점수  {scores}")
    print()

    rows = []
    for name, scores in models.items():
        y_pred = [1 if s >= 0.5 else 0 for s in scores]
        tp, fp, fn, tn = confusion(y_true, y_pred)
        accuracy = (tp + tn) / len(y_true)
        precision = tp / (tp + fp)
        recall = tp / (tp + fn)
        f1 = 2 * tp / (2 * tp + fp + fn)
        rows.append((name, [
            f"TP={tp} FP={fp} FN={fn} TN={tn}",
            f"정확도={accuracy:.3f}",
            f"정밀도={precision:.3f}",
            f"재현율={recall:.3f}",
            f"F1={f1:.3f}",
            f"AUC={roc_auc(y_true, scores):.3f}",
            f"LogLoss={log_loss(y_true, scores):.3f}",
        ]))
    print_rows("분류 — 임계값 0.5", rows)


# ---------- 회귀 ----------

def regression_scores(y_true, y_pred):
    n = len(y_true)
    errors = [p - t for t, p in zip(y_true, y_pred)]
    mae = sum(abs(e) for e in errors) / n
    mse = sum(e * e for e in errors) / n
    rmse = math.sqrt(mse)
    mean = sum(y_true) / n
    ss_tot = sum((t - mean) ** 2 for t in y_true)
    r2 = 1 - sum(e * e for e in errors) / ss_tot
    mape = sum(abs(e) / abs(t) for t, e in zip(y_true, errors)) / n
    return errors, mae, mse, rmse, r2, mape


def regression_demo():
    y_true = [20, 22, 25, 30, 28, 35]
    mean = sum(y_true) / len(y_true)
    models = {
        "모델 A": [22, 20, 27, 28, 30, 33],   # 모든 점에서 2씩 틀린다
        "모델 B": [20, 22, 25, 30, 28, 47],   # 한 점에서만 12 틀린다
        "평균 예측": [mean] * len(y_true),
    }
    print(f"실제값       {y_true}")
    rows = []
    for name, y_pred in models.items():
        errors, mae, mse, rmse, r2, mape = regression_scores(y_true, y_pred)
        rows.append((name, [
            f"오차={[round(e, 2) for e in errors]}",
            f"MAE={mae:.3f}",
            f"MSE={mse:.3f}",
            f"RMSE={rmse:.3f}",
            f"R2={r2:.3f}",
            f"MAPE={mape * 100:.1f}%",
        ]))
    print_rows("회귀 — MAE 가 같은 두 모델", rows)

    # 실제값이 0 근처면 MAPE 가 한 점에 끌려간다
    y_small = [0.5, 20, 25, 30]
    y_pred_small = [1.5, 21, 26, 31]
    errors, mae, mse, rmse, r2, mape = regression_scores(y_small, y_pred_small)
    per_point = [abs(e) / abs(t) * 100 for t, e in zip(y_small, errors)]
    print("[회귀 — 실제값이 0 근처일 때 MAPE]")
    print(f"  실제값 {y_small}  예측값 {y_pred_small}")
    print(f"  점별 백분율 오차 {[round(p, 1) for p in per_point]}")
    print(f"  MAE={mae:.3f}  MAPE={mape * 100:.1f}%")
    print()


# ---------- 군집 ----------

def silhouette(points, labels):
    values = []
    for i, (x, c) in enumerate(zip(points, labels)):
        same = [abs(x - y) for j, (y, d) in enumerate(zip(points, labels)) if d == c and j != i]
        a = sum(same) / len(same)
        b = min(
            sum(abs(x - y) for y, d in zip(points, labels) if d == other)
            / sum(1 for d in labels if d == other)
            for other in set(labels) if other != c
        )
        values.append((b - a) / max(a, b))
    return sum(values) / len(values)


def adjusted_rand_index(truth, pred):
    pairs = list(combinations(range(len(truth)), 2))
    n_pairs = len(pairs)
    both = sum(1 for i, j in pairs if truth[i] == truth[j] and pred[i] == pred[j])
    same_truth = sum(1 for i, j in pairs if truth[i] == truth[j])
    same_pred = sum(1 for i, j in pairs if pred[i] == pred[j])
    expected = same_truth * same_pred / n_pairs
    maximum = (same_truth + same_pred) / 2
    return (both - expected) / (maximum - expected)


def clustering_demo():
    points = [1, 2, 3, 10, 11, 12]
    truth = [0, 0, 0, 1, 1, 1]
    results = {
        "군집 X": [0, 0, 0, 1, 1, 1],
        "군집 Y": [0, 0, 1, 1, 1, 1],
        "군집 Z": [0, 1, 0, 1, 0, 1],
    }
    print(f"좌표         {points}")
    print(f"정답 레이블  {truth}")
    rows = []
    for name, labels in results.items():
        rows.append((name, [
            f"레이블={labels}",
            f"실루엣={silhouette(points, labels):.3f}",
            f"ARI={adjusted_rand_index(truth, labels):.3f}",
        ]))
    print_rows("군집 — 정답 없이(실루엣) / 정답과 비교(ARI)", rows)


if __name__ == "__main__":
    classification_demo()
    regression_demo()
    clustering_demo()
