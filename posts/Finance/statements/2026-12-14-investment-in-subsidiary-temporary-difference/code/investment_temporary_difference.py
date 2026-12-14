"""종속기업·관계기업 투자의 일시적차이 — K-IFRS 제1012호 문단 38~45·81⑹·87을 가상 지주회사로 계산한다.

배당 수령분 과세 비율과 세율은 계산 원리를 보이기 위한 가정이다. 실제 과세 방식은 세법이 정한다.
"""

TAX_RATE = 0.20
# 배당으로 들어오는 이익 중 과세소득에 들어가는 비율 (가정). 나머지는 이중과세 조정으로 빠진다고 둔다.
DIVIDEND_TAXABLE_SHARE = 0.30
DIVIDEND_RATE = TAX_RATE * DIVIDEND_TAXABLE_SHARE   # 배당으로 회수할 때의 실효 부담
DISPOSAL_RATE = TAX_RATE                            # 처분으로 회수할 때 처분이익 전액 과세 (가정)


def show_assumptions():
    print("[0] 가정")
    print(f"    법인세율 {TAX_RATE:.0%}")
    print(f"    배당으로 회수: 받은 배당의 {DIVIDEND_TAXABLE_SHARE:.0%} 만 과세소득 -> 실효 {DIVIDEND_RATE:.0%}")
    print(f"    처분으로 회수: 처분이익 전액 과세 -> {DISPOSAL_RATE:.0%}")
    print("    투자주식의 세무기준액은 취득원가")
    print()


def show_subsidiary():
    print("[1] 종속기업 다라물산 (지분 100%) — 미배당이익에서 생긴 가산할 일시적차이 (문단 38·39·40)")
    tax_base, consolidated_share = 1000, 1500
    difference = consolidated_share - tax_base
    print(f"    세무기준액(취득원가) {tax_base}, 연결상 순자산 지분 {consolidated_share}"
          f" -> 가산할 일시적차이 {difference} (취득 뒤 쌓인 미배당이익)")
    print("    상황                                        부채 인식 대상  이연법인세부채  주석 공시(81⑹)")

    # 가: 배당정책을 통제하고, 예측가능한 미래에 배당받지 않기로 결정했다.
    print(f"    가. 예측가능한 미래에 배당받지 않기로 결정        {0:>6}  {0:>12}       {difference}")
    # 나: 다음 해 200 을 배당받기로 했다. 그 부분은 예측가능한 미래에 소멸한다.
    planned_dividend = 200
    liability = planned_dividend * DIVIDEND_RATE
    print(f"    나. 다음 해 {planned_dividend} 배당 예정, 나머지는 유보               {planned_dividend:>6}"
          f"  {liability:>12.0f}       {difference - planned_dividend}")
    print(f"    가.의 미인식 부채를 계산할 수 있으면 주석 공시 권장 (문단 87): "
          f"{difference} x {DIVIDEND_RATE:.0%} = {difference * DIVIDEND_RATE:.0f}")
    print()


def show_associate():
    print("[2] 관계기업 마바산업 (지분 30%) — 배당정책을 통제하지 못한다 (문단 42)")
    cost, equity_method_amount = 600, 800
    difference = equity_method_amount - cost
    print(f"    취득원가 {cost}, 지분법 장부금액 {equity_method_amount} -> 가산할 일시적차이 {difference}")
    print("    배당을 받지 않는다는 약정이 없으므로 부채를 인식한다")
    print("    예상 회수 방식              세율   이연법인세부채")
    print(f"    배당으로 회수              {DIVIDEND_RATE:>5.0%}  {difference * DIVIDEND_RATE:>12.0f}")
    print(f"    지분 처분으로 회수          {DISPOSAL_RATE:>5.0%}  {difference * DISPOSAL_RATE:>12.0f}")
    print("    같은 차이 200 을 종속기업 [1] 가.처럼 두면 부채 0 -> 관계기업은 그 선택지가 없다")
    print()


def show_deductible_difference():
    print("[3] 관계기업 사바테크 (지분 25%) — 차감할 일시적차이 (문단 44)")
    cost, equity_method_amount = 500, 300
    difference = cost - equity_method_amount
    print(f"    취득원가 {cost}, 지분법 손실 반영 뒤 장부금액 {equity_method_amount}"
          f" -> 차감할 일시적차이 {difference}")
    print("    상황                                         예측가능한 미래 소멸  과세소득  이연법인세자산")
    cases = [
        ("가. 계속 보유, 처분 계획 없음", False, True),
        ("나. 다음 해 매각 계약 체결, 과세소득 충분", True, True),
        ("다. 다음 해 매각 예정, 과세소득 전망 없음", True, False),
    ]
    for label, reverses, has_taxable_profit in cases:
        asset = difference * DISPOSAL_RATE if reverses and has_taxable_profit else 0
        print(f"    {label:<34}  {'예' if reverses else '아니오':>10}  {'예' if has_taxable_profit else '아니오':>8}"
              f"  {asset:>12.0f}")
    print()


def show_policy_change():
    print("[4] 가나지주 20X2 — 다라물산 이익을 배당받기로 방침을 바꾼 해 (문단 39·40)")
    difference = 500
    pretax_income, current_tax = 1000, 200
    new_liability = difference * DIVIDEND_RATE
    tax_expense = current_tax + new_liability
    print(f"    20X1 말: 배당받지 않기로 결정 -> 이연법인세부채 0, 일시적차이 {difference} 공시")
    print(f"    20X2 말: 다음 해 {difference} 전액 배당받기로 결정 -> 이연법인세부채 {new_liability:.0f}")
    print(f"    연결 세전이익 {pretax_income}, 당기법인세 {current_tax} (가정)")
    print(f"    법인세비용 {current_tax} + {new_liability:.0f} = {tax_expense:.0f}, "
          f"유효세율 {tax_expense / pretax_income:.1%}")


if __name__ == "__main__":
    show_assumptions()
    show_subsidiary()
    show_associate()
    show_deductible_difference()
    show_policy_change()
