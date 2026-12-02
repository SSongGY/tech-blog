"""무형자산의 제거 — 처분손익, 대체된 부분, 상각을 멈추는 날.

K-IFRS 제1038호 문단 112~117.

가상 회사 다라미디어의 무형자산 네 건으로 제거 손익을 계산한다.
금액 단위는 억원이다.
"""


def f1(x: float) -> str:
    """소수 첫째 자리 문자열. 부동소수 잔차가 '-0.0'으로 찍히지 않게 0을 더한다."""
    return f"{round(x, 1) + 0.0:.1f}"


def s1(x: float) -> str:
    return f"{round(x, 1) + 0.0:+.1f}"


def carrying_amount(cost: float, life_years: float, used_years: float) -> float:
    """정액법, 잔존가치 0. 내용연수를 넘겨 써도 장부금액은 0 아래로 내려가지 않는다."""
    return cost - cost / life_years * min(used_years, life_years)


def disposal_gain(proceeds: float, selling_cost: float, carrying: float) -> float:
    """문단 113 — 순매각금액과 장부금액의 차이."""
    return (proceeds - selling_cost) - carrying


def print_table(title: str, header: list[str], rows: list[list[str]]) -> None:
    print(title)
    widths = [max(len(h), *(len(r[i]) for r in rows)) + 2 for i, h in enumerate(header)]
    print("".join(h.rjust(w) for h, w in zip(header, widths)))
    print("-" * sum(widths))
    for r in rows:
        print("".join(v.rjust(w) for v, w in zip(r, widths)))
    print()


def main() -> None:
    # [1] 매각 — 방송 포맷 라이선스. 원가 600, 6년. 3년차 말부터 쓰지 않았고
    #     4년차 중간(3.5년 시점)에 매수자가 통제를 얻었다. 대가 300, 매각 부대원가 10.
    cost, life, proceeds, selling = 600.0, 6.0, 300.0, 10.0
    right = carrying_amount(cost, life, 3.5)       # 문단 117 — 쓰지 않아도 상각을 잇는다
    wrong = carrying_amount(cost, life, 3.0)       # 사용을 멈춘 날 상각도 멈춘 경우
    rows = []
    for label, carrying, year4_amort in (("처분일까지 상각", right, cost / life * 0.5),
                                         ("사용 중단일에 상각 중지", wrong, 0.0)):
        gain = disposal_gain(proceeds, selling, carrying)
        rows.append([label, f1(year4_amort), f1(carrying), f1(proceeds - selling),
                     s1(gain), s1(gain - year4_amort)])
    print_table("[1] 매각 — 상각을 어디까지 하느냐에 따른 처분손익 (단위: 억원)",
                ["처리", "4년차 상각비", "처분일 장부", "순매각금액", "처분손익", "4년차 손익 합계"], rows)

    # [2] 폐기 — 자체 개발 편집 소프트웨어. 원가 200, 5년. 2년차 말 사용을 끝내고
    #     팔 곳도 없어 미래경제적효익이 기대되지 않는다.
    scrap = carrying_amount(200.0, 5.0, 2.0)
    print_table("[2] 폐기 — 미래경제적효익이 기대되지 않을 때 (문단 112⑵, 단위: 억원)",
                ["항목", "금액"],
                [["취득원가", f1(200.0)], ["2년 상각누계액", f1(200.0 - scrap)],
                 ["제거일 장부금액", f1(scrap)], ["순매각금액", f1(0.0)],
                 ["제거손익", s1(disposal_gain(0.0, 0.0, scrap))]])

    # [3] 일부 대체 — 스트리밍 플랫폼. 원가 800, 8년. 4년차 말 결제 모듈을 150에 새로 만들어
    #     갈아 끼웠다. 옛 모듈의 원가는 따로 기록하지 않았다.
    platform_cost, platform_life, used = 800.0, 8.0, 4.0
    before = carrying_amount(platform_cost, platform_life, used)
    replacement_cost = 150.0
    # 문단 115 — 대체된 부분의 장부금액을 실무적으로 정할 수 없으면 대체원가를
    # 그 부분을 취득·창출한 시점의 원가를 나타내는 자료로 쓸 수 있다.
    # 원가를 150으로 보고 지난 4년의 상각을 뺀 금액을 옛 모듈의 장부금액으로 추정한다.
    old_part = carrying_amount(replacement_cost, platform_life, used)
    after = before - old_part + replacement_cost
    print_table("[3] 일부 대체 — 대체된 부분의 장부금액 추정 (문단 115, 단위: 억원)",
                ["항목", "금액"],
                [["대체 전 플랫폼 장부금액", f1(before)],
                 ["옛 모듈 원가 추정 (= 대체원가)", f1(replacement_cost)],
                 ["옛 모듈 장부금액 추정 (4/8 상각 후)", f1(old_part)],
                 ["제거손실 (당기손익)", s1(-old_part)],
                 ["새 모듈 원가 가산", s1(replacement_cost)],
                 ["대체 후 플랫폼 장부금액", f1(after)]])
    no_derecog = before + replacement_cost
    print(f"  옛 모듈을 제거하지 않으면 장부금액 {f1(no_derecog)} — 없는 모듈 {f1(old_part)}이 자산에 남는다")
    print()

    # [4] 변동대가 — 음원 판권. 처분일 장부 180. 고정 대가 200에 더해 1년 뒤 실적에 따라
    #     최대 50을 추가로 받는다. 처분일에는 20까지만 포함했고(제1115호 변동대가 제약),
    #     1년 뒤 50으로 확정됐다.
    carrying, fixed, constrained, settled = 180.0, 200.0, 20.0, 50.0
    at_disposal = disposal_gain(fixed + constrained, 0.0, carrying)
    later = settled - constrained
    print_table("[4] 대가에 변동 부분이 있는 처분 (문단 116, 단위: 억원)",
                ["시점", "대가에 포함한 금액", "장부금액", "손익 인식"],
                [["처분일", f1(fixed + constrained), f1(carrying), s1(at_disposal)],
                 ["1년 뒤 확정", s1(later), "-", s1(later)],
                 ["합계", f1(fixed + settled), f1(carrying), s1(at_disposal + later)]])

    # [5] 처분손익은 수익이 아니다 — [1]의 4년차 손익계산서 표시
    #     본업 매출은 1,000으로 둔다. 매각 대가를 매출에 넣으면 매출이 대가만큼 커진다.
    revenue = 1000.0
    gain = disposal_gain(proceeds, selling, right)
    print_table("[5] 처분 차익을 수익에 넣었을 때와 넣지 않았을 때 (문단 113, 단위: 억원)",
                ["항목", "기준서대로", "대가를 수익에 넣으면"],
                [["수익(매출)", f1(revenue), f1(revenue + proceeds)],
                 ["무형자산처분이익", f1(gain), f1(0.0)],
                 ["수익이 커진 비율", "-", f"{proceeds / revenue * 100:+.1f}%"]])


if __name__ == "__main__":
    main()
