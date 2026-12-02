"""무형자산 재평가모형 — 활성시장 조건과 재평가잉여금의 이동.

K-IFRS 제1038호 문단 72~87.

가상 회사 가나수산이 양도 가능한 어획 할당량을 1,000억원에 샀다.
내용연수 10년, 정액법, 잔존가치 0이다. 같은 자산을 원가모형과 재평가모형으로
5년 동안 따라가며 당기손익·기타포괄손익·이익잉여금으로 가는 금액을 나눈다.
"""

COST = 1000.0
LIFE = 10
YEARS = 5

# 연말 활성시장 가격. None은 그해 재평가하지 않았다는 뜻이다.
# 4년차부터는 할당량 거래 제도가 바뀌어 활성시장이 없어졌다고 둔다.
FAIR_VALUE = {1: 1080.0, 2: None, 3: 630.0, 4: None, 5: None}
MARKET_ACTIVE = {1: True, 2: True, 3: True, 4: False, 5: False}


def f1(x: float) -> str:
    """소수 첫째 자리 문자열. 부동소수 잔차가 '-0.0'으로 찍히지 않게 0을 더한다."""
    return f"{round(x, 1) + 0.0:.1f}"


def split_revaluation(change: float, surplus: float, prior_loss: float) -> dict[str, float]:
    """재평가 증감을 기타포괄손익과 당기손익으로 나눈다.

    문단 85 — 증가는 기타포괄손익. 다만 같은 자산에서 전에 당기손익으로 인식한
              감소액이 있으면 그 금액까지는 당기손익으로 인식한다.
    문단 86 — 감소는 당기손익. 다만 그 자산의 재평가잉여금 잔액까지는
              기타포괄손익으로 인식해 잉여금을 줄인다.
    """
    if change >= 0:
        to_pl = min(change, prior_loss)
        return {"pl": to_pl, "oci": change - to_pl}
    to_oci = min(-change, surplus)
    return {"pl": change + to_oci, "oci": -to_oci}


def print_table(title: str, header: list[str], rows: list[list[str]]) -> None:
    print(title)
    widths = [max(len(h), *(len(r[i]) for r in rows)) + 2 for i, h in enumerate(header)]
    print("".join(h.rjust(w) for h, w in zip(header, widths)))
    print("-" * sum(widths))
    for r in rows:
        print("".join(v.rjust(w) for v, w in zip(r, widths)))
    print()


def run_revaluation() -> list[dict[str, float | str]]:
    rows = []
    carrying, surplus, prior_loss = COST, 0.0, 0.0
    cost_amort = COST / LIFE
    for year in range(1, YEARS + 1):
        remaining = LIFE - year + 1
        amort = carrying / remaining
        carrying -= amort
        # 문단 87 — 사용하면서 실현되는 잉여금은 재평가 기준 상각액과 원가 기준 상각액의 차이다
        transfer = min(surplus, max(0.0, amort - cost_amort))
        surplus -= transfer
        before = carrying
        fair = FAIR_VALUE[year]
        pl = oci = 0.0
        note = ""
        if fair is not None and MARKET_ACTIVE[year]:
            parts = split_revaluation(fair - carrying, surplus, prior_loss)
            pl, oci = parts["pl"], parts["oci"]
            surplus += oci
            prior_loss = max(0.0, prior_loss - pl) if pl > 0 else prior_loss - pl
            carrying = fair
            note = "재평가"
        elif not MARKET_ACTIVE[year]:
            note = "활성시장 없음 (문단 82)"
        rows.append({"year": year, "amort": amort, "before": before, "fair": fair,
                     "pl": pl, "oci": oci, "transfer": transfer, "surplus": surplus,
                     "carrying": carrying, "note": note})
    return rows


def main() -> None:
    # [1] 문단 85·86 — 증감과 기존 잔액의 네 조합
    cases = [
        ("증가, 과거 손실 없음", 180.0, 0.0, 0.0),
        ("증가, 과거 당기손실 70", 120.0, 0.0, 70.0),
        ("감소, 잉여금 140", -210.0, 140.0, 0.0),
        ("감소, 잉여금 없음", -90.0, 0.0, 0.0),
    ]
    table = []
    for label, change, surplus, prior in cases:
        parts = split_revaluation(change, surplus, prior)
        table.append([label, f"{change:+.1f}", f1(surplus), f1(prior),
                      f"{parts['pl'] + 0.0:+.1f}", f"{parts['oci'] + 0.0:+.1f}"])
    print_table("[1] 재평가 증감의 배분 (문단 85·86, 단위: 억원)",
                ["경우", "증감", "잉여금 잔액", "과거 당기손실", "당기손익", "기타포괄손익"], table)

    # [2] 문단 80 — 1년차 말 재평가에서 상각누계액을 처리하는 두 방법
    gross, accumulated, fair = COST, COST / LIFE, FAIR_VALUE[1]
    net = gross - accumulated
    ratio = fair / net
    print_table(
        "[2] 1년차 말 재평가 — 상각누계액 처리 두 방법 (문단 80, 단위: 억원)",
        ["구분", "재평가 전", "⑴ 비례 수정", "⑵ 누계액 제거"],
        [["총장부금액", f1(gross), f1(gross * ratio), f1(fair)],
         ["상각누계액", f1(accumulated), f1(accumulated * ratio), f1(0.0)],
         ["장부금액", f1(net), f1(gross * ratio - accumulated * ratio), f1(fair)]],
    )
    print(f"  비례 수정 배율 = {f1(fair)} / {f1(net)} = {ratio:.2f}")
    print()

    # [3] 재평가모형 5년
    rev = run_revaluation()
    print_table(
        "[3] 재평가모형 5년 (단위: 억원)",
        ["연차", "상각", "재평가 전 장부", "공정가치", "당기손익", "기타포괄손익",
         "잉여금→이익잉여금", "잉여금 잔액", "연말 장부", "비고"],
        [[str(r["year"]), f1(r["amort"]), f1(r["before"]),
          "-" if r["fair"] is None else f1(r["fair"]),
          f"{r['pl']:+.1f}", f"{r['oci']:+.1f}", f1(r["transfer"]), f1(r["surplus"]),
          f1(r["carrying"]), str(r["note"])] for r in rev],
    )

    # [4] 원가모형과 5년 합계 비교
    cost_amort_total = COST / LIFE * YEARS
    cost_carrying = COST - cost_amort_total
    rev_amort_total = sum(r["amort"] for r in rev)
    rev_pl_loss = -sum(r["pl"] for r in rev)
    rev_oci = sum(r["oci"] for r in rev)
    rev_transfer = sum(r["transfer"] for r in rev)
    rev_carrying = rev[-1]["carrying"]
    print_table(
        "[4] 5년 합계 — 원가모형 대 재평가모형 (단위: 억원)",
        ["항목", "원가모형", "재평가모형"],
        [["상각비 (당기손익)", f1(cost_amort_total), f1(rev_amort_total)],
         ["재평가손실 (당기손익)", f1(0.0), f1(rev_pl_loss)],
         ["당기손익에 실린 비용 합계", f1(cost_amort_total), f1(rev_amort_total + rev_pl_loss)],
         ["기타포괄손익 순액", f1(0.0), f"{rev_oci:+.1f}"],
         ["이익잉여금 직접 대체", f1(0.0), f1(rev_transfer)],
         ["5년 말 장부금액", f1(cost_carrying), f1(rev_carrying)]],
    )
    equity_change = -(rev_amort_total + rev_pl_loss) + rev_oci
    print(f"  검산: 자본 변동 {equity_change:+.1f} = 5년 말 장부 {f1(rev_carrying)} - 취득원가 {f1(COST)}")
    print(f"  5년 말 잉여금 잔액 {f1(rev[-1]['surplus'])} = 기타포괄손익 순액 {rev_oci:+.1f} - 대체 {f1(rev_transfer)}")


if __name__ == "__main__":
    main()
