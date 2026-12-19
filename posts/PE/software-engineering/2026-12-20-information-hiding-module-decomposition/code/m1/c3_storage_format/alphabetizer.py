"""분할 1 · 정렬 모듈 — 변경 ③: 단어 목록 형식을 읽도록 고친다."""


def _shift_text(lines, line_no, word_no):
    words = lines[line_no]
    return " ".join(words[word_no:] + words[:word_no])


def run(data, mods):
    lines = data["lines"]
    data["sorted"] = sorted(
        data["shifts"],
        key=lambda s: _shift_text(lines, *s).lower(),
    )
