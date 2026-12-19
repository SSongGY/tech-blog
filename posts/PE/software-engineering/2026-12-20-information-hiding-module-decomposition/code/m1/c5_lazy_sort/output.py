"""분할 1 · 출력 모듈 — 변경 ⑤: 정렬된 배열 대신 ith(i)를 불러 하나씩 받는다."""


def run(data, mods):
    chars, starts = data["chars"], data["line_start"]
    result = []
    for i in range(len(data["shifts"])):
        line_no, pos = data["ith"](i)
        start = starts[line_no]
        end = chars.index("\n", start)
        if pos == start:
            result.append(chars[start:end])
        else:
            result.append(chars[pos:end] + " " + chars[start:pos - 1])
    return result
