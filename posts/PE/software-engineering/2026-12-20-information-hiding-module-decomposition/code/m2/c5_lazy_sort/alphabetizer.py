"""분할 2 · 정렬 모듈 — 변경 ⑤: 한 번에 다 정렬하지 않고 i번째가 필요할 때까지만 꺼낸다.

ith(i)의 뜻이 그대로라 출력 모듈은 바뀌지 않는다.
"""

import heapq

_heap = []
_taken = []


def _text(cs, i):
    return " ".join(cs.word(i, w) for w in range(cs.words(i))).lower()


def setup(mods):
    cs = mods["circular_shift"]
    _heap.extend((_text(cs, i), i) for i in range(cs.count()))
    heapq.heapify(_heap)


def ith(i):
    while len(_taken) <= i:
        _taken.append(heapq.heappop(_heap)[1])
    return _taken[i]
