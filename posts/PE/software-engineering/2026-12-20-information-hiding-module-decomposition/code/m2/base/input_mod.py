"""분할 2 · 입력 모듈 — 숨기는 결정: 입력 형식. 줄 저장 모듈의 함수로만 저장한다."""


def run(text, mods):
    for line in text.splitlines():
        mods["line_storage"].add_line(line.split())
