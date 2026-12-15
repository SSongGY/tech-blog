"""조건부발행보통주 — 기본·희석 주당이익에 들어가는 시점 (K-IFRS 제1033호 문단 5·24·52~55).

가상 회사 자차바이오가 20X1년 1월 1일에 조건부주식약정 셋을 맺었다.
조건기간은 모두 20X1~20X3년이고, 조건을 채우면 20X3년 12월 31일에 대가 없이 보통주를 발행한다.
금액 단위는 억원, 주가 단위는 원. 숫자는 모두 예제용 가정이다.
"""

EOK = 100_000_000
DAYS = 365
BASE_SHARES = 10_000_000

YEARS = ["20X1", "20X2", "20X3"]
NET_INCOME = {"20X1": 130.0, "20X2": 110.0, "20X3": 125.0}
YEAR_END_PRICE = {"20X1": 18_000, "20X2": 21_000, "20X3": 21_500}

EARNINGS_TARGET = 120.0
PRICE_TARGET = 20_000

# (약정, 발행 주식 수, 조건 설명)
ARRANGEMENTS = [
    ("A 이익 유지", 1_000_000, "20X1~20X3 해마다 순이익 120억원 이상"),
    ("B 주가", 500_000, "20X3년 말 주가 20,000원 이상"),
    ("C 이익+주가", 300_000, "20X3년 순이익 120억원 이상 그리고 20X3년 말 주가 20,000원 이상"),
]


def condition_met_so_far(name, year):
    """보고기간말이 조건기간 만료일이라고 가정할 때 조건이 충족되는가(문단 52~55)."""
    upto = YEARS[: YEARS.index(year) + 1]
    earnings_ok = NET_INCOME[year] >= EARNINGS_TARGET
    price_ok = YEAR_END_PRICE[year] >= PRICE_TARGET
    if name.startswith("A"):
        # 해마다 유지해야 하므로 지난 연도 가운데 한 번이라도 미달하면 다시는 충족될 수 없다
        return all(NET_INCOME[y] >= EARNINGS_TARGET for y in upto)
    if name.startswith("B"):
        return price_ok
    return earnings_ok and price_ok   # 문단 55 — 둘 다 충족해야 한다


def actually_met(name):
    """조건기간이 끝난 20X3년 말에 실제로 조건이 충족됐는가."""
    return condition_met_so_far(name, "20X3")


def basic_weight(name, year):
    """기본 EPS 분모 — 모든 조건이 충족된 날부터 포함(문단 24). 충족일은 20X3-12-31."""
    if year == "20X3" and actually_met(name):
        return 1 / DAYS
    return 0.0


def eps(income, shares):
    return income * EOK / shares


def main():
    print("[1] 자차바이오의 3년 — 순이익과 연말 주가, 기본 유통보통주식수 10,000,000주")
    print(f"  {'연도':<6}{'순이익(억원)':>12}{'연말 주가':>12}{'목표이익 120':>14}{'목표주가 20,000':>16}")
    for y in YEARS:
        print(f"  {y:<6}{NET_INCOME[y]:>12.1f}{YEAR_END_PRICE[y]:>12,}"
              f"{'충족' if NET_INCOME[y] >= EARNINGS_TARGET else '미달':>14}"
              f"{'충족' if YEAR_END_PRICE[y] >= PRICE_TARGET else '미달':>16}")
    print()

    print("[2] 약정별 판정 — 기본 EPS는 조건 충족일부터, 희석 EPS는 보고기간말을 조건기간 만료일로 가정")
    for name, shares, desc in ARRANGEMENTS:
        print(f"  {name}  {shares:>9,}주  조건: {desc}")
        for y in YEARS:
            dil = condition_met_so_far(name, y)
            bw = basic_weight(name, y)
            print(f"    {y}  희석 분모 {'포함' if dil else '제외':<4} {shares if dil else 0:>9,}주"
                  f"   기본 분모 가중 {shares * bw:>9,.0f}주")
        print(f"    조건기간 종료 결과: {'발행' if actually_met(name) else '발행 안 함'}")
    print()

    print("[3] 연도별 기본 EPS와 희석 EPS")
    print(f"  {'연도':<6}{'기본 분모':>14}{'기본 EPS':>12}{'희석 증분':>12}{'희석 분모':>14}{'희석 EPS':>12}{'희석률':>9}  포함된 약정")
    for y in YEARS:
        basic_shares = BASE_SHARES + sum(s * basic_weight(n, y) for n, s, _ in ARRANGEMENTS)
        included = [(n, s) for n, s, _ in ARRANGEMENTS if condition_met_so_far(n, y)]
        incremental = sum(s for _, s in included)
        # 당기 충족분은 기본 분모에 이미 일부 들어가 있으므로 희석 분모는 기초부터 전부 센 값으로 맞춘다
        diluted_shares = BASE_SHARES + incremental
        labels = ", ".join(n.split()[0] for n, _ in included) or "없음"
        basic_eps = eps(NET_INCOME[y], basic_shares)
        diluted_eps = eps(NET_INCOME[y], diluted_shares)
        dilution = (basic_eps - diluted_eps) / basic_eps
        print(f"  {y:<6}{basic_shares:>14,.0f}{basic_eps:>12,.2f}"
              f"{incremental:>12,}{diluted_shares:>14,}{diluted_eps:>12,.2f}{dilution:>9.2%}  {labels}")
    print()

    print("[4] 20X1년 희석 EPS는 나중에 고치지 않는다 (문단 52)")
    first = eps(NET_INCOME["20X1"], BASE_SHARES + 1_000_000)
    print(f"  20X1년 보고: A의 1,000,000주를 넣은 희석 EPS {first:,.2f}원")
    print(f"  A는 20X2년 순이익 미달로 결국 발행되지 않았다 → 20X1년 값 {first:,.2f}원은 그대로 둔다")
    print(f"  만약 A를 빼고 다시 계산했다면 {eps(NET_INCOME['20X1'], BASE_SHARES):,.2f}원")


if __name__ == "__main__":
    main()
