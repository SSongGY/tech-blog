"""Luhn·ISBN-13·ISSN 검사 숫자가 어떤 입력 오류를 놓치는지 실제로 오류를 만들어 센다."""
import platform
import random
from collections import Counter

SEED = 20261220
BASE_COUNT = 500  # 방식마다 만들어 볼 정상 번호 수


# ---------- 세 가지 방식 ----------

def luhn_is_valid(code: str) -> bool:
    total = 0
    # 오른쪽 끝(검사 숫자)부터 세어 두 번째 자리마다 두 배로 바꾼다
    for index, char in enumerate(reversed(code)):
        digit = int(char)
        if index % 2 == 1:
            digit *= 2
            if digit > 9:
                digit -= 9  # 두 자리 수의 각 자리 합과 같다 (12 -> 1+2)
        total += digit
    return total % 10 == 0


def luhn_check_digit(body: str) -> str:
    for candidate in "0123456789":
        if luhn_is_valid(body + candidate):
            return candidate
    raise ValueError(body)


def isbn13_is_valid(code: str) -> bool:
    weights = [1, 3] * 6 + [1]
    return sum(int(c) * w for c, w in zip(code, weights)) % 10 == 0


def isbn13_check_digit(body: str) -> str:
    weighted = sum(int(c) * w for c, w in zip(body, [1, 3] * 6))
    return str((10 - weighted % 10) % 10)


def issn_value(char: str) -> int | None:
    if char.isdigit():
        return int(char)
    return 10 if char == "X" else None


def issn_is_valid(code: str) -> bool:
    values = [issn_value(c) for c in code]
    # X 는 검사 숫자 자리에만 올 수 있다
    if None in values or 10 in values[:7]:
        return False
    weights = [8, 7, 6, 5, 4, 3, 2, 1]
    return sum(v * w for v, w in zip(values, weights)) % 11 == 0


def issn_check_digit(body: str) -> str:
    weighted = sum(int(c) * w for c, w in zip(body, [8, 7, 6, 5, 4, 3, 2]))
    check = (11 - weighted % 11) % 11
    return "X" if check == 10 else str(check)


SCHEMES = {
    "Luhn (16자리)": (16, luhn_check_digit, luhn_is_valid),
    "ISBN-13": (13, isbn13_check_digit, isbn13_is_valid),
    "ISSN (8자리)": (8, issn_check_digit, issn_is_valid),
}


# ---------- 오류 만들기 ----------

def single_errors(code: str):
    for pos, original in enumerate(code):
        for replacement in "0123456789":
            if replacement != original:
                yield code[:pos] + replacement + code[pos + 1:], (original, replacement)


def adjacent_transpositions(code: str):
    for pos in range(len(code) - 1):
        a, b = code[pos], code[pos + 1]
        if a != b:
            yield code[:pos] + b + a + code[pos + 2:], (a + b)


def jump_transpositions(code: str):
    # abc -> cba : 가운데를 두고 양 끝이 자리를 바꾼다
    for pos in range(len(code) - 2):
        a, c = code[pos], code[pos + 2]
        if a != c:
            yield code[:pos] + c + code[pos + 1] + a + code[pos + 3:], (a + "_" + c)


def twin_errors(code: str):
    # aa -> bb : 같은 숫자 두 개를 다른 같은 숫자 두 개로 잘못 친다
    for pos in range(len(code) - 1):
        a = code[pos]
        if a == code[pos + 1] and a.isdigit():
            for b in "0123456789":
                if b != a:
                    yield code[:pos] + b + b + code[pos + 2:], (a + a + "->" + b + b)


ERROR_KINDS = {
    "한 자리 오류": single_errors,
    "인접 전치 ab->ba": adjacent_transpositions,
    "건너뛴 전치 abc->cba": jump_transpositions,
    "쌍둥이 오류 aa->bb": twin_errors,
}


def make_bases(length: int, check_digit, rng: random.Random) -> list[str]:
    bases = []
    for _ in range(BASE_COUNT):
        body = "".join(rng.choice("0123456789") for _ in range(length - 1))
        # 쌍둥이 오류를 만들 자리가 늘 있도록 앞 두 자리를 같게 둔다
        body = body[0] + body[0] + body[2:]
        bases.append(body + check_digit(body))
    return bases


def main() -> None:
    print(f"Python {platform.python_version()} / 시드 {SEED} / 방식마다 정상 번호 {BASE_COUNT}개")

    print("\n== 출처의 예제로 구현 검산 ==")
    print("Luhn 특허 예: 4872148 + 검사 숫자 ->", luhn_check_digit("4872148"),
          "/ 48721484 유효?", luhn_is_valid("48721484"))
    print("ISBN 매뉴얼 예: 978929505512 + ? ->", isbn13_check_digit("978929505512"),
          "/ 가중합", sum(int(c) * w for c, w in zip("978929505512", [1, 3] * 6)))
    print("ISSN 예: 0317847 + ? ->", issn_check_digit("0317847"),
          "/ 가중합", sum(int(c) * w for c, w in zip("0317847", [8, 7, 6, 5, 4, 3, 2])))

    print("\n== Luhn 두 배 자리의 치환표 (d -> 2d 의 각 자리 합) ==")
    print("  " + "  ".join(f"{d}->{(2 * d) - 9 if 2 * d > 9 else 2 * d}" for d in range(10)))

    rng = random.Random(SEED)
    for name, (length, check_digit, is_valid) in SCHEMES.items():
        bases = make_bases(length, check_digit, rng)
        assert all(is_valid(b) for b in bases)
        print(f"\n== {name} ==")
        for kind, generator in ERROR_KINDS.items():
            total = missed = 0
            missed_patterns: Counter[str] = Counter()
            for base in bases:
                for wrong, pattern in generator(base):
                    total += 1
                    if is_valid(wrong):
                        missed += 1
                        missed_patterns["".join(pattern) if isinstance(pattern, tuple) else pattern] += 1
            rate = 100 * missed / total
            print(f"  {kind:<20} 만든 오류 {total:>7,}  놓침 {missed:>6,}  ({rate:5.2f}%)")
            if missed_patterns:
                shown = sorted(missed_patterns)[:12]
                more = len(missed_patterns) - len(shown)
                print(f"    놓친 꼴 {len(missed_patterns)}종: {' '.join(shown)}" + (f" 외 {more}종" if more else ""))

    print("\n== ISSN 에서 검사 숫자가 X 인 비율 ==")
    xs = sum(issn_check_digit("".join(rng.choice("0123456789") for _ in range(7))) == "X"
             for _ in range(110_000))
    print(f"  무작위 본문 110,000개 중 {xs:,}개 ({100 * xs / 110_000:.2f}%)")


if __name__ == "__main__":
    main()
