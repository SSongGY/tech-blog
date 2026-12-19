"""분할 2 · 출력 모듈 — 숨기는 결정: 출력 형식. ith와 순환 이동 함수만 부른다."""


def run(mods):
    cs, alph = mods["circular_shift"], mods["alphabetizer"]
    result = []
    for i in range(cs.count()):
        k = alph.ith(i)
        result.append(" ".join(cs.word(k, w) for w in range(cs.words(k))))
    return result
