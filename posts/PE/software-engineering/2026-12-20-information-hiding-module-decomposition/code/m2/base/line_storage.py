"""분할 2 · 줄 저장 모듈 — 숨기는 결정: 줄을 어떤 형식으로 저장하는가.

밖에는 '몇 번째 줄의 몇 번째 단어' 단위의 함수만 드러낸다.
지금은 모든 줄을 한 문자열에 잇고 줄 시작 위치를 따로 둔다.
"""

_chars = ""
_line_start = []


def add_line(words):
    global _chars
    _line_start.append(len(_chars))
    _chars += " ".join(words) + "\n"


def lines():
    return len(_line_start)


def _words_of(r):
    start = _line_start[r]
    return _chars[start:_chars.index("\n", start)].split(" ")


def words(r):
    return len(_words_of(r))


def word(r, w):
    return _words_of(r)[w]
