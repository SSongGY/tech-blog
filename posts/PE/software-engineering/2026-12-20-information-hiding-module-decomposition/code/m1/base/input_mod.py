"""분할 1 · 입력 모듈 — 줄을 읽어 공유 배열에 담는다.

저장 형식(모든 줄을 한 문자열에 잇고 줄 시작 위치를 색인)은 이 모듈이 정하지만,
뒤의 모듈들이 그 배열을 직접 읽으므로 형식이 모두에게 드러난다.
"""


def run(text, data, mods):
    chunks = []
    line_start = []
    pos = 0
    for line in text.splitlines():
        line_start.append(pos)
        chunk = " ".join(line.split()) + "\n"
        chunks.append(chunk)
        pos += len(chunk)
    data["chars"] = "".join(chunks)
    data["line_start"] = line_start
