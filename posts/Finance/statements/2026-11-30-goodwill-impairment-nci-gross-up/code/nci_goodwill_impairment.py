"""비지배지분이 있는 현금창출단위의 영업권 손상 (K-IFRS 제1036호 문단 90·104, 부록 C4~C8).

가상 회사 사아전자가 자차소재 지분 80%를 인수했다. 자차소재는 그 자체로
현금창출단위다(C6). 비지배지분을 두 방법으로 측정한 경우를 나란히 계산한다.
단위는 억원, 법인세는 없다고 둔다.
"""

OWNERSHIP = 0.80
CONSIDERATION = 1000.0        # 이전대가
NET_ASSETS_FV = 1000.0        # 식별 가능한 순자산의 취득일 공정가치
NCI_FAIR_VALUE = 240.0        # 비지배지분 20%의 공정가치 (가정)
RECOVERABLE_CASES = {"가": 1150.0, "나": 950.0}


def acquisition():
    nci_proportionate = NET_ASSETS_FV * (1 - OWNERSHIP)
    partial = CONSIDERATION + nci_proportionate - NET_ASSETS_FV
    full = CONSIDERATION + NCI_FAIR_VALUE - NET_ASSETS_FV
    print("[1] 취득일 영업권 (제1103호 문단 19·32)")
    print(f"    비례 몫 측정: 비지배지분 {nci_proportionate:7.2f} → 영업권 {partial:7.2f}")
    print(f"    공정가치 측정: 비지배지분 {NCI_FAIR_VALUE:7.2f} → 영업권 {full:7.2f}")
    return partial, full


def test(label, goodwill_book, goodwill_test, recoverable, unrecognised_share):
    """goodwill_test 는 검사에 쓰는 영업권(총액 환산 포함), goodwill_book 은 장부 영업권."""
    carrying = NET_ASSETS_FV + goodwill_test
    loss = max(0.0, carrying - recoverable)
    # 영업권을 먼저 줄이고 남으면 나머지 자산에 배분한다 (문단 104)
    loss_goodwill = min(loss, goodwill_test)
    loss_assets = loss - loss_goodwill
    # 장부에 없는 비지배지분 몫 영업권에 해당하는 손상은 인식하지 않는다 (C8)
    not_recognised = loss_goodwill * unrecognised_share
    recognised_goodwill = loss_goodwill - not_recognised
    recognised = recognised_goodwill + loss_assets
    # 인식한 손상차손은 당기손익과 같은 기준으로 지배·비지배에 나눈다 (C6)
    to_parent = recognised * OWNERSHIP
    to_nci = recognised - to_parent
    print(f"    {label}")
    print(f"      검사 장부금액 {carrying:8.2f} / 회수가능액 {recoverable:8.2f} → 손상차손 {loss:7.2f}")
    print(f"      영업권 몫 {loss_goodwill:7.2f}, 나머지 자산 몫 {loss_assets:7.2f}")
    if unrecognised_share:
        print(f"      그중 장부에 없는 비지배지분 몫 영업권 {not_recognised:7.2f} → 인식하지 않음")
    print(f"      인식 손상차손 {recognised:7.2f} (영업권 {recognised_goodwill:7.2f} + 자산 {loss_assets:7.2f})")
    print(f"      귀속: 지배기업 {to_parent:7.2f}, 비지배지분 {to_nci:7.2f}")
    print(f"      손상 후 장부 영업권 {goodwill_book - recognised_goodwill:7.2f}")
    return recognised


def main():
    partial, full = acquisition()
    grossed = partial / OWNERSHIP
    print()
    print("[2] 비례 몫 측정 — 영업권을 총액으로 환산해 검사 (C4)")
    print(f"    장부 영업권 {partial:7.2f} ÷ 지분율 {OWNERSHIP:.2f} = 총액 환산 영업권 {grossed:7.2f}")
    print(f"    장부에 없는 비지배지분 몫 {grossed - partial:7.2f}")
    # 환산하지 않고 장부금액 그대로 비교하면 얼마가 나오는지 (기준서가 허용하지 않는 계산)
    for case, recoverable in RECOVERABLE_CASES.items():
        naive = max(0.0, NET_ASSETS_FV + partial - recoverable)
        print(f"    (참고) 환산 없이 사례 {case}: {NET_ASSETS_FV + partial:8.2f} - {recoverable:8.2f} → {naive:7.2f}")
    results = {}
    for case, recoverable in RECOVERABLE_CASES.items():
        results[("비례", case)] = test(f"사례 {case} (회수가능액 {recoverable:.0f})",
                                      partial, grossed, recoverable,
                                      (grossed - partial) / grossed)
    print()
    print("[3] 공정가치 측정 — 장부 영업권 그대로 검사")
    for case, recoverable in RECOVERABLE_CASES.items():
        results[("공정", case)] = test(f"사례 {case} (회수가능액 {recoverable:.0f})",
                                      full, full, recoverable, 0.0)
    print()
    print("[4] 인식 손상차손 비교")
    print("    사례   비례 몫 측정   공정가치 측정")
    for case in RECOVERABLE_CASES:
        print(f"    {case}     {results[('비례', case)]:8.2f}      {results[('공정', case)]:8.2f}")


if __name__ == "__main__":
    main()
