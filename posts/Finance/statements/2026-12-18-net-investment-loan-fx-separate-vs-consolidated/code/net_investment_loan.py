"""해외사업장 순투자의 일부인 장기대여금 외환차이 — K-IFRS 제1021호 15·32·33·45.

가상 회사 가나전자(기능통화 원화)가 미국 자회사 가나USA(기능통화 달러)에
상환 계획이 없는 장기대여금을 빌려준다. 같은 대여금을 달러로 표시한 경우와
원화로 표시한 경우, 그리고 같은 그룹 안의 달러 매출채권을 견준다.
금액 단위는 억원, 환율은 원/달러다. 숫자는 예제용 가정이다.
"""

USD_LOAN = 10_000_000          # 대여금 1,000만 달러
RATE_START = 1_300             # 대여일 환율
RATE_X1_END = 1_400            # 20X1년 말 마감환율
RATE_X1_AVG = 1_350            # 20X1년 평균환율 (자회사 손익 환산용)
RATE_X2_END = 1_350            # 20X2년 말 마감환율
USD_TRADE = 5_000_000          # 그룹 안 매출채권 500만 달러 (결제 예정)
EOK = 100_000_000              # 1억원


def eok(won):
    return won / EOK


def print_assumptions():
    print("[1] 가정")
    print(f"  대여금 {USD_LOAN:,} 달러 상당, 대여일 환율 {RATE_START:,}원")
    print(f"  20X1년 말 {RATE_X1_END:,}원 (평균 {RATE_X1_AVG:,}원), 20X2년 말 {RATE_X2_END:,}원")
    print("  대여금은 상환 계획이 없어 순투자의 일부 (문단 15)")
    print(f"  비교용 그룹 안 매출채권 {USD_TRADE:,} 달러는 다음 해 결제 예정 → 순투자가 아니다")
    print()


def case_usd_loan():
    """대여금을 달러로 표시 — 외환차이는 지배기업(원화 기능통화) 쪽에서 생긴다."""
    print("[2] 대여금을 달러로 표시한 경우 (문단 32)")
    print(f"  {'연도':<6}{'환율':>8}{'대여금(억)':>12}{'별도 당기손익':>14}{'연결 당기손익':>14}{'연결 OCI':>10}")
    previous = USD_LOAN * RATE_START
    cumulative_oci = 0.0
    for year, rate in (("20X1", RATE_X1_END), ("20X2", RATE_X2_END)):
        current = USD_LOAN * rate
        diff = eok(current - previous)
        cumulative_oci += diff
        print(f"  {year:<6}{rate:>8,}{eok(current):>12.2f}{diff:>14.2f}{0:>14.2f}{diff:>10.2f}")
        previous = current
    print(f"  연결 자본에 쌓인 해외사업환산차이 누계 {cumulative_oci:.2f}억 — 처분 때 당기손익으로 재분류 (문단 48)")
    print()


def case_krw_loan():
    """대여금을 원화로 표시 — 외환차이는 자회사(달러 기능통화) 쪽에서 생긴다."""
    print("[3] 대여금을 원화로 표시한 경우 (문단 33) — 20X1")
    krw_payable = USD_LOAN * RATE_START                    # 130억원 고정
    usd_at_start = krw_payable / RATE_START
    usd_at_end = krw_payable / RATE_X1_END
    sub_gain_usd = usd_at_start - usd_at_end
    print(f"  가나전자 별도: 원화 채권 {eok(krw_payable):.2f}억 그대로 → 외환차이 0")
    print(f"  가나USA 별도: 원화 차입금이 {usd_at_start:,.0f} → {usd_at_end:,.0f} 달러")
    print(f"               외환이익 {sub_gain_usd:,.0f} 달러를 당기손익으로 (문단 28)")

    # 자회사 재무상태: 현금 1,000만 달러, 원화 차입금. 자본 = 당기 외환이익.
    sub_profit_krw = sub_gain_usd * RATE_X1_AVG            # 손익은 평균환율
    sub_net_assets_krw = (USD_LOAN - usd_at_end) * RATE_X1_END   # 순자산은 마감환율
    translation_diff = sub_net_assets_krw - sub_profit_krw
    print(f"  연결 환산: 자회사 순자산 {eok(sub_net_assets_krw):.2f}억 (마감환율)")
    print(f"             자회사 순이익 {eok(sub_profit_krw):.2f}억 (평균환율) + 환산차이 {eok(translation_diff):.2f}억")
    print(f"  연결: 자회사 외환이익 {eok(sub_profit_krw):.2f}억을 당기손익에서 OCI로 옮긴다")
    total_oci = sub_profit_krw + translation_diff
    print(f"        연결 당기손익 0.00억, 연결 OCI {eok(total_oci):.2f}억")
    print()
    return eok(total_oci)


def case_trade_receivable():
    """결제 예정인 그룹 안 매출채권 — 연결에서도 당기손익에 남는다."""
    print("[4] 비교 — 결제 예정인 그룹 안 달러 매출채권 (문단 45) — 20X1")
    diff = eok(USD_TRADE * (RATE_X1_END - RATE_START))
    print(f"  가나전자 별도: 매출채권 외환이익 {diff:.2f}억 당기손익")
    print("  가나USA 별도: 달러 매입채무, 기능통화와 같아 외환차이 0")
    print(f"  연결: 채권·채무는 제거되지만 외환이익 {diff:.2f}억은 연결 당기손익에 남는다")
    print()
    return diff


def summary(usd_oci, krw_oci, trade_pl):
    print("[5] 20X1년 연결재무제표로 모으면")
    print(f"  {'항목':<26}{'연결 당기손익':>12}{'연결 OCI':>10}")
    print(f"  {'달러 표시 장기대여금':<24}{0:>14.2f}{usd_oci:>10.2f}")
    print(f"  {'원화 표시 장기대여금':<24}{0:>14.2f}{krw_oci:>10.2f}")
    print(f"  {'결제 예정 달러 매출채권':<23}{trade_pl:>14.2f}{0:>10.2f}")


def main():
    print_assumptions()
    case_usd_loan()
    usd_x1 = eok(USD_LOAN * (RATE_X1_END - RATE_START))
    krw_x1 = case_krw_loan()
    trade = case_trade_receivable()
    summary(usd_x1, krw_x1, trade)


if __name__ == "__main__":
    main()
