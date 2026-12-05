"""투자부동산 대체 — 원가모형의 장부금액 승계, 공정가치모형의 간주원가, 재고자산 대체 차액.

기업회계기준서 제1040호 문단 59·60·63·65를 가상 회사로 계산한다.
- 차카리츠(원가모형)와 타파자산(공정가치모형)이 같은 날 같은 값에 산 같은 건물을
  10년 임대하다가 자가사용으로 돌린다.
- 하나개발이 분양하려던 재고 토지를 임대로 돌리고, 임대 건물을 분양용으로 돌리고,
  임대용으로 짓던 건물을 완공한다.
단위: 억원.
"""

COST = 300.0
USEFUL_LIFE = 30
YEARS_AS_IP = 10
FAIR_VALUES = [295, 290, 288, 282, 279, 275, 270, 268, 264, 260]   # 연도 말 공정가치


def cost_model_company():
    """원가모형 — 투자부동산 기간에도 감가상각, 대체 때 장부금액을 승계한다 (문단 59)."""
    annual = COST / USEFUL_LIFE
    pl_before = -annual * YEARS_AS_IP
    carrying = COST + pl_before
    remaining = USEFUL_LIFE - YEARS_AS_IP
    return {
        "before": pl_before,
        "transfer": 0.0,
        "new_cost": COST,                  # 원가 300과 누계 100을 그대로 넘긴다
        "carrying": carrying,
        "annual_after": carrying / remaining,
        "after": -carrying,
    }


def fair_value_company():
    """공정가치모형 — 공정가치 변동을 당기손익, 대체일 공정가치가 간주원가 (문단 35·60)."""
    previous = COST
    pl_before = 0.0
    for fv in FAIR_VALUES:
        pl_before += fv - previous
        previous = fv
    deemed = FAIR_VALUES[-1]
    remaining = USEFUL_LIFE - YEARS_AS_IP
    return {
        "before": pl_before,
        "transfer": 0.0,                   # 대체일 장부금액이 곧 공정가치라 차액이 없다
        "new_cost": deemed,
        "carrying": deemed,
        "annual_after": deemed / remaining,
        "after": -deemed,
    }


def main():
    a, b = cost_model_company(), fair_value_company()
    print(f"[1] 투자부동산 → 자가사용부동산 — 원가 {COST:.0f}, 내용연수 {USEFUL_LIFE}년, "
          f"{YEARS_AS_IP}년 임대 후 대체 (단위: 억원)")
    print(f"{'항목':>22}{'차카리츠 원가모형':>16}{'타파자산 공정가치모형':>18}")
    print("-" * 64)
    rows = [
        ("임대 10년 당기손익", "before"),
        ("대체일 당기손익", "transfer"),
        ("자가사용부동산 원가", "new_cost"),
        ("대체일 장부금액", "carrying"),
        ("이후 연 감가상각비", "annual_after"),
        ("이후 20년 당기손익", "after"),
    ]
    for label, key in rows:
        print(f"{label:>22}{a[key]:>16.1f}{b[key]:>18.1f}")
    total_a = a["before"] + a["transfer"] + a["after"]
    total_b = b["before"] + b["transfer"] + b["after"]
    print(f"{'30년 합계':>22}{total_a:>16.1f}{total_b:>18.1f}")
    print(f"  타파자산 연도 말 공정가치: {FAIR_VALUES}")

    # 하나개발 — 재고자산·자가건설과 투자부동산 사이 (공정가치모형)
    inv_carrying, inv_fv = 150.0, 190.0           # 분양 토지를 운용리스로 돌림 (문단 57 ⑷·63)
    ip_fv, sale_price = 220.0, 260.0              # 임대 건물을 분양 목적으로 개발 시작 (57 ⑵·60)
    build_cost, completion_fv = 180.0, 230.0      # 임대용 자가건설 완공 (53·65)
    print()
    print("[2] 하나개발 — 재고자산·건설중 부동산과 투자부동산 사이, 공정가치모형 (단위: 억원)")
    print(f"{'대체':>26}{'근거':>10}{'옮기기 전':>10}{'옮긴 금액':>10}{'당기손익':>10}")
    print("-" * 70)
    print(f"{'재고 토지 → 투자부동산':>26}{'문단 63':>10}{inv_carrying:>10.1f}{inv_fv:>10.1f}"
          f"{inv_fv - inv_carrying:>+10.1f}")
    print(f"{'투자부동산 → 재고 건물':>26}{'문단 60':>10}{ip_fv:>10.1f}{ip_fv:>10.1f}{0.0:>+10.1f}")
    print(f"{'건설중 → 완공 투자부동산':>26}{'문단 65':>10}{build_cost:>10.1f}{completion_fv:>10.1f}"
          f"{completion_fv - build_cost:>+10.1f}")
    print(f"  재고로 옮긴 건물을 {sale_price:.0f}에 분양하면 매출 {sale_price:.1f}, "
          f"매출원가 {ip_fv:.1f}(간주원가), 매출총이익 {sale_price - ip_fv:+.1f}")

    # 같은 재고 토지를 원가모형 회사가 옮겼다면 — 토지라 감가상각이 없다
    next_fv, land_sale = 200.0, 210.0
    fv_rows = (inv_fv - inv_carrying, next_fv - inv_fv, land_sale - next_fv)
    cost_rows = (0.0, 0.0, land_sale - inv_carrying)
    print()
    print(f"[3] 재고 토지 → 투자부동산, 2년째 {land_sale:.0f}에 매각 — 두 모형의 당기손익 (단위: 억원)")
    print(f"{'모형':>24}{'대체일':>10}{'1년 뒤 평가':>12}{'2년째 매각':>12}{'합계':>10}")
    print("-" * 70)
    for label, values in (("공정가치모형 (문단 63)", fv_rows), ("원가모형 (문단 59 승계)", cost_rows)):
        cells = "".join(f"{v:>+12.1f}" if i else f"{v:>+10.1f}" for i, v in enumerate(values))
        print(f"{label:>24}{cells}{sum(values):>+10.1f}")


if __name__ == "__main__":
    main()
