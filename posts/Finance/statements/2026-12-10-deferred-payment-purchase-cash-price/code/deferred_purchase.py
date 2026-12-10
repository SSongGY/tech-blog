"""후불조건 구입 — 원가는 현금가격상당액, 차액은 신용기간의 이자비용.

K-IFRS 제1002호 문단 18(재고자산), 제1016호 문단 23(유형자산),
제1040호 문단 24(투자부동산)를 가상 회사 두 곳으로 계산한다.
금액 단위는 백만원이다.
"""


def print_title(title):
    print()
    print(title)


def solve_rate(cash_price, payments):
    """현금가격과 지급 일정이 주어졌을 때 내재 이자율을 이분법으로 구한다.

    payments 는 (연차, 금액) 목록이다. 현금가격이 있으면 이자율은 계약서에
    적혀 있지 않아도 거꾸로 풀린다 — 차액을 기간에 나누려면 이 율이 필요하다.
    """
    low, high = 0.0, 1.0
    for _ in range(200):
        mid = (low + high) / 2
        present_value = sum(amount / (1 + mid) ** year for year, amount in payments)
        if present_value > cash_price:
            low = mid
        else:
            high = mid
    return (low + high) / 2


def amortise(cash_price, rate, payments):
    """유효이자율로 미지급금 잔액을 굴리며 연도별 이자비용을 낸다."""
    balance = cash_price
    rows = []
    last_year = max(year for year, _ in payments)
    for year in range(1, last_year + 1):
        interest = balance * rate
        paid = sum(amount for y, amount in payments if y == year)
        closing = balance + interest - paid
        # 이분법으로 푼 율은 끝자리 오차가 있어 마지막 잔액이 -0.00 으로 찍힌다
        if abs(closing) < 0.005:
            closing = 0.0
        rows.append((year, balance, interest, paid, closing))
        balance = closing
    return rows


def print_dataset():
    print("[0] 가상 회사와 거래")
    print("    가나유통  20X1-01-01 상품 매입. 정상신용조건 매입가격 1,000")
    print("              대금은 3년 뒤 20X3-12-31 에 1,331 일시 지급")
    print("              매입한 상품은 20X1 년 안에 전부 1,500 에 판매")
    print("    다라기계  20X1-01-01 기계 취득. 현금가격 1,000")
    print("              대금은 20X1~20X3 매년 말 400 씩 3회 지급 (총 1,200)")
    print("              내용연수 5년, 잔존가치 0, 정액법")


def inventory_case():
    print_title("[1] 가나유통 — 재고자산 후불 매입 (제1002호 문단 18)")
    cash_price = 1000.0
    payments = [(3, 1331.0)]
    rate = solve_rate(cash_price, payments)
    print(f"    내재 이자율                         {rate:.4%}")
    print("    연차   기초 미지급금     이자비용     지급액    기말 미지급금")
    rows = amortise(cash_price, rate, payments)
    for year, opening, interest, paid, closing in rows:
        print(f"    20X{year}  {opening:12,.2f} {interest:12,.2f} {paid:10,.2f} {closing:14,.2f}")
    total_interest = sum(row[2] for row in rows)
    print(f"    이자비용 합계                       {total_interest:,.2f}")
    return rows


def inventory_compare(rows):
    print_title("[2] 같은 매입을 두 방식으로 적으면 — 20X1 손익계산서")
    sales = 1500.0
    interest_y1 = rows[0][2]
    # 기준서대로: 상품 원가는 현금가격, 차액은 금융원가
    cogs_std = 1000.0
    # 총지급액을 원가로 올린 경우: 차액 331 이 매출원가에 섞인다
    cogs_gross = 1331.0
    print("                         기준서대로(현금가격)   총지급액을 원가로")
    print(f"    매출                    {sales:12,.2f}   {sales:14,.2f}")
    print(f"    매출원가                {cogs_std:12,.2f}   {cogs_gross:14,.2f}")
    op_std = sales - cogs_std
    op_gross = sales - cogs_gross
    print(f"    영업이익                {op_std:12,.2f}   {op_gross:14,.2f}")
    print(f"    금융원가(이자비용)        {interest_y1:12,.2f}   {0:14,.2f}")
    print(f"    세전이익                {op_std - interest_y1:12,.2f}   {op_gross:14,.2f}")
    print(f"    매출총이익률            {op_std / sales:12.1%}   {op_gross / sales:14.1%}")

    print_title("[3] 3년을 합치면 — 비용 총액은 같고 이름과 시점이 다르다")
    total_std = cogs_std + sum(row[2] for row in rows)
    print("    연차   기준서대로: 매출원가 + 이자비용     총지급액을 원가로: 매출원가")
    for year, _, interest, _, _ in rows:
        cogs = cogs_std if year == 1 else 0.0
        gross = cogs_gross if year == 1 else 0.0
        print(f"    20X{year}   {cogs:10,.2f} + {interest:8,.2f} = {cogs + interest:9,.2f}"
              f"     {gross:10,.2f}")
    print(f"    합계                          {total_std:9,.2f}     {cogs_gross:10,.2f}")


def machine_case():
    print_title("[4] 다라기계 — 유형자산 할부 취득 (제1016호 문단 23)")
    cash_price = 1000.0
    payments = [(1, 400.0), (2, 400.0), (3, 400.0)]
    rate = solve_rate(cash_price, payments)
    print(f"    내재 이자율 (1,000 = 400 x 3년 연금 현가)   {rate:.4%}")
    print("    연차   기초 미지급금     이자비용     지급액    기말 미지급금")
    rows = amortise(cash_price, rate, payments)
    for year, opening, interest, paid, closing in rows:
        print(f"    20X{year}  {opening:12,.2f} {interest:12,.2f} {paid:10,.2f} {closing:14,.2f}")

    print_title("[5] 다라기계 — 연도별 비용, 원가를 어느 금액으로 잡느냐에 따라")
    dep_std = cash_price / 5
    dep_gross = 1200.0 / 5
    print("    연차   감가상각비(현금가격)  이자비용   합계   |  감가상각비(총지급액)")
    total_std = 0.0
    total_gross = 0.0
    for year in range(1, 6):
        interest = rows[year - 1][2] if year <= 3 else 0.0
        total_std += dep_std + interest
        total_gross += dep_gross
        print(f"    20X{year}   {dep_std:16,.2f} {interest:9,.2f} {dep_std + interest:7,.2f}"
              f"   |  {dep_gross:16,.2f}")
    print(f"    5년 합계                         {total_std:7,.2f}   |  {total_gross:16,.2f}")
    print("    앞 3년은 이자가 붙어 비용이 크고, 뒤 2년은 감가상각비만 남아 작다.")


def capitalisation_note():
    print_title("[6] 세 기준서의 문구 차이")
    print("    제1002호 문단 18  재고자산   금융요소 → 금융이 이루어지는 기간의 이자비용")
    print("    제1016호 문단 23  유형자산   일반적 신용기간 초과 이연 → 신용기간의 이자")
    print("                               단, 제1023호에 따라 자본화하는 경우는 제외")
    print("    제1040호 문단 24  투자부동산 취득시점 현금가격상당액, 차액은 신용기간의 이자비용")


def main():
    print_dataset()
    rows = inventory_case()
    inventory_compare(rows)
    machine_case()
    capitalisation_note()


if __name__ == "__main__":
    main()
