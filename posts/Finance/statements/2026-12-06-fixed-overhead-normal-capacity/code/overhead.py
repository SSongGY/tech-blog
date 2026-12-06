"""고정제조간접원가 배부 — 실제조업도로 나눌 때와 정상조업도로 배부할 때.

가상 회사 마바식품의 공장 한 곳을 4년 동안 따라간다. 단위: 백만원, 개.
K-IFRS 제1002호 문단 12·13(정상조업도 배부), 16(비정상 낭비)을 따른다.
"""
import platform

FIXED_OVERHEAD = 1_200     # 연 고정제조간접원가 — 감가상각비·공장 관리비
NORMAL_CAPACITY = 1_000    # 정상조업도 — 평균적으로 기대되는 연 생산량
VARIABLE_COST = 3.0        # 개당 재료·노무·변동제조간접원가
PRICE = 6.0                # 개당 판매가

# (연도, 생산량, 판매량) — 2년차는 설비 고장으로 덜 만들고, 3년차는 특근으로 더 만든다
YEARS = [(1, 1_000, 1_000), (2, 600, 400), (3, 1_500, 1_300), (4, 1_000, 1_400)]
NORMAL_RATE = FIXED_OVERHEAD / NORMAL_CAPACITY


def fixed_per_unit(produced, method):
    """개당 고정제조간접원가 배부액."""
    if method == "actual":
        return FIXED_OVERHEAD / produced
    # 문단 13 — 정상조업도 기준. 과다 생산 해에는 원가를 넘지 않게 실제조업도로 낮춘다
    return min(NORMAL_RATE, FIXED_OVERHEAD / produced)


def simulate(method):
    layers = []                # 선입선출 층 [(수량, 단가)]
    rows = []
    for year, produced, sold in YEARS:
        unit_fixed = fixed_per_unit(produced, method)
        unit_cost = VARIABLE_COST + unit_fixed
        unallocated = FIXED_OVERHEAD - unit_fixed * produced   # 문단 13 — 발생 기간 비용
        layers.append([produced, unit_cost])
        cogs, left = 0.0, sold
        while left:
            take = min(left, layers[0][0])
            cogs += take * layers[0][1]
            layers[0][0] -= take
            left -= take
            if layers[0][0] == 0:
                layers.pop(0)
        ending_qty = sum(q for q, _ in layers)
        ending_amt = sum(q * c for q, c in layers)
        profit = sold * PRICE - cogs - unallocated
        rows.append((year, produced, sold, unit_fixed, unit_cost, unallocated,
                     cogs, ending_qty, ending_amt, profit))
    return rows


def print_assumptions():
    print("[0] 가정 — 마바식품 공장 (단위: 백만원, 개)")
    print(f"    연 고정제조간접원가 {FIXED_OVERHEAD:,}, 정상조업도 {NORMAL_CAPACITY:,}개 "
          f"→ 정상 배부율 개당 {NORMAL_RATE:.2f}")
    print(f"    개당 변동원가 {VARIABLE_COST:.1f}, 판매가 {PRICE:.1f}, 원가 흐름 선입선출")
    print(f"    {'연도':>4} {'생산':>7} {'판매':>7}")
    for year, produced, sold in YEARS:
        print(f"    {year:>4} {produced:>7,} {sold:>7,}")
    print()


def print_unit_costs(actual, standard):
    print("[1] 개당 고정제조간접원가와 미배부액 (문단 13)")
    print(f"    {'연도':>4} {'생산':>6} | {'실제조업도 배부':>8} {'미배부':>6} | "
          f"{'정상조업도 배부':>8} {'미배부':>6}")
    for a, s in zip(actual, standard):
        print(f"    {a[0]:>4} {a[1]:>6,} | {a[3]:>13.2f} {a[5]:>8.0f} | "
              f"{s[3]:>13.2f} {s[5]:>8.0f}")
    print("    3년차 정상 배부율 1.20 을 그대로 쓰면 1,500개 × 1.20 = "
          f"{1_500 * NORMAL_RATE:,.0f} 로 실제 고정비 {FIXED_OVERHEAD:,} 를 넘는다")
    print()


def print_profits(actual, standard):
    print("[2] 연도별 매출원가·미배부 비용·기말재고·영업이익")
    header = (f"    {'연도':>4} {'방식':<10} {'매출원가':>8} {'미배부비용':>8} "
              f"{'기말수량':>6} {'기말재고':>8} {'이익':>7}")
    print(header)
    for a, s in zip(actual, standard):
        for name, r in (("실제조업도", a), ("정상조업도", s)):
            print(f"    {r[0]:>4} {name:<10} {r[6]:>10,.0f} {r[5]:>11,.0f} "
                  f"{r[7]:>9,} {r[8]:>10,.0f} {r[9]:>9,.0f}")
    total_a = sum(r[9] for r in actual)
    total_s = sum(r[9] for r in standard)
    print(f"    4년 이익 합계 — 실제조업도 {total_a:,.0f}, 정상조업도 {total_s:,.0f}")
    print(f"    2년차 이익 차이 {actual[1][9] - standard[1][9]:+,.0f} = "
          f"기말재고 차이 {actual[1][8] - standard[1][8]:+,.0f}")
    print()


def print_waste():
    print("[3] 2년차 원재료 비정상 낭비 60 — 원가에 넣을 때와 비용으로 뺄 때 (문단 16 ⑴)")
    waste, produced, ending = 60, 600, 200
    in_cost = waste / produced
    print(f"    원가에 넣으면 개당 +{in_cost:.2f}, 기말재고 200개에 "
          f"{in_cost * ending:,.0f} 이 남아 다음 해로 넘어간다")
    print(f"    문단 16 대로 빼면 2년차 비용 {waste:,} 전액, 재고 단가는 그대로")
    print()


def main():
    print(f"환경: Python {platform.python_version()}, 표준 라이브러리만 사용")
    print()
    print_assumptions()
    actual = simulate("actual")
    standard = simulate("normal")
    print_unit_costs(actual, standard)
    print_profits(actual, standard)
    print_waste()


if __name__ == "__main__":
    main()
