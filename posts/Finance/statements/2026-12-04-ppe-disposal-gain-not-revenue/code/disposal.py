"""유형자산 처분손익 — 처분일, 순매각금액, 수익과의 구분.

K-IFRS 제1016호 문단 55·67~72·68A, 제1115호 문단 60~65(유의적인 금융요소).

같은 차량 한 대(원가 50, 처분 시 장부금액 30)를 두 가상 회사가 판다.
가나건설은 현장에서 쓰던 차를 팔고, 파하렌터카는 빌려주던 차를 정상 영업으로 판다.
금액 단위는 백만원이다.
"""


def f1(x: float) -> str:
    """소수 첫째 자리 문자열. 부동소수 잔차가 '-0.0'으로 찍히지 않게 0을 더한다."""
    return f"{round(x, 1) + 0.0:.1f}"


def s1(x: float) -> str:
    return f"{round(x, 1) + 0.0:+.1f}"


def width(s: str) -> int:
    return sum(2 if ord(c) > 0x1100 else 1 for c in s)


def rj(s: str, w: int) -> str:
    return " " * (w - width(s)) + s


def print_table(title: str, header: list[str], rows: list[list[str]]) -> None:
    print(title)
    widths = [max(width(h), *(width(r[i]) for r in rows)) + 2 for i, h in enumerate(header)]
    print("".join(rj(h, w) for h, w in zip(header, widths)))
    print("-" * sum(widths))
    for r in rows:
        print("".join(rj(v, w) for v, w in zip(r, widths)))
    print()


COST, LIFE = 50.0, 5          # 정액법, 잔존가치 0 — 연 상각비 10
CARRYING = 30.0               # 2년 사용 후 장부금액
PRICE = 36.0                  # 매각 대금
SELLING_COST = 1.0            # 중개 수수료·명의 이전 비용


def main() -> None:
    print(f"차량 한 대: 원가 {f1(COST)}, 내용연수 {LIFE}년 정액법, 2년 사용 후 장부금액 {f1(CARRYING)},"
          f" 매각 대금 {f1(PRICE)}, 매각 비용 {f1(SELLING_COST)} (단위: 백만원)")
    print()

    # [1] 처분손익 = 순매각금액 - 장부금액 (문단 71). 수익으로 분류하지 않는다 (문단 68)
    net = PRICE - SELLING_COST
    print_table("[1] 가나건설 — 현장 차량 매각 (문단 68·71, 단위: 백만원)",
                ["항목", "금액"],
                [["매각 대금", f1(PRICE)],
                 ["매각 비용", s1(-SELLING_COST)],
                 ["순매각금액", f1(net)],
                 ["장부금액", s1(-CARRYING)],
                 ["유형자산처분이익 (수익이 아니다)", s1(net - CARRYING)]])

    # [2] 같은 차를 파하렌터카가 판다 — 빌려주다 정상 영업으로 파는 회사 (문단 68A)
    #     임대를 멈추고 판매 목적으로 보유하면 장부금액을 재고자산으로 대체하고,
    #     대가는 제1115호에 따라 수익이다.
    rows = [["매출(수익)", f1(0.0), f1(PRICE)],
            ["매출원가", f1(0.0), s1(-CARRYING)],
            ["판매비", f1(0.0), s1(-SELLING_COST)],
            ["유형자산처분이익", s1(net - CARRYING), f1(0.0)],
            ["손익 합계", s1(net - CARRYING), s1(PRICE - CARRYING - SELLING_COST)]]
    print_table("[2] 같은 매각, 두 회사의 손익계산서 (문단 68·68A, 단위: 백만원)",
                ["줄", "가나건설", "파하렌터카"], rows)

    # [3] 대금을 2년 뒤 한 번에 받는다 — 대가는 제1115호 거래가격 규정으로 정한다 (문단 72).
    #     인도와 지급 사이가 1년을 넘으므로 유의적인 금융요소를 조정한다 (제1115호 문단 60~65).
    rate = 0.06
    pv = PRICE / (1 + rate) ** 2
    gain = pv - SELLING_COST - CARRYING
    interest_1 = pv * rate
    interest_2 = (pv + interest_1) * rate
    print_table("[3] 대금 36.0을 2년 뒤에 받을 때 — 할인율 6% (문단 72, 단위: 백만원)",
                ["항목", "처분 연도", "1년 뒤", "2년 뒤", "합계"],
                [["처분이익", s1(gain), f1(0.0), f1(0.0), s1(gain)],
                 ["이자수익", f1(0.0), s1(interest_1), s1(interest_2), s1(interest_1 + interest_2)],
                 ["손익 합계", s1(gain), s1(interest_1), s1(interest_2),
                  s1(gain + interest_1 + interest_2)]])
    print(f"  처분일에 인식하는 대가(현재가치) = 36.0 / 1.06^2 = {f1(pv)}")
    print()

    # [4] 처분일이 해를 넘기면 (문단 55·69) — 12월 계약, 1월 인도.
    #     처분일은 받는 쪽이 통제를 얻는 날이다. 그 전까지는 매각예정으로 분류하지 않는 한 상각을 계속한다.
    monthly = COST / LIFE / 12
    print_table("[4] 12월 20일 계약, 다음 해 1월 10일 인도 — 손익이 잡히는 해 (문단 55·69, 단위: 백만원)",
                ["처리", "계약한 해", "인도한 해"],
                [["처분이익 (1월 상각 후 장부금액 기준)", f1(0.0),
                  s1(net - (CARRYING - monthly))],
                 ["1월 감가상각비 (한 달분)", f1(0.0), s1(-monthly)]])

    # [5] 쓸 수 없어 폐기 — 기대되는 효익이 없으면 제거한다 (문단 67 ⑵)
    scrap = 2.0
    print_table("[5] 사고로 폐차 — 고철 값만 받는다 (문단 67 ⑵·71, 단위: 백만원)",
                ["항목", "금액"],
                [["장부금액", f1(CARRYING)],
                 ["고철 매각 순액", f1(scrap)],
                 ["유형자산처분손실", s1(scrap - CARRYING)]])


if __name__ == "__main__":
    main()
