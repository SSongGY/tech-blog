"""매각계획을 철회한 설비의 장부금액을 다시 정하고, 10년 동안의 비용을 비교한다.

기업회계기준서 제1105호는 매각예정 분류 요건을 더 이상 충족하지 못한 자산을
(1) 분류하지 않았다면 인식했을 감가상각 등을 반영한 분류 전 장부금액과
(2) 매각하지 않기로 결정한 날의 회수가능액 중 작은 금액으로 측정하게 한다(문단 27).
장부금액에 반영하는 조정액은 요건을 충족하지 못하게 된 기간의 계속영업손익에 넣는다(문단 28).
"""

from dataclasses import dataclass

LIFE = 10
COST = 1000.0  # 억원, 잔존가치 0, 정액법
CLASSIFIED_YEAR = 4  # 4년 말에 매각예정으로 분류 (그 해 상각까지 인식한 뒤)
WITHDRAWN_YEAR = 5  # 5년 말에 매각하지 않기로 결정
FAIR_VALUE = 540.0  # 분류 시점과 철회 시점의 공정가치 (변동 없다고 둔다)
DISPOSAL_COST = 20.0


@dataclass(frozen=True)
class Case:
    name: str
    recoverable: float  # 철회 결정일의 회수가능액


CASES = [
    Case("가: 회수가능액 560", 560.0),
    Case("나: 회수가능액 470", 470.0),
]


def row(cells: list[str], widths: list[int]) -> str:
    return "".join(cell.rjust(w) for cell, w in zip(cells, widths))


def straight_line() -> float:
    return COST / LIFE


def never_classified(case: Case) -> list[dict[str, float]]:
    """처음부터 분류하지 않았다고 본다. 5년 말에 회수가능액이 장부금액보다 낮으면 손상차손을 인식한다."""
    rows, carrying, dep = [], COST, straight_line()
    for year in range(1, LIFE + 1):
        loss = 0.0
        carrying -= dep
        if year == WITHDRAWN_YEAR and case.recoverable < carrying:
            loss = carrying - case.recoverable
            carrying = case.recoverable
            dep = carrying / (LIFE - year)  # 손상 뒤 남은 내용연수에 다시 배분한다
        rows.append({"연차": year, "상각": dep if loss == 0.0 else COST / LIFE, "손상·조정": loss, "장부": carrying})
    return rows


def classified_then_withdrawn(case: Case) -> tuple[list[dict[str, float]], dict[str, float]]:
    dep = straight_line()
    rows, carrying = [], COST
    detail: dict[str, float] = {}
    for year in range(1, LIFE + 1):
        charge = 0.0
        this_dep = dep
        if year <= CLASSIFIED_YEAR:
            carrying -= dep
            if year == CLASSIFIED_YEAR:
                net_fair = FAIR_VALUE - DISPOSAL_COST
                charge = max(0.0, carrying - net_fair)  # 문단 15·20
                carrying = min(carrying, net_fair)
        elif year == WITHDRAWN_YEAR:
            this_dep = 0.0  # 문단 25 — 분류 기간에는 상각하지 않는다
            as_if = COST - straight_line() * WITHDRAWN_YEAR  # 문단 27⑴
            remeasured = min(as_if, case.recoverable)  # 문단 27
            charge = carrying - remeasured  # 양수면 비용, 음수면 이익 (문단 28)
            detail = {
                "철회 직전 장부금액": carrying,
                "⑴ 분류하지 않았다면의 장부금액": as_if,
                "⑵ 회수가능액": case.recoverable,
                "새 장부금액 (작은 금액)": remeasured,
                "계속영업손익 조정액": -charge,
            }
            carrying = remeasured
            dep = carrying / (LIFE - year)
        else:
            carrying -= dep
        rows.append({"연차": year, "상각": this_dep, "손상·조정": charge, "장부": carrying})
    return rows, detail


def print_classification() -> None:
    before = COST - straight_line() * CLASSIFIED_YEAR
    net_fair = FAIR_VALUE - DISPOSAL_COST
    print("[1] 분류 시점(4년 말)의 측정 (단위: 억원)")
    w = [30, 10]
    for label, value in [
        ("분류 직전 장부금액", before),
        ("순공정가치 (540 - 20)", net_fair),
        ("측정액 (작은 금액)", min(before, net_fair)),
        ("손상차손", before - min(before, net_fair)),
    ]:
        print(row([label, f"{value:.1f}"], w))
    print()


def print_withdrawal(detail_by_case: dict[str, dict[str, float]]) -> None:
    print("[2] 철회 시점(5년 말)의 재측정 — 문단 27의 두 금액 중 작은 금액 (단위: 억원)")
    names = list(detail_by_case)
    w = [34] + [22] * len(names)
    print(row(["항목"] + names, w))
    print("-" * sum(w))
    for label in detail_by_case[names[0]]:
        print(row([label] + [f"{detail_by_case[n][label]:.1f}" for n in names], w))
    print()


def print_years(case: Case, a: list[dict[str, float]], b: list[dict[str, float]]) -> None:
    print(f"[3-{case.name[0]}] 연차별 설비 비용 — {case.name} (단위: 억원)")
    w = [6, 12, 14, 12, 12, 14, 12]
    print(row(["연차", "미분류 상각", "미분류 손상", "미분류 장부", "분류 상각", "분류 손상·조정", "분류 장부"], w))
    print("-" * sum(w))
    for x, y in zip(a, b):
        print(
            row(
                [
                    f"{int(x['연차'])}",
                    f"{x['상각']:.1f}",
                    f"{x['손상·조정']:.1f}",
                    f"{x['장부']:.1f}",
                    f"{y['상각']:.1f}",
                    f"{y['손상·조정']:.1f}",
                    f"{y['장부']:.1f}",
                ],
                w,
            )
        )
    total_a = sum(r["상각"] + r["손상·조정"] for r in a)
    total_b = sum(r["상각"] + r["손상·조정"] for r in b)
    five_a = sum(r["상각"] + r["손상·조정"] for r in a[:WITHDRAWN_YEAR])
    five_b = sum(r["상각"] + r["손상·조정"] for r in b[:WITHDRAWN_YEAR])
    print()
    print(f"  1~5년 비용 합계: 미분류 {five_a:.1f} / 분류 후 철회 {five_b:.1f}")
    print(f"  10년 비용 합계:  미분류 {total_a:.1f} / 분류 후 철회 {total_b:.1f}")
    print(f"  5년 말 장부금액 같은가: {a[WITHDRAWN_YEAR - 1]['장부'] == b[WITHDRAWN_YEAR - 1]['장부']}")
    print()


def main() -> None:
    print("가상 회사 바사정밀 — 설비 취득원가 1,000억원, 내용연수 10년, 정액법")
    print("4년 말 매각예정 분류, 5년 말 매각계획 철회")
    print()
    print_classification()
    details, paths = {}, {}
    for case in CASES:
        rows, detail = classified_then_withdrawn(case)
        details[case.name] = detail
        paths[case.name] = rows
    print_withdrawal(details)
    for case in CASES:
        print_years(case, never_classified(case), paths[case.name])


if __name__ == "__main__":
    main()
