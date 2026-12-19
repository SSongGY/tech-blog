"""해외사업장 취득으로 생긴 영업권과 공정가치 조정액 — K-IFRS 제1021호 47·39.

가상 회사 가나전자가 2026-01-01 미국 회사 마바USA 지분 80%를 산다.
영업권과 건물 공정가치 조정액을 해외사업장의 자산으로 보아 달러로 두고
매년 마감환율로 환산하는 방식(문단 47)과, 취득일 원화 금액으로 고정하는
방식을 2년 동안 견준다. 비지배지분은 식별 가능한 순자산의 비례 몫으로 잰다.

금액 단위: 달러는 백만 달러(m), 원화는 억원. 1m 달러 × 1,000원 = 10억원.
숫자는 예제용 가정이고, 이연법인세는 없다고 둔다.
"""

OWNERSHIP = 0.8
CONSIDERATION_USD = 50.0       # 이전대가
BOOK_NET_ASSETS_USD = 40.0     # 마바USA 장부상 순자산
BUILDING_UPLIFT_USD = 5.0      # 건물 공정가치 − 장부금액
BUILDING_LIFE = 10             # 남은 내용연수(년), 정액법

RATE_ACQUISITION = 1_200
YEARS = [
    # (연도, 평균환율, 마감환율)
    (2026, 1_250, 1_300),
    (2027, 1_225, 1_150),
]


def krw(usd, rate):
    return usd * rate / 100


def acquisition():
    fair_net_assets = BOOK_NET_ASSETS_USD + BUILDING_UPLIFT_USD
    nci = fair_net_assets * (1 - OWNERSHIP)
    goodwill = CONSIDERATION_USD + nci - fair_net_assets
    print(f"[1] 취득일 2026-01-01 (환율 {RATE_ACQUISITION:,}원, 백만 달러)")
    print(f"  식별 가능한 순자산 공정가치 {BOOK_NET_ASSETS_USD:.2f} + 건물 조정 {BUILDING_UPLIFT_USD:.2f} = {fair_net_assets:.2f}")
    print(f"  비지배지분 {fair_net_assets:.2f} × 20% = {nci:.2f}")
    print(f"  영업권 = 이전대가 {CONSIDERATION_USD:.2f} + 비지배지분 {nci:.2f} − 순자산 {fair_net_assets:.2f} = {goodwill:.2f}"
          f"  (원화 {krw(goodwill, RATE_ACQUISITION):.2f}억)")
    print(f"  건물 조정액 {BUILDING_UPLIFT_USD:.2f} (원화 {krw(BUILDING_UPLIFT_USD, RATE_ACQUISITION):.2f}억), "
          f"연 상각 {BUILDING_UPLIFT_USD / BUILDING_LIFE:.2f}")
    print()
    return goodwill


def roll_forward(goodwill_usd):
    """문단 47 방식: 영업권과 조정액을 달러 자산으로 두고 마감환율로 환산한다."""
    print("[2] 문단 47 — 달러 자산으로 보고 마감환율로 환산 (억원)")
    print(f"  {'연도':<6}{'영업권':>8}{'영업권 OCI':>11}{'조정액 잔액':>11}{'추가 상각':>10}{'조정액 OCI':>11}{'지배 몫 OCI':>12}{'비지배 몫 OCI':>13}")
    gw_prev = krw(goodwill_usd, RATE_ACQUISITION)
    adj_prev = krw(BUILDING_UPLIFT_USD, RATE_ACQUISITION)
    adj_usd = BUILDING_UPLIFT_USD
    totals = {"parent": 0.0, "nci": 0.0, "dep": 0.0}
    for year, avg, close in YEARS:
        gw_now = krw(goodwill_usd, close)
        gw_oci = gw_now - gw_prev
        dep = krw(BUILDING_UPLIFT_USD / BUILDING_LIFE, avg)
        adj_usd -= BUILDING_UPLIFT_USD / BUILDING_LIFE
        adj_now = krw(adj_usd, close)
        adj_oci = adj_now - (adj_prev - dep)
        # 부분 영업권이라 영업권 환산차이는 전부 지배기업 몫, 조정액은 지분율로 나뉜다
        parent = gw_oci + adj_oci * OWNERSHIP
        nci = adj_oci * (1 - OWNERSHIP)
        totals["parent"] += parent
        totals["nci"] += nci
        totals["dep"] += dep
        print(f"  {year:<8}{gw_now:>8.2f}{gw_oci:>11.2f}{adj_now:>13.2f}{dep:>12.3f}{adj_oci:>12.3f}{parent:>14.3f}{nci:>14.3f}")
        gw_prev, adj_prev = gw_now, adj_now
    print(f"  2년 누계 지배기업 몫 OCI {totals['parent']:.3f} · 비지배지분 몫 OCI {totals['nci']:.3f} · 추가 상각 {totals['dep']:.3f}")
    print()
    return totals


def fixed_in_krw(goodwill_usd):
    """비교: 취득일 원화 금액으로 고정한다 (문단 47이 택하지 않은 방식)."""
    gw = krw(goodwill_usd, RATE_ACQUISITION)
    dep = krw(BUILDING_UPLIFT_USD / BUILDING_LIFE, RATE_ACQUISITION)
    adj = krw(BUILDING_UPLIFT_USD, RATE_ACQUISITION)
    print("[3] 비교 — 취득일 원화로 고정 (억원)")
    print(f"  {'연도':<6}{'영업권':>8}{'조정액 잔액':>12}{'추가 상각':>10}{'OCI':>7}")
    for year, _avg, _close in YEARS:
        adj -= dep
        print(f"  {year:<8}{gw:>8.2f}{adj:>14.2f}{dep:>12.3f}{0:>8.2f}")
    print(f"  2년 누계 추가 상각 {dep * len(YEARS):.3f}")
    print()


def year_end_gap(goodwill_usd):
    print("[4] 두 방식의 연말 영업권 차이 (억원)")
    fixed = krw(goodwill_usd, RATE_ACQUISITION)
    for year, _avg, close in YEARS:
        closing = krw(goodwill_usd, close)
        print(f"  {year}: 마감환율 {close:,}  문단 47 {closing:.2f} − 원화 고정 {fixed:.2f} = {closing - fixed:+.2f}")
    print()


def disposal(totals):
    print("[5] 2027-12-31에 전부 처분하면 — 이 두 항목에서 재분류되는 누계액 (문단 48, 억원)")
    print(f"  지배기업 몫 {totals['parent']:+.3f} → 당기손익으로 재분류")
    print(f"  비지배지분 몫 {totals['nci']:+.3f} → 제거만, 재분류 없음 (문단 48B)")


def main():
    goodwill = acquisition()
    totals = roll_forward(goodwill)
    fixed_in_krw(goodwill)
    year_end_gap(goodwill)
    disposal(totals)


if __name__ == "__main__":
    main()
