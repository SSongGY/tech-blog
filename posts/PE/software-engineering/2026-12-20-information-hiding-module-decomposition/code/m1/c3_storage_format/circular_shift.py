"""분할 1 · 순환 이동 모듈 — 변경 ③: 글자 위치 대신 (줄 번호, 단어 번호)로 색인한다."""


def run(data, mods):
    data["shifts"] = [
        (line_no, word_no)
        for line_no, words in enumerate(data["lines"])
        for word_no in range(len(words))
    ]
