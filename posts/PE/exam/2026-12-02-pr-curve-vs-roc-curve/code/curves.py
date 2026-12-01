"""같은 모델 점수로 ROC 곡선과 PR 곡선을 그리고, 음성만 10배로 늘렸을 때 두 곡선이
어떻게 달라지는지 계산한다.

점수 분포는 그대로 두고 음성 건수만 늘리므로 '모델 성능은 같고 클래스 비율만 바뀐'
상황이 된다. 분수로 계산해 곡선 면적에 부동소수점 오차가 끼지 않게 했다.
"""
import platform
from fractions import Fraction

# 양성 10건·음성 10건의 모델 점수. 두 분포가 일부 겹치게 골랐다 —
# 완전히 갈리면 두 곡선 모두 꼭짓점에 붙어 비교할 것이 없다.
POSITIVE_SCORES = [0.95, 0.90, 0.85, 0.80, 0.70, 0.65, 0.55, 0.45, 0.35, 0.20]
NEGATIVE_SCORES = [0.75, 0.60, 0.50, 0.40, 0.30, 0.25, 0.15, 0.10, 0.08, 0.05]


def curve_points(positive_scores, negative_scores):
    """임계값을 점수 내림차순으로 하나씩 내리며 (임계값, TP, FP, FN, TN)을 모은다."""
    thresholds = sorted(set(positive_scores + negative_scores), reverse=True)
    total_pos, total_neg = len(positive_scores), len(negative_scores)
    rows = []
    for threshold in thresholds:
        tp = sum(score >= threshold for score in positive_scores)
        fp = sum(score >= threshold for score in negative_scores)
        rows.append((threshold, tp, fp, total_pos - tp, total_neg - fp))
    return rows


def roc_auc(rows, total_pos, total_neg):
    """ROC 면적. 점 사이를 직선으로 이어 사다리꼴로 더한다."""
    area, prev_tpr, prev_fpr = Fraction(0), Fraction(0), Fraction(0)
    for _, tp, fp, _, _ in rows:
        tpr, fpr = Fraction(tp, total_pos), Fraction(fp, total_neg)
        area += (fpr - prev_fpr) * (tpr + prev_tpr) / 2
        prev_tpr, prev_fpr = tpr, fpr
    return area


def average_precision(rows, total_pos):
    """AP = Σ (R_n − R_{n−1}) · P_n. PR 공간은 직선 보간이 성립하지 않으므로 계단으로 더한다."""
    area, prev_recall = Fraction(0), Fraction(0)
    for _, tp, fp, _, _ in rows:
        recall = Fraction(tp, total_pos)
        precision = Fraction(tp, tp + fp)
        area += (recall - prev_recall) * precision
        prev_recall = recall
    return area


def report(title, positive_scores, negative_scores, show_rows):
    total_pos, total_neg = len(positive_scores), len(negative_scores)
    rows = curve_points(positive_scores, negative_scores)
    print(f"[{title}] 양성 {total_pos} : 음성 {total_neg}")
    if show_rows:
        print(f"{'임계값':>6} {'TP':>3} {'FP':>4} {'FN':>3} {'TN':>4}"
              f" {'TPR=재현율':>10} {'FPR':>7} {'정밀도':>7}")
    for threshold, tp, fp, fn, tn in rows:
        if show_rows:
            print(f"{threshold:>6.2f} {tp:>3} {fp:>4} {fn:>3} {tn:>4}"
                  f" {tp / total_pos:>10.3f} {fp / total_neg:>7.3f} {tp / (tp + fp):>7.3f}")
    auc = roc_auc(rows, total_pos, total_neg)
    ap = average_precision(rows, total_pos)
    baseline = Fraction(total_pos, total_pos + total_neg)
    print(f"ROC-AUC            {float(auc):.4f}   (무작위 기준선 0.5000)")
    print(f"AP (PR 면적)        {float(ap):.4f}   (무작위 기준선 P/(P+N) = {float(baseline):.4f})")
    print()
    return rows, auc, ap


def main():
    print(f"Python {platform.python_version()}")
    print()
    balanced_rows, auc_b, ap_b = report("균형", POSITIVE_SCORES, NEGATIVE_SCORES, True)
    # 같은 점수의 음성을 10번 복제한다 — 모델이 음성을 다루는 방식은 그대로다
    _, auc_i, ap_i = report("음성 10배", POSITIVE_SCORES, NEGATIVE_SCORES * 10, False)

    print("[같은 임계값에서 두 데이터 비교]")
    print(f"{'임계값':>6} {'재현율':>6} {'FPR':>6} {'정밀도(균형)':>12} {'정밀도(음성10배)':>15}")
    for threshold, tp, fp, _, _ in balanced_rows:
        recall = tp / len(POSITIVE_SCORES)
        fpr = fp / len(NEGATIVE_SCORES)
        print(f"{threshold:>6.2f} {recall:>6.2f} {fpr:>6.2f}"
              f" {tp / (tp + fp):>12.3f} {tp / (tp + fp * 10):>15.3f}")
    print()
    print(f"ROC-AUC 변화  {float(auc_b):.4f} -> {float(auc_i):.4f}  (같다: {auc_b == auc_i})")
    print(f"AP 변화       {float(ap_b):.4f} -> {float(ap_i):.4f}")


if __name__ == "__main__":
    main()
