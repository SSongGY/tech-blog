"""확정급여제도의 정산 — K-IFRS 제1019호 문단 8·109~112·115·128.

가상 회사 다라물산의 퇴직자 연금 지급 의무를 세 가지 방식으로 정리했을 때
정산손익(당기손익)과 재측정요소(기타포괄손익)가 어떻게 갈리는지 계산한다.
연금은 매년 말 같은 금액을 정해진 해 수만큼 주고, 사망·물가연동은 없다고 둔다.
"""

EOK = 100_000_000  # 억원


def annuity_factor(rate, years):
    """매년 말 1원씩 years 번 받는 연금의 현재가치."""
    return sum(1 / (1 + rate) ** t for t in range(1, years + 1))


def eok(value):
    return f"{value / EOK:8.2f}"


def main():
    retirees = 100
    annual_pension = 12_000_000  # 1인당 연 1,200만원
    years = 20
    discount_rate = 0.040  # 정산일 현재 우량회사채 수익률 가정 (문단 83·99)
    insurer_rate = 0.033  # 보험사가 보험료를 계산하는 이율 — 더 보수적이다
    lump_sum_rate = 0.050  # 제도 규약에 정한 일시금 환산이율
    plan_assets = 150 * EOK

    per_person_dbo = annual_pension * annuity_factor(discount_rate, years)
    dbo = retirees * per_person_dbo
    premium = retirees * annual_pension * annuity_factor(insurer_rate, years)

    print("[1] 퇴직자 연금 지급 의무 (2026-09-30, 정산일 현재 가정으로 다시 잰 값)")
    print(f"  수급자 {retirees}명 x 연 {annual_pension // 10_000:,}만원 x {years}년, 매년 말 지급")
    print(f"  할인율 {discount_rate:.1%} → 연금현가계수 {annuity_factor(discount_rate, years):.4f}")
    print(f"  확정급여채무        {eok(dbo)} 억원")
    print(f"  사외적립자산        {eok(plan_assets)} 억원")
    print(f"  순확정급여부채      {eok(dbo - plan_assets)} 억원")
    print(f"  보험사 견적 보험료  {eok(premium)} 억원 (보험사 이율 {insurer_rate:.1%}, 계수 {annuity_factor(insurer_rate, years):.4f})")

    company_cash = premium - plan_assets

    print()
    print("[2] 바이아웃 — 의무 전부를 보험사로 넘기고 회사는 더 지지 않는다 (문단 8·109·111)")
    print(f"  정산가격 = 이전한 사외적립자산 {eok(plan_assets)} + 회사가 직접 낸 현금 {eok(company_cash)} = {eok(premium)}")
    settlement_loss = premium - dbo
    print(f"  정산손익 = 정산대상 채무 {eok(dbo)} − 정산가격 {eok(premium)} = {eok(-settlement_loss)} → 당기손익")
    print(f"  정산 후 확정급여채무 {eok(0)}, 사외적립자산 {eok(0)}")

    print()
    print("[3] 바이인 — 같은 보험료로 보험계약을 사서 기금이 보유, 보험사가 못 주면 회사가 준다 (문단 112·115)")
    print(f"  회사가 기금에 낸 기여금 {eok(company_cash)} → 사외적립자산 {eok(plan_assets + company_cash)}")
    policy_fair_value = dbo  # 금액·시기가 완전히 일치하는 적격보험계약은 관련 채무의 현재가치로 본다
    asset_loss = premium - policy_fair_value
    print(f"  보험계약 평가액 = 관련 채무의 현재가치 {eok(policy_fair_value)} (문단 115)")
    print(f"  사외적립자산 감소 {eok(asset_loss)} → 사외적립자산의 수익(손실), 재측정요소, 기타포괄손익 (문단 127)")
    print(f"  확정급여채무 {eok(dbo)} 그대로 남고, 순확정급여부채 {eok(dbo - policy_fair_value)}")

    print()
    print("[4] 규약대로 일시금 — 60명이 규약의 일시금 선택권을 행사 (문단 8·111·128⑵)")
    electors = 60
    lump_sum = electors * annual_pension * annuity_factor(lump_sum_rate, years)
    electors_dbo = electors * per_person_dbo
    print(f"  일시금 = 60명 x 연금 x 환산계수 {annuity_factor(lump_sum_rate, years):.4f}(규약 이율 {lump_sum_rate:.1%}) = {eok(lump_sum)}")
    print(f"  60명분 채무(일시금 선택을 가정하지 않았던 측정) {eok(electors_dbo)}")
    print(f"  차이 {eok(electors_dbo - lump_sum)} → 급여지급선택권 가정의 변동, 보험수리적이익, 기타포괄손익")
    print("  규약이 정한 지급이므로 정산이 아니다")

    print()
    print("[5] 같은 날 세 방식의 손익 비교 (억원)")
    print("  방식        당기손익(정산손익)   기타포괄손익(재측정요소)   남는 채무")
    print(f"  바이아웃    {eok(-settlement_loss)}             {eok(0)}                 {eok(0)}")
    print(f"  바이인      {eok(0)}             {eok(-asset_loss)}                 {eok(dbo)}")
    print(f"  일시금      {eok(0)}             {eok(electors_dbo - lump_sum)}                 {eok(dbo - electors_dbo)}")


if __name__ == "__main__":
    main()
