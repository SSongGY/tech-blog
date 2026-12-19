"""분할 2 · 정렬 모듈 — 숨기는 결정: 언제, 어떤 방법으로 정렬하는가.

밖에는 ith(i) — 알파벳순 i번째인 순환 이동의 번호 — 만 드러낸다.
지금은 setup 때 한 번에 다 정렬한다.
"""

_order = []


def _text(cs, i):
    return " ".join(cs.word(i, w) for w in range(cs.words(i))).lower()


def setup(mods):
    cs = mods["circular_shift"]
    _order.extend(sorted(range(cs.count()), key=lambda i: _text(cs, i)))


def ith(i):
    return _order[i]
