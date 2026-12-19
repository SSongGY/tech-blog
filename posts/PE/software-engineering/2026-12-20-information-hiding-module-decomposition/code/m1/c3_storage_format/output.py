"""분할 1 · 출력 모듈 — 변경 ③: 단어 목록 형식을 읽도록 고친다."""


def run(data, mods):
    lines = data["lines"]
    result = []
    for line_no, word_no in data["sorted"]:
        words = lines[line_no]
        result.append(" ".join(words[word_no:] + words[:word_no]))
    return result
