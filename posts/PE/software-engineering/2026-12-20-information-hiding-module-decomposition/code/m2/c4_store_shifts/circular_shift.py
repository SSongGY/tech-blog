"""분할 2 · 순환 이동 모듈 — 변경 ④: 색인 대신 이동된 단어 목록 자체를 저장한다."""

_shifts = []


def setup(mods):
    store = mods["line_storage"]
    for r in range(store.lines()):
        line = [store.word(r, w) for w in range(store.words(r))]
        for first in range(len(line)):
            _shifts.append(line[first:] + line[:first])


def count():
    return len(_shifts)


def words(i):
    return len(_shifts[i])


def word(i, w):
    return _shifts[i][w]
