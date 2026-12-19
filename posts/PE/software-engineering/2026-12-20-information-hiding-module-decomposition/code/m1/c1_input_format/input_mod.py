"""분할 1 · 입력 모듈 — 변경 ①: 줄 구분을 줄바꿈 대신 세미콜론으로 받는다."""


def run(text, data, mods):
    chunks = []
    line_start = []
    pos = 0
    for line in text.split(";"):
        if not line.strip():
            continue
        line_start.append(pos)
        chunk = " ".join(line.split()) + "\n"
        chunks.append(chunk)
        pos += len(chunk)
    data["chars"] = "".join(chunks)
    data["line_start"] = line_start
