"""현금창출단위 손상차손환입 배분 — K-IFRS 제1036호 문단 104·105, 117, 122~124.

가상 회사 사아화학의 생산 단위 하나를 두 해 동안 따라간다.
1년차 말에 손상차손을 배분하고(문단 104·105), 2년차 말에 회수가능액이 회복되면
영업권을 뺀 자산에 비례 배분하되 자산별 상한을 넘지 않게 환입한다(문단 122·123).
단위는 억원이다.
"""

import platform

# 손상 전 장부금액과 남은 내용연수(년). 토지는 상각하지 않는다
ORIGINAL = {"영업권": 30.0, "공장": 300.0, "기계": 200.0, "토지": 100.0}
REMAINING_LIFE = {"공장": 10, "기계": 5}

RECOVERABLE_YEAR1 = 480.0
LAND_FVLCD_YEAR1 = 90.0   # 1년차 토지 순공정가치 — 손상 배분 하한(문단 105)
LAND_FVLCD_YEAR2 = 96.0   # 2년차 토지 순공정가치 — 환입 상한의 한쪽(문단 123⑴)


def proportional(amount: float, bases: dict[str, float], limits: dict[str, float]):
    """amount 를 bases 비례로 나누되 자산별 limits 를 넘기지 않는다. 넘친 몫은 나머지에 재배분한다."""
    given = {name: 0.0 for name in bases}
    active = list(bases)
    rest = amount
    log = []
    round_no = 1
    while rest > 1e-9 and active:
        base = sum(bases[name] for name in active)
        shares = {name: rest * bases[name] / base for name in active}
        detail = ", ".join(f"{name} {shares[name]:.2f}" for name in active)
        log.append(f"{round_no}차 비례 배분 {rest:.2f} → {detail}")
        bound = [name for name in active if shares[name] > limits[name] + 1e-9]
        if not bound:
            for name in active:
                given[name] += shares[name]
            rest = 0.0
            break
        for name in bound:
            log.append(f"  {name} 한도 {limits[name]:.2f}에 걸림 → {shares[name] - limits[name]:.2f} 재배분")
            given[name] = limits[name]
            rest -= limits[name]
            active.remove(name)
        round_no += 1
    return given, rest, log


def year1_impairment():
    print("[1] 1년차 말 손상 (문단 104·105)")
    carrying = sum(ORIGINAL.values())
    loss = carrying - RECOVERABLE_YEAR1
    print(f"    장부금액 {carrying:.2f} / 회수가능액 {RECOVERABLE_YEAR1:.2f} → 손상차손 {loss:.2f}")
    goodwill_cut = min(ORIGINAL["영업권"], loss)
    print(f"    영업권 먼저 차감 {goodwill_cut:.2f}")
    others = {k: v for k, v in ORIGINAL.items() if k != "영업권"}
    # 손상 배분 한도 = 장부금액 - 하한. 하한이 없는 자산은 0까지 깎을 수 있다
    limits = {"공장": others["공장"], "기계": others["기계"], "토지": others["토지"] - LAND_FVLCD_YEAR1}
    cut, left, log = proportional(loss - goodwill_cut, others, limits)
    for line in log:
        print(f"      {line}")
    after = {"영업권": ORIGINAL["영업권"] - goodwill_cut}
    after.update({k: others[k] - cut[k] for k in others})
    print(f"    {'자산':<6}{'손상 전':>10}{'손상차손':>10}{'손상 후':>10}")
    for name in ORIGINAL:
        print(f"    {name:<6}{ORIGINAL[name]:>10.2f}{ORIGINAL[name] - after[name]:>10.2f}{after[name]:>10.2f}")
    print(f"    {'합계':<6}{carrying:>10.2f}{loss:>10.2f}{sum(after.values()):>10.2f}")
    print()
    return after


def depreciate(book: dict[str, float]) -> dict[str, float]:
    out = dict(book)
    for name, life in REMAINING_LIFE.items():
        out[name] = book[name] - book[name] / life
    return out


def year2_tracks(after_impairment: dict[str, float]):
    print("[2] 2년차 말 — 상각 후 두 궤적 (문단 117의 비교 대상)")
    impaired = depreciate(after_impairment)
    never_impaired = depreciate(ORIGINAL)
    print(f"    {'자산':<6}{'손상 반영':>10}{'손상 없었다면':>14}")
    for name in ("공장", "기계", "토지"):
        print(f"    {name:<6}{impaired[name]:>10.2f}{never_impaired[name]:>14.2f}")
    print(f"    {'영업권':<6}{impaired['영업권']:>10.2f}{'(환입 대상 아님)':>14}")
    print()
    return impaired, never_impaired


def reversal(label: str, recoverable: float, impaired, never_impaired):
    print(f"[{label}] 2년차 말 회수가능액 {recoverable:.2f}으로 회복 (문단 122·123)")
    assets = {k: impaired[k] for k in ("공장", "기계", "토지")}
    unit_carrying = sum(impaired.values())
    gap = recoverable - unit_carrying
    print(f"    단위 장부금액 {unit_carrying:.2f} → 회복분 {gap:.2f}")
    caps = {
        "공장": never_impaired["공장"],
        "기계": never_impaired["기계"],
        "토지": min(LAND_FVLCD_YEAR2, never_impaired["토지"]),  # 회수가능액을 산정할 수 있는 자산은 둘 중 작은 쪽
    }
    room = {k: caps[k] - assets[k] for k in assets}
    print("    자산별 상한 = min(회수가능액, 손상 없었다면 장부금액)")
    for name in assets:
        print(f"      {name:<4} 상한 {caps[name]:>7.2f} - 현재 {assets[name]:>7.2f} = 여유 {room[name]:>6.2f}")
    given, left, log = proportional(gap, assets, room)
    for line in log:
        print(f"      {line}")
    total = sum(given.values())
    print(f"    {'자산':<6}{'환입 전':>10}{'환입액':>10}{'환입 후':>10}")
    for name in assets:
        print(f"    {name:<6}{assets[name]:>10.2f}{given[name]:>10.2f}{assets[name] + given[name]:>10.2f}")
    print(f"    {'영업권':<6}{impaired['영업권']:>10.2f}{0.0:>10.2f}{impaired['영업권']:>10.2f}")
    print(f"    손상차손환입(당기손익, 문단 119) {total:.2f}")
    print(f"    인식하지 못한 회복분 {left:.2f}")
    print(f"    환입 후 단위 장부금액 {unit_carrying + total:.2f} / 회수가능액 {recoverable:.2f}")
    print()


def main():
    print(f"환경: Python {platform.python_version()}")
    print("단위: 억원 / 가상 회사 사아화학")
    print()
    after = year1_impairment()
    impaired, never_impaired = year2_tracks(after)
    reversal("3", 500.0, impaired, never_impaired)
    reversal("4", 560.0, impaired, never_impaired)


if __name__ == "__main__":
    main()
