"""분할 2 · 줄 저장 모듈 — 변경 ③: 한 문자열 대신 줄마다 단어 목록으로 저장한다.

함수 이름과 인자는 그대로라 다른 모듈은 이 변경을 모른다.
"""

_lines = []


def add_line(words):
    _lines.append(list(words))


def lines():
    return len(_lines)


def words(r):
    return len(_lines[r])


def word(r, w):
    return _lines[r][w]
