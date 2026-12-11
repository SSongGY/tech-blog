"""기타포괄손익에 붙는 법인세 — K-IFRS 제1012호 문단 58·61A·62·64, 제1001호 문단 90·91.

가상 회사 가나전자(토지를 재평가)와 다라물산(원가모형)을 같은 영업 실적으로 두고,
재평가차익에 붙는 이연법인세를 어디에 인식하느냐에 따라 법인세비용과 유효세율,
기타포괄손익 표시가 어떻게 달라지는지 계산한다. 금액 단위는 백만원, 세율은
계산을 단순하게 하려고 단일 20%로 가정한다.
"""

TAX_RATE = 0.20


def won(value):
    return f"{value:>9,.0f}"


def land_revaluation():
    # 세법은 회계상 재평가를 인정하지 않으므로 세무기준액은 원가에 머문다
    cost = 1_000
    fair_value = 1_400
    tax_base = cost
    surplus_gross = fair_value - cost
    temporary_difference = fair_value - tax_base
    deferred_tax_liability = temporary_difference * TAX_RATE
    surplus_net = surplus_gross - deferred_tax_liability

    print("[1] 가나전자 토지 재평가 — 장부금액과 세무기준액 (제1012호 문단 5·62)")
    print(f"    원가(세무기준액)               {won(tax_base)}")
    print(f"    재평가 후 장부금액             {won(fair_value)}")
    print(f"    가산할 일시적차이              {won(temporary_difference)}")
    print(f"    이연법인세부채 (x {TAX_RATE:.0%})         {won(deferred_tax_liability)}")
    print("    분개")
    print(f"      (차) 토지        {won(surplus_gross)}   (대) 재평가잉여금(기타포괄손익) {won(surplus_gross)}")
    print(f"      (차) 재평가잉여금 {won(deferred_tax_liability)}   (대) 이연법인세부채           {won(deferred_tax_liability)}")
    print(f"    자본에 남는 재평가잉여금 (세후) {won(surplus_net)}")
    print()
    return surplus_gross, deferred_tax_liability


def income_statement(surplus_gross, deferred_tax_liability):
    pretax_income = 500
    current_tax = pretax_income * TAX_RATE

    rows = {
        "다라물산 (원가모형)": (current_tax, 0, 0),
        "가나전자 (기준서대로)": (current_tax, 0, surplus_gross - deferred_tax_liability),
        "가나전자 (세액을 손익에)": (current_tax + deferred_tax_liability, 0, surplus_gross),
    }
    print("[2] 세전이익 500 이 같은 두 회사 — 이연법인세를 어디에 두느냐 (제1012호 문단 58·61A)")
    print("    회사                       법인세비용    당기순이익   유효세율   기타포괄손익")
    for name, (tax_expense, _, oci) in rows.items():
        net_income = pretax_income - tax_expense
        rate = tax_expense / pretax_income
        print(f"    {name:<22}{won(tax_expense)}    {won(net_income)}    {rate:>6.1%}    {won(oci)}")
    print("    가나전자 두 줄은 총포괄이익이 같다 — 세액이 놓인 줄만 다르다:")
    for name, (tax_expense, _, oci) in rows.items():
        if not name.startswith("가나전자"):
            continue
        total = pretax_income - tax_expense + oci
        print(f"      {name:<22} 총포괄이익 {won(total)}")
    print()


def oci_presentation(surplus_gross, deferred_tax_liability):
    # 기타포괄-공정가치 채무상품 평가이익은 처분 시 당기손익으로 재분류되는 항목이다
    debt_gain = 50
    debt_tax = debt_gain * TAX_RATE

    print("[3] 기타포괄손익 표시 두 방식 (제1001호 문단 90·91)")
    print("    방식 (1) 항목마다 세후 순액")
    print("      재분류되지 않는 항목")
    print(f"        재평가잉여금                     {won(surplus_gross - deferred_tax_liability)}")
    print("      재분류되는 항목")
    print(f"        기타포괄-공정가치 채무상품 평가이익 {won(debt_gain - debt_tax)}")
    print(f"      기타포괄손익 합계                  {won(surplus_gross - deferred_tax_liability + debt_gain - debt_tax)}")
    print("    방식 (2) 세전 금액 + 법인세를 묶음별로 한 줄")
    print("      재분류되지 않는 항목")
    print(f"        재평가잉여금 (세전)               {won(surplus_gross)}")
    print(f"        관련 법인세                       {won(-deferred_tax_liability)}")
    print("      재분류되는 항목")
    print(f"        채무상품 평가이익 (세전)           {won(debt_gain)}")
    print(f"        관련 법인세                       {won(-debt_tax)}")
    print(f"      기타포괄손익 합계                  {won(surplus_gross - deferred_tax_liability + debt_gain - debt_tax)}")
    print()


def building_transfer():
    # 건물은 재평가 후 감가상각이 커지므로 차이가 해마다 풀린다
    carrying_before = 1_000
    revalued = 1_200
    remaining_years = 10
    surplus_gross = revalued - carrying_before
    deferred_tax_liability = surplus_gross * TAX_RATE
    surplus_net = surplus_gross - deferred_tax_liability

    book_depreciation = revalued / remaining_years
    tax_depreciation = carrying_before / remaining_years
    extra_depreciation = book_depreciation - tax_depreciation
    deferred_tax_income = extra_depreciation * TAX_RATE
    transfer_net = extra_depreciation - deferred_tax_income

    print("[4] 가나전자 건물 재평가 — 재평가잉여금을 이익잉여금으로 대체할 때 (제1012호 문단 64)")
    print(f"    재평가 전 장부금액 = 세무기준액 {won(carrying_before)}, 재평가 후 {won(revalued)}, 잔여 내용연수 {remaining_years}년")
    print(f"    재평가잉여금 세전 {won(surplus_gross)}, 이연법인세부채 {won(deferred_tax_liability)}, 세후 {won(surplus_net)}")
    print(f"    해마다 회계 감가상각 {won(book_depreciation)}, 세무 감가상각 {won(tax_depreciation)}, 차이 {won(extra_depreciation)}")
    print(f"    이연법인세부채 감소 = 이연법인세수익(당기손익) {won(deferred_tax_income)}")
    print(f"    이익잉여금 대체액 = 차이 {extra_depreciation:,.0f} - 법인세 {deferred_tax_income:,.0f} = {transfer_net:,.0f} (세후 순액)")
    print("    연차   재평가잉여금 잔액   이연법인세부채 잔액")
    surplus_balance = surplus_net
    liability_balance = deferred_tax_liability
    print(f"    기초        {won(surplus_balance)}            {won(liability_balance)}")
    for year in range(1, remaining_years + 1):
        surplus_balance -= transfer_net
        liability_balance -= deferred_tax_income
        if year in (1, 2, 3, remaining_years):
            print(f"    {year:>2}년        {won(surplus_balance)}            {won(liability_balance)}")
        elif year == 4:
            print("    ...")
    print()


def main():
    surplus_gross, deferred_tax_liability = land_revaluation()
    income_statement(surplus_gross, deferred_tax_liability)
    oci_presentation(surplus_gross, deferred_tax_liability)
    building_transfer()


if __name__ == "__main__":
    main()
