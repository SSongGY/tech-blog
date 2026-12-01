"""무형자산 상각 방법 — 정액법과 수익기준 상각을 두 가상 회사로 비교한다.

K-IFRS 제1038호 문단 97·98·98A~98C.

- 가나도로: 도로 운영권. 계약이 누적 통행료 수익 3,000억원에 이르면 운영이 끝난다.
  주된 한정요소가 수익 한도이므로 수익기준 상각을 쓸 수 있는 경우(문단 98C)다.
- 다라방송: 송출권 라이선스. 계약 기간 5년이 끝나면 권리가 끝난다.
  주된 한정요소가 기간이므로 수익기준 상각은 반박되지 않는 한 부적절하다(문단 98A).

두 회사 모두 통행량·시청 수요는 해마다 같고 가격만 연 10% 오른다고 둔다.
가격 인상이 '소비'인지 아닌지가 두 계약에서 갈린다는 것을 보이려는 설계다.
"""

from dataclasses import dataclass

PRICE_GROWTH = 0.10


@dataclass(frozen=True)
class Concession:
    name: str
    cost: float
    revenue_cap: float      # 운영이 끝나는 누적 수익
    base_revenue: float     # 1년차 수익(가격 인상 전)


@dataclass(frozen=True)
class License:
    name: str
    cost: float
    term_years: int
    base_revenue: float


def revenues(base: float, years: int, growth: float) -> list[float]:
    return [base * (1 + growth) ** i for i in range(years)]


def concession_schedule(c: Concession, growth: float) -> list[dict[str, float]]:
    """수익 한도에 닿는 해까지 연도별 인식 수익과 수익기준 상각을 계산한다.

    한도를 넘는 수익은 계약상 생기지 않으므로 마지막 해는 남은 한도만큼만 센다.
    """
    rows, cumulative, year = [], 0.0, 0
    while cumulative < c.revenue_cap - 1e-9:
        year += 1
        planned = c.base_revenue * (1 + growth) ** (year - 1)
        revenue = min(planned, c.revenue_cap - cumulative)
        cumulative += revenue
        amort = c.cost * revenue / c.revenue_cap
        rows.append({"year": year, "revenue": revenue, "cumulative": cumulative, "amort": amort})
    return rows


def f1(x: float) -> str:
    """소수 첫째 자리 문자열. 부동소수 잔차가 '-0.0'으로 찍히지 않게 0을 더한다."""
    return f"{round(x, 1) + 0.0:.1f}"


def straight_line(cost: float, years: int) -> list[float]:
    return [cost / years] * years


def print_table(title: str, header: list[str], rows: list[list[str]]) -> None:
    print(title)
    widths = [max(len(h), *(len(r[i]) for r in rows)) + 2 for i, h in enumerate(header)]
    print("".join(h.rjust(w) for h, w in zip(header, widths)))
    print("-" * sum(widths))
    for r in rows:
        print("".join(v.rjust(w) for v, w in zip(r, widths)))
    print()


def main() -> None:
    gana = Concession("가나도로", cost=900.0, revenue_cap=3000.0, base_revenue=500.0)
    dara = License("다라방송", cost=500.0, term_years=5, base_revenue=200.0)

    # [1] 가나도로 — 가격이 그대로일 때와 오를 때, 운영이 끝나는 해가 달라진다
    flat = concession_schedule(gana, 0.0)
    rising = concession_schedule(gana, PRICE_GROWTH)
    print_table(
        "[1] 가나도로 운영권 — 누적 통행료 3,000억원에서 운영 종료 (단위: 억원)",
        ["연차", "가격고정 수익", "가격고정 상각", "가격인상 수익", "가격인상 상각"],
        [
            [
                str(y),
                f"{flat[y - 1]['revenue']:.1f}" if y <= len(flat) else "-",
                f"{flat[y - 1]['amort']:.1f}" if y <= len(flat) else "-",
                f"{rising[y - 1]['revenue']:.1f}" if y <= len(rising) else "-",
                f"{rising[y - 1]['amort']:.1f}" if y <= len(rising) else "-",
            ]
            for y in range(1, max(len(flat), len(rising)) + 1)
        ],
    )
    print(f"  운영 종료 연차: 가격고정 {len(flat)}년, 가격인상 {len(rising)}년")
    print(f"  상각 합계: 가격고정 {sum(r['amort'] for r in flat):.1f}, "
          f"가격인상 {sum(r['amort'] for r in rising):.1f}")
    print()

    # [2] 가나도로 — 취득 때 가격고정을 가정해 정액 6년으로 잡았는데 가격이 올랐다면
    sl = straight_line(gana.cost, len(flat))
    carrying_sl, carrying_rev, out = gana.cost, gana.cost, []
    for y, r in enumerate(rising, start=1):
        carrying_sl -= sl[y - 1]
        carrying_rev -= r["amort"]
        out.append([str(y), f"{r['cumulative']:.1f}", f"{sl[y - 1]:.1f}", f"{carrying_sl:.1f}",
                    f"{r['amort']:.1f}", f1(carrying_rev)])
    print_table(
        "[2] 가나도로 가격인상 경로 — 정액 6년 대 수익기준 (단위: 억원)",
        ["연차", "누적 수익", "정액 상각", "정액 장부", "수익기준 상각", "수익기준 장부"],
        out,
    )
    print(f"  운영이 끝난 {len(rising)}년차 말 정액법 장부금액 {carrying_sl:.1f} — 권리는 끝났는데 남는다")
    print()

    # [3] 다라방송 — 기간 5년짜리 권리를 수익기준으로 상각하면
    rev = revenues(dara.base_revenue, dara.term_years, PRICE_GROWTH)
    total = sum(rev)
    rev_amort = [dara.cost * r / total for r in rev]
    sl_amort = straight_line(dara.cost, dara.term_years)
    rows, c_sl, c_rev = [], dara.cost, dara.cost
    for y in range(dara.term_years):
        c_sl -= sl_amort[y]
        c_rev -= rev_amort[y]
        rows.append([str(y + 1), f"{rev[y]:.1f}", f"{sl_amort[y]:.1f}", f"{rev_amort[y]:.1f}",
                     f"{rev_amort[y] - sl_amort[y]:+.1f}", f1(c_sl), f1(c_rev)])
    print_table(
        "[3] 다라방송 송출권 5년 — 수요 고정, 가격만 연 10% 인상 (단위: 억원)",
        ["연차", "수익", "정액 상각", "수익기준 상각", "차이", "정액 장부", "수익기준 장부"],
        rows,
    )
    print(f"  5년 수익 합계 {total:.1f}, 수익기준 1년차 상각 비율 {rev[0] / total * 100:.1f}% "
          f"(기간 경과 비율 {100 / dara.term_years:.1f}%)")
    print()

    # [4] 다라방송 — 수익에서 가격 효과를 걷어 내면 소비 형태가 드러난다
    volume = [r / (1 + PRICE_GROWTH) ** i for i, r in enumerate(rev)]
    vol_amort = [dara.cost * v / sum(volume) for v in volume]
    print_table(
        "[4] 다라방송 — 가격 효과를 뺀 수요 기준 배분 (단위: 억원)",
        ["연차", "수익", "1년차 가격 환산", "수요 기준 상각", "정액 상각"],
        [[str(i + 1), f"{rev[i]:.1f}", f"{volume[i]:.1f}", f"{vol_amort[i]:.1f}", f"{sl_amort[i]:.1f}"]
         for i in range(dara.term_years)],
    )
    # 1년차 영업이익: 상각 외 비용은 해마다 80억원으로 고정한 단순 모형
    other_cost = 80.0
    op_sl = rev[0] - other_cost - sl_amort[0]
    op_rev = rev[0] - other_cost - rev_amort[0]
    print(f"  1년차 영업이익(상각 외 비용 {other_cost:.0f}): 정액 {op_sl:.1f}, 수익기준 {op_rev:.1f}, "
          f"차이 {op_rev - op_sl:+.1f}")
    op_sl5 = rev[4] - other_cost - sl_amort[4]
    op_rev5 = rev[4] - other_cost - rev_amort[4]
    print(f"  5년차 영업이익: 정액 {op_sl5:.1f}, 수익기준 {op_rev5:.1f}, 차이 {op_rev5 - op_sl5:+.1f}")


if __name__ == "__main__":
    main()
