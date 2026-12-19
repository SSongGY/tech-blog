"""분할 1 · 정렬 모듈 — 변경 ④: 색인이 아니라 저장된 줄로 비교한다."""


def run(data, mods):
    data["sorted"] = sorted(data["shifts"], key=lambda s: s[1].lower())
