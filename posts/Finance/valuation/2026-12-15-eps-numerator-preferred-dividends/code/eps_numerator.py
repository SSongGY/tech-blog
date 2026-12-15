"""기본주당이익의 분자 — 우선주 관련 조정 (K-IFRS 제1033호 문단 12~18).

모든 회사는 가상이다. 금액 단위는 억원, 주식 수 단위는 주.
우선주 배당에는 법인세효과가 없다고 가정한다(세후 금액 = 배당 금액).
"""

EOK = 100_000_000  # 1억원


def eps(numerator_eok, shares):
    return numerator_eok * EOK / shares


def won(value):
    return f"{value:,.2f}"


def section_dividends():
    """문단 14 — 어느 우선주 배당을 분자에서 빼는가."""
    net_income = 100.0          # 지배기업 보통주·우선주 모두에 대한 당기순이익
    common_shares = 10_000_000  # 가중평균유통보통주식수
    annual_pref = 10.0          # 우선주 액면 200억원 × 배당률 5%

    cases = [
        # (회사, 우선주 종류, 당기 결의·지급 내용, 분자에서 빼는 금액, 근거)
        ("아자전자", "비누적적", "당기분 10억 결의", annual_pref, "14⑴ 결의된 당기분"),
        ("차카물산", "비누적적", "결의 없음", 0.0, "14⑴ 결의가 없으면 0"),
        ("타파화학", "누적적", "결의 없음", annual_pref, "14⑵ 결의와 무관하게 당기분"),
        ("하나기계", "누적적", "전기분 10억 + 당기분 10억 지급", annual_pref, "14⑵ 전기분은 제외"),
    ]

    print("[1] 문단 14 — 순이익 100억원, 보통주 10,000,000주, 우선주 연 배당 10억원인 네 회사")
    print(f"  {'회사':<8}{'종류':<8}{'당기 결의·지급':<24}{'현금 배당':>8}{'분자 차감':>10}{'보통주 귀속':>12}{'기본 EPS':>12}  근거")
    for name, kind, action, deduct, basis in cases:
        cash_paid = {"아자전자": 10.0, "차카물산": 0.0, "타파화학": 0.0, "하나기계": 20.0}[name]
        numerator = net_income - deduct
        print(f"  {name:<8}{kind:<8}{action:<24}{cash_paid:>8.1f}{deduct:>10.1f}{numerator:>12.1f}{won(eps(numerator, common_shares)):>12}  {basis}")
    print(f"  우선주를 무시하고 순이익 전체로 나누면 {won(eps(net_income, common_shares))}원")
    print()


def section_increasing_rate():
    """문단 15 — 처음 3년 무배당 우선주의 할인발행차금 상각."""
    face = 100.0
    rate = 0.08                 # 4년차부터 액면의 8%를 영구히 배당, 시장 요구수익률도 8%
    grace_years = 3
    issue_price = face / (1 + rate) ** grace_years
    net_income = 100.0
    common_shares = 10_000_000

    print("[2] 문단 15 — 처음 3년 무배당, 4년차부터 액면 100억원의 8%를 배당하는 우선주")
    print(f"  발행가액 = 100 / 1.08^3 = {issue_price:.2f}억원  (할인발행차금 {face - issue_price:.2f}억원)")
    print(f"  {'연도':<6}{'기초 장부':>10}{'상각액':>10}{'기말 장부':>10}{'현금 배당':>10}{'분자 차감':>10}{'기본 EPS':>12}{'차감 안 하면':>14}")
    carrying = issue_price
    total = 0.0
    for year in range(1, 6):
        if year <= grace_years:
            accretion = carrying * rate
            cash = 0.0
            deduct = accretion
        else:
            accretion = 0.0
            cash = face * rate
            deduct = cash
        start = carrying
        carrying += accretion
        total += accretion
        print(f"  {year}년차{start:>11.2f}{accretion:>10.2f}{carrying:>10.2f}{cash:>10.2f}{deduct:>10.2f}"
              f"{won(eps(net_income - deduct, common_shares)):>12}{won(eps(net_income, common_shares)):>14}")
    print(f"  1~3년차 상각액 합계 {total:.2f}억원 = 할인발행차금 {face - issue_price:.2f}억원")
    print()


def section_settlements():
    """문단 16~18 — 재매입·조기전환 유도 때 장부금액과 대가의 차이."""
    net_income = 100.0
    common_shares = 10_000_000
    carrying = 200.0            # 우선주 장부금액(자본)

    print("[3] 문단 16·18 — 장부금액 200억원인 우선주 전부를 재매입 (당기 우선주 배당은 이미 차감 끝, 순이익 100억원)")
    print(f"  {'재매입 대가':>12}{'차이':>10}{'분자 조정':>10}{'보통주 귀속':>12}{'기본 EPS':>12}  근거")
    for paid in (230.0, 200.0, 185.0):
        diff = paid - carrying
        adjust = carrying - paid   # 초과 지급이면 빼고(16), 덜 지급했으면 더한다(18)
        basis = "16 초과분 차감" if diff > 0 else ("조정 없음" if diff == 0 else "18 미달분 가산")
        numerator = net_income + adjust
        print(f"  {paid:>12.1f}{diff:>+10.1f}{adjust:>+10.1f}{numerator:>12.1f}{won(eps(numerator, common_shares)):>12}  {basis}")
    print()

    original_shares = 1_000_000
    induced_shares = 1_200_000
    fair_value = 15_000
    excess = (induced_shares - original_shares) * fair_value / EOK
    print("[4] 문단 17 — 전환우선주 조기전환 유도")
    print(f"  원래 조건으로 전환하면 보통주 {original_shares:,}주, 유도 조건으로 {induced_shares:,}주 교부, 보통주 공정가치 {fair_value:,}원")
    print(f"  초과 교부 {induced_shares - original_shares:,}주 × {fair_value:,}원 = {excess:.1f}억원 → 분자에서 차감")
    print(f"  기본 EPS {won(eps(net_income, common_shares))}원 → {won(eps(net_income - excess, common_shares))}원 (분모는 전환일 이후 늘어난 주식을 따로 가중평균한다)")


if __name__ == "__main__":
    section_dividends()
    section_increasing_rate()
    section_settlements()
