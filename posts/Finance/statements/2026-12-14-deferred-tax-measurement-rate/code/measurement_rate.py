"""이연법인세의 측정 세율 — K-IFRS 제1012호 문단 47·49·51·51A·51B·60을 가상 회사로 계산한다.

세율 구간과 매각 차익 세율은 계산 원리를 보이기 위한 가정이다. 실제 세율은 세법이 정한다.
"""

# 가정한 누진 구간: (구간 상한, 세율). 마지막 구간은 상한이 없다.
PROGRESSIVE_BRACKETS = [(200, 0.10), (None, 0.20)]
ORDINARY_RATE = 0.20      # 사용으로 회수할 때 붙는 일반 세율 (가정)
SALE_GAIN_RATE = 0.10     # 원가를 넘는 매각 차익에 붙는 세율 (가정)


def progressive_tax(taxable_income):
    """누진 구간을 차례로 채우며 세액을 더한다."""
    tax = 0.0
    lower = 0
    for upper, rate in PROGRESSIVE_BRACKETS:
        if upper is None or taxable_income <= upper:
            tax += (taxable_income - lower) * rate
            return tax
        tax += (upper - lower) * rate
        lower = upper
    return tax


def show_average_rate():
    print("[1] 누진세율 — 소멸 연도 과세소득에 기대되는 평균세율 (제1012호 문단 49)")
    print("    가정 구간: 200 이하 10%, 200 초과분 20%")
    print("    가산할 일시적차이는 두 회사 모두 100, 소멸 연도는 20X2 (과세소득 전망에 소멸분 포함)")
    print("    회사       20X2 과세소득 전망   예상 세액   평균세율   이연법인세부채")
    temporary_difference = 100
    for company_name, expected_income in [("가나전자", 500), ("다라물산", 150)]:
        tax = progressive_tax(expected_income)
        average_rate = tax / expected_income
        liability = temporary_difference * average_rate
        print(f"    {company_name}  {expected_income:>14}  {tax:>12.0f}  {average_rate:>9.1%}  {liability:>12.0f}")
    print("    비교: 최고세율 20% 를 쓰면 20, 최저세율 10% 를 쓰면 10")
    print()


def show_recovery_manner():
    print("[2] 회수 방식 — 사용인가 매각인가 (제1012호 문단 51·51A·51B)")
    print(f"    가정 세율: 사용으로 회수 {ORDINARY_RATE:.0%}, 원가 초과 매각 차익 {SALE_GAIN_RATE:.0%}")
    print("    세무상 감가상각누계액을 매각으로 되찾는 부분은 일반 세율로 과세된다고 가정")
    print("    가나전자가 재평가모형으로 측정하는 건물과 토지")

    # 건물: 재평가모형, 상각자산. 회수 방식은 경영진의 예상에 따른다.
    cost, tax_depreciation, carrying_amount = 100, 30, 150
    tax_base = cost - tax_depreciation
    difference = carrying_amount - tax_base
    use_liability = difference * ORDINARY_RATE
    recapture = tax_depreciation
    gain_over_cost = carrying_amount - cost
    sale_liability = recapture * ORDINARY_RATE + gain_over_cost * SALE_GAIN_RATE
    print(f"    건물  원가 {cost}, 세무상 상각누계 {tax_depreciation}, 세무기준액 {tax_base}, 재평가 장부금액 {carrying_amount}")
    print(f"      가산할 일시적차이 {difference}")
    print(f"      계속 사용 예정: {difference} x {ORDINARY_RATE:.0%} = {use_liability:.0f}")
    print(f"      매각 예정    : {recapture} x {ORDINARY_RATE:.0%} + {gain_over_cost} x {SALE_GAIN_RATE:.0%}"
          f" = {sale_liability:.0f}")

    # 토지: 재평가모형, 비상각자산. 문단 51B 가 매각 세율을 쓰게 한다.
    land_cost, land_carrying = 400, 600
    land_difference = land_carrying - land_cost
    land_liability = land_difference * SALE_GAIN_RATE
    print(f"    토지  원가(세무기준액) {land_cost}, 재평가 장부금액 {land_carrying}")
    print(f"      비상각자산이므로 매각으로 회수한다고 보고 측정: {land_difference} x {SALE_GAIN_RATE:.0%}"
          f" = {land_liability:.0f}")
    print(f"      계속 쓸 계획이어도 {land_difference} x {ORDINARY_RATE:.0%} = "
          f"{land_difference * ORDINARY_RATE:.0f} 로 재지 않는다")
    print()


def show_rate_change():
    print("[3] 세율 변경의 제정 — 이미 쌓인 잔액을 다시 잰다 (제1012호 문단 47·60·61A)")
    old_rate, new_rate = 0.20, 0.18
    # 일시적차이는 그대로 두고 세율만 바뀌는 해를 만든다.
    differences = {
        "감가상각 차이 (당기손익에서 생김)": (500, "당기손익"),
        "건물 재평가 (기타포괄손익에서 생김)": (300, "기타포괄손익"),
    }
    print("    다라물산. 두 차이 모두 계속 사용으로 회수할 예정이라 일반 세율로 잰다")
    print("    20X2년 중 20X3년부터 일반 세율을 20% -> 18% 로 낮추는 법이 제정됐다 (가정)")
    print("    항목                                일시적차이  기초 부채(20%)  기말 부채(18%)  변동  반영 위치")
    change_by_place = {"당기손익": 0.0, "기타포괄손익": 0.0}
    for label, (difference, place) in differences.items():
        opening = difference * old_rate
        closing = difference * new_rate
        change = closing - opening
        change_by_place[place] += change
        print(f"    {label:<28}  {difference:>8}  {opening:>12.0f}  {closing:>13.0f}  {change:>5.0f}  {place}")

    pretax_income = 1000
    # 20X2 과세소득에는 아직 옛 세율이 붙는다. 바뀐 세율은 이연법인세에만 먼저 반영된다.
    current_tax = pretax_income * old_rate
    tax_expense = current_tax + change_by_place["당기손익"]
    print(f"    20X2 세전이익 {pretax_income}, 과세소득 {pretax_income} (일시적차이 증감 없음 가정)")
    print(f"    당기법인세 {pretax_income} x {old_rate:.0%} = {current_tax:.0f}")
    print(f"    세율 변경에 따른 이연법인세 {change_by_place['당기손익']:.0f}  (문단 80⑷)")
    print(f"    법인세비용 {tax_expense:.0f}, 유효세율 {tax_expense / pretax_income:.1%}")
    print(f"    기타포괄손익으로 가는 세율 변경 효과 {-change_by_place['기타포괄손익']:.0f}"
          " (재평가잉여금 쪽 이연법인세부채 감소)")
    print()


def show_rate_by_reversal_year():
    print("[4] 소멸 연도마다 세율이 다를 때 (제1012호 문단 47)")
    schedule = [("20X3", 200, 0.19), ("20X4", 300, 0.18)]
    print("    이미 제정된 세율: 20X3 19%, 20X4 이후 18% (가정)")
    print("    소멸 연도   소멸액   세율   이연법인세부채")
    total = 0.0
    for year, amount, rate in schedule:
        liability = amount * rate
        total += liability
        print(f"    {year}  {amount:>10}  {rate:>5.0%}  {liability:>12.0f}")
    print(f"    합계 {total:.0f}  (한 세율 18% 로 재면 {500 * 0.18:.0f}, 19% 로 재면 {500 * 0.19:.0f})")


if __name__ == "__main__":
    show_average_rate()
    show_recovery_manner()
    show_rate_change()
    show_rate_by_reversal_year()
