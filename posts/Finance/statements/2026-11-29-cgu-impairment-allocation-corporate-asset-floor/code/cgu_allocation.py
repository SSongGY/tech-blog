"""현금창출단위 손상차손 배분 — K-IFRS 제1036호 문단 100~105.

가상 회사 마바전자는 사업부 셋(A·B·C)과 세 사업부가 같이 쓰는 본사 건물(공동자산)을 가진다.
본사 건물을 사업부에 배분할 수 있을 때(문단 102⑴)와 없을 때(문단 102⑵)의 검사를 각각 돌리고,
사업부 C 안에서 영업권 먼저 차감 → 비례 배분 → 개별 자산 하한 → 재배분(문단 104·105)을 계산한다.
단위는 억원이다.
"""

import platform

HQ_BUILDING = 150.0  # 공동자산: 본사 건물 장부금액

# 사업부별 자산 장부금액. 영업권은 C에만 있다
UNITS = {
    "A": {"건물": 180.0, "기계": 120.0},
    "B": {"건물": 120.0, "기계": 80.0},
    "C": {"영업권": 20.0, "공장": 250.0, "기계": 150.0, "토지": 80.0},
}

# 사업부별 회수가능액(사용가치). 사업부 묶음의 회수가능액은 합계로 둔다
RECOVERABLE = {"A": 330.0, "B": 260.0, "C": 450.0}

# 문단 105의 하한: 순공정가치를 측정할 수 있는 자산만 적는다. 나머지는 하한 0
FLOORS = {("C", "토지"): 75.0}


def carrying(assets: dict[str, float]) -> float:
    return sum(assets.values())


def allocate_loss(assets: dict[str, float], floors: dict[str, float], loss: float):
    """문단 104·105대로 손상차손을 배분하고 (자산별 차감액, 배분 못 한 금액, 과정 기록)을 돌려준다."""
    cut = {name: 0.0 for name in assets}
    log = []

    goodwill = assets.get("영업권", 0.0)
    goodwill_cut = min(goodwill, loss)
    if goodwill_cut:
        cut["영업권"] = goodwill_cut
        log.append(f"영업권 먼저 차감 {goodwill_cut:.2f} (문단 104⑴)")
    rest = loss - goodwill_cut

    # 하한에 걸린 자산은 하한까지만 깎고 빠진다. 남은 금액은 나머지 자산에 다시 비례 배분한다
    active = [name for name in assets if name != "영업권"]
    round_no = 1
    while rest > 1e-9 and active:
        base = sum(assets[name] for name in active)
        shares = {name: rest * assets[name] / base for name in active}
        bound = [
            name for name in active
            if assets[name] - shares[name] < floors.get(name, 0.0) - 1e-9
        ]
        detail = ", ".join(f"{name} {shares[name]:.2f}" for name in active)
        log.append(f"{round_no}차 비례 배분 {rest:.2f} → {detail}")
        if not bound:
            for name in active:
                cut[name] += shares[name]
            rest = 0.0
            break
        for name in bound:
            allowed = assets[name] - floors.get(name, 0.0)
            log.append(
                f"  {name} 하한 {floors.get(name, 0.0):.2f}에 걸림 → {allowed:.2f}만 차감, "
                f"{shares[name] - allowed:.2f} 재배분 (문단 105)"
            )
            cut[name] = allowed
            rest -= allowed
            active.remove(name)
        round_no += 1
    return cut, rest, log


def print_unit_result(title: str, assets: dict[str, float], cut: dict[str, float]):
    print(f"  {title}")
    print(f"    {'자산':<8}{'배분 전':>10}{'손상차손':>10}{'배분 후':>10}")
    for name, amount in assets.items():
        print(f"    {name:<8}{amount:>10.2f}{cut[name]:>10.2f}{amount - cut[name]:>10.2f}")
    total_cut = sum(cut.values())
    print(f"    {'합계':<8}{carrying(assets):>10.2f}{total_cut:>10.2f}{carrying(assets) - total_cut:>10.2f}")


def case_allocatable():
    print("[1] 본사 건물을 장부금액 비율로 배분할 수 있는 경우 (문단 102⑴)")
    total = sum(carrying(a) for a in UNITS.values())
    hq_share = {unit: HQ_BUILDING * carrying(a) / total for unit, a in UNITS.items()}
    print(f"    {'단위':<4}{'자체 자산':>10}{'본사 몫':>10}{'합계':>10}{'회수가능액':>12}{'손상차손':>10}")
    losses = {}
    for unit, assets in UNITS.items():
        with_hq = carrying(assets) + hq_share[unit]
        loss = max(0.0, with_hq - RECOVERABLE[unit])
        losses[unit] = loss
        print(f"    {unit:<4}{carrying(assets):>10.2f}{hq_share[unit]:>10.2f}{with_hq:>10.2f}"
              f"{RECOVERABLE[unit]:>12.2f}{loss:>10.2f}")
    print(f"    손상차손 합계 {sum(losses.values()):.2f}")
    print()

    hq_cut_total = 0.0
    for unit in ("A", "C"):
        assets = dict(UNITS[unit])
        assets["본사 몫"] = hq_share[unit]
        floors = {name: FLOORS.get((unit, name), 0.0) for name in assets}
        cut, left, log = allocate_loss(assets, floors, losses[unit])
        print(f"  사업부 {unit} 안의 배분 (손상차손 {losses[unit]:.2f})")
        for line in log:
            print(f"    {line}")
        print_unit_result(f"사업부 {unit} 결과", assets, cut)
        print(f"    배분 못 한 금액 {left:.2f}")
        hq_cut_total += cut["본사 몫"]
        print()
    print(f"  본사 건물 손상차손 = A 몫 + C 몫 = {hq_cut_total:.2f} → 장부금액 {HQ_BUILDING - hq_cut_total:.2f}")
    print()
    return losses


def case_not_allocatable():
    print("[2] 본사 건물을 배분할 합리적 기준이 없는 경우 (문단 102⑵)")
    print("  (가) 본사 건물을 빼고 사업부마다 검사")
    after = {}
    step_a_loss = 0.0
    for unit, assets in UNITS.items():
        loss = max(0.0, carrying(assets) - RECOVERABLE[unit])
        print(f"    {unit}: 장부금액 {carrying(assets):.2f} / 회수가능액 {RECOVERABLE[unit]:.2f} → 손상차손 {loss:.2f}")
        floors = {name: FLOORS.get((unit, name), 0.0) for name in assets}
        cut, _, log = allocate_loss(assets, floors, loss)
        for line in log:
            print(f"      {line}")
        after[unit] = {name: assets[name] - cut[name] for name in assets}
        step_a_loss += loss
    print()

    print("  (나)(다) 본사 건물을 배분할 수 있는 가장 작은 묶음 = 회사 전체 (A+B+C+본사)")
    group = {}
    floors = {}
    for unit, assets in after.items():
        for name, amount in assets.items():
            if amount <= 1e-9:  # (가)에서 0이 된 영업권은 묶음 배분에 낄 자리가 없다
                continue
            key = f"{unit}-{name}"
            group[key] = amount
            floors[key] = FLOORS.get((unit, name), 0.0)
    group["본사 건물"] = HQ_BUILDING
    floors["본사 건물"] = 0.0
    group_carrying = carrying(group)
    group_recoverable = sum(RECOVERABLE.values())
    group_loss = max(0.0, group_carrying - group_recoverable)
    print(f"    묶음 장부금액 {group_carrying:.2f} (가 단계 반영 후) / 회수가능액 {group_recoverable:.2f}"
          f" → 손상차손 {group_loss:.2f}")
    cut, left, log = allocate_loss(group, floors, group_loss)
    for line in log:
        print(f"      {line}")
    print("    자산별 차감액 (0이 아닌 것)")
    for name, amount in cut.items():
        if amount > 1e-9:
            print(f"      {name:<10}{amount:>8.2f}")
    print(f"    배분 못 한 금액 {left:.2f}")
    print()
    print(f"  손상차손 합계 = (가) {step_a_loss:.2f} + (다) {group_loss:.2f} = {step_a_loss + group_loss:.2f}")
    b_after = sum(group[k] - cut[k] for k in group if k.startswith("B-"))
    print(f"  사업부 B 자산 배분 후 합계 {b_after:.2f} (B 단독 회수가능액 {RECOVERABLE['B']:.2f})")
    print()


def case_no_hq():
    print("[0] 본사 건물을 아예 보지 않았다면")
    for unit, assets in UNITS.items():
        loss = max(0.0, carrying(assets) - RECOVERABLE[unit])
        print(f"    {unit}: 장부금액 {carrying(assets):.2f} / 회수가능액 {RECOVERABLE[unit]:.2f} → 손상차손 {loss:.2f}")
    print(f"    본사 건물 {HQ_BUILDING:.2f}은 어느 검사에도 들어가지 않는다")
    print()


def main():
    print(f"환경: Python {platform.python_version()}")
    print("단위: 억원 / 가상 회사 마바전자")
    print()
    case_no_hq()
    case_allocatable()
    case_not_allocatable()


if __name__ == "__main__":
    main()
