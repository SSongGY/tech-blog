"""표준원가법과 소매재고법 — K-IFRS 제1002호 문단 21·22.

두 방법은 평가 결과가 실제 원가와 유사할 때만 편의상 쓸 수 있다(문단 21).
가상 회사 두 곳으로 그 조건이 깨지는 경로를 계산한다.

- 카타공업: 재료 단가가 분기마다 오르는데 표준원가를 언제 고치느냐에 따라
  기말재고가 실제 원가에서 얼마나 벗어나는지
- 자차유통: 판매가 인하를 원가율에 반영하는지, 이익률이 다른 상품을 한 부문으로
  묶는지에 따라 소매재고법 추정치가 실제 원가에서 얼마나 벗어나는지

금액 단위는 천원이다.
"""

QUARTERLY_UNITS = 250
ACTUAL_UNIT_COST = [2.0, 2.2, 2.4, 2.6]
ENDING_UNITS = 300


def pct(estimate, actual):
    return (estimate - actual) / actual * 100


def standard_cost_case():
    print("[1] 카타공업 — 분기별 실제 재료 단가와 표준원가 검토 주기")
    print(f"    분기별 생산 {QUARTERLY_UNITS}개, 실제 단가 {ACTUAL_UNIT_COST}")
    print(f"    기말재고 {ENDING_UNITS}개 — 선입선출이라 4분기 생산 250개와 3분기 생산 50개가 남는다")
    # 선입선출로 남는 물량을 뒤 분기부터 채운다
    remaining = ENDING_UNITS
    layers = []
    for quarter in range(3, -1, -1):
        take = min(remaining, QUARTERLY_UNITS)
        layers.append((quarter, take))
        remaining -= take
        if remaining == 0:
            break
    actual = sum(units * ACTUAL_UNIT_COST[q] for q, units in layers)

    policies = {
        "연초 표준 고정": [2.0, 2.0, 2.0, 2.0],
        "분기마다 직전 분기 실적으로": [2.0, 2.0, 2.2, 2.4],
        "분기마다 당기 예상으로": [2.0, 2.2, 2.4, 2.6],
    }
    print(f"    {'검토 방식':<22}{'기말재고(표준)':>12}{'실제 원가':>10}{'차이':>9}{'차이율':>8}")
    for label, standards in policies.items():
        at_standard = sum(units * standards[q] for q, units in layers)
        print(f"    {label:<22}{at_standard:>12,.1f}{actual:>10,.1f}"
              f"{at_standard - actual:>9,.1f}{pct(at_standard, actual):>7.1f}%")
    total_actual = sum(QUARTERLY_UNITS * c for c in ACTUAL_UNIT_COST)
    total_fixed = QUARTERLY_UNITS * 4 * 2.0
    print(f"    연초 표준 고정 시 한 해 가격차이(불리) {total_actual - total_fixed:,.1f}"
          f" = 실제 {total_actual:,.1f} − 표준 {total_fixed:,.1f}")
    print()


def retail_markdown_case():
    print("[2] 자차유통 의류 부문 — 판매가 인하를 원가율에 반영하는가")
    items = 100
    cost_each, price_each, markdown_price = 60, 100, 70
    marked_down = 30
    sold_regular, sold_marked = 50, 10
    cost_total = items * cost_each
    retail_original = items * price_each
    markdowns = marked_down * (price_each - markdown_price)
    sales = sold_regular * price_each + sold_marked * markdown_price
    ending_retail = retail_original - markdowns - sales
    ending_units = items - sold_regular - sold_marked
    actual = ending_units * cost_each
    print(f"    매입 {items}벌 원가 {cost_total:,} / 최초 판매가 {retail_original:,}")
    print(f"    인하 {marked_down}벌 × ({price_each}→{markdown_price}) = {markdowns:,}")
    print(f"    매출 {sold_regular}벌 × {price_each} + {sold_marked}벌 × {markdown_price} = {sales:,}")
    print(f"    기말재고 판매가 {retail_original:,} − {markdowns:,} − {sales:,} = {ending_retail:,}"
          f" ({ending_units}벌, 실제 원가 {actual:,})")
    ratio_ignore = cost_total / retail_original
    ratio_reflect = cost_total / (retail_original - markdowns)
    print(f"    {'원가율 계산':<26}{'원가율':>8}{'추정 원가':>10}{'차이':>9}{'차이율':>8}")
    for label, ratio in (("인하 무시 (원가 ÷ 최초 판매가)", ratio_ignore),
                         ("인하 반영 (원가 ÷ 인하 후 판매가)", ratio_reflect)):
        estimate = ending_retail * ratio
        print(f"    {label:<26}{ratio:>8.4f}{estimate:>10,.1f}{estimate - actual:>9,.1f}"
              f"{pct(estimate, actual):>7.1f}%")
    print()


def retail_mix_case():
    print("[3] 자차유통 — 이익률이 다른 두 상품군을 한 부문으로 묶을 때")
    lines = {
        "X 생활용품": {"units": 50, "cost": 60, "price": 100, "sold": 45},
        "Y 가전소품": {"units": 50, "cost": 90, "price": 100, "sold": 15},
    }
    cost_total = sum(l["units"] * l["cost"] for l in lines.values())
    retail_total = sum(l["units"] * l["price"] for l in lines.values())
    ending_retail = sum((l["units"] - l["sold"]) * l["price"] for l in lines.values())
    actual = sum((l["units"] - l["sold"]) * l["cost"] for l in lines.values())
    for name, l in lines.items():
        left = l["units"] - l["sold"]
        print(f"    {name}: 원가율 {l['cost'] / l['price']:.2f}, 판매 {l['sold']}개, 기말 {left}개"
              f" (판매가 {left * l['price']:,}, 원가 {left * l['cost']:,})")
    merged = ending_retail * cost_total / retail_total
    split = sum((l["units"] - l["sold"]) * l["price"] * l["cost"] / l["price"] for l in lines.values())
    print(f"    {'부문 구분':<22}{'추정 원가':>10}{'실제 원가':>10}{'차이':>9}{'차이율':>8}")
    print(f"    {'한 부문 (원가율 ' + format(cost_total / retail_total, '.2f') + ')':<22}"
          f"{merged:>10,.1f}{actual:>10,}{merged - actual:>9,.1f}{pct(merged, actual):>7.1f}%")
    print(f"    {'상품군별 부문':<22}{split:>10,.1f}{actual:>10,}{split - actual:>9,.1f}"
          f"{pct(split, actual):>7.1f}%")


if __name__ == "__main__":
    standard_cost_case()
    retail_markdown_case()
    retail_mix_case()
