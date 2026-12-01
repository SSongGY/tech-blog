"""무형자산 잔존가치 — 영으로 보는 원칙, 두 예외, 상각이 멈추는 경우.

K-IFRS 제1038호 문단 100~104.

가상 회사 가나소프트가 취득원가 1,000억원, 내용연수 5년, 정액법인 라이선스를
갖고 있다. 잔존가치 가정만 바꿔 상각비와 장부금액을 비교한다.
"""

COST = 1000.0
LIFE = 5


def f1(x: float) -> str:
    """소수 첫째 자리 문자열. 부동소수 잔차가 '-0.0'으로 찍히지 않게 0을 더한다."""
    return f"{round(x, 1) + 0.0:.1f}"


def residual_allowed(third_party_commitment: bool, market_determines: bool,
                     market_probable_at_end: bool) -> bool:
    """문단 100 — 잔존가치를 영이 아닌 값으로 둘 수 있는가.

    ⑴ 제3자 구입 약정이 있거나, ⑵ 활성시장이 있고 (가)·(나)를 모두 충족해야 한다.
    """
    return third_party_commitment or (market_determines and market_probable_at_end)


def schedule(residual_by_year: list[float]) -> list[dict[str, float]]:
    """연초에 알고 있는 잔존가치 추정으로 그해 상각비를 정한다.

    추정 변경은 전진 처리하므로(문단 102, 제1008호) 남은 상각대상금액을
    남은 내용연수로 다시 나눈다. 잔존가치가 장부금액 이상이면 그해 상각비는 0이다(문단 103).
    """
    rows, carrying = [], COST
    for year in range(1, LIFE + 1):
        residual = residual_by_year[year - 1]
        remaining = LIFE - year + 1
        amort = max(0.0, (carrying - residual) / remaining)
        carrying -= amort
        rows.append({"year": year, "residual": residual, "amort": amort, "carrying": carrying})
    return rows


def print_table(title: str, header: list[str], rows: list[list[str]]) -> None:
    print(title)
    widths = [max(len(h), *(len(r[i]) for r in rows)) + 2 for i, h in enumerate(header)]
    print("".join(h.rjust(w) for h, w in zip(header, widths)))
    print("-" * sum(widths))
    for r in rows:
        print("".join(v.rjust(w) for v, w in zip(r, widths)))
    print()


def main() -> None:
    # [1] 문단 100 — 영이 아닌 잔존가치를 둘 수 있는 조합
    combos = [
        (False, False, False, "약정 없음, 활성시장 없음"),
        (True, False, False, "제3자 구입 약정"),
        (False, True, False, "시장가격은 있으나 종료 시 시장 존속 불확실"),
        (False, False, True, "시장은 남겠지만 그 시장으로 가치 결정 불가"),
        (False, True, True, "활성시장 (가)·(나) 모두 충족"),
    ]
    print_table(
        "[1] 잔존가치를 영이 아닌 값으로 둘 수 있는가 (문단 100)",
        ["경우", "약정", "(가)", "(나)", "판정"],
        [[label, "O" if a else "-", "O" if b else "-", "O" if c else "-",
          "허용" if residual_allowed(a, b, c) else "영으로 본다"] for a, b, c, label in combos],
    )

    # [2] 잔존가치 0 대 제3자가 5년 말 300억원에 사기로 약정
    zero = schedule([0.0] * LIFE)
    committed = schedule([300.0] * LIFE)
    print_table(
        "[2] 잔존가치 0 대 제3자 구입 약정 300 (단위: 억원)",
        ["연차", "0 상각", "0 장부", "약정 상각", "약정 장부", "상각 차이"],
        [[str(z["year"]), f1(z["amort"]), f1(z["carrying"]), f1(c["amort"]), f1(c["carrying"]),
          f"{c['amort'] - z['amort']:+.1f}"] for z, c in zip(zero, committed)],
    )
    print(f"  상각대상금액: 잔존가치 0 → {COST:.1f}, 약정 300 → {COST - 300:.1f} (문단 101)")
    print()

    # [3] 활성시장 가격이 올라 2년차 말 잔존가치를 800으로 올리고, 3년차 말 500으로 내린 경우
    path = [300.0, 300.0, 800.0, 500.0, 500.0]
    moved = schedule(path)
    print_table(
        "[3] 잔존가치 추정 변경 — 2년차 말 800으로 상향, 3년차 말 500으로 하향 (단위: 억원)",
        ["연차", "연초 장부", "적용 잔존가치", "상각", "연말 장부", "비고"],
        [[str(r["year"]),
          f1(r["carrying"] + r["amort"]),
          f1(r["residual"]),
          f1(r["amort"]),
          f1(r["carrying"]),
          "잔존가치 ≥ 장부 → 상각 0 (문단 103)" if r["amort"] == 0 else ""]
         for r in moved],
    )
    total = sum(r["amort"] for r in moved)
    print(f"  5년 상각 합계 {f1(total)} = 취득원가 {COST:.1f} - 최종 잔존가치 {path[-1]:.1f}")
    print(f"  5년 말 장부금액 {f1(moved[-1]['carrying'])} = 최종 잔존가치 {path[-1]:.1f}")
    print()

    # [4] 영업이익 영향 — 상각 외 영업이익을 해마다 400억원으로 고정한 단순 모형
    base = 400.0
    print_table(
        "[4] 영업이익 — 상각 외 영업이익 400 고정 (단위: 억원)",
        ["연차", "잔존가치 0", "약정 300", "추정 변경"],
        [[str(i + 1), f1(base - zero[i]["amort"]), f1(base - committed[i]["amort"]),
          f1(base - moved[i]["amort"])] for i in range(LIFE)],
    )


if __name__ == "__main__":
    main()
