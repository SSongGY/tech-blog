"""분할 1 · 정렬 모듈 — 변경 ⑤: 한 번에 다 정렬하지 않고 i번째가 필요할 때까지만 꺼낸다.

결과가 '정렬된 배열'에서 'i번째를 돌려주는 함수'로 바뀌므로
그 배열을 읽던 출력 모듈도 바뀌어야 한다.
"""

import heapq


def _shift_text(chars, starts, line_no, pos):
    start = starts[line_no]
    end = chars.index("\n", start)
    if pos == start:
        return chars[start:end]
    return chars[pos:end] + " " + chars[start:pos - 1]


def run(data, mods):
    chars, starts = data["chars"], data["line_start"]
    heap = [(_shift_text(chars, starts, *s).lower(), s) for s in data["shifts"]]
    heapq.heapify(heap)
    taken = []

    def ith(i):
        while len(taken) <= i:
            taken.append(heapq.heappop(heap)[1])
        return taken[i]

    data["ith"] = ith
