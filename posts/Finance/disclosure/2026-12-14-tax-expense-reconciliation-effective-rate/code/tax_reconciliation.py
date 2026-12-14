"""법인세비용 조정표 — K-IFRS 제1012호 문단 81⑶·84·85·86을 가상 회사로 계산한다.

아래에서 위로(과세소득 -> 당기법인세 + 이연법인세) 구한 법인세비용과,
위에서 아래로(회계이익 x 적용세율 -> 조정 항목) 구한 법인세비용이 같은지 맞춰 본다.
세율은 계산 원리를 보이기 위한 가정이다. 실제 세율은 세법이 정한다.
"""

DOMESTIC_RATE = 0.20  # 가정한 국내 적용세율
FOREIGN_RATE = 0.12   # 가정한 해외 관할 세율


def bottom_up(year):
    """과세소득에서 출발해 당기법인세와 이연법인세를 더한다."""
    taxable_income = (year["pretax_profit"]
                      - year["exempt_income"]
                      + year["non_deductible"]
                      - year["temporary_increase"]
                      - year["unrecognised_loss_used"])
    current_tax = taxable_income * DOMESTIC_RATE
    # 가산할 일시적차이가 늘면 당기법인세는 줄고 같은 금액의 이연법인세비용이 생긴다.
    deferred_tax = year["temporary_increase"] * DOMESTIC_RATE
    return taxable_income, current_tax, deferred_tax


def top_down(year):
    """회계이익 x 적용세율에서 출발하는 조정 항목을 돌려준다."""
    return [
        ("회계이익 x 적용세율", year["pretax_profit"] * DOMESTIC_RATE),
        ("비과세수익", -year["exempt_income"] * DOMESTIC_RATE),
        ("세무상 공제되지 않는 비용", year["non_deductible"] * DOMESTIC_RATE),
        ("이전에 인식하지 않은 세무상결손금의 사용", -year["unrecognised_loss_used"] * DOMESTIC_RATE),
    ]


YEAR_20X1 = {
    "pretax_profit": 1000,
    "exempt_income": 50,
    "non_deductible": 80,
    "temporary_increase": 100,       # 세무상 감가상각이 회계상보다 100 많다
    "unrecognised_loss_used": 150,   # 이연법인세자산을 인식하지 않았던 결손금
}
YEAR_20X2 = dict(YEAR_20X1, unrecognised_loss_used=0)


def show_bottom_up():
    year = YEAR_20X1
    taxable_income, current_tax, deferred_tax = bottom_up(year)
    print("[1] 아래에서 위로 — 과세소득에서 법인세비용까지 (가나전자 20X1, 가정 세율 20%)")
    print(f"    회계이익(세전이익)                          {year['pretax_profit']:>6}")
    print(f"    - 비과세수익                                {-year['exempt_income']:>6}")
    print(f"    + 세무상 공제되지 않는 비용                 {year['non_deductible']:>6}")
    print(f"    - 가산할 일시적차이 증가 (세무상 감가상각)  {-year['temporary_increase']:>6}")
    print(f"    - 이전에 인식하지 않은 세무상결손금 사용    {-year['unrecognised_loss_used']:>6}")
    print(f"    = 과세소득                                  {taxable_income:>6}")
    print(f"    당기법인세 {taxable_income} x {DOMESTIC_RATE:.0%} = {current_tax:.0f}")
    print(f"    이연법인세비용 {year['temporary_increase']} x {DOMESTIC_RATE:.0%} = {deferred_tax:.0f}")
    print(f"    법인세비용 {current_tax + deferred_tax:.0f}")
    print()


def show_amount_reconciliation():
    year = YEAR_20X1
    _, current_tax, deferred_tax = bottom_up(year)
    print("[2] 금액 조정 — 회계이익 x 적용세율에서 법인세비용까지 (제1012호 문단 81⑶ 첫째 형식)")
    total = 0.0
    for label, amount in top_down(year):
        total += amount
        print(f"    {label:<24}  {amount:>6.0f}")
    print(f"    {'법인세비용':<24}  {total:>6.0f}")
    assert abs(total - (current_tax + deferred_tax)) < 1e-9
    print(f"    [1]의 법인세비용 {current_tax + deferred_tax:.0f} 과 일치."
          " 일시적차이 100 은 조정 항목에 없다 (당기 -20, 이연 +20)")
    print()


def show_rate_reconciliation():
    year = YEAR_20X1
    print("[3] 세율 조정 — 적용세율에서 평균유효세율까지 (제1012호 문단 81⑶ 둘째 형식, 문단 86)")
    total = 0.0
    for label, amount in top_down(year):
        rate_effect = amount / year["pretax_profit"]
        total += rate_effect
        shown_label = "적용세율" if label.startswith("회계이익") else label
        print(f"    {shown_label:<24}  {rate_effect:>+7.1%}")
    print(f"    {'평균유효세율':<24}  {total:>+7.1%}  (법인세비용 {total * year['pretax_profit']:.0f}"
          f" / 회계이익 {year['pretax_profit']})")
    print()


def show_two_jurisdictions():
    print("[4] 관할이 둘일 때 — 국내 세율 방식과 관할별 합산 방식 (제1012호 문단 85)")
    domestic_profit, foreign_profit, non_deductible = 700, 300, 80
    total_profit = domestic_profit + foreign_profit
    print(f"    가나전자 국내 이익 {domestic_profit} (세율 {DOMESTIC_RATE:.0%}),"
          f" 해외 종속기업 이익 {foreign_profit} (세율 {FOREIGN_RATE:.0%})")
    print(f"    세무상 공제되지 않는 비용은 국내에서 {non_deductible}")

    at_domestic = total_profit * DOMESTIC_RATE
    non_deductible_effect = non_deductible * DOMESTIC_RATE
    foreign_rate_effect = foreign_profit * (FOREIGN_RATE - DOMESTIC_RATE)
    expense_a = at_domestic + non_deductible_effect + foreign_rate_effect
    print("    (가) 국내 세율 하나로 시작")
    print(f"        회계이익 {total_profit} x {DOMESTIC_RATE:.0%}            {at_domestic:>6.0f}")
    print(f"        세무상 공제되지 않는 비용         {non_deductible_effect:>6.0f}")
    print(f"        해외 관할의 낮은 세율 효과        {foreign_rate_effect:>6.0f}")
    print(f"        법인세비용                        {expense_a:>6.0f}")

    at_each_rate = domestic_profit * DOMESTIC_RATE + foreign_profit * FOREIGN_RATE
    expense_b = at_each_rate + non_deductible_effect
    print("    (나) 관할별 국내 세율로 구해 합산")
    print(f"        {domestic_profit} x {DOMESTIC_RATE:.0%} + {foreign_profit} x {FOREIGN_RATE:.0%}"
          f"             {at_each_rate:>6.0f}")
    print(f"        세무상 공제되지 않는 비용         {non_deductible_effect:>6.0f}")
    print(f"        법인세비용                        {expense_b:>6.0f}")
    assert abs(expense_a - expense_b) < 1e-9
    print(f"    두 방식의 법인세비용은 같고 ({expense_a:.0f}), 평균유효세율은 {expense_a / total_profit:.1%}")
    print(f"    (나)의 출발 세율은 {at_each_rate / total_profit:.1%} 로, 이익의 관할별 구성이 바뀌면 같이 바뀐다")
    print()


def show_recurring_rate():
    print("[5] 두 해를 나란히 — 반복되지 않는 조정 항목을 걸러 읽는다 (제1012호 문단 84)")
    print("    항목                            20X1    20X2")
    rows_20x1 = top_down(YEAR_20X1)
    rows_20x2 = top_down(YEAR_20X2)
    for (label, first), (_, second) in zip(rows_20x1, rows_20x2):
        print(f"    {label:<24}  {first:>6.0f}  {second:>6.0f}")
    expense_20x1 = sum(amount for _, amount in rows_20x1)
    expense_20x2 = sum(amount for _, amount in rows_20x2)
    profit = YEAR_20X1["pretax_profit"]
    print(f"    {'법인세비용':<24}  {expense_20x1:>6.0f}  {expense_20x2:>6.0f}")
    print(f"    {'평균유효세율':<24}  {expense_20x1 / profit:>6.1%}  {expense_20x2 / profit:>6.1%}")
    loss_effect = YEAR_20X1["unrecognised_loss_used"] * DOMESTIC_RATE
    print(f"    20X1 에서 결손금 사용 효과 {loss_effect:.0f} 을 빼고 보면"
          f" {(expense_20x1 + loss_effect) / profit:.1%} 로 20X2 와 같다")


if __name__ == "__main__":
    show_bottom_up()
    show_amount_reconciliation()
    show_rate_reconciliation()
    show_two_jurisdictions()
    show_recurring_rate()
