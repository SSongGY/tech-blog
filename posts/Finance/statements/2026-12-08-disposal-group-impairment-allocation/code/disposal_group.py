"""처분자산집단의 손상차손과 환입을 자산별로 배분한다.

기업회계기준서 제1105호는 처분자산집단 전체를 장부금액과 순공정가치(공정가치에서
처분부대원가를 뺀 금액) 중 작은 금액으로 잰다(문단 4·15). 집단 안에서 이 기준서의
측정 규정이 적용되지 않는 자산·부채는 해당 기준서대로 먼저 잰다(문단 18·19).
집단의 손상차손과 환입은 제1036호 문단 104⑴⑵·122의 순서로, 이 기준서 측정 규정이
적용되는 비유동자산에만 배분한다(문단 23).
"""

# 단위: 억원. in_scope=True 는 제1105호 측정 규정이 적용되는 비유동자산이다.
ASSETS = [
    {"name": "영업권", "carrying": 30.0, "in_scope": True, "goodwill": True},
    {"name": "설비", "carrying": 400.0, "in_scope": True, "goodwill": False},
    {"name": "건물", "carrying": 200.0, "in_scope": True, "goodwill": False},
    {"name": "재고자산", "carrying": 100.0, "in_scope": False, "goodwill": False},  # 제1002호
    {"name": "매출채권", "carrying": 70.0, "in_scope": False, "goodwill": False},  # 제1109호 (문단 5⑶)
]
LIABILITY = 150.0  # 집단과 함께 이전되는 차입금

# 연도별 사건 — 재고 순실현가능가치, 집단의 순공정가치
INVENTORY_NRV = {1: 90.0, 2: 85.0, 3: 85.0}
GROUP_NET_FAIR = {1: 540.0, 2: 520.0, 3: 550.0}


def row(cells: list[str], widths: list[int]) -> str:
    return "".join(cell.rjust(w) for cell, w in zip(cells, widths))


def group_carrying(assets: list[dict]) -> float:
    return sum(a["carrying"] for a in assets) - LIABILITY


def remeasure_other_standards(assets: list[dict], year: int) -> float:
    """문단 18·19 — 범위 밖 자산을 자기 기준서로 먼저 잰다. 재고는 저가법만 반영한다."""
    inv = next(a for a in assets if a["name"] == "재고자산")
    write_down = max(0.0, inv["carrying"] - INVENTORY_NRV[year])
    inv["carrying"] -= write_down
    return write_down


def allocate_loss(assets: list[dict], loss: float) -> dict[str, float]:
    """제1036호 문단 104⑴ 영업권 먼저, ⑵ 나머지는 장부금액 비례. 범위 밖 자산은 제외한다."""
    share: dict[str, float] = {}
    goodwill = next(a for a in assets if a["goodwill"])
    to_goodwill = min(loss, goodwill["carrying"])
    goodwill["carrying"] -= to_goodwill
    share["영업권"] = to_goodwill
    rest = loss - to_goodwill
    others = [a for a in assets if a["in_scope"] and not a["goodwill"]]
    base = sum(a["carrying"] for a in others)
    for a in others:
        part = rest * a["carrying"] / base
        a["carrying"] -= part
        share[a["name"]] = part
    return share


def allocate_reversal(assets: list[dict], gain: float) -> dict[str, float]:
    """제1036호 문단 122 — 영업권을 뺀 자산에 장부금액 비례로 배분한다 (영업권은 환입하지 않는다, 124)."""
    share: dict[str, float] = {"영업권": 0.0}
    others = [a for a in assets if a["in_scope"] and not a["goodwill"]]
    base = sum(a["carrying"] for a in others)
    for a in others:
        part = gain * a["carrying"] / base
        a["carrying"] += part
        share[a["name"]] = part
    return share


def print_assets(title: str, assets: list[dict], moves: dict[str, float] | None = None) -> None:
    print(title)
    w = [10, 14, 12, 12]
    print(row(["자산", "제1105호 측정", "배분액", "장부금액"], w))
    print("-" * sum(w))
    for a in assets:
        moved = (moves or {}).get(a["name"], 0.0)
        scope = "대상" if a["in_scope"] else "밖"
        print(row([a["name"], scope, f"{moved:.1f}", f"{a['carrying']:.1f}"], w))
    print(row(["부채", "밖", "0.0", f"{-LIABILITY:.1f}"], w))
    print(row(["집단 순액", "", "", f"{group_carrying(assets):.1f}"], w))
    print()


def naive_pro_rata(loss: float) -> None:
    """틀린 배분 — 범위 밖 자산까지 장부금액 비례로 깎으면 어떻게 되는가."""
    snapshot = [dict(a) for a in ASSETS]
    snapshot[3]["carrying"] = INVENTORY_NRV[1]
    base = sum(a["carrying"] for a in snapshot)
    print("[참고] 집단의 모든 자산에 장부금액 비례로 나눈 경우 — 기준서의 방법이 아니다 (단위: 억원)")
    w = [10, 12, 12]
    print(row(["자산", "배분액", "장부금액"], w))
    print("-" * sum(w))
    for a in snapshot:
        part = loss * a["carrying"] / base
        print(row([a["name"], f"{part:.1f}", f"{a['carrying'] - part:.1f}"], w))
    print(f"  재고자산이 순실현가능가치 {INVENTORY_NRV[1]:.1f} 아래로, 매출채권이 제1109호 측정치 아래로 내려간다.")
    print()


def main() -> None:
    assets = [dict(a) for a in ASSETS]
    print("가상 회사 아자물산 — 한 사업부를 처분자산집단으로 묶어 1년 말에 매각예정으로 분류")
    print()
    print_assets("[0] 분류 직전 장부금액 (단위: 억원)", assets)

    # 1년 말 — 최초 분류
    wd = remeasure_other_standards(assets, 1)
    print(f"[1-1] 분류 직전 재측정 (문단 18): 재고자산 저가법 평가손실 {wd:.1f} — 제1002호로 인식")
    carrying = group_carrying(assets)
    net_fair = GROUP_NET_FAIR[1]
    loss = max(0.0, carrying - net_fair)
    print(f"[1-2] 집단 장부금액 {carrying:.1f} 대 순공정가치 {net_fair:.1f} → 손상차손 {loss:.1f} (문단 15·20)")
    print()
    moves = allocate_loss(assets, loss)
    print_assets("[1-3] 손상차손 배분 — 영업권 먼저, 나머지는 설비·건물에 장부금액 비례 (문단 23)", assets, moves)
    cumulative = loss
    naive_pro_rata(loss)

    # 2년 말 — 순공정가치 추가 하락
    wd = remeasure_other_standards(assets, 2)
    carrying = group_carrying(assets)
    net_fair = GROUP_NET_FAIR[2]
    loss = max(0.0, carrying - net_fair)
    print(f"[2-1] 2년 말 재측정 순서 (문단 19): 재고자산 평가손실 {wd:.1f} (제1002호) → 집단 장부금액 {carrying:.1f}")
    print(f"[2-2] 순공정가치 {net_fair:.1f} → 제1105호 손상차손 {loss:.1f} (문단 20, 제1002호 몫 {wd:.1f} 은 제외)")
    print(f"      집단 장부금액 감소 합계 {wd + loss:.1f} = 제1002호 {wd:.1f} + 제1105호 {loss:.1f}")
    print()
    moves = allocate_loss(assets, loss)
    print_assets("[2-3] 손상차손 배분 — 영업권은 이미 0이므로 설비·건물에만 (단위: 억원)", assets, moves)
    cumulative += loss

    # 3년 말 — 순공정가치 회복
    wd = remeasure_other_standards(assets, 3)
    carrying = group_carrying(assets)
    net_fair = GROUP_NET_FAIR[3]
    increase = net_fair - GROUP_NET_FAIR[2]
    gain = min(max(0.0, net_fair - carrying), increase, cumulative)
    print(f"[3-1] 3년 말: 재고자산 변동 {wd:.1f}, 집단 장부금액 {carrying:.1f}, 순공정가치 {net_fair:.1f}")
    print(f"[3-2] 환입 = min(순공정가치 증가 {increase:.1f}, 손상차손누계액 {cumulative:.1f}) = {gain:.1f} (문단 22)")
    print()
    moves = allocate_reversal(assets, gain)
    print_assets("[3-3] 환입 배분 — 영업권 제외, 설비·건물에 장부금액 비례 (단위: 억원)", assets, moves)
    print(f"  영업권 손상차손 {ASSETS[0]['carrying']:.1f} 은 되돌아오지 않았다.")


if __name__ == "__main__":
    main()
