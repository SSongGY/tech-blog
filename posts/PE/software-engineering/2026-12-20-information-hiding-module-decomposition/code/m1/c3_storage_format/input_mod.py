"""분할 1 · 입력 모듈 — 변경 ③: 한 문자열 대신 줄마다 단어 목록으로 저장한다."""


def run(text, data, mods):
    data["lines"] = [line.split() for line in text.splitlines()]
