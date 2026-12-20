"""통화를 교환할 수 없을 때의 환율 — K-IFRS 제1021호 8·8A·8B·19A·A7~A17.

가상 회사 가나전자(표시통화 원화)의 종속기업 가나LC(지분 100%, 기능통화 LC)가 있는
나라에서 2026년 중 외환 통제가 시작됐다. 수입 대금은 당국이 고정한 공식환율로 바꿀 수
있지만, 배당과 투자 회수 송금은 연간 할당량 안에서만 된다.

같은 날 두 목적의 교환가능성이 갈리는 것(A7·A9), 할당량이 '경미한 금액'인지(8B·A10),
순투자 목적의 현물환율을 세 후보로 추정했을 때 연결 숫자가 얼마나 달라지는지(19A·A12~A17)를 계산한다.

금액 단위: LC는 백만 LC, 원화는 억원. 1백만 LC × r원 = r/100 억원.
숫자는 예제용 가정이다. 연결 환산을 단순하게 하려고 연중 추정 현물환율이 기말과 같다고 둔다.
"""

RATE_PRIOR_CLOSING = 12.0        # 2025-12-31 마감환율(그때는 교환가능), 원/LC
NET_ASSETS_PRIOR = 900.0         # 2025-12-31 가나LC 순자산
NET_INCOME = 100.0               # 2026년 가나LC 당기순이익
NET_ASSETS_CLOSING = NET_ASSETS_PRIOR + NET_INCOME

IMPORT_PAYABLE_KRW = 20.0        # 가나LC가 외부 공급사에 갚을 원화 수입대금(억원)
ANNUAL_REMITTANCE_QUOTA = 5.0    # 배당·투자 회수로 연간 바꿔 보낼 수 있는 한도(백만 LC)

# 순투자 목적의 현물환율 후보 (원/LC)
CANDIDATES = [
    ("공식환율", 10.0, "당국 고정, 18개월 불변, 수입 대금에만 적용 (A14)"),
    ("병행시장 환율", 4.0, "집행가능한 권리·의무를 만들지 않는 시장 (A17)"),
    ("첫 번째 후속환율", 3.5, "2027-02-15 송금 재개 첫날, 측정일 뒤 46일 (A15·A16)"),
]


def krw(lc, rate):
    """백만 LC × 원/LC → 억원."""
    return lc * rate / 100


def lc(krw_amount, rate):
    """억원 ÷ 원/LC → 백만 LC."""
    return krw_amount * 100 / rate


def show_dataset():
    print("[1] 가정 — 가나LC, 2026-12-31 측정일")
    print(f"  2025-12-31 순자산 {NET_ASSETS_PRIOR:,.0f} × 마감환율 {RATE_PRIOR_CLOSING}원 = {krw(NET_ASSETS_PRIOR, RATE_PRIOR_CLOSING):.2f}억")
    print(f"  2026년 당기순이익 {NET_INCOME:,.0f}, 2026-12-31 순자산 {NET_ASSETS_CLOSING:,.0f} (백만 LC)")
    print(f"  원화 수입대금 {IMPORT_PAYABLE_KRW:.2f}억 — 수입 대금 송금은 공식환율 10원에 허용")
    print(f"  배당·투자 회수 송금 한도 연 {ANNUAL_REMITTANCE_QUOTA:,.0f} (백만 LC)")
    print()


def assess_by_purpose():
    """A7·A9: 목적마다 따로 평가한다. A10: 얻을 수 있는 금액을 그 목적에 필요한 총액과 견준다."""
    print("[2] 목적별 교환가능성 평가 (문단 8A·8B, A7·A9·A10)")
    payable_lc = lc(IMPORT_PAYABLE_KRW, 10.0)
    print(f"  (1) 개별 거래 — 원화 수입대금 결제: 공식환율로 전액 교환 가능 → 교환가능")
    print(f"      가나LC 장부의 수입대금 = {IMPORT_PAYABLE_KRW:.2f}억 ÷ 10원 = {payable_lc:,.0f} (백만 LC)")
    share = ANNUAL_REMITTANCE_QUOTA / NET_ASSETS_CLOSING
    print(f"  (3) 순투자의 실현 — 배당·처분 대금 송금: 필요 {NET_ASSETS_CLOSING:,.0f} 중 얻을 수 있는 것 {ANNUAL_REMITTANCE_QUOTA:,.0f}")
    print(f"      비율 {share:.1%} → 이 예제는 경미하다고 판단 → 교환가능하지 않음 → 현물환율 추정 (문단 19A)")
    wrong_lc = lc(IMPORT_PAYABLE_KRW, 4.0)
    print(f"  목적을 섞어 수입대금에 병행시장 4원을 쓰면 {wrong_lc:,.0f} (백만 LC), 가나LC 장부에서 {wrong_lc - payable_lc:,.0f} 과대")
    print()


def translate_candidates():
    """순투자 목적의 추정 현물환율 후보별로 연결 환산 결과를 견준다."""
    opening = krw(NET_ASSETS_PRIOR, RATE_PRIOR_CLOSING)
    print("[3] 추정 현물환율 후보별 연결 환산 (억원)")
    print(f"  {'후보':<12}{'환율':>6}{'기말 순자산':>12}{'당기순이익':>10}{'환산차이(OCI)':>14}")
    results = []
    for name, rate, _ in CANDIDATES:
        closing = krw(NET_ASSETS_CLOSING, rate)
        income = krw(NET_INCOME, rate)
        oci = closing - opening - income
        results.append((name, rate, closing, income, oci))
        print(f"  {name:<12}{rate:>6.1f}{closing:>12.2f}{income:>10.2f}{oci:>14.2f}")
    print(f"  기초 순자산 환산액 {opening:.2f}억 → 기말 − 기초 − 순이익 = 환산차이")
    print()
    for name, rate, reason in CANDIDATES:
        print(f"  {name}: {reason}")
    print()
    return results


def compare(results):
    official = results[0]
    print("[4] 공식환율을 그대로 쓴 경우와의 차이 (억원)")
    for name, rate, closing, income, oci in results[1:]:
        print(f"  {name}: 기말 순자산 {closing - official[2]:+.2f}, 당기순이익 {income - official[3]:+.2f}, 환산차이 {oci - official[4]:+.2f}")
    print()


def main():
    show_dataset()
    assess_by_purpose()
    results = translate_candidates()
    compare(results)


if __name__ == "__main__":
    main()
