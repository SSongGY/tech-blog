"""연산품 결합원가 배부와 부산물 — K-IFRS 제1002호 문단 14.

가상 회사 사아화학의 분해 공정 하나에서 주산물 A·B와 부산물 C가 함께 나온다.
결합원가를 수량 기준과 분리점 상대적 판매가치 기준으로 나눌 때 제품별
이익률과 기말재고가 어떻게 갈리는지, 부산물을 순실현가능가치로 주산물 원가에서
빼는 방법과 팔릴 때 수익으로 두는 방법이 연도별 이익을 어떻게 옮기는지 계산한다.
금액 단위는 백만원, 수량 단위는 톤이다.
"""

JOINT_COST = 1_030.0

# 분리점에서 바로 팔 수 있는 상태라고 둔다 — 추가 가공원가가 없어야 분리점 판매가치가 곧 배부 기준이 된다
PRODUCTS = {
    "A": {"tons": 400, "price": 3.0, "sold_ratio": 1.0},
    "B": {"tons": 600, "price": 0.9, "sold_ratio": 0.5},
}

BYPRODUCT = {"tons": 50, "price": 0.8, "disposal_cost": 10.0}


def byproduct_nrv(byproduct):
    return byproduct["tons"] * byproduct["price"] - byproduct["disposal_cost"]


def allocate(cost, products, basis):
    if basis == "quantity":
        weights = {name: p["tons"] for name, p in products.items()}
    else:
        weights = {name: p["tons"] * p["price"] for name, p in products.items()}
    total = sum(weights.values())
    return {name: cost * w / total for name, w in weights.items()}


def product_results(cost, products, basis):
    allocated = allocate(cost, products, basis)
    rows = []
    for name, p in products.items():
        unit_cost = allocated[name] / p["tons"]
        sold_tons = p["tons"] * p["sold_ratio"]
        sales = sold_tons * p["price"]
        cogs = sold_tons * unit_cost
        ending_tons = p["tons"] - sold_tons
        ending_cost = ending_tons * unit_cost
        # 문단 9 저가법 — 판매비용은 없다고 둔 단순화라 순실현가능가치 = 판매가격
        write_down = max(0.0, ending_tons * (unit_cost - p["price"]))
        rows.append({
            "name": name, "allocated": allocated[name], "unit_cost": unit_cost,
            "sales": sales, "cogs": cogs, "ending_tons": ending_tons,
            "ending_cost": ending_cost - write_down, "write_down": write_down,
        })
    return rows


def fmt(value):
    return f"{value:,.1f}"


def print_allocation():
    nrv = byproduct_nrv(BYPRODUCT)
    cost = JOINT_COST - nrv
    print("[1] 결합원가에서 부산물 순실현가능가치를 뺀 배부 대상 원가")
    print(f"    결합원가 {fmt(JOINT_COST)} − 부산물 C 순실현가능가치 "
          f"({BYPRODUCT['tons']}톤 × {BYPRODUCT['price']} − 처분비용 {fmt(BYPRODUCT['disposal_cost'])} = {fmt(nrv)})"
          f" = {fmt(cost)}")
    print()
    print("[2] 배부 기준별 제품 원가와 1년차 손익 (A 전량 판매, B 절반 판매)")
    print(f"    {'기준':<10}{'제품':>4}{'배부액':>9}{'톤당원가':>9}{'매출':>9}{'매출원가':>9}"
          f"{'이익률':>8}{'평가손실':>9}{'기말재고':>9}")
    totals = {}
    for basis, label in (("quantity", "수량"), ("sales_value", "상대판매가치")):
        profit = 0.0
        for r in product_results(cost, PRODUCTS, basis):
            margin = (r["sales"] - r["cogs"]) / r["sales"] * 100
            profit += r["sales"] - r["cogs"] - r["write_down"]
            print(f"    {label:<10}{r['name']:>4}{fmt(r['allocated']):>9}{r['unit_cost']:>9.3f}"
                  f"{fmt(r['sales']):>9}{fmt(r['cogs']):>9}{margin:>7.1f}%{fmt(r['write_down']):>9}"
                  f"{fmt(r['ending_cost']):>9}")
        totals[label] = profit
    for label, profit in totals.items():
        print(f"    {label} 기준 1년차 이익 합계 {fmt(profit)}")
    print(f"    차이 {fmt(totals['상대판매가치'] - totals['수량'])}")
    print()


def print_byproduct_methods():
    nrv = byproduct_nrv(BYPRODUCT)
    sale = BYPRODUCT["tons"] * BYPRODUCT["price"]
    disposal = BYPRODUCT["disposal_cost"]
    print("[3] 부산물 처리 방법별 연도 손익 — C는 1년차에 생산해 2년차에 판다")
    print("    A·B는 상대판매가치 기준, 1년차 판매 비율은 [2]와 같다")
    print(f"    {'방법':<24}{'1년차 A·B 이익':>14}{'2년차 C 손익':>12}{'합계':>8}")
    results = {}
    for method, label in (("deduct", "순실현가능가치 차감"), ("revenue", "판매 시 수익")):
        cost = JOINT_COST - nrv if method == "deduct" else JOINT_COST
        rows = product_results(cost, PRODUCTS, "sales_value")
        year1 = sum(r["sales"] - r["cogs"] - r["write_down"] for r in rows)
        # 차감법은 C를 순실현가능가치로 재고에 두었으므로 2년차 판매에서 남는 손익이 0이다
        year2 = sale - disposal - nrv if method == "deduct" else sale - disposal
        results[label] = (year1, year2, {r["name"]: r for r in rows})
        print(f"    {label:<24}{fmt(year1):>14}{fmt(year2):>12}{fmt(year1 + year2):>8}")
    deduct_rows = results["순실현가능가치 차감"][2]
    revenue_rows = results["판매 시 수익"][2]
    extra_a = revenue_rows["A"]["cogs"] - deduct_rows["A"]["cogs"]
    extra_b = revenue_rows["B"]["cogs"] - deduct_rows["B"]["cogs"]
    extra_b_stock = revenue_rows["B"]["ending_cost"] - deduct_rows["B"]["ending_cost"]
    print(f"    판매 시 수익 방법은 부산물 몫 {fmt(nrv)}이 A·B 원가에 더 실린다 — "
          f"A 매출원가 +{fmt(extra_a)}, B 매출원가 +{fmt(extra_b)}, B 기말재고 +{fmt(extra_b_stock)}")
    print(f"    두 해 합계 차이 {fmt(results['판매 시 수익'][0] + results['판매 시 수익'][1] - results['순실현가능가치 차감'][0] - results['순실현가능가치 차감'][1])}"
          f" — B 기말재고에 남은 몫 {fmt(extra_b_stock)}은 B를 파는 해에 비용이 된다")
    print()


def print_material_byproduct():
    big = {"tons": 50, "price": 6.4, "disposal_cost": 10.0}
    nrv = byproduct_nrv(big)
    print("[4] C의 시세가 0.8 → 6.4로 오른 경우 — 부산물로 둘 때와 연산품으로 볼 때")
    as_byproduct = allocate(JOINT_COST - nrv, PRODUCTS, "sales_value")
    print(f"    부산물로 차감: C 순실현가능가치 {fmt(nrv)}, A·B 배부 대상 {fmt(JOINT_COST - nrv)}")
    for name, value in as_byproduct.items():
        print(f"      {name} 배부액 {fmt(value)}  톤당 {value / PRODUCTS[name]['tons']:.3f}")
    joint = dict(PRODUCTS)
    joint["C"] = {"tons": big["tons"], "price": big["price"], "sold_ratio": 0.0}
    as_joint = allocate(JOINT_COST, joint, "sales_value")
    total_value = sum(p["tons"] * p["price"] for p in joint.values())
    print(f"    연산품으로 배부: 판매가치 합계 {fmt(total_value)}, C 비중 "
          f"{big['tons'] * big['price'] / total_value * 100:.1f}%")
    for name, value in as_joint.items():
        print(f"      {name} 배부액 {fmt(value)}  톤당 {value / joint[name]['tons']:.3f}")
    print(f"    C 장부금액 — 부산물 {fmt(nrv)} / 연산품 {fmt(as_joint['C'])}")


if __name__ == "__main__":
    print_allocation()
    print_byproduct_methods()
    print_material_byproduct()
