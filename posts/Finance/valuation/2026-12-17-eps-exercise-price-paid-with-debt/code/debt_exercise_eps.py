"""행사가격을 채무상품으로 내는 주식매입권의 희석주당이익 — K-IFRS 제1033호 적용지침 A7·A9.

가상 회사 타파물산. 주식매입권 300,000주(행사가격 9,000원), 법인세율 20%.
  - A7: 행사대금을 사채로 낸다 → 행사되어 사채가 소멸한다고 가정. 주식 전부가 분모에,
        세후 이자비용이 분자에 들어간다
  - A9: 행사대금으로 사채를 상환한다 → 상환 가정액을 넘는 대금은 자기주식법으로 처리
사채의 시장가격은 액면과 같다고 가정한다(예제 가정).
단위: 원. 금액은 억원 표기를 위해 EOK로 곱한다.
"""

EOK = 100_000_000
TAX_RATE = 0.20
BASIC_SHARES = 5_000_000
WARRANT_SHARES = 300_000
STRIKE = 9_000

YEARS = [
    ("20X1", 50 * EOK, 10_000),
    ("20X2", 50 * EOK, 8_500),
    ("20X3", 10 * EOK, 10_000),
]


def after_tax_interest(face, rate):
    return face * rate * (1 - TAX_RATE)


def treasury_stock(n, strike, avg):
    # 비교용: 행사대금이 현금일 때의 자기주식법 (문단 45·46)
    return 0.0 if avg <= strike else n - n * strike / avg


def a7_candidate(net_income, avg, face, rate):
    # A7(1): 평균시장가격이 행사가격을 초과할 때만 희석 효과가 있다
    if avg <= STRIKE:
        return None
    return after_tax_interest(face, rate), WARRANT_SHARES


def a9_candidate(avg, bond_face, rate):
    # A9: 대금으로 사채를 (시장가격=액면으로) 상환하고, 남는 대금으로 평균시장가격에 보통주를 산다
    if avg <= STRIKE:
        return None
    proceeds = WARRANT_SHARES * STRIKE
    redeemed = min(proceeds, bond_face)
    bought = (proceeds - redeemed) / avg
    return after_tax_interest(redeemed, rate), WARRANT_SHARES - bought


def decide(net_income, numerator_add, shares_add):
    basic = net_income / BASIC_SHARES
    per_inc = numerator_add / shares_add
    diluted = (net_income + numerator_add) / (BASIC_SHARES + shares_add)
    return basic, per_inc, diluted, per_inc < basic


def main():
    print("[1] 가정 — 타파물산, 기본 유통보통주식수 5,000,000주, 법인세율 20%")
    print(f"  주식매입권 {WARRANT_SHARES:,}주 행사가격 {STRIKE:,}원 → 행사대금 {WARRANT_SHARES * STRIKE / EOK:.2f}억원")
    print("  A7 사례: 행사대금 전부를 액면 27억원 사채(이자율 6%)로 낸다")
    print("  A9 사례: 행사대금으로 액면 20억원 사채(이자율 6%)를 상환한다")
    print()

    print("[2] A7 — 사채로 내는 경우, 연도별 판정")
    print(f"  {'연도':<6}{'순이익(억)':>10}{'평균주가':>9}{'증분 분자(억)':>14}{'증분 주식':>10}{'증분 1주당':>11}{'기본 EPS':>10}{'희석 EPS':>10}  판정")
    for y, ni, avg in YEARS:
        cand = a7_candidate(ni, avg, 27 * EOK, 0.06)
        if cand is None:
            print(f"  {y:<6}{ni / EOK:>10.0f}{avg:>9,}{'-':>14}{'-':>10}{'-':>11}{ni / BASIC_SHARES:>10.2f}{ni / BASIC_SHARES:>10.2f}  평균주가 ≤ 행사가격: 넣지 않는다")
            continue
        num, sh = cand
        basic, per_inc, dil, ok = decide(ni, num, sh)
        shown = dil if ok else basic
        print(f"  {y:<6}{ni / EOK:>10.0f}{avg:>9,}{num / EOK:>14.3f}{sh:>10,.0f}{per_inc:>11.2f}{basic:>10.2f}{shown:>10.2f}  "
              f"{'희석성: 넣는다' if ok else '반희석성: 뺀다'}")
    print()

    print("[3] 같은 주식매입권, 행사대금이 현금이면 (자기주식법과 비교) — 20X1")
    inc = treasury_stock(WARRANT_SHARES, STRIKE, 10_000)
    eps = 50 * EOK / (BASIC_SHARES + inc)
    print(f"  증분주식 {inc:,.0f}주, 희석 EPS {eps:,.2f}원")
    num, sh = a7_candidate(50 * EOK, 10_000, 27 * EOK, 0.06)
    print(f"  사채로 내면 증분주식 {sh:,.0f}주 + 분자 {num / EOK:.3f}억원 → 희석 EPS "
          f"{(50 * EOK + num) / (BASIC_SHARES + sh):,.2f}원")
    print()

    print("[4] A9 — 대금으로 사채를 상환하는 경우 (20X1, 평균주가 10,000원)")
    proceeds = WARRANT_SHARES * STRIKE
    num, sh = a9_candidate(10_000, 20 * EOK, 0.06)
    bought = WARRANT_SHARES - sh
    print(f"  행사대금 {proceeds / EOK:.2f}억원 중 상환 {20:.2f}억원, 남은 {(proceeds - 20 * EOK) / EOK:.2f}억원으로 "
          f"평균주가에 {bought:,.0f}주를 산다고 본다")
    print(f"  증분주식 {WARRANT_SHARES:,} − {bought:,.0f} = {sh:,.0f}주, 분자 가산 {num / EOK:.3f}억원(상환한 사채의 세후 이자)")
    basic, per_inc, dil, ok = decide(50 * EOK, num, sh)
    print(f"  증분 1주당 {per_inc:.2f}원 < 기본 EPS {basic:.2f}원 → {'희석성' if ok else '반희석성'}, 희석 EPS {dil:,.2f}원")


if __name__ == "__main__":
    main()
