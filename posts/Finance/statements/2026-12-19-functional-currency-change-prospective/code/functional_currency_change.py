"""해외사업장의 기능통화 변경 — K-IFRS 제1021호 13·35~37.

가상 회사 가나전자의 미국 종속기업 가나USA(지분 100%)는 본사 제품을 원화 가격으로
받아 팔던 동안 기능통화가 원화였다. 2026-07-01부터 현지에서 달러로 사서 달러로
팔게 되어 기능통화가 달러로 바뀌었다. 변경일 환율로 모든 항목을 달러로 환산하는
전진적용(문단 37)과, 처음부터 달러였던 것처럼 다시 계산하는 잘못된 소급 방식을 견준다.

금액 단위: 달러는 백만 달러(m), 원화는 억원. 1m 달러 × 1,000원 = 10억원.
숫자는 예제용 가정이다.
"""

RATE_LAND_PURCHASE = 1_100     # 토지를 산 날의 환율
RATE_INVENTORY_PURCHASE = 1_300  # 재고를 산 날의 환율
RATE_CHANGE = 1_350            # 기능통화가 바뀐 날(2026-07-01)의 환율
RATE_H2_AVERAGE = 1_380        # 하반기 평균환율
RATE_CLOSING = 1_400           # 2026-12-31 마감환율

LAND_USD = 10.0                # 토지 매입가
INVENTORY_USD = 3.0            # 재고 매입가
CASH_USD = 2.0                 # 달러 예금
BANK_LOAN_USD = 5.0            # 현지 은행 달러 차입금
PARENT_LOAN_KRW = 20.0         # 본사에서 빌린 원화 차입금(억원)
SALES_USD = 4.0                # 하반기에 재고 전부를 달러 현금으로 판다


def krw(usd, rate):
    """백만 달러 × 환율 → 억원."""
    return usd * rate / 100


def usd(krw_amount, rate):
    """억원 ÷ 환율 → 백만 달러."""
    return krw_amount * 100 / rate


def book_before_change():
    """기능통화가 원화인 동안의 장부(2026-06-30). 비화폐성은 역사적환율, 화폐성은 마감환율."""
    book = {
        "토지": krw(LAND_USD, RATE_LAND_PURCHASE),
        "재고자산": krw(INVENTORY_USD, RATE_INVENTORY_PURCHASE),
        "현금(달러 예금)": krw(CASH_USD, RATE_CHANGE),
        "은행 차입금(달러)": -krw(BANK_LOAN_USD, RATE_CHANGE),
        "본사 차입금(원화)": -PARENT_LOAN_KRW,
    }
    print("[1] 변경 직전 장부 — 기능통화 원화, 2026-06-30 (억원)")
    for name, amount in book.items():
        print(f"  {name:<14}{amount:>10.2f}")
    print(f"  {'순자산':<14}{sum(book.values()):>10.2f}")
    print()
    return book


def translate_at_change(book):
    """문단 37: 변경일 환율로 모든 항목을 새 기능통화로 환산한다."""
    print(f"[2] 변경일 환산 — 모든 항목을 변경일 환율 {RATE_CHANGE:,}원으로 (문단 37, 백만 달러)")
    prospective = {name: usd(amount, RATE_CHANGE) for name, amount in book.items()}
    retrospective = {
        "토지": LAND_USD,
        "재고자산": INVENTORY_USD,
        "현금(달러 예금)": CASH_USD,
        "은행 차입금(달러)": -BANK_LOAN_USD,
        "본사 차입금(원화)": -usd(PARENT_LOAN_KRW, RATE_CHANGE),
    }
    print(f"  {'':<14}{'전진적용(37)':>12}{'처음부터 달러였다면':>14}{'차이':>9}")
    for name in prospective:
        gap = retrospective[name] - prospective[name]
        print(f"  {name:<14}{prospective[name]:>12.4f}{retrospective[name]:>18.4f}{gap:>11.4f}")
    p_total, r_total = sum(prospective.values()), sum(retrospective.values())
    print(f"  {'순자산':<14}{p_total:>12.4f}{r_total:>18.4f}{r_total - p_total:>11.4f}")
    print(f"  변경 전 순자산 {sum(book.values()):.2f}억 = 변경 후 {p_total:.4f}m × {RATE_CHANGE:,}원 "
          f"= {krw(p_total, RATE_CHANGE):.2f}억 → 변경일에 생기는 손익 0")
    print()
    return prospective, retrospective


def second_half(opening):
    """하반기: 재고를 팔고, 원화 차입금이 외화 화폐성항목이 되어 외환차이가 난다."""
    cogs = opening["재고자산"]
    gross = SALES_USD - cogs
    loan_open = -opening["본사 차입금(원화)"]
    loan_close = usd(PARENT_LOAN_KRW, RATE_CLOSING)
    fx_gain = loan_open - loan_close
    profit = gross + fx_gain
    closing = dict(opening)
    closing["재고자산"] = 0.0
    closing["현금(달러 예금)"] += SALES_USD
    closing["본사 차입금(원화)"] = -loan_close
    print("[3] 하반기 가나USA 손익 — 기능통화 달러 (백만 달러)")
    print(f"  매출 {SALES_USD:.4f} − 매출원가 {cogs:.4f}(변경일에 정해진 새 원가) = 매출총이익 {gross:.4f}")
    print(f"  처음부터 달러였다면 매출원가 {INVENTORY_USD:.4f}, 매출총이익 {SALES_USD - INVENTORY_USD:.4f}")
    print(f"  본사 원화 차입금 20.00억: {loan_open:.4f}m → {loan_close:.4f}m, 외환이익 {fx_gain:.4f} (변경 전에는 외화가 아니었다)")
    print(f"  당기순이익 {profit:.4f}")
    print()
    return closing, profit


def consolidate(opening, closing, profit):
    """연결: 달러 재무제표를 원화로 표시한다(문단 39). 변경일 이후 차이만 기타포괄손익."""
    open_na = sum(opening.values())
    close_na = sum(closing.values())
    open_krw = krw(open_na, RATE_CHANGE)
    profit_krw = krw(profit, RATE_H2_AVERAGE)
    close_krw = krw(close_na, RATE_CLOSING)
    oci = close_krw - open_krw - profit_krw
    print(f"[4] 가나전자 연결 — 표시통화 원화로 환산 (문단 39, 억원)")
    print(f"  기초 순자산 {open_na:.4f}m × {RATE_CHANGE:,} = {open_krw:.2f}")
    print(f"  하반기 순이익 {profit:.4f}m × 평균 {RATE_H2_AVERAGE:,} = {profit_krw:.2f}")
    print(f"  기말 순자산 {close_na:.4f}m × 마감 {RATE_CLOSING:,} = {close_krw:.2f}")
    print(f"  해외사업환산차이(기타포괄손익) {oci:.2f} — 변경일 이후 분만 생긴다")
    print()


def land_gap(prospective, retrospective):
    """토지는 처분할 때까지 새 역사적원가로 남는다."""
    p_land = krw(prospective["토지"], RATE_CLOSING)
    r_land = krw(retrospective["토지"], RATE_CLOSING)
    print(f"[5] 2026-12-31 연결재무상태표의 토지 (억원)")
    print(f"  전진적용: {prospective['토지']:.4f}m × {RATE_CLOSING:,} = {p_land:.2f}")
    print(f"  처음부터 달러였다면: {retrospective['토지']:.4f}m × {RATE_CLOSING:,} = {r_land:.2f}")
    print(f"  차이 {r_land - p_land:.2f} — 토지를 처분할 때까지 남는다")


def main():
    book = book_before_change()
    prospective, retrospective = translate_at_change(book)
    closing, profit = second_half(prospective)
    consolidate(prospective, closing, profit)
    land_gap(prospective, retrospective)


if __name__ == "__main__":
    main()
