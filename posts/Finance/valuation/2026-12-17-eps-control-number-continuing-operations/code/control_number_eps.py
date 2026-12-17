"""희석주당이익의 기준이익(통제 수치) — K-IFRS 제1033호 문단 41~43과 적용지침 A3.

가상 회사 차카전자의 3년. 잠재적보통주 400천주(옵션의 증분주식)는 매년 같고,
계속영업손익과 중단영업손익의 부호만 해마다 바뀐다.
  - 희석 여부는 지배기업 귀속 계속영업손익 한 줄로만 판정한다 (문단 41·42)
  - 희석이면 같은 잠재적보통주를 중단영업·당기순손익 줄에도 넣는다
단위: 백만원, 천주. 주당 금액은 원 미만 둘째 자리까지.
"""

POTENTIAL_SHARES = 400
BASIC_SHARES = 2_000

# (연도, 지배기업 귀속 계속영업손익, 중단영업손익)
YEARS = [
    ("20X1", 4_800, -7_200),
    ("20X2", -3_000, 5_000),
    ("20X3", 3_000, 1_000),
]


def per_share(amount, shares):
    return amount / shares


def control_number_test(continuing, basic_shares, potential_shares):
    # 문단 41: 주당계속영업이익이 줄거나 주당계속영업손실이 늘 때만 희석성이다
    basic = per_share(continuing, basic_shares)
    with_potential = per_share(continuing, basic_shares + potential_shares)
    return with_potential < basic, basic, with_potential


def main():
    print("[1] 적용지침 A3 숫자로 확인 (기준서 예시를 그대로 옮김)")
    cont, disc = 4_800, -7_200
    net = cont + disc
    b, d = BASIC_SHARES, BASIC_SHARES + POTENTIAL_SHARES
    print(f"  계속영업이익 {cont:,} 중단영업손실 {disc:,} 순손실 {net:,}, 보통주 {b:,}주 잠재적보통주 {POTENTIAL_SHARES}주")
    print(f"  기본: 계속 {per_share(cont, b):.2f}  중단 {per_share(disc, b):.2f}  순손익 {per_share(net, b):.2f}")
    print(f"  희석: 계속 {per_share(cont, d):.2f}  중단 {per_share(disc, d):.2f}  순손익 {per_share(net, d):.2f}")
    print()

    print("[2] 연도별 손익 — 단위 백만원, 기본 유통보통주식수 2,000천주, 잠재적보통주 400천주")
    print(f"  {'연도':<6}{'계속영업':>10}{'중단영업':>10}{'순손익':>10}")
    for y, c, dsc in YEARS:
        print(f"  {y:<6}{c:>10,}{dsc:>10,}{c + dsc:>10,}")
    print()

    print("[3] 희석 판정 — 기준은 계속영업 줄이다")
    print(f"  {'연도':<6}{'기본 계속':>10}{'넣은 계속':>10}  판정")
    results = []
    for y, c, dsc in YEARS:
        dilutive, basic_c, with_c = control_number_test(c, BASIC_SHARES, POTENTIAL_SHARES)
        results.append((y, c, dsc, dilutive))
        verdict = "희석성 → 모든 줄에 넣는다" if dilutive else "반희석성 → 모든 줄에서 뺀다"
        print(f"  {y:<6}{basic_c:>10.2f}{with_c:>10.2f}  {verdict}")
    print()

    print("[4] 연도별 주당이익 — 기본과 희석 (원)")
    print(f"  {'연도':<6}{'구분':<8}{'계속영업':>10}{'중단영업':>10}{'순손익':>10}")
    for y, c, dsc, dilutive in results:
        n = c + dsc
        print(f"  {y:<6}{'기본':<8}{per_share(c, BASIC_SHARES):>10.2f}{per_share(dsc, BASIC_SHARES):>10.2f}{per_share(n, BASIC_SHARES):>10.2f}")
        sh = BASIC_SHARES + (POTENTIAL_SHARES if dilutive else 0)
        print(f"  {'':<6}{'희석':<8}{per_share(c, sh):>10.2f}{per_share(dsc, sh):>10.2f}{per_share(n, sh):>10.2f}  주식 {sh:,}천주")
    print()

    print("[5] 순손익 줄을 기준으로 삼았다면 — 판정이 달라지는 해")
    print(f"  {'연도':<6}{'순손익 기준':<14}{'계속영업 기준':<14}")
    for y, c, dsc, dilutive in results:
        by_net, _, _ = control_number_test(c + dsc, BASIC_SHARES, POTENTIAL_SHARES)
        print(f"  {y:<6}{('넣는다' if by_net else '뺀다'):<14}{('넣는다' if dilutive else '뺀다'):<14}"
              f"{'← 어긋남' if by_net != dilutive else ''}")


if __name__ == "__main__":
    main()
