"""PR 공간에서 두 점 사이를 잇는 세 가지 방법의 면적을 비교한다.

  계단 합   AP = Σ (R_n − R_{n−1}) · P_n          (scikit-learn average_precision_score)
  직선 보간  두 점을 직선으로 잇고 사다리꼴로 더한다
  개수 보간  TP·FP 개수를 선형으로 늘리고 정밀도를 다시 계산한다 (Davis·Goadrich 2006)

개수 보간의 면적은 정밀도 P(t) = t / ((1+s)·t + c) 를 재현율에 대해 적분한 값이다.
s 는 국소 편향 (FP_B − FP_A)/(TP_B − TP_A), c = FP_A − s·TP_A 다.
"""
import math
import platform
from fractions import Fraction

# 기출 답안과 같은 점수. 음성은 같은 점수를 10번 복제해 1:10 으로 만든다.
POSITIVE_SCORES = [0.95, 0.90, 0.85, 0.80, 0.70, 0.65, 0.55, 0.45, 0.35, 0.20]
NEGATIVE_SCORES = [0.75, 0.60, 0.50, 0.40, 0.30, 0.25, 0.15, 0.10, 0.08, 0.05] * 10


def precision(tp, fp):
    return Fraction(tp, tp + fp)


def area_step(point_a, point_b, total_pos):
    """오른쪽 끝점의 정밀도로 구간 전체를 채운다."""
    (tp_a, _), (tp_b, fp_b) = point_a, point_b
    return Fraction(tp_b - tp_a, total_pos) * precision(tp_b, fp_b)


def area_linear(point_a, point_b, total_pos, precision_a=None):
    """두 점을 직선으로 이은 사다리꼴. precision_a 는 재현율 0 인 시작점에만 준다."""
    (tp_a, fp_a), (tp_b, fp_b) = point_a, point_b
    left = precision_a if precision_a is not None else precision(tp_a, fp_a)
    return Fraction(tp_b - tp_a, total_pos) * (left + precision(tp_b, fp_b)) / 2


def area_count(point_a, point_b, total_pos):
    """TP·FP 개수를 선형으로 늘린 곡선의 면적. 로그가 들어가므로 실수로 돌려준다."""
    (tp_a, fp_a), (tp_b, fp_b) = point_a, point_b
    if tp_a == tp_b:
        return 0.0
    skew = Fraction(fp_b - fp_a, tp_b - tp_a)
    offset = fp_a - skew * tp_a
    slope = 1 + skew
    if offset == 0:
        # 원점에서 출발하는 구간. 정밀도가 1/(1+s) 로 일정하다.
        return float(Fraction(tp_b - tp_a, total_pos) / slope)

    def antiderivative(tp):
        return tp / float(slope) - float(offset / slope**2) * math.log(float(slope * tp + offset))

    return (antiderivative(tp_b) - antiderivative(tp_a)) / total_pos


def area_count_trapezoid(point_a, point_b, total_pos):
    """논문의 방식. TP 를 1씩 늘린 중간 점을 만들고 그 사이를 사다리꼴로 더한다."""
    (tp_a, fp_a), (tp_b, fp_b) = point_a, point_b
    skew = Fraction(fp_b - fp_a, tp_b - tp_a)
    area = Fraction(0)
    for tp in range(tp_a, tp_b):
        left = Fraction(tp) / (tp + fp_a + skew * (tp - tp_a))
        right = Fraction(tp + 1) / (tp + 1 + fp_a + skew * (tp + 1 - tp_a))
        area += Fraction(1, total_pos) * (left + right) / 2
    return float(area)


def curve_areas(points, total_pos):
    """(TP, FP) 점 목록 전체의 세 가지 면적. 시작은 TP=0, FP=0 이다.

    직선 보간은 scikit-learn precision_recall_curve 처럼 재현율 0 에 정밀도 1 을 둔다.
    """
    step, linear, count = Fraction(0), Fraction(0), 0.0
    previous = (0, 0)
    for index, point in enumerate(points):
        step += area_step(previous, point, total_pos)
        start_precision = Fraction(1) if index == 0 else None
        linear += area_linear(previous, point, total_pos, start_precision)
        count += area_count(previous, point, total_pos)
        previous = point
    return float(step), float(linear), count


def operating_points(thresholds):
    return [(sum(score >= threshold for score in POSITIVE_SCORES),
             sum(score >= threshold for score in NEGATIVE_SCORES))
            for threshold in thresholds]


def show_paper_table():
    """Davis·Goadrich 논문 표 1 을 다시 계산하고, 같은 재현율의 직선 보간 값을 옆에 둔다."""
    total_pos = 20
    point_a, point_b = (5, 5), (10, 30)
    skew = Fraction(point_b[1] - point_a[1], point_b[0] - point_a[0])
    print("[1] 두 점 사이 — 양성 20, 음성 2000, A(TP 5, FP 5), B(TP 10, FP 30)")
    print(f"국소 편향 = (30-5)/(10-5) = {skew}  (양성 1건을 더 맞히는 데 음성 {skew}건이 따라온다)")
    print(f"{'TP':>4} {'FP':>4} {'재현율':>6} {'개수 보간':>9} {'직선 보간':>9} {'차이':>7}")
    precision_a, precision_b = precision(*point_a), precision(*point_b)
    for tp in range(point_a[0], point_b[0] + 1):
        fp = point_a[1] + skew * (tp - point_a[0])
        by_count = Fraction(tp) / (tp + fp)
        fraction_done = Fraction(tp - point_a[0], point_b[0] - point_a[0])
        by_line = precision_a + (precision_b - precision_a) * fraction_done
        print(f"{tp:>4} {int(fp):>4} {tp / total_pos:>8.2f} {float(by_count):>11.3f}"
              f" {float(by_line):>11.3f} {float(by_line - by_count):>+9.3f}")
    step = float(area_step(point_a, point_b, total_pos))
    linear = float(area_linear(point_a, point_b, total_pos))
    count = area_count(point_a, point_b, total_pos)
    count_trapezoid = area_count_trapezoid(point_a, point_b, total_pos)
    print(f"구간 면적  계단 합 {step:.5f}  개수 보간 {count:.5f}  직선 보간 {linear:.5f}")
    print(f"개수 보간을 중간 점 4개의 사다리꼴로 더하면 {count_trapezoid:.5f}")
    print(f"직선 보간 / 개수 보간 = {linear / count:.3f}")
    print()


def show_paper_figure():
    """논문 그림 6. 재현율 0.02·정밀도 1 인 점 하나와 끝점 (1, 0.008) 을 잇는다."""
    total_pos, total_neg = 433, 56164
    # 논문은 TP 개수를 적지 않았다. 재현율 0.02 에 가까운 정수 8·9 를 둘 다 본다.
    print("[2] 점이 하나뿐인 곡선 — 양성 433, 음성 56164, 재현율 0.02·정밀도 1 인 점 하나")
    print(f"끝점 정밀도 = 433/(433+56164) = {total_pos / (total_pos + total_neg):.4f}")
    print(f"{'점':<14} {'재현율':>6} {'계단 합':>7} {'개수 보간':>8} {'(사다리꼴)':>9} {'직선 보간':>8} {'직선/개수':>8}")
    for tp in (8, 9):
        points = [(tp, 0), (total_pos, total_neg)]
        step, linear, count = curve_areas(points, total_pos)
        count_trapezoid = (tp / total_pos
                           + area_count_trapezoid(points[0], points[1], total_pos))
        print(f"(TP {tp}, FP 0)   {tp / total_pos:>8.4f} {step:>9.3f} {count:>11.3f}"
              f" {count_trapezoid:>11.3f} {linear:>11.3f} {linear / count:>10.1f}")
    print()


def show_sampling_effect():
    """같은 모델 점수에서 임계값을 촘촘히 잡을 때와 3개만 잡을 때를 비교한다."""
    total_pos = len(POSITIVE_SCORES)
    all_thresholds = sorted(set(POSITIVE_SCORES + NEGATIVE_SCORES), reverse=True)
    cases = [
        (f"임계값 {len(all_thresholds)}개 (점수마다)", all_thresholds),
        ("임계값 3개 (0.75, 0.50, 0.20)", [0.75, 0.50, 0.20]),
        ("임계값 2개 (0.75, 0.20)", [0.75, 0.20]),
    ]
    print(f"[3] 같은 점수, 임계값 개수만 다르게 — 양성 {total_pos}, 음성 {len(NEGATIVE_SCORES)}")
    print(f"{'':<30} {'계단 합':>7} {'개수 보간':>8} {'직선 보간':>8}")
    for label, thresholds in cases:
        step, linear, count = curve_areas(operating_points(thresholds), total_pos)
        padding = " " * (30 - sum(2 if ord(ch) > 0x2E7F else 1 for ch in label))
        print(f"{label}{padding} {step:>9.4f} {count:>11.4f} {linear:>11.4f}")
    print()
    print("임계값 3개일 때의 점 (TP, FP):", operating_points([0.75, 0.50, 0.20]))


def main():
    print(f"Python {platform.python_version()}")
    print()
    show_paper_table()
    show_paper_figure()
    show_sampling_effect()


if __name__ == "__main__":
    main()
