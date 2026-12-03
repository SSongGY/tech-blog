"""유형자산 구성요소별 감가상각 — 나눠서 상각할 때와 통째로 상각할 때.

K-IFRS 제1016호 문단 43~47, 13·70(대체된 부분의 제거).

가상 회사 마바항공의 항공기 한 대(원가 1,000억원)를 두 방식으로 10년 동안 상각한다.
5년차 말에 좌석·객실 내장을, 10년차 말에 엔진과 좌석을 새것으로 바꾼다.
금액 단위는 억원, 상각은 모두 정액법·잔존가치 0이다.
"""


def f1(x: float) -> str:
    """소수 첫째 자리 문자열. 부동소수 잔차가 '-0.0'으로 찍히지 않게 0을 더한다."""
    return f"{round(x, 1) + 0.0:.1f}"


def print_table(title: str, header: list[str], rows: list[list[str]]) -> None:
    print(title)
    widths = [max(len(h), *(len(r[i]) for r in rows)) + 2 for i, h in enumerate(header)]
    print("".join(h.rjust(w) for h, w in zip(header, widths)))
    print("-" * sum(widths))
    for r in rows:
        print("".join(v.rjust(w) for v, w in zip(r, widths)))
    print()


# 구성요소: (이름, 원가, 내용연수). 엔진 두 기는 내용연수·상각방법이 같아 한 집단으로 묶는다(문단 45).
# 배선·전자장비 등 개별로 유의적이지 않은 부분은 '나머지'로 모아 근사 내용연수를 쓴다(문단 46).
COMPONENTS = [
    ("동체", 520.0, 25),
    ("엔진 2기 (한 집단)", 300.0, 10),
    ("좌석·객실 내장", 100.0, 5),
    ("나머지 부분", 80.0, 15),
]
WHOLE_LIFE = 25
SEAT_REPLACEMENT = 110.0     # 5년차 말, 10년차 말 좌석 교체 원가
ENGINE_REPLACEMENT = 330.0   # 10년차 말 엔진 교체 원가
YEARS = 10
WHOLE_LOSS_DETAIL: list[tuple[int, str, float, float]] = []


def component_method() -> tuple[list[tuple[float, float]], float]:
    """구성요소별. 좌석·엔진은 교체 시점에 이미 다 상각돼 제거손실이 없다."""
    parts = {name: {"cost": c, "life": life, "acc": 0.0} for name, c, life in COMPONENTS}
    yearly = []
    for year in range(1, YEARS + 1):
        dep = 0.0
        for p in parts.values():
            amount = min(p["cost"] / p["life"], p["cost"] - p["acc"])
            p["acc"] += amount
            dep += amount
        loss = 0.0
        replaced = []
        if year == 5:
            replaced = [("좌석·객실 내장", SEAT_REPLACEMENT)]
        if year == 10:
            replaced = [("엔진 2기 (한 집단)", ENGINE_REPLACEMENT), ("좌석·객실 내장", SEAT_REPLACEMENT)]
        for name, new_cost in replaced:
            p = parts[name]
            loss += p["cost"] - p["acc"]          # 대체된 부분의 장부금액 제거(문단 13·70)
            p["cost"], p["acc"] = new_cost, 0.0
        yearly.append((dep, loss))
    carrying = sum(p["cost"] - p["acc"] for p in parts.values())
    return yearly, carrying


def whole_method() -> tuple[list[tuple[float, float]], float]:
    """통째로 25년. 교체한 새 부분은 남은 내용연수에 걸쳐 상각하고,
    대체된 옛 부분은 원가에 25년 정액 상각을 적용해 장부금액을 구한 뒤 제거한다."""
    layers = [{"name": "최초 원가", "cost": 1000.0, "start": 0, "acc": 0.0}]
    # 옛 부분의 원가: 최초 배분값을 안다고 둔다
    embedded = {"좌석·객실 내장": [(100.0, 0)], "엔진 2기 (한 집단)": [(300.0, 0)]}
    yearly = []
    for year in range(1, YEARS + 1):
        dep = 0.0
        for layer in layers:
            remaining_life = WHOLE_LIFE - layer["start"]
            dep += layer["cost"] / remaining_life
            layer["acc"] += layer["cost"] / remaining_life
        loss = 0.0
        replaced = []
        if year == 5:
            replaced = [("좌석·객실 내장", SEAT_REPLACEMENT)]
        if year == 10:
            replaced = [("엔진 2기 (한 집단)", ENGINE_REPLACEMENT), ("좌석·객실 내장", SEAT_REPLACEMENT)]
        for name, new_cost in replaced:
            old_cost, start = embedded[name][-1]
            old_carrying = old_cost - old_cost / (WHOLE_LIFE - start) * (year - start)
            loss += old_carrying
            WHOLE_LOSS_DETAIL.append((year, name, old_cost, old_carrying))
            # 옛 부분이 속한 층에서 원가와 상각누계액을 함께 덜어 낸다
            for layer in layers:
                if layer["start"] == start:
                    layer["cost"] -= old_cost
                    layer["acc"] -= old_cost - old_carrying
                    break
            layers.append({"name": name, "cost": new_cost, "start": year, "acc": 0.0})
            embedded[name].append((new_cost, year))
        yearly.append((dep, loss))
    carrying = sum(layer["cost"] - layer["acc"] for layer in layers)
    return yearly, carrying


def main() -> None:
    total = sum(c for _, c, _ in COMPONENTS)
    rows = [[name, f1(c), str(life), f1(c / life), f"{c / total * 100:.0f}%"] for name, c, life in COMPONENTS]
    rows.append(["합계", f1(total), "-", f1(sum(c / life for _, c, life in COMPONENTS)), "100%"])
    rows.append(["(통째로 상각)", f1(total), str(WHOLE_LIFE), f1(total / WHOLE_LIFE), "-"])
    print_table("[1] 마바항공 항공기 원가 배분 (문단 44~46, 단위: 억원)",
                ["구성요소", "원가", "내용연수", "연 상각비", "원가 비중"], rows)

    comp, comp_carrying = component_method()
    whole, whole_carrying = whole_method()
    rows = []
    for year in range(YEARS):
        cd, cl = comp[year]
        wd, wl = whole[year]
        rows.append([f"{year + 1}년차", f1(wd), f1(wl), f1(wd + wl), f1(cd), f1(cl), f1(cd + cl),
                     f1((wd + wl) - (cd + cl))])
    print_table("[2] 연도별 비용 — 통째로 25년 대 구성요소별 (단위: 억원)",
                ["연도", "통째 상각", "통째 제거손실", "통째 합계", "구성 상각", "구성 제거손실", "구성 합계",
                 "차이(통째-구성)"], rows)

    print_table("[2-1] 통째로 상각한 쪽의 제거손실 내역 (문단 13·70, 단위: 억원)",
                ["연도", "대체된 부분", "옛 부분 원가", "제거한 장부금액"],
                [[f"{y}년차", n, f1(c), f1(l)] for y, n, c, l in WHOLE_LOSS_DETAIL])

    w9 = sum(d + l for d, l in whole[:9])
    c9 = sum(d + l for d, l in comp[:9])
    w10 = sum(d + l for d, l in whole)
    c10 = sum(d + l for d, l in comp)
    print_table("[3] 누적 비용과 10년차 말 장부금액 (단위: 억원)",
                ["항목", "통째로 25년", "구성요소별"],
                [["1~9년차 비용 누계", f1(w9), f1(c9)],
                 ["10년차 비용", f1(whole[9][0] + whole[9][1]), f1(comp[9][0] + comp[9][1])],
                 ["1~10년차 비용 누계", f1(w10), f1(c10)],
                 ["10년차 말 장부금액", f1(whole_carrying), f1(comp_carrying)],
                 ["교체 원가 합계", f1(SEAT_REPLACEMENT * 2 + ENGINE_REPLACEMENT),
                  f1(SEAT_REPLACEMENT * 2 + ENGINE_REPLACEMENT)]])
    print(f"  검산: 최초 원가 1000.0 + 교체 원가 {f1(SEAT_REPLACEMENT * 2 + ENGINE_REPLACEMENT)}"
          f" - 비용 누계 = 장부금액 → 통째 {f1(1000 + 550 - w10)}, 구성 {f1(1000 + 550 - c10)}")


if __name__ == "__main__":
    main()
