"""분할 1 · 순환 이동 모듈 — 변경 ④: 색인 대신 이동된 줄 자체를 저장한다."""


def run(data, mods):
    chars, starts = data["chars"], data["line_start"]
    shifts = []
    for line_no, start in enumerate(starts):
        words = chars[start:chars.index("\n", start)].split(" ")
        for word_no in range(len(words)):
            shifts.append((line_no, " ".join(words[word_no:] + words[:word_no])))
    data["shifts"] = shifts
