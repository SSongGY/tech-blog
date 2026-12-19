"""분할 1 · 주 제어 모듈 — 처리 단계를 차례로 부른다."""


def run(text, mods):
    data = {}
    mods["input_mod"].run(text, data, mods)
    mods["circular_shift"].run(data, mods)
    mods["alphabetizer"].run(data, mods)
    return mods["output"].run(data, mods)
