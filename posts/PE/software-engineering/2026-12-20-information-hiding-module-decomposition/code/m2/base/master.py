"""분할 2 · 주 제어 모듈 — 각 모듈을 준비시키고 출력을 받는다."""


def run(text, mods):
    mods["input_mod"].run(text, mods)
    mods["circular_shift"].setup(mods)
    mods["alphabetizer"].setup(mods)
    return mods["output"].run(mods)
