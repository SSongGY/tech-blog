"""보통주나 현금으로 결제할 수 있는 계약의 희석주당이익 — K-IFRS 제1033호 문단 58~61.

가상 회사 마바산업이 만기에 원금 100억원을 현금 또는 보통주 1,000,000주로
결제할 수 있는 사채를 가지고 있다. 결제 선택권이 기업에 있는 경우(문단 58)와
보유자에게 있는 경우(문단 60)를 3년 동안 순이익만 바꿔 가며 판정한다.
"""

EOK = 100_000_000  # 1억원

BASIC_SHARES = 10_000_000
FACE = 100 * EOK
SETTLE_SHARES = 1_000_000
INTEREST = 5 * EOK          # 당기손익에 인식한 이자비용 (예제 가정: 액면 5%)
TAX_RATE = 0.20             # 예제 가정

YEARS = [
    ("20X1", 120 * EOK),
    ("20X2", 30 * EOK),
    ("20X3", -20 * EOK),
]


def eps(numerator, shares):
    return numerator / shares


def share_settled(net_income):
    # 문단 59: 부채로 분류된 계약을 지분상품으로 봤다면 없었을 손익(세후 이자)을 되돌린다
    add_back = INTEREST * (1 - TAX_RATE)
    return net_income + add_back, BASIC_SHARES + SETTLE_SHARES


def is_dilutive(basic, candidate, net_income):
    # 문단 41: 이익이면 EPS를 줄일 때, 손실이면 주당손실을 늘릴 때만 희석성
    return candidate < basic


def main():
    after_tax = INTEREST * (1 - TAX_RATE)
    print("[1] 마바산업의 사채와 결제 조건 (예제 가정)")
    print(f"  기본 유통보통주식수        {BASIC_SHARES:>14,}주")
    print(f"  사채 원금                  {FACE / EOK:>14,.0f}억원")
    print(f"  만기 결제                  현금 {FACE / EOK:,.0f}억원 또는 보통주 {SETTLE_SHARES:,}주")
    print(f"  당기 이자비용 / 세율       {INTEREST / EOK:>10,.1f}억원 / {TAX_RATE:.0%}")
    print(f"  세후 이자 (분자 가산액)    {after_tax / EOK:>14,.1f}억원")
    print(f"  증분주식 1주당 분자 증가   {after_tax / SETTLE_SHARES:>14,.2f}원")
    print()

    print("[2] 연도별 두 후보 — 현금 결제 가정과 주식 결제 가정")
    print(f"  {'연도':<6}{'순이익(억원)':>12}{'현금 결제 EPS':>16}{'주식 결제 분자(억원)':>22}"
          f"{'주식 결제 분모':>16}{'주식 결제 EPS':>16}")
    rows = []
    for year, ni in YEARS:
        basic = eps(ni, BASIC_SHARES)
        num, den = share_settled(ni)
        cand = eps(num, den)
        rows.append((year, ni, basic, cand))
        print(f"  {year:<6}{ni / EOK:>12,.1f}{basic:>16,.2f}{num / EOK:>22,.1f}"
              f"{den:>16,}{cand:>16,.2f}")
    print()

    print("[3] 결제 선택권이 기업에 있을 때 (문단 58) — 주식 결제로 가정하고 희석성만 따진다")
    print(f"  {'연도':<6}{'기본 EPS':>12}{'희석 EPS':>12}  판정")
    for year, ni, basic, cand in rows:
        if is_dilutive(basic, cand, ni):
            print(f"  {year:<6}{basic:>12,.2f}{cand:>12,.2f}  주식 결제 가정이 희석성 → 포함")
        else:
            print(f"  {year:<6}{basic:>12,.2f}{basic:>12,.2f}  주식 결제 가정이 반희석 → 제외 (문단 41·43)")
    print()

    print("[4] 결제 선택권이 보유자에게 있을 때 (문단 60) — 두 후보 중 더 희석적인 쪽")
    print(f"  {'연도':<6}{'현금 결제':>12}{'주식 결제':>12}{'희석 EPS':>12}  고른 쪽")
    for year, ni, basic, cand in rows:
        pick = "주식 결제" if cand < basic else "현금 결제"
        print(f"  {year:<6}{basic:>12,.2f}{cand:>12,.2f}{min(basic, cand):>12,.2f}  {pick}")
    print()

    year, ni, basic, cand = rows[0]
    print("[5] 20X1년 — 기업이 그동안 현금으로만 결제해 왔다는 이유로 현금 결제를 가정했다면")
    print(f"  문단 58에 따른 희석 EPS        {cand:>10,.2f}원")
    print(f"  현금 결제를 가정한 값          {basic:>10,.2f}원")
    print(f"  차이                           {basic - cand:>10,.2f}원 ({(basic - cand) / basic:.2%})")
    print()

    print("[6] 증분주식 1주당 분자 증가액과 기본 EPS 비교 — 포함 여부가 갈리는 경계")
    threshold = after_tax / SETTLE_SHARES
    for year, ni, basic, cand in rows:
        side = "크다 → 희석성" if basic > threshold else "작거나 같다 → 반희석"
        print(f"  {year}: 기본 EPS {basic:>10,.2f}원 vs 1주당 분자 증가 {threshold:,.2f}원 — 기본 EPS가 {side}")


if __name__ == "__main__":
    main()
