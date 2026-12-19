"""분할 2 · 입력 모듈 — 변경 ①: 줄 구분을 줄바꿈 대신 세미콜론으로 받는다."""


def run(text, mods):
    for line in text.split(";"):
        if line.strip():
            mods["line_storage"].add_line(line.split())
