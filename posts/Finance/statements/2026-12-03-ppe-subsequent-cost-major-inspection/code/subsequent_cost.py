"""유형자산 후속 원가 — 일상 수선, 정기 종합검사, 부품 교체.

K-IFRS 제1016호 문단 7·12·13·14·70.

가상 회사 아자해운의 선박 한 척(원가 800억원, 내용연수 25년)으로
후속 원가를 비용으로 두는 경우와 장부금액에 더하는 경우를 계산한다.
금액 단위는 억원, 상각은 모두 정액법·잔존가치 0이다.
"""


def f1(x: float) -> str:
    """소수 첫째 자리 문자열. 부동소수 잔차가 '-0.0'으로 찍히지 않게 0을 더한다."""
    return f"{round(x, 1) + 0.0:.1f}"


def s1(x: float) -> str:
    return f"{round(x, 1) + 0.0:+.1f}"


def print_table(title: str, header: list[str], rows: list[list[str]]) -> None:
    print(title)
    widths = [max(len(h), *(len(r[i]) for r in rows)) + 2 for i, h in enumerate(header)]
    print("".join(h.rjust(w) for h, w in zip(header, widths)))
    print("-" * sum(widths))
    for r in rows:
        print("".join(v.rjust(w) for v, w in zip(r, widths)))
    print()


SHIP_COST, SHIP_LIFE = 800.0, 25
CYCLE = 5                    # 도크 검사 주기(년)
EST_INSPECTION = 50.0        # 취득 시점에 추정한 다음 검사 원가 — 문단 14의 '지표'
ACTUAL_INSPECTION = 55.0     # 실제 검사 원가(5년차 말, 10년차 말)
ROUTINE = 12.0               # 연간 일상 수선·유지(노무비·소모품)
YEARS = 10


def main() -> None:
    # [1] 취득 원가에서 검사 요소를 떼어 낸다 (문단 14)
    hull = SHIP_COST - EST_INSPECTION
    print_table("[1] 취득 원가 배분 — 검사 요소 분리 (문단 14, 단위: 억원)",
                ["요소", "원가", "상각 기간(년)", "연 상각비"],
                [["선체·기관", f1(hull), str(SHIP_LIFE), f1(hull / SHIP_LIFE)],
                 ["직전 검사 요소 (추정원가)", f1(EST_INSPECTION), str(CYCLE), f1(EST_INSPECTION / CYCLE)],
                 ["합계", f1(SHIP_COST), "-", f1(hull / SHIP_LIFE + EST_INSPECTION / CYCLE)]])

    # [2] 연도별 비용 — 기준서대로(검사 원가를 자본화해 다음 검사까지 상각) 대
    #     검사 원가를 발생할 때 전액 비용으로 둔 경우(선박 원가를 통째로 25년 상각)
    rows = []
    a_total = b_total = 0.0
    insp_cost, insp_acc = EST_INSPECTION, 0.0
    for year in range(1, YEARS + 1):
        insp_dep = insp_cost / CYCLE
        insp_acc += insp_dep
        a = hull / SHIP_LIFE + insp_dep + ROUTINE
        b = SHIP_COST / SHIP_LIFE + ROUTINE
        if year % CYCLE == 0:
            b += ACTUAL_INSPECTION
            insp_cost, insp_acc = ACTUAL_INSPECTION, 0.0   # 직전 검사 잔액은 이 시점에 0
        a_total += a
        b_total += b
        rows.append([f"{year}년차", f1(a), f1(b), f1(b - a)])
    rows.append(["10년 합계", f1(a_total), f1(b_total), f1(b_total - a_total)])
    print_table("[2] 연도별 비용 — 검사 원가 자본화 대 발생 시 비용 (일상 수선 12.0 포함, 단위: 억원)",
                ["연도", "기준서대로", "검사 때 전액 비용", "차이"], rows)
    a_carry = (SHIP_COST - EST_INSPECTION) * (1 - YEARS / SHIP_LIFE) + ACTUAL_INSPECTION
    b_carry = SHIP_COST * (1 - YEARS / SHIP_LIFE)
    print(f"  10년차 말 장부금액: 기준서대로 {f1(a_carry)} (방금 한 검사 {f1(ACTUAL_INSPECTION)} 포함),"
          f" 검사 때 전액 비용 {f1(b_carry)}")
    print()

    # [3] 검사를 4년차 말로 앞당긴 경우 — 직전 검사 요소의 남은 장부금액을 제거 (문단 14)
    early_year = 4
    remaining = EST_INSPECTION - EST_INSPECTION / CYCLE * early_year
    print_table("[3] 검사를 4년차 말로 앞당겼을 때 (문단 14, 단위: 억원)",
                ["항목", "금액"],
                [["직전 검사 요소 원가", f1(EST_INSPECTION)],
                 ["4년 상각누계액", f1(EST_INSPECTION - remaining)],
                 ["남은 장부금액 → 제거손실", s1(-remaining)],
                 ["새 검사 원가 가산", s1(ACTUAL_INSPECTION)],
                 ["새 검사 요소 연 상각비 (다음 검사까지 5년)", f1(ACTUAL_INSPECTION / CYCLE)]])

    # [4] 12년차 말 프로펠러 교체. 교체 원가 36, 옛 프로펠러 원가는 따로 기록하지 않았다.
    #     문단 70 — 대체된 부분의 장부금액을 정하기 어려우면 대체원가를
    #     그 부분을 취득한 시점의 원가를 추정하는 지표로 쓸 수 있다.
    used = 12
    replacement = 36.0
    rows = []
    for label, old_cost in (("대체원가 36.0을 옛 원가로 봄", replacement),
                            ("옛 원가가 실제로 30.0이었다면", 30.0)):
        old_carrying = old_cost * (1 - used / SHIP_LIFE)
        rows.append([label, f1(old_cost), f1(old_carrying), s1(-old_carrying)])
    print_table("[4] 프로펠러 교체 — 대체된 부분의 장부금액 추정 (문단 13·70, 단위: 억원)",
                ["가정", "옛 부분 원가", "12년 상각 후 장부금액", "제거손실"], rows)

    # [5] 일상 수선과 교체의 구분 (문단 12·13) — 10년 동안 같은 120을 쓴 두 처리
    print_table("[5] 같은 지출 120.0을 비용으로 둘 때와 자산에 더할 때 — 첫해 영향 (단위: 억원)",
                ["처리", "첫해 비용", "첫해 말 자산 증가"],
                [["일상 수선으로 비용 (문단 12)", f1(120.0), f1(0.0)],
                 ["대체 원가로 자본화, 10년 상각 (문단 13)", f1(120.0 / 10), f1(120.0 - 120.0 / 10)]])


if __name__ == "__main__":
    main()
