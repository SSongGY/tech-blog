"""유형자산 교환 취득 — 상업적 실질과 취득원가.

K-IFRS 제1016호 문단 6·24·25·26.

가상 회사 차카물류가 쓰던 화물차 묶음(원가 120억원, 감가상각누계액 70억원)을
다른 자산과 바꾼다. 상업적 실질이 있는지와 공정가치를 측정할 수 있는지에 따라
새 자산의 원가와 처분손익이 어떻게 갈리는지 계산한다. 금액 단위는 억원이다.
"""


def f1(x: float) -> str:
    """소수 첫째 자리 문자열. 부동소수 잔차가 '-0.0'으로 찍히지 않게 0을 더한다."""
    return f"{round(x, 1) + 0.0:.1f}"


def s1(x: float) -> str:
    return f"{round(x, 1) + 0.0:+.1f}"


def width(s: str) -> int:
    """한글은 두 칸으로 센다. 표가 터미널에서 맞게 보이도록."""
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


OLD_COST, OLD_ACC_DEP = 120.0, 70.0
OLD_CARRYING = OLD_COST - OLD_ACC_DEP    # 50.0
OLD_FAIR_VALUE = 65.0
RATE = 0.08                              # 세후 할인율 — 문단 25는 기업특유가치에 세후 현금흐름을 쓰게 한다


def pv(flows: list[float], rate: float) -> float:
    return sum(cf / (1 + rate) ** t for t, cf in enumerate(flows, start=1))


def main() -> None:
    print(f"차카물류 화물차 묶음: 원가 {f1(OLD_COST)}, 감가상각누계액 {f1(OLD_ACC_DEP)},"
          f" 장부금액 {f1(OLD_CARRYING)}, 공정가치 {f1(OLD_FAIR_VALUE)} (단위: 억원)")
    print()

    # [1] 상업적 실질 판단 (문단 25). 받을 자산이 만들 세후 현금흐름을 내준 자산과 견준다.
    old_flows = [17.0] * 5                       # 화물차: 5년 동안 고르게
    same_trucks = [17.0] * 5                     # 같은 연식·같은 용도의 화물차
    crane = [6.0, 10.0, 16.0, 18.0, 18.0, 18.0, 18.0]  # 항만 크레인: 늦게 늘고 오래 간다
    v_old = pv(old_flows, RATE)
    rows = []
    for label, flows in (("같은 화물차와 교환", same_trucks), ("항만 크레인과 교환", crane)):
        v_new = pv(flows, RATE)
        same_shape = flows == old_flows
        diff = v_new - v_old
        rows.append([label, "같다" if same_shape else "다르다", f1(v_old), f1(v_new),
                     s1(diff), f"{abs(diff) / OLD_FAIR_VALUE * 100:.1f}%"])
    print_table("[1] 상업적 실질 판단 — 세후 현금흐름 현재가치, 할인율 8% (문단 25, 단위: 억원)",
                ["교환 상대", "현금흐름 구성", "내준 자산 가치", "받은 자산 가치", "변동", "공정가치 대비"],
                rows)
    print("  현금흐름 연도별: 화물차", old_flows)
    print("                   크레인", crane)
    print()

    # [2] 경우별 취득원가와 처분손익 (문단 24·26, 문단 6)
    cases = [
        # (경우, 근거, 받은 자산 원가)
        ("실질 있음, 내준 자산 공정가치 측정", "문단 26", OLD_FAIR_VALUE),
        ("실질 있음, 받은 자산 공정가치 70.0이 더 명백", "문단 26 단서", 70.0),
        ("실질 있음, 현금 10.0을 더 지급", "문단 6·26", OLD_FAIR_VALUE + 10.0),
        ("상업적 실질 없음", "문단 24 ⑴", OLD_CARRYING),
        ("양쪽 공정가치 모두 측정 불가", "문단 24 ⑵", OLD_CARRYING),
    ]
    rows = []
    for label, basis, cost in cases:
        cash = 10.0 if "현금" in label else 0.0
        gain = cost - cash - OLD_CARRYING
        rows.append([label, basis, f1(cost), s1(gain)])
    print_table("[2] 받은 자산의 원가와 내준 자산의 처분손익 (단위: 억원)",
                ["경우", "근거", "받은 자산 원가", "처분손익"], rows)

    # [3] 같은 화물차를 맞바꾼 두 회사 — 실질 요건이 없다면
    other_carrying, other_fv = 48.0, 65.0
    rows = [["차카물류", f1(OLD_CARRYING), f1(OLD_FAIR_VALUE),
             s1(OLD_FAIR_VALUE - OLD_CARRYING), s1(0.0)],
            ["타파운송", f1(other_carrying), f1(other_fv),
             s1(other_fv - other_carrying), s1(0.0)]]
    total_if_fv = (OLD_FAIR_VALUE - OLD_CARRYING) + (other_fv - other_carrying)
    rows.append(["두 회사 합계", f1(OLD_CARRYING + other_carrying), f1(OLD_FAIR_VALUE + other_fv),
                 s1(total_if_fv), s1(0.0)])
    print_table("[3] 같은 화물차를 맞바꾼 두 회사 — 공정가치로 잴 때와 장부금액을 이어 쓸 때 (단위: 억원)",
                ["회사", "내준 자산 장부금액", "공정가치", "공정가치로 재면 이익", "문단 24 ⑴대로"],
                rows)

    # [4] 이익이 다음 해들로 어떻게 돌아오는가 — 크레인 교환, 남은 내용연수 7년, 정액법
    life = 7
    rows = []
    for label, cost in (("공정가치 65.0으로 인식", OLD_FAIR_VALUE), ("장부금액 50.0을 이어 씀", OLD_CARRYING)):
        gain = cost - OLD_CARRYING
        dep = cost / life
        rows.append([label, s1(gain), f1(dep), f1(dep * life), s1(gain - dep * life)])
    print_table("[4] 교환 첫해 이익과 이후 7년 감가상각비 — 크레인 (단위: 억원)",
                ["처리", "교환 시 이익", "연 상각비", "7년 상각비 합계", "이익 - 상각비 합계"], rows)


if __name__ == "__main__":
    main()
