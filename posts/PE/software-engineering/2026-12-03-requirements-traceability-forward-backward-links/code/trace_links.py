"""추적 링크를 방향 그래프로 두고 세 가지를 계산한다.

  순방향 점검  요구사항에서 설계·코드·검증으로 내려가는 링크가 있는가
  역방향 점검  산출물에서 근거 요구사항으로 올라가는 링크가 있는가
  영향 분석    한 항목이 바뀌면 링크를 따라 닿는 항목은 무엇인가

ID 와 링크는 설명용으로 만든 가상 값이다.
"""
import platform

# 접두어가 산출물 종류를 정한다.
KINDS = {
    "SYS": "상위 요구사항",
    "SR": "SW 요구사항",
    "D": "설계 구성요소",
    "SRC": "소스 코드",
    "V": "검증",
    "HZ": "시스템 위험",
}

ITEMS = [
    "SYS-03", "SYS-04",
    "SR-010", "SR-011", "SR-012", "SR-015",
    "D-AUTH-01", "D-AUTH-02", "D-UI-07", "D-LOG-09",
    "SRC-login", "SRC-lockout", "SRC-theme", "SRC-auditlog",
    "V-ST-021", "V-UT-104", "V-ST-040",
    "HZ-02",
]

# (위쪽, 아래쪽). 링크 하나를 한 번만 적고 양방향으로 읽는다.
LINKS = [
    ("SYS-03", "SR-010"), ("SYS-03", "SR-011"), ("SYS-04", "SR-012"),
    ("SR-010", "D-AUTH-01"), ("SR-011", "D-AUTH-02"), ("SR-015", "D-UI-07"),
    ("D-AUTH-01", "SRC-login"), ("D-AUTH-02", "SRC-lockout"),
    ("D-UI-07", "SRC-theme"), ("D-LOG-09", "SRC-auditlog"),
    ("SR-010", "V-ST-021"), ("SR-010", "V-UT-104"), ("SR-015", "V-ST-040"),
    ("SR-010", "HZ-02"), ("SR-011", "HZ-02"),
]


def kind_of(item):
    return item.split("-")[0]


def children(item, kind=None):
    return [low for high, low in LINKS
            if high == item and (kind is None or kind_of(low) == kind)]


def parents(item, kind=None):
    return [high for high, low in LINKS
            if low == item and (kind is None or kind_of(high) == kind)]


def reachable(start, step):
    """step 으로 한 칸씩 가며 닿는 항목을 모은다. 넣은 순서를 지킨다."""
    found, queue = [], [start]
    while queue:
        for neighbor in step(queue.pop(0)):
            if neighbor not in found:
                found.append(neighbor)
                queue.append(neighbor)
    return found


def items_of(kind):
    return [item for item in ITEMS if kind_of(item) == kind]


def show_inventory():
    print("[추적 링크]")
    for kind, label in KINDS.items():
        print(f"  {label:<8} {', '.join(items_of(kind))}")
    print(f"  항목 {len(ITEMS)}개, 링크 {len(LINKS)}개")
    print()


def check_forward():
    print("[1] 순방향 점검 — SW 요구사항에서 아래로")
    print(f"  {'요구사항':<8} {'설계':<12} {'코드':<14} {'검증':<20} 판정")
    for requirement in items_of("SR"):
        designs = children(requirement, "D")
        sources = [src for design in designs for src in children(design, "SRC")]
        verifications = children(requirement, "V")
        if not designs:
            verdict = "미구현 (설계 링크 없음)"
        elif not verifications:
            verdict = "미검증 (검증 링크 없음)"
        else:
            verdict = "이어짐"
        print(f"  {requirement:<10} {', '.join(designs) or '-':<14}"
              f" {', '.join(sources) or '-':<16} {', '.join(verifications) or '-':<22} {verdict}")
    print()


def check_backward():
    print("[2] 역방향 점검 — 산출물에서 위로")
    rules = [("SR", "SYS", "부모 요구사항 없음"),
             ("D", "SR", "근거 요구사항 없음"),
             ("SRC", "D", "근거 설계 없음"),
             ("V", "SR", "근거 요구사항 없음")]
    orphan_count = 0
    for kind, parent_kind, message in rules:
        for item in items_of(kind):
            if not parents(item, parent_kind):
                orphan_count += 1
                print(f"  {item:<14} {message}")
    print(f"  부모가 없는 항목 {orphan_count}개")
    print()


def show_impact():
    print("[3] 영향 분석 — 링크를 따라 닿는 항목")
    changed = "SYS-03"
    print(f"  {changed} 변경 → 아래로 {len(reachable(changed, children))}개: "
          f"{', '.join(reachable(changed, children))}")
    failed = "V-UT-104"
    print(f"  {failed} 실패 → 위로 {len(reachable(failed, parents))}개: "
          f"{', '.join(reachable(failed, parents))}")
    hazard = "HZ-02"
    print(f"  {hazard} 재평가 → 위로 {len(reachable(hazard, parents))}개: "
          f"{', '.join(reachable(hazard, parents))}")
    isolated = "SRC-auditlog"
    print(f"  {isolated} 수정 → 위로 {len(reachable(isolated, parents))}개: "
          f"{', '.join(reachable(isolated, parents))}  (요구사항에 닿지 않는다)")


def main():
    print(f"Python {platform.python_version()}")
    print()
    show_inventory()
    check_forward()
    check_backward()
    show_impact()


if __name__ == "__main__":
    main()
