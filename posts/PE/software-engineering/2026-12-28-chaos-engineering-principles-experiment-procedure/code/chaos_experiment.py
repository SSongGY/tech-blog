"""카오스 실험의 판정 방식과 폭발 반경을 모의 실험으로 확인한다.

서비스 하나가 60분 동안 요청을 받는다. 30분째부터 하위 서비스 하나를 실패시킨다.
폴백에 약점이 있는 세계와 없는 세계를 둘 다 만들어, 어떤 비교가 둘을 가르는지 본다.
"""

import math
import random
import sys

from dbshow import print_rows

SEED = 20261228
MINUTES = 60
INJECT_AT = 30  # 이 분부터 장애를 넣는다
RATE_START = 2000  # 0분의 분당 요청 수
RATE_END = 2600  # 59분의 분당 요청 수. 저녁 시간대라 요청이 늘어난다
BASE_SUCCESS = 0.995  # 평소 요청 성공률
WEAK_SUCCESS = 0.985  # 폴백에 약점이 있을 때, 장애를 맞은 요청의 성공률
Z_THRESHOLD = 1.96  # 양측 5% 유의수준
TRIALS = 1000  # 4번 표에서 시드를 바꿔 되풀이하는 횟수


def requests_at(minute: int) -> int:
    return round(RATE_START + (RATE_END - RATE_START) * minute / (MINUTES - 1))


def before_after(rng: random.Random, injected_success: float) -> tuple:
    """전체 요청에 장애를 넣고 주입 전 30분과 후 30분의 분당 성공 수를 견준다."""
    before, after, failed_after = [], [], 0
    for minute in range(MINUTES):
        total = requests_at(minute)
        if minute < INJECT_AT:
            before.append(rng.binomialvariate(total, BASE_SUCCESS))
        else:
            ok = rng.binomialvariate(total, injected_success)
            after.append(ok)
            failed_after += total - ok
    mean_before = sum(before) / len(before)
    mean_after = sum(after) / len(after)
    return mean_before, mean_after, failed_after


def z_score(ok_a: int, n_a: int, ok_b: int, n_b: int) -> float:
    """두 집단의 성공률 차이를 표준오차로 나눈 값 (두 비율의 z 검정)."""
    pooled = (ok_a + ok_b) / (n_a + n_b)
    stderr = math.sqrt(pooled * (1 - pooled) * (1 / n_a + 1 / n_b))
    return (ok_a / n_a - ok_b / n_b) / stderr


def control_vs_experiment(rng: random.Random, fraction: float, injected_success: float) -> tuple:
    """같은 30분 동안 요청의 fraction 씩을 대조군과 실험군으로 떼어 견준다."""
    n_control = n_experiment = ok_control = ok_experiment = 0
    for minute in range(INJECT_AT, MINUTES):
        total = requests_at(minute)
        in_experiment = rng.binomialvariate(total, fraction)
        in_control = rng.binomialvariate(total - in_experiment, fraction / (1 - fraction))
        n_experiment += in_experiment
        n_control += in_control
        ok_experiment += rng.binomialvariate(in_experiment, injected_success)
        ok_control += rng.binomialvariate(in_control, BASE_SUCCESS)
    return n_control, ok_control, n_experiment, ok_experiment


def percent(ok: int, total: int) -> str:
    return f"{100 * ok / total:.2f}%"


def main() -> None:
    print(f"Python {sys.version.split()[0]} · 시드 {SEED}")
    print(
        f"분당 요청 {RATE_START} -> {RATE_END} · 평소 성공률 {BASE_SUCCESS:.1%}"
        f" · 약점이 있을 때 {WEAK_SUCCESS:.1%} · 주입 구간 {MINUTES - INJECT_AT}분"
    )
    print()

    worlds = [("약점 없음", BASE_SUCCESS), ("약점 있음", WEAK_SUCCESS)]

    rows = []
    for name, injected_success in worlds:
        rng = random.Random(SEED)
        mean_before, mean_after, failed_after = before_after(rng, injected_success)
        change = 100 * (mean_after - mean_before) / mean_before
        rows.append((name, f"{mean_before:.1f}", f"{mean_after:.1f}", f"{change:+.1f}%", failed_after))
    print_rows(
        ["폴백", "주입 전 분당 성공", "주입 후 분당 성공", "변화", "주입 후 실패 요청"],
        rows,
        label="1 전후 비교 - 전체 요청에 주입",
    )

    rows = []
    for name, injected_success in worlds:
        rng = random.Random(SEED)
        n_c, ok_c, n_e, ok_e = control_vs_experiment(rng, 0.01, injected_success)
        z = z_score(ok_c, n_c, ok_e, n_e)
        verdict = "가설 기각" if abs(z) >= Z_THRESHOLD else "가설 유지"
        rows.append((name, n_c, percent(ok_c, n_c), n_e, percent(ok_e, n_e), f"{z:.2f}", verdict))
    print_rows(
        ["폴백", "대조군 요청", "대조군 성공률", "실험군 요청", "실험군 성공률", "z", "판정"],
        rows,
        label="2 대조군 대 실험군 - 요청의 1% 씩",
    )

    rows = []
    for fraction in (0.001, 0.01, 0.05, 0.20, 0.50):
        rng = random.Random(SEED)
        n_c, ok_c, n_e, ok_e = control_vs_experiment(rng, fraction, WEAK_SUCCESS)
        z = z_score(ok_c, n_c, ok_e, n_e)
        verdict = "가설 기각" if abs(z) >= Z_THRESHOLD else "가설 유지"
        rows.append(
            (f"{fraction:.1%}", n_e, n_e - ok_e, percent(ok_c, n_c), percent(ok_e, n_e), f"{z:.2f}", verdict)
        )
    print_rows(
        ["실험군 비율", "실험군 요청", "실험군 실패", "대조군 성공률", "실험군 성공률", "z", "판정"],
        rows,
        label="3 폭발 반경 - 약점이 있는 세계에서 실험군 비율을 바꿈",
    )

    # 한 번의 결과는 우연일 수 있으므로 시드만 바꿔 같은 실험을 되풀이한다
    rows = []
    for fraction in (0.001, 0.01, 0.05, 0.20, 0.50):
        rejected = {BASE_SUCCESS: 0, WEAK_SUCCESS: 0}
        failed = 0
        for trial in range(TRIALS):
            for injected_success in rejected:
                rng = random.Random(SEED + trial)
                n_c, ok_c, n_e, ok_e = control_vs_experiment(rng, fraction, injected_success)
                if ok_c + ok_e < n_c + n_e and abs(z_score(ok_c, n_c, ok_e, n_e)) >= Z_THRESHOLD:
                    rejected[injected_success] += 1
                if injected_success == WEAK_SUCCESS:
                    failed += n_e - ok_e
        rows.append(
            (
                f"{fraction:.1%}",
                f"{failed / TRIALS:.1f}",
                f"{100 * rejected[WEAK_SUCCESS] / TRIALS:.1f}%",
                f"{100 * rejected[BASE_SUCCESS] / TRIALS:.1f}%",
            )
        )
    print_rows(
        ["실험군 비율", "실험군 실패(평균)", "약점 있음: 기각한 비율", "약점 없음: 기각한 비율"],
        rows,
        label=f"4 같은 실험을 {TRIALS}번 반복",
    )


if __name__ == "__main__":
    main()
