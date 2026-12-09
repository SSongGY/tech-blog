"""매각이 1년 뒤로 예상되는 매각예정 설비에서 처분부대원가를 현재가치로 잴 때의 비용 흐름.

기업회계기준서 제1105호는 매각예정 자산을 장부금액과 순공정가치 중 작은 금액으로 잰다(문단 15).
매각이 1년 이후로 예상되면 처분부대원가를 현재가치로 재고, 시간이 지나 현재가치가 늘어나는 몫은
금융원가로 당기손익에 넣는다(문단 17). 같은 설비를 할인하지 않고 잰 경우와 비교한다.
"""

from dataclasses import dataclass

CARRYING_BEFORE = 600.0  # 억원, 분류 직전 장부금액 (취득원가 1,000, 10년 정액법, 4년 상각)
FAIR_VALUE = 540.0  # 분류일부터 매각일까지 바뀌지 않는다고 둔다
DISPOSAL_COST = 30.0  # 매각일에 지급하는 처분부대원가 (명목금액)
YEARS_TO_SALE = 2  # 분류일(4년 말)부터 매각일(6년 말)까지
RATE = 0.05  # 할인율 가정 — 문단 17 본문에는 할인율 지정이 없다


@dataclass(frozen=True)
class YearRow:
    label: str
    cost_pv: float  # 그 시점 처분부대원가의 현재가치
    net_fair: float  # 공정가치 - 처분부대원가(현재가치)
    impairment: float  # 손상차손 (문단 20)
    finance_cost: float  # 현재가치 증가분 (문단 17)
    carrying: float


def pv(amount: float, years: int) -> float:
    return amount / (1 + RATE) ** years


def discounted_path() -> list[YearRow]:
    rows = []
    cost_pv = pv(DISPOSAL_COST, YEARS_TO_SALE)
    net_fair = FAIR_VALUE - cost_pv
    carrying = min(CARRYING_BEFORE, net_fair)
    rows.append(YearRow("4년 말 분류", cost_pv, net_fair, CARRYING_BEFORE - carrying, 0.0, carrying))
    for elapsed in range(1, YEARS_TO_SALE + 1):
        new_pv = pv(DISPOSAL_COST, YEARS_TO_SALE - elapsed)
        unwind = new_pv - cost_pv  # 시간 경과분 — 공정가치가 그대로라 순공정가치 감소분 전부가 이것이다
        cost_pv = new_pv
        net_fair = FAIR_VALUE - cost_pv
        carrying -= unwind
        rows.append(YearRow(f"{4 + elapsed}년 말", cost_pv, net_fair, 0.0, unwind, carrying))
    return rows


def undiscounted_path() -> list[YearRow]:
    net_fair = FAIR_VALUE - DISPOSAL_COST
    carrying = min(CARRYING_BEFORE, net_fair)
    rows = [YearRow("4년 말 분류", DISPOSAL_COST, net_fair, CARRYING_BEFORE - carrying, 0.0, carrying)]
    for elapsed in range(1, YEARS_TO_SALE + 1):
        rows.append(YearRow(f"{4 + elapsed}년 말", DISPOSAL_COST, net_fair, 0.0, 0.0, carrying))
    return rows


def row(cells: list[str], widths: list[int]) -> str:
    return "".join(cell.rjust(w) for cell, w in zip(cells, widths))


def print_path(title: str, rows: list[YearRow]) -> None:
    print(title)
    w = [14, 16, 14, 12, 12, 12]
    print(row(["시점", "처분원가 현재가치", "순공정가치", "손상차손", "금융원가", "장부금액"], w))
    print("-" * sum(w))
    for r in rows:
        print(
            row(
                [r.label, f"{r.cost_pv:.2f}", f"{r.net_fair:.2f}", f"{r.impairment:.2f}", f"{r.finance_cost:.2f}", f"{r.carrying:.2f}"],
                w,
            )
        )
    print()


def print_sale(name: str, rows: list[YearRow]) -> None:
    last = rows[-1]
    proceeds_net = FAIR_VALUE - DISPOSAL_COST
    gain = round(proceeds_net - last.carrying, 2) + 0.0  # 부동소수 잔차로 -0.00 이 찍히지 않게 한다
    loss = -gain + 0.0
    impairment = sum(r.impairment for r in rows)
    finance = sum(r.finance_cost for r in rows)
    print(
        f"  {name}: 매각대가 {FAIR_VALUE:.2f} - 처분원가 {DISPOSAL_COST:.2f} - 장부금액 {last.carrying:.2f}"
        f" = 처분손익 {gain:.2f}"
    )
    print(f"  {name}: 손상차손 {impairment:.2f} + 금융원가 {finance:.2f} + 처분손실 {loss:.2f} = {impairment + finance + loss:.2f}")


def main() -> None:
    print("가상 회사 차카화학 — 설비 분류 직전 장부금액 600억원, 공정가치 540억원")
    print(f"처분부대원가 {DISPOSAL_COST:.0f}억원(매각일 지급), 매각 예상 {YEARS_TO_SALE}년 뒤, 할인율 연 {RATE:.0%} (가정)")
    print()
    discounted = discounted_path()
    undiscounted = undiscounted_path()
    print_path("[1] 처분부대원가를 현재가치로 잰 경우 — 문단 17 (단위: 억원)", discounted)
    print_path("[2] 비교: 할인하지 않은 경우 (단위: 억원)", undiscounted)
    print("[3] 매각일(6년 말) 정산과 비용 합계 (단위: 억원)")
    print_sale("할인", discounted)
    print_sale("비할인", undiscounted)
    print()
    print("[4] 할인율에 따른 분류일 손상차손과 이후 금융원가 (단위: 억원)")
    w = [10, 18, 14, 10]
    print(row(["할인율", "분류일 손상차손", "금융원가 합계", "합계"], w))
    print("-" * sum(w))
    for rate in (0.0, 0.03, 0.05, 0.08):
        cost_pv = DISPOSAL_COST / (1 + rate) ** YEARS_TO_SALE
        loss = CARRYING_BEFORE - min(CARRYING_BEFORE, FAIR_VALUE - cost_pv)
        finance = DISPOSAL_COST - cost_pv
        print(row([f"{rate:.0%}", f"{loss:.2f}", f"{finance:.2f}", f"{loss + finance:.2f}"], w))


if __name__ == "__main__":
    main()
