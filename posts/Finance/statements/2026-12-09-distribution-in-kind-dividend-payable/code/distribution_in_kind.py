"""토지를 주주에게 현물로 나눠 주는 회사의 자산·부채·자본 흐름.

자산 쪽: 기업회계기준서 제1105호는 분배예정으로 분류한 자산을 장부금액과
         분배부대원가를 뺀 공정가치 중 작은 금액으로 잰다(문단 12A·15A).
부채 쪽: 해석서 제2117호는 미지급배당을 분배할 자산의 공정가치로 재고(문단 11),
         보고기간말과 결제일에 다시 재며 그 변동은 자본에서 인식한다(문단 13).
결제일: 분배한 자산의 장부금액과 미지급배당의 장부금액 차이는 당기손익이다(문단 14).
"""

from dataclasses import dataclass

CARRYING = 300.0  # 억원, 토지 장부금액 (원가모형)
DISTRIBUTION_COST = 0.0  # 분배부대원가 — 대비를 흐리지 않으려고 0으로 둔다 (문단 15A는 이 금액을 뺀다)


@dataclass(frozen=True)
class Case:
    name: str
    fair_values: dict[str, float]  # 시점별 토지 공정가치


STAGES = ["분류(이사회 확약)", "주총 승인", "보고기간말", "결제일"]

CASES = [
    Case("가: 공정가치 상승", {"분류(이사회 확약)": 420.0, "주총 승인": 420.0, "보고기간말": 440.0, "결제일": 450.0}),
    Case("나: 공정가치 하락", {"분류(이사회 확약)": 310.0, "주총 승인": 310.0, "보고기간말": 290.0, "결제일": 280.0}),
]


@dataclass
class Row:
    stage: str
    fair_value: float
    asset: float  # 분배예정 자산 장부금액
    impairment: float  # 당기손익 (제1105호 문단 20)
    payable: float  # 미지급배당
    equity_charge: float  # 이익잉여금에서 빠지는 금액 (최초 인식 + 재측정)
    settlement_pl: float  # 결제 차이 (제2117호 문단 14)


def simulate(case: Case) -> list[Row]:
    rows: list[Row] = []
    asset, payable = CARRYING, 0.0
    for stage in STAGES:
        fv = case.fair_values[stage]
        net = fv - DISTRIBUTION_COST
        impairment = max(0.0, asset - net)  # 오르는 쪽은 원래 장부금액을 넘어 올리지 않는다
        asset -= impairment
        equity_charge = 0.0
        if stage == "주총 승인":
            payable = fv  # 제2117호 문단 10·11 — 재량이 없어진 때, 공정가치로
            equity_charge = fv
        elif stage in ("보고기간말", "결제일"):
            equity_charge = fv - payable  # 문단 13 — 변동은 자본에서
            payable = fv
        settlement_pl = 0.0
        if stage == "결제일":
            settlement_pl = payable - asset  # 문단 14 — 양수면 이익
        rows.append(Row(stage, fv, asset, impairment, payable, equity_charge, settlement_pl))
    return rows


def cell(x: float) -> str:
    return f"{x + 0.0:.1f}"


def print_case(case: Case, rows: list[Row]) -> None:
    print(f"[{case.name[0]}] {case.name[3:]} (단위: 억원)")
    w = [18, 10, 12, 10, 12, 14, 12]
    print("".join(c.rjust(x) for c, x in zip(["시점", "공정가치", "분배예정 자산", "손상차손", "미지급배당", "이익잉여금 차감", "결제 손익"], w)))
    print("-" * sum(w))
    for r in rows:
        cells = [r.stage, cell(r.fair_value), cell(r.asset), cell(r.impairment), cell(r.payable), cell(r.equity_charge), cell(r.settlement_pl)]
        print("".join(c.rjust(x) for c, x in zip(cells, w)))
    impairment = sum(r.impairment for r in rows)
    equity_charge = sum(r.equity_charge for r in rows)
    settlement = rows[-1].settlement_pl
    pl = settlement - impairment
    print()
    print(f"  당기손익 합계: 결제 손익 {cell(settlement)} - 손상차손 {cell(impairment)} = {cell(pl)}")
    print(f"  이익잉여금 직접 차감 합계: {cell(equity_charge)}  (결제일 공정가치와 같은가: {equity_charge == rows[-1].fair_value})")
    print(f"  자본 총변동: 당기손익 {cell(pl)} - 직접 차감 {cell(equity_charge)} = {cell(pl - equity_charge)}  (토지 장부금액 {cell(CARRYING)})")
    print()


def main() -> None:
    print("가상 회사 타파홀딩스 — 장부금액 300억원 토지를 주주 전원에게 지분비율대로 현물 분배")
    print("분배부대원가는 0으로 둔다. 세금은 보지 않는다.")
    print()
    for case in CASES:
        print_case(case, simulate(case))


if __name__ == "__main__":
    main()
