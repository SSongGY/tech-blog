"""가비지 컬렉션 4가지 방식을 같은 객체 그래프에 돌려 비교한다.

[1]~[2]는 CPython의 실제 동작(참조 계수와 순환 수집기)을 확인하고,
[3]~[5]는 작은 가상 힙에서 마크 앤 스윕·복사·세대별 수집이 하는 일을 센다.
"""

import gc
import platform
import weakref


class Node:
    def __init__(self, name):
        self.name = name
        self.ref = None


print(f"Python {platform.python_version()}  gc.get_threshold() = {gc.get_threshold()}")
print()

# ---------------------------------------------------------------- [1]
print("[1] 참조 계수 — 마지막 참조가 사라지는 순간 회수")
freed = []
a = Node("a")
watch = weakref.ref(a, lambda _: freed.append("a"))
del a
print(f"  del 직후 회수 여부: {watch() is None}, 콜백 기록: {freed}")
print()

# ---------------------------------------------------------------- [2]
print("[2] 순환 참조 — 참조 계수만으로는 회수되지 않는다")
gc.disable()  # 자동 수집이 끼어들면 참조 계수만의 결과를 볼 수 없다
x, y = Node("x"), Node("y")
x.ref, y.ref = y, x
watch_x = weakref.ref(x)
del x, y
print(f"  del 직후 x 회수 여부: {watch_x() is None}  (서로를 가리켜 계수가 1로 남는다)")
found = gc.collect()
print(f"  gc.collect() 가 찾은 도달 불가 객체 수: {found}, x 회수 여부: {watch_x() is None}")
gc.enable()
print()


# ---------------------------------------------------------------- 가상 힙
# 객체 = (이름, 크기, 가리키는 객체들). 힙은 할당 순서대로 연속 배치한다.
HEAP_SIZE = 16
# 죽은 객체(D, E, F)를 산 객체 사이사이에 둬서 스윕 뒤 구멍이 흩어지게 한다.
OBJECTS = {
    "A": (2, ["B"]),
    "D": (2, []),          # 아무도 안 가리킨다
    "B": (1, ["C"]),
    "E": (2, ["F"]),
    "C": (2, []),
    "F": (2, ["E"]),       # E <-> F 순환, 루트에서 못 닿는다
    "G": (2, []),
}
ROOTS = ["A", "G"]


def layout(order):
    address, placed = 0, {}
    for name in order:
        placed[name] = address
        address += OBJECTS[name][0]
    return placed


def draw(placed):
    cells = ["."] * HEAP_SIZE
    for name, address in placed.items():
        for offset in range(OBJECTS[name][0]):
            cells[address + offset] = name
    return "".join(cells)


def free_holes(placed):
    used = draw(placed)
    holes, run = [], 0
    for cell in used:
        if cell == ".":
            run += 1
        elif run:
            holes.append(run)
            run = 0
    if run:
        holes.append(run)
    return holes


def refcount_survivors():
    counts = {name: 0 for name in OBJECTS}
    for name in ROOTS:
        counts[name] += 1
    for _, (_, refs) in OBJECTS.items():
        for target in refs:
            counts[target] += 1
    return {name for name, count in counts.items() if count > 0}


def mark(roots):
    marked, stack, visits = set(), list(roots), 0
    while stack:
        name = stack.pop()
        visits += 1
        if name in marked:
            continue
        marked.add(name)
        stack.extend(OBJECTS[name][1])
    return marked, visits


def cheney_copy(roots):
    # 너비 우선으로 to-space 에 차례로 복사한다. scan 포인터가 free 포인터를 따라잡으면 끝.
    to_space, copied = [], set()
    for name in roots:
        if name not in copied:
            copied.add(name)
            to_space.append(name)
    scan = 0
    while scan < len(to_space):
        for target in OBJECTS[to_space[scan]][1]:
            if target not in copied:
                copied.add(target)
                to_space.append(target)
        scan += 1
    return to_space


before = layout(OBJECTS)
print("[3] 같은 힙에 세 방식을 적용 (힙 16칸, 루트 = A, G)")
print(f"  수집 전            {draw(before)}")

survivors = refcount_survivors()
print(f"  참조 계수          {draw({n: before[n] for n in survivors})}"
      f"   남은 객체 {sorted(survivors)}  <- E·F 순환이 남는다")

marked, visits = mark(ROOTS)
after_sweep = {n: before[n] for n in marked}
holes = free_holes(after_sweep)
print(f"  마크 앤 스윕       {draw(after_sweep)}"
      f"   표시 {len(marked)}개, 스윕이 훑은 객체 {len(OBJECTS)}개, 빈 구멍 {holes}")

to_space = cheney_copy(ROOTS)
after_copy = layout(to_space)
print(f"  복사 (Cheney)      {draw(after_copy)}"
      f"   복사 {len(to_space)}개 = 살아 있는 것만, 빈 공간 {free_holes(after_copy)}")
print()

print("[4] 크기 4짜리 객체 할당")
print(f"  마크 앤 스윕: 빈 칸 합 {sum(holes)}, 가장 큰 구멍 {max(holes)} -> "
      f"{'성공' if max(holes) >= 4 else '실패 (단편화)'}")
copy_free = free_holes(after_copy)
print(f"  복사       : 빈 칸 합 {sum(copy_free)}, 가장 큰 구멍 {max(copy_free)} -> "
      f"{'성공' if max(copy_free) >= 4 else '실패'}")
print()

# ---------------------------------------------------------------- [5]
print("[5] 세대별 수집 — 매 주기 100개 할당, 그중 5개만 오래 산다, 20주기")
ROUNDS, PER_ROUND, LONG_LIVED = 20, 100, 5
old_generation = 0
full_scanned = minor_scanned = 0
for _ in range(ROUNDS):
    # 전체 수집: 매번 오래된 객체까지 전부 훑는다
    full_scanned += old_generation + PER_ROUND
    # 세대별: 젊은 세대(이번 주기 할당분)만 훑고 살아남은 것은 승격한다
    minor_scanned += PER_ROUND
    old_generation += LONG_LIVED
print(f"  매번 전체 힙 수집 : 훑은 객체 {full_scanned}")
print(f"  젊은 세대만 수집  : 훑은 객체 {minor_scanned}   (오래된 세대 {old_generation}개는 건드리지 않음)")
print("  -> 대부분이 일찍 죽는다는 가정이 맞으면 이 차이가 이득이다. 오래된 세대가 젊은 객체를")
print("     가리키는 경우는 따로 기록해 루트에 더해야 한다 (기억 집합).")
