"""매튜스 상관계수(MCC)를 다른 지표와 나란히 계산한다.

혼동행렬 네 칸만 있으면 되므로 표준 라이브러리만 쓴다.
분수(Fraction)로 계산해 반올림 오차가 비교를 흐리지 않게 한다.
"""

import math
import platform
from fractions import Fraction


def ratio(numerator, denominator):
    # 분모 0은 지표가 정의되지 않는 경우다. 0으로 메우면 '정의 안 됨'과 '최악'이 섞인다.
    return None if denominator == 0 else Fraction(numerator, denominator)


def metrics(tp, fp, fn, tn):
    recall = ratio(tp, tp + fn)
    specificity = ratio(tn, tn + fp)
    precision = ratio(tp, tp + fp)
    npv = ratio(tn, tn + fn)
    denominator = (tp + fp) * (tp + fn) * (tn + fp) * (tn + fn)
    mcc = None if denominator == 0 else (tp * tn - fp * fn) / math.sqrt(denominator)
    result = {
        "accuracy": ratio(tp + tn, tp + fp + fn + tn),
        "precision": precision,
        "recall": recall,
        "specificity": specificity,
        "f1": ratio(2 * tp, 2 * tp + fp + fn),
        "ba": None if None in (recall, specificity) else (recall + specificity) / 2,
        "bm": None if None in (recall, specificity) else recall + specificity - 1,
        "mk": None if None in (precision, npv) else precision + npv - 1,
        "mcc": mcc,
    }
    return result


def show(value, width=7):
    if value is None:
        return "정의안됨".rjust(width - 1)
    return f"{float(value):{width}.3f}"


HEADER = "  {:<22} {:>5} {:>5} {:>5} {:>6}  {:>7}{:>7}{:>7}{:>7}{:>7}".format(
    "경우", "TP", "FP", "FN", "TN", "정확도", "F1", "특이도", "균형정확", "MCC"
)


def row(label, tp, fp, fn, tn):
    m = metrics(tp, fp, fn, tn)
    print(
        f"  {label:<22} {tp:>5} {fp:>5} {fn:>5} {tn:>6}  "
        f"{show(m['accuracy'])}{show(m['f1'])}{show(m['specificity'])}{show(m['ba'])}{show(m['mcc'])}"
    )
    return m


print(f"Python {platform.python_version()}")
print()

print("[1] F1이 같은 네 모델 — TP·FP·FN은 고정하고 TN만 바꾼다")
print(HEADER)
for tn in (0, 5, 100, 900):
    row(f"TN={tn}", 90, 5, 5, tn)
print("  -> F1 = 2TP/(2TP+FP+FN) 에 TN이 없으므로 네 줄 모두 같다. MCC만 TN을 반영한다.")
print()

print("[2] 정확도·F1은 높은데 MCC는 0 근처 — Chicco·Jurman(2020) 사용 사례 A1의 수치")
print(HEADER)
row("A1", 90, 9, 1, 0)
row("전부 양성이라고 답함", 91, 9, 0, 0)
print("  -> 음성 9건을 하나도 못 거른다. 정확도 0.90, F1 0.95가 이를 가린다.")
print()

print("[3] 양성·음성 이름을 바꾸면 — 같은 모델, 같은 예측")
print(HEADER)
original = row("원래 (양성=사기)", 30, 20, 10, 940)
swapped = row("뒤집음 (양성=정상)", 940, 10, 20, 30)
print(f"  -> F1  {float(original['f1']):.3f} -> {float(swapped['f1']):.3f}  (달라진다)")
print(f"  -> MCC {original['mcc']:.3f} -> {swapped['mcc']:.3f}  (같다)")
print()

print("[4] 균형 정확도는 높은데 MCC가 낮은 경우 — 양성 비율 1%")
print(HEADER)
low_prev = row("TPR 0.95, TNR 0.95", 95, 495, 5, 9405)
print(f"  정밀도 {float(low_prev['precision']):.3f}  (양성 판정 590건 중 95건만 진짜)")
print("  -> 균형 정확도는 TPR·TNR만 보므로 0.95. 오경보 495건이 정밀도를 떨어뜨린 것은 MCC에만 나타난다.")
print()

print("[5] MCC² = BM × MK 확인 (BM = TPR+TNR-1, MK = PPV+NPV-1)")
for label, cells in (("[3] 원래", (30, 20, 10, 940)), ("[4]", (95, 495, 5, 9405)), ("[1] TN=100", (90, 5, 5, 100))):
    m = metrics(*cells)
    print(
        f"  {label:<12} BM {float(m['bm']):.4f}  MK {float(m['mk']):.4f}  "
        f"sqrt(BM*MK) {math.sqrt(m['bm'] * m['mk']):.4f}  MCC {m['mcc']:.4f}"
    )
print()

print("[6] 아무 정보 없는 분류기 — 양성 비율과 무관하게 MCC = 0")
print(HEADER)
for positives, negatives in ((500, 500), (100, 900), (10, 990)):
    # 실제 클래스를 보지 않고 절반을 양성이라고 찍는 분류기의 기대 혼동행렬
    tp, fn = positives // 2, positives - positives // 2
    fp, tn = negatives // 2, negatives - negatives // 2
    row(f"양성 {positives}/{positives + negatives}", tp, fp, fn, tn)
print("  -> 똑같이 쓸모없는 분류기인데 F1은 양성 비율을 따라 0.500에서 0.020까지 움직인다. MCC는 0에 머문다.")
