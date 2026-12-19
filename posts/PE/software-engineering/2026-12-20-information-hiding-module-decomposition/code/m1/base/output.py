"""분할 1 · 출력 모듈 — 정렬된 색인을 따라 이동된 줄을 찍는다.

정렬 모듈의 결과 배열과 입력 모듈의 글자 배열을 함께 읽는다.
"""


def run(data, mods):
    chars, starts = data["chars"], data["line_start"]
    result = []
    for line_no, pos in data["sorted"]:
        start = starts[line_no]
        end = chars.index("\n", start)
        if pos == start:
            result.append(chars[start:end])
        else:
            result.append(chars[pos:end] + " " + chars[start:pos - 1])
    return result
