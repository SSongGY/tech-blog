"""확정급여제도 개정·축소의 과거근무원가 — K-IFRS 제1019호 문단 99~108.

가상 회사 가나전자의 확정급여제도를 예측단위적립방식으로 단순화해 계산한다.
- 급여 = 퇴직 시 월급 x 근속연수 x 지급배수, 퇴직 시점에 일시 지급
- 이직·사망은 없다고 두고, 근속연수만큼 귀속된 급여를 할인한다
같은 날 일어난 일을 두 단계로 나눠야 과거근무원가가 보험수리적손익과 섞이지 않는다(문단 99).
"""

from dataclasses import dataclass, replace

EOK = 100_000_000  # 억원


@dataclass(frozen=True)
class Cohort:
    name: str
    headcount: int
    monthly_salary: int  # 측정일 현재 월급(원)
    past_years: float  # 측정일까지 근속연수
    years_to_retire: float  # 측정일부터 퇴직까지


@dataclass(frozen=True)
class Assumptions:
    discount_rate: float
    salary_growth: float


def cohort_dbo(cohort, assumptions, multiplier):
    """측정일까지 귀속된 급여의 현재가치. 미래 임금상승은 반영하고 미래 근속은 넣지 않는다."""
    final_salary = cohort.monthly_salary * (1 + assumptions.salary_growth) ** cohort.years_to_retire
    attributed_benefit = final_salary * cohort.past_years * multiplier
    discount = (1 + assumptions.discount_rate) ** cohort.years_to_retire
    return cohort.headcount * attributed_benefit / discount


def plan_dbo(cohorts, assumptions, multiplier):
    return sum(cohort_dbo(c, assumptions, multiplier) for c in cohorts)


def eok(value):
    return f"{value / EOK:8.2f}"


def roll_back(cohort, years):
    """측정일을 years 만큼 앞당긴 모습 — 근속은 줄고 남은 기간·월급 기준은 바뀐다."""
    return replace(
        cohort,
        past_years=cohort.past_years - years,
        years_to_retire=cohort.years_to_retire + years,
    )


def main():
    # 2026-07-01 현재 모습
    cohorts = [
        Cohort("A 본사", 40, 5_000_000, 10.0, 15.0),
        Cohort("B 숙련", 30, 6_500_000, 20.0, 8.0),
        Cohort("C 구미공장", 30, 4_200_000, 6.0, 20.0),
    ]
    old_assumptions = Assumptions(discount_rate=0.045, salary_growth=0.03)
    new_assumptions = Assumptions(discount_rate=0.040, salary_growth=0.03)
    plan_assets = 45 * EOK  # 사외적립자산 공정가치 — 개정으로 바뀌지 않는다

    print("[1] 가정과 종업원 집단 (2026-07-01)")
    print("  급여 = 퇴직 시 월급 x 근속연수 x 지급배수, 이직·사망 없음")
    print(f"  직전 측정(2025-12-31) 가정: 할인율 {old_assumptions.discount_rate:.1%}, 임금상승률 {old_assumptions.salary_growth:.1%}")
    print(f"  사건일 현재 가정:           할인율 {new_assumptions.discount_rate:.1%}, 임금상승률 {new_assumptions.salary_growth:.1%}")
    print("  집단        인원   월급(만원)  근속  잔여")
    for c in cohorts:
        print(f"  {c.name:<10}{c.headcount:4d}   {c.monthly_salary // 10_000:8,d}   {c.past_years:4.0f}  {c.years_to_retire:4.0f}")
    print(f"  사외적립자산 공정가치 {eok(plan_assets)} 억원")

    # 직전 측정일의 채무를 기대대로 굴린 값 = 장부상 기대 채무
    opening = plan_dbo([roll_back(c, 0.5) for c in cohorts], old_assumptions, 1.0)
    expected = plan_dbo(cohorts, old_assumptions, 1.0)
    print()
    print("[2] 장부상 기대 채무 — 직전 측정의 가정 그대로 반년을 굴린다 (억원)")
    print(f"  2025-12-31 확정급여채무              {eok(opening)}")
    print(f"  반년 근무원가·이자원가               {eok(expected - opening)}")
    print(f"  2026-07-01 기대 채무(옛 가정·옛 제도) {eok(expected)}")

    # 1단계: 옛 제도를 현재 가정으로 다시 잰다 → 차이는 보험수리적손익(재측정요소)
    before = plan_dbo(cohorts, new_assumptions, 1.0)
    # 2단계: 새 제도를 같은 현재 가정으로 잰다 → 차이가 과거근무원가
    amended = plan_dbo(cohorts, new_assumptions, 1.2)
    print()
    print("[3] 제도 개정 — 지급배수 1.0 → 1.2, 과거 근속에도 적용 (문단 99·102·104)")
    print(f"  개정 전 채무(현재 가정)  {eok(before)}   기대 채무와의 차이 {eok(before - expected)} → 보험수리적손실, 기타포괄손익")
    print(f"  개정 후 채무(현재 가정)  {eok(amended)}   개정 전과의 차이   {eok(amended - before)} → 과거근무원가, 당기손익")
    print(f"  잘못 나눈 경우: 개정 후 − 기대 채무 = {eok(amended - expected)} 를 전부 과거근무원가로 잡으면")
    print(f"                  당기손익의 비용이 {eok(before - expected)} 만큼 크고 기타포괄손익의 손실이 그만큼 작다")
    print(f"  순확정급여부채: 개정 전 {eok(before - plan_assets)} → 개정 후 {eok(amended - plan_assets)}")

    # 축소: C 집단이 공장 폐쇄로 오늘 퇴직하고 규약대로 현재 월급 기준 퇴직금을 받는다
    closing = cohorts[2]
    c_before = cohort_dbo(closing, new_assumptions, 1.0)
    c_payout = closing.headcount * closing.monthly_salary * closing.past_years * 1.0
    print()
    print("[4] 제도 축소 — 구미공장 폐쇄로 C 집단 30명이 오늘 퇴직 (문단 99·105·106)")
    print(f"  C 집단 채무(퇴직 예정 시점 월급을 할인) {eok(c_before)}")
    print(f"  C 집단 채무(오늘 월급으로 오늘 지급)    {eok(c_payout)}")
    print(f"  차이                                    {eok(c_payout - c_before)} → 과거근무원가, 당기손익의 비용")
    growth = (1 + new_assumptions.salary_growth) ** closing.years_to_retire
    discount = (1 + new_assumptions.discount_rate) ** closing.years_to_retire
    print(f"  이유: 20년 임금상승 배수 {growth:.4f} < 20년 할인 배수 {discount:.4f}")
    print("        → 먼 퇴직일의 큰 급여를 할인한 값보다 오늘 월급으로 오늘 주는 값이 크다")
    print("  지급액 자체는 규약대로 준 것이므로 정산이 아니다 (문단 8·111)")

    # 임금상승률이 할인율보다 높으면 같은 축소가 비용이 된다
    high_growth = Assumptions(discount_rate=0.040, salary_growth=0.050)
    c_before_high = cohort_dbo(closing, high_growth, 1.0)
    print()
    print("[5] 같은 축소, 임금상승률 5.0% 가정이라면")
    print(f"  C 집단 채무(할인) {eok(c_before_high)}  오늘 지급 {eok(c_payout)}  차이 {eok(c_payout - c_before_high)}")
    print("  → 음(−)의 과거근무원가, 당기손익의 이익 (문단 106)")
    print("  축소의 부호는 임금상승률과 할인율의 크기 관계가 정한다")


if __name__ == "__main__":
    main()
