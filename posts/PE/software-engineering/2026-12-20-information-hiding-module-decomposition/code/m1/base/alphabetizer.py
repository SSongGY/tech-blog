"""분할 1 · 정렬 모듈 — 순환 이동 색인을 알파벳순으로 다시 늘어놓는다.

비교하려면 이동된 줄의 글자를 읽어야 하므로 입력 모듈의 저장 형식과
순환 이동 모듈의 색인 형식을 둘 다 안다.
"""


def _shift_text(chars, starts, line_no, pos):
    start = starts[line_no]
    end = chars.index("\n", start)
    if pos == start:
        return chars[start:end]
    return chars[pos:end] + " " + chars[start:pos - 1]


def run(data, mods):
    chars, starts = data["chars"], data["line_start"]
    data["sorted"] = sorted(
        data["shifts"],
        key=lambda s: _shift_text(chars, starts, *s).lower(),
    )
