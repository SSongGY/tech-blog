"""사업결합에서 생기는 이연법인세 — K-IFRS 제1012호 문단 15⑴·19·21·21A·21B·26⑶·66~68을 가상 회사로 계산한다.

세율과 세무상 공제 기간은 계산 원리를 보이기 위한 가정이다. 실제 세율과 공제 여부는 세법이 정한다.
"""

TAX_RATE = 0.20  # 가정한 단일 세율

# 가나전자가 다라물산 지분 100% 를 취득한다. 금액 단위는 백만원.
CONSIDERATION = 1000
BOOK_NET_ASSETS = 600          # 다라물산 장부상 순자산 = 세무기준액 (가정)
INTANGIBLE_UPLIFT = 200        # 취득일에 새로 인식한 고객관계 무형자산. 세무기준액 0
ASSUMED_PROVISION = 50         # 취득일에 인수부채로 인식한 충당부채. 지급할 때 세무상 공제
INTANGIBLE_LIFE = 5


def acquisition_date():
    """취득일 이연법인세와 영업권을 계산해 돌려준다."""
    deferred_tax_liability = INTANGIBLE_UPLIFT * TAX_RATE
    deferred_tax_asset = ASSUMED_PROVISION * TAX_RATE
    net_assets_before_tax = BOOK_NET_ASSETS + INTANGIBLE_UPLIFT - ASSUMED_PROVISION
    net_assets = net_assets_before_tax - deferred_tax_liability + deferred_tax_asset
    goodwill = CONSIDERATION - net_assets
    return deferred_tax_liability, deferred_tax_asset, net_assets_before_tax, net_assets, goodwill


def show_acquisition_date():
    liability, asset, before_tax, net_assets, goodwill = acquisition_date()
    print("[1] 취득일 — 공정가치 조정에 붙는 이연법인세가 영업권을 바꾼다 (제1012호 문단 19·26⑶·66)")
    print(f"    가나전자가 다라물산 지분 100% 를 {CONSIDERATION} 에 취득. 가정 세율 {TAX_RATE:.0%}")
    print(f"    다라물산 장부상 순자산(= 세무기준액)                 {BOOK_NET_ASSETS:>6}")
    print(f"    + 고객관계 무형자산 (공정가치 {INTANGIBLE_UPLIFT}, 세무기준액 0)      {INTANGIBLE_UPLIFT:>6}")
    print(f"    - 인수한 충당부채 (지급할 때 세무상 공제)            {-ASSUMED_PROVISION:>6}")
    print(f"    = 이연법인세를 빼고 본 식별가능 순자산               {before_tax:>6}")
    print(f"    - 이연법인세부채 {INTANGIBLE_UPLIFT} x {TAX_RATE:.0%}                         {-liability:>6.0f}")
    print(f"    + 이연법인세자산 {ASSUMED_PROVISION} x {TAX_RATE:.0%}                          {asset:>6.0f}")
    print(f"    = 식별가능 순자산                                    {net_assets:>6.0f}")
    print(f"    영업권 = {CONSIDERATION} - {net_assets:.0f} = {goodwill:.0f}")
    print(f"    이연법인세를 무시하면 영업권 = {CONSIDERATION} - {before_tax} = {CONSIDERATION - before_tax}"
          f"  (차이 {goodwill - (CONSIDERATION - before_tax):.0f} = 순 이연법인세부채)")
    print()


def show_goodwill_circularity():
    _, _, _, net_assets, goodwill = acquisition_date()
    print("[2] 영업권 자체에 이연법인세부채를 인식한다면 (제1012호 문단 15⑴·21 이 막는 계산)")
    print(f"    영업권 {goodwill:.0f}, 세무기준액 0 이라고 가정 -> 가산할 일시적차이 {goodwill:.0f}")
    print("    부채를 인식하면 순자산이 줄고, 잔여금액인 영업권이 다시 커진다")
    print("    반복   영업권   영업권에 붙인 이연법인세부채")
    current_goodwill = goodwill
    for step in range(1, 6):
        liability_on_goodwill = current_goodwill * TAX_RATE
        next_goodwill = CONSIDERATION - (net_assets - liability_on_goodwill)
        print(f"    {step:>4}  {current_goodwill:>7.2f}  {liability_on_goodwill:>12.2f}")
        current_goodwill = next_goodwill
    converged = goodwill / (1 - TAX_RATE)
    print(f"    수렴값 영업권 {goodwill:.0f} / (1 - {TAX_RATE:.0%}) = {converged:.0f},"
          f" 이연법인세부채 {converged * TAX_RATE:.0f}")
    print(f"    기준서는 이 부채를 인식하지 않는다 -> 영업권 {goodwill:.0f}, 영업권 관련 이연법인세부채 0")
    print()


def show_unwinding():
    liability, _, _, _, _ = acquisition_date()
    annual_amortisation = INTANGIBLE_UPLIFT / INTANGIBLE_LIFE
    print("[3] 취득 후 — 무형자산을 상각하면 이연법인세부채가 같이 줄어든다")
    print(f"    고객관계 {INTANGIBLE_UPLIFT} 을 {INTANGIBLE_LIFE} 년 정액 상각. 세무상 공제는 없다 (세무기준액 0)")
    print("    연차   상각비   기말 장부금액   기말 이연법인세부채   이연법인세수익   세후 이익 영향")
    balance = liability
    for year in range(1, INTANGIBLE_LIFE + 1):
        carrying = INTANGIBLE_UPLIFT - annual_amortisation * year
        closing = carrying * TAX_RATE
        income = balance - closing
        print(f"    {year:>4}  {annual_amortisation:>7.0f}  {carrying:>13.0f}  {closing:>18.0f}"
              f"  {income:>14.0f}  {-annual_amortisation + income:>13.0f}")
        balance = closing
    print(f"    5년 합계: 상각비 {INTANGIBLE_UPLIFT}, 이연법인세수익 {liability:.0f},"
          f" 세후 이익 영향 {-INTANGIBLE_UPLIFT + liability:.0f}")
    print()


def show_goodwill_after_acquisition():
    _, _, _, _, goodwill = acquisition_date()
    print("[4] 영업권의 이후 변동 (제1012호 문단 21A·21B)")
    impairment = 80
    profit_before_impairment = 500
    pretax_profit = profit_before_impairment - impairment
    # 세무상 영업권 손상은 공제되지 않는다고 가정한다. 과세소득은 손상 전 이익 그대로다.
    current_tax = profit_before_impairment * TAX_RATE
    print(f"    (가) 세무기준액 0 인 영업권 {goodwill:.0f} 에서 손상차손 {impairment} 을 인식")
    print(f"        미인식 가산할 일시적차이 {goodwill:.0f} -> {goodwill - impairment:.0f}."
          " 줄어든 몫에도 이연법인세를 인식하지 않는다")
    print(f"        손상 전 이익 {profit_before_impairment}, 세전이익 {pretax_profit},"
          f" 과세소득 {profit_before_impairment}, 법인세비용 {current_tax:.0f}")
    print(f"        유효세율 {current_tax / pretax_profit:.1%}  (손상이 없으면 {TAX_RATE:.1%})")

    deductible_goodwill = 300
    deduction_rate = 0.20
    print(f"    (나) 세무상 공제되는 영업권 {deductible_goodwill} (취득일 장부금액 = 세무기준액),"
          f" 매년 {deduction_rate:.0%} 씩 공제")
    print("        연차   장부금액   세무기준액   가산할 일시적차이   이연법인세부채")
    for year in range(0, 4):
        tax_base = deductible_goodwill * (1 - deduction_rate * year)
        difference = deductible_goodwill - tax_base
        print(f"        {year:>4}  {deductible_goodwill:>8}  {tax_base:>10.0f}  {difference:>16.0f}"
              f"  {difference * TAX_RATE:>13.0f}")
    print("        최초 인식 뒤에 생긴 차이이므로 이연법인세부채를 인식한다")
    print()


def show_later_recognition():
    _, _, _, _, goodwill = acquisition_date()
    print("[5] 결합 뒤에 인식하는 이연법인세자산 — 영업권인가 당기손익인가 (제1012호 문단 67·68)")
    acquirer_benefit = 30
    acquiree_benefit = 20
    cases = [
        ("취득자 가나전자의 미인식 결손금 효익이 결합으로 실현 가능해짐", acquirer_benefit, False),
        ("다라물산 결손금 효익, 측정기간 안에 취득일 당시 사실의 새 정보로 인식", acquiree_benefit, True),
        ("다라물산 결손금 효익, 측정기간 뒤에 인식", acquiree_benefit, False),
    ]
    print(f"    취득일 영업권 {goodwill:.0f}")
    print("    경우                                                              효익   영업권   당기손익(법인세수익)")
    for label, benefit, reduces_goodwill in cases:
        goodwill_after = goodwill - benefit if reduces_goodwill else goodwill
        profit_effect = 0 if reduces_goodwill else benefit
        print(f"    {label:<46}  {benefit:>4}  {goodwill_after:>7.0f}  {profit_effect:>10}")


if __name__ == "__main__":
    show_acquisition_date()
    show_goodwill_circularity()
    show_unwinding()
    show_goodwill_after_acquisition()
    show_later_recognition()
