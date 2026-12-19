"""분할 1 · 순환 이동 모듈 — 각 순환 이동이 시작하는 글자 위치를 색인한다.

입력 모듈의 배열을 직접 읽는다. 결과는 (원래 줄 번호, 시작 글자 위치) 쌍의 배열이다.
"""


def run(data, mods):
    chars, starts = data["chars"], data["line_start"]
    shifts = []
    for line_no, start in enumerate(starts):
        end = chars.index("\n", start)
        for pos in range(start, end):
            if pos == start or chars[pos - 1] == " ":
                shifts.append((line_no, pos))
    data["shifts"] = shifts
