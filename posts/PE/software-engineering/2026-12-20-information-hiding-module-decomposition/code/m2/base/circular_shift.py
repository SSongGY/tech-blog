"""분할 2 · 순환 이동 모듈 — 숨기는 결정: 순환 이동을 저장하는가, 그때그때 계산하는가.

지금은 (줄 번호, 첫 단어 번호) 색인만 두고 단어는 줄 저장 모듈에서 꺼내 온다.
"""

_index = []
_store = None


def setup(mods):
    global _store
    _store = mods["line_storage"]
    for r in range(_store.lines()):
        for first in range(_store.words(r)):
            _index.append((r, first))


def count():
    return len(_index)


def words(i):
    return _store.words(_index[i][0])


def word(i, w):
    r, first = _index[i]
    return _store.word(r, (first + w) % _store.words(r))
