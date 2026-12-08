"""Gururangan 외(ACL 2020) 표 3·5·9 숫자를 다시 계산해 본문 주장과 맞춰 본다.

숫자는 논문 표에서 옮겨 적은 것이다(테스트 세트, ChemProt·RCT 는 micro-F1, 나머지는 macro-F1).
학습을 다시 돌리는 것이 아니라 "표가 본문 문장을 뒷받침하는가"를 계산으로 확인한다.

1) 표 5 — 과업 8개에서 DAPT·TAPT·DAPT+TAPT 가 RoBERTa 대비 얼마나 올랐나, 과업마다 무엇이 1등인가
2) 표 3 — 관련 없는 도메인으로 이어 학습(¬DAPT)하면 RoBERTa 보다 나빠지는 과업 수
3) 표 9 — DAPT 와 TAPT 의 학습 단계·저장 공간 비율을 본문 문장(약 60배, 5.8M 배)과 비교
"""

TASKS = [
    # (도메인, 과업, RoBERTa, DAPT, TAPT, DAPT+TAPT, ¬DAPT)  — 표 3·표 5
    ("BioMed", "ChemProt", 81.9, 84.2, 82.6, 84.4, 79.4),
    ("BioMed", "RCT", 87.2, 87.6, 87.7, 87.8, 86.9),
    ("CS", "ACL-ARC", 63.0, 75.4, 67.4, 75.6, 66.4),
    ("CS", "SciERC", 77.3, 80.8, 79.3, 81.3, 79.2),
    ("News", "HyperPartisan", 86.6, 88.2, 90.4, 90.0, 76.4),
    ("News", "AGNews", 93.9, 93.9, 94.5, 94.6, 93.5),
    ("Reviews", "Helpfulness", 65.1, 66.5, 68.5, 68.7, 65.1),
    ("Reviews", "IMDB", 95.0, 95.4, 95.5, 95.6, 94.1),
]
METHODS = ["DAPT", "TAPT", "DAPT+TAPT"]

# 표 5 의 HyperPartisan 표준편차 (5개 시드)
HYPERPARTISAN_STD = {"RoBERTa": 0.9, "DAPT": 5.9, "TAPT": 5.2, "DAPT+TAPT": 6.6}

# 표 9 — RCT-500 과업 (단계, 문서 수, 저장 공간 바이트)
DAPT_COST = {"steps": 12_500, "docs": 25_000_000, "storage": ("47", "GB")}
TAPT_COST = {"steps": 200, "docs": 500, "storage": ("80", "KB")}
UNIT_DECIMAL = {"KB": 10**3, "MB": 10**6, "GB": 10**9}
UNIT_BINARY = {"KB": 2**10, "MB": 2**20, "GB": 2**30}


def to_bytes(storage: tuple[str, str], units: dict[str, int]) -> int:
    value, unit = storage
    return int(value) * units[unit]


def report_gains() -> None:
    print("[1] 표 5 — RoBERTa 대비 상승폭 (점)과 과업별 1등")
    print(f"    {'과업':<14}{'DAPT':>7}{'TAPT':>7}{'D+T':>7}   1등")
    best_count = {name: 0 for name in METHODS}
    for domain, task, base, dapt, tapt, both, _ in TASKS:
        scores = {"DAPT": dapt, "TAPT": tapt, "DAPT+TAPT": both}
        top = max(scores.values())
        winners = [name for name, score in scores.items() if score == top]
        for name in winners:
            best_count[name] += 1
        gains = [score - base for score in scores.values()]
        print(f"    {task:<14}" + "".join(f"{gain:>+7.1f}" for gain in gains)
              + "   " + ", ".join(winners))
    print(f"    1등 횟수: {best_count}")
    no_gain = [task for _, task, base, dapt, *_ in TASKS if dapt <= base]
    print(f"    DAPT 가 RoBERTa 보다 오르지 않은 과업: {no_gain}")
    tapt_over_dapt = [task for _, task, _, dapt, tapt, *_ in TASKS if tapt > dapt]
    print(f"    TAPT 단독이 DAPT 보다 높은 과업: {tapt_over_dapt}")
    print()

    gap = 90.4 - 90.0
    print("[1-1] HyperPartisan — TAPT 90.4 vs DAPT+TAPT 90.0")
    print(f"    차이 {gap:.1f}점, 표준편차 TAPT ±{HYPERPARTISAN_STD['TAPT']}"
          f" / DAPT+TAPT ±{HYPERPARTISAN_STD['DAPT+TAPT']}")
    print(f"    차이가 작은 쪽 표준편차의 {gap / HYPERPARTISAN_STD['TAPT']:.0%}")
    print()


def report_irrelevant_domain() -> None:
    print("[2] 표 3 — 관련 없는 도메인으로 이어 학습(¬DAPT)")
    worse, better, same = [], [], []
    for _, task, base, dapt, _, _, other in TASKS:
        bucket = worse if other < base else better if other > base else same
        bucket.append(f"{task}({other - base:+.1f})")
    print(f"    RoBERTa 보다 나쁨 {len(worse)}개: {', '.join(worse)}")
    print(f"    RoBERTa 보다 좋음 {len(better)}개: {', '.join(better)}")
    print(f"    같음 {len(same)}개: {', '.join(same)}")
    beaten = sum(1 for _, _, _, dapt, _, _, other in TASKS if dapt > other)
    print(f"    DAPT 가 ¬DAPT 보다 높은 과업: {beaten}/{len(TASKS)}")
    print()


def report_cost() -> None:
    print("[3] 표 9 — RCT-500 에서 DAPT 와 TAPT 의 비용 비율")
    step_ratio = DAPT_COST["steps"] / TAPT_COST["steps"]
    doc_ratio = DAPT_COST["docs"] / TAPT_COST["docs"]
    print(f"    학습 단계 12.5K / 0.2K = {step_ratio:.1f}배   (본문: 약 60배 빠르다)")
    print(f"    문서 수   25M / 500    = {doc_ratio:,.0f}배")
    for label, units in (("10진(1KB=1000B)", UNIT_DECIMAL), ("2진(1KB=1024B)", UNIT_BINARY)):
        ratio = to_bytes(DAPT_COST["storage"], units) / to_bytes(TAPT_COST["storage"], units)
        print(f"    저장 공간 47GB / 80KB, {label:<16} = {ratio:,.0f}배")
    print("    본문 문장의 저장 공간 비율: 5.8M 배")
    print()


def main() -> None:
    report_gains()
    report_irrelevant_domain()
    report_cost()


if __name__ == "__main__":
    main()
