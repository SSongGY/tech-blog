"""RFC 3492 Punycode 를 직접 구현해 표준 라이브러리 코덱과 RFC 예시에 대조한다.

1) RFC 7.1 예시 문자열 — 직접 만든 인코더·디코더 vs 기대값 vs punycode 코덱
2) 한글 레이블 하나를 단계별로 — 삽입 위치·delta·가변 길이 정수·bias
3) 무작위 문자열 2,000개 — 직접 구현과 코덱이 같은지
4) 레이블 63 옥텟 제한 — 한글 몇 자까지 들어가는가
5) idna 코덱(IDNA 2003)이 퓨니코드 앞에서 하는 일 — 대소문자·ß·전각 문자
6) 잘못된 입력 — 디코더가 거부해야 하는 것
"""
import platform
import random
import sys

BASE = 36
T_MIN = 1
T_MAX = 26
SKEW = 38
DAMP = 700
INITIAL_BIAS = 72
INITIAL_N = 128
DELIMITER = "-"


def adapt(delta, num_points, first_time):
    """RFC 3492 6.1 — 다음 delta 의 크기를 예상해 bias 를 고친다."""
    delta = delta // DAMP if first_time else delta // 2
    delta += delta // num_points
    k = 0
    while delta > ((BASE - T_MIN) * T_MAX) // 2:
        delta //= BASE - T_MIN
        k += BASE
    return k + (((BASE - T_MIN + 1) * delta) // (delta + SKEW))


def digit_to_char(digit):
    # 0~25 는 a~z, 26~35 는 0~9 (RFC 3492 5)
    return chr(ord("a") + digit) if digit < 26 else chr(ord("0") + digit - 26)


def char_to_digit(ch):
    code = ord(ch)
    if 0x30 <= code <= 0x39:
        return code - 0x30 + 26
    if 0x41 <= code <= 0x5A:
        return code - 0x41
    if 0x61 <= code <= 0x7A:
        return code - 0x61
    raise ValueError(f"퓨니코드 숫자가 아니다: {ch!r}")


def threshold(k, bias):
    if k <= bias:
        return T_MIN
    if k >= bias + T_MAX:
        return T_MAX
    return k - bias


def encode_varint(q, bias, trace=None):
    """일반화된 가변 길이 정수 (RFC 3492 3.3) — 자리마다 문턱값 t 가 다르다."""
    out = []
    k = BASE
    while True:
        t = threshold(k, bias)
        if q < t:
            out.append(digit_to_char(q))
            if trace is not None:
                trace.append((t, q))
            return "".join(out)
        digit = t + (q - t) % (BASE - t)
        out.append(digit_to_char(digit))
        if trace is not None:
            trace.append((t, digit))
        q = (q - t) // (BASE - t)
        k += BASE


def encode(text, steps=None):
    code_points = [ord(c) for c in text]
    basic = [c for c in code_points if c < 0x80]
    output = "".join(chr(c) for c in basic)
    handled = len(basic)
    if handled:
        output += DELIMITER
    n, delta, bias = INITIAL_N, 0, INITIAL_BIAS
    first = True
    while handled < len(code_points):
        m = min(c for c in code_points if c >= n)
        delta += (m - n) * (handled + 1)
        n = m
        for c in code_points:
            if c < n:
                delta += 1
            elif c == n:
                trace = []
                chunk = encode_varint(delta, bias, trace)
                if steps is not None:
                    steps.append((chr(c), delta, bias, trace, chunk))
                output += chunk
                bias = adapt(delta, handled + 1, first)
                first = False
                delta = 0
                handled += 1
        delta += 1
        n += 1
    return output


def decode(text):
    pos = text.rfind(DELIMITER)
    if pos >= 0:
        output = [ord(c) for c in text[:pos]]
        rest = text[pos + 1:]
    else:
        output, rest = [], text
    if any(c >= 0x80 for c in output):
        raise ValueError("구분자 앞에 기본 코드 포인트가 아닌 문자가 있다")
    n, i, bias = INITIAL_N, 0, INITIAL_BIAS
    index = 0
    first = True
    while index < len(rest):
        old_i, weight, k = i, 1, BASE
        while True:
            if index >= len(rest):
                raise ValueError("가변 길이 정수가 중간에 끊겼다")
            digit = char_to_digit(rest[index])
            index += 1
            i += digit * weight
            t = threshold(k, bias)
            if digit < t:
                break
            weight *= BASE - t
            k += BASE
        bias = adapt(i - old_i, len(output) + 1, first)
        first = False
        n += i // (len(output) + 1)
        i %= len(output) + 1
        if n < 0x80:
            raise ValueError("기본 코드 포인트를 삽입하려 했다")
        output.insert(i, n)
        i += 1
    return "".join(chr(c) for c in output)


RFC_SAMPLES = [
    ("(A) Arabic (Egyptian)",
     "0644 064A 0647 0645 0627 0628 062A 0643 0644 0645 0648 0634 0639 0631 0628 064A 061F",
     "egbpdaj6bu4bxfgehfvwxn"),
    ("(B) Chinese (simplified)",
     "4ED6 4EEC 4E3A 4EC0 4E48 4E0D 8BF4 4E2D 6587",
     "ihqwcrb4cv8a8dqg056pqjye"),
    ("(H) Korean (Hangul syllables)",
     "C138 ACC4 C758 BAA8 B4E0 C0AC B78C B4E4 C774 D55C AD6D C5B4 B97C C774 D574 D55C B2E4 "
     "BA74 C5BC B9C8 B098 C88B C744 AE4C",
     "989aomsvi5e83db1d2a355cv1e0vak1dwrv93d5xbh15a0dt30a5jpsd879ccm6fea98c"),
    ("(S) -> $1.00 <-",
     "002D 003E 0020 0024 0031 002E 0030 0030 0020 003C 002D",
     "-> $1.00 <--"),
]


def main():
    print(f"Python {platform.python_version()} / {platform.system()} {platform.release()}")
    print(f"sys.maxunicode = {sys.maxunicode:#x}")

    print("\n[1] RFC 3492 7.1 예시 — 직접 구현 vs 기대값 vs 표준 라이브러리 punycode 코덱")
    for name, hex_points, expected in RFC_SAMPLES:
        text = "".join(chr(int(h, 16)) for h in hex_points.split())
        mine = encode(text)
        codec = text.encode("punycode").decode("ascii")
        back = decode(expected)
        print(f"    {name}")
        print(f"      입력 {len(text)}자 -> 출력 {len(mine)}자 {mine}")
        print(f"      기대값과 같음={mine == expected}  코덱과 같음={mine == codec}  "
              f"디코드 왕복={back == text}")

    label = "한국어"
    print(f"\n[2] '{label}' 를 단계별로 인코딩")
    print("    코드 포인트: " + " ".join(f"U+{ord(c):04X}" for c in label))
    steps = []
    result = encode(label, steps)
    print("    처리 순서는 코드 포인트가 작은 것부터다 (문자열 순서가 아니다)")
    for ch, delta, bias, trace, chunk in steps:
        digits = ", ".join(f"t={t}:{d}" for t, d in trace)
        print(f"    {ch} U+{ord(ch):04X}  delta={delta:>7,}  bias={bias:>3}  자리=[{digits}]  -> '{chunk}'")
    print(f"    결과: xn--{result}")
    print(f"    idna 코덱: {(label + '.kr').encode('idna')!r}")

    print("\n[3] 무작위 문자열 2,000개 — 직접 구현 vs punycode 코덱")
    rng = random.Random(3492)
    pools = [range(0x61, 0x7B), range(0xAC00, 0xD7A4), range(0x4E00, 0x9FA6),
             range(0x0400, 0x0450), range(0x1F600, 0x1F650)]
    mismatch = 0
    for _ in range(2000):
        length = rng.randint(1, 20)
        text = "".join(chr(rng.choice(rng.choice(pools))) for _ in range(length))
        mine = encode(text)
        if mine != text.encode("punycode").decode("ascii") or decode(mine) != text:
            mismatch += 1
    print(f"    불일치 {mismatch}건")

    print("\n[4] 레이블 63 옥텟 제한 — 'xn--' 포함 63자 안에 들어가는 최대 글자 수")
    hangul_sentence = "".join(chr(int(h, 16)) for h in RFC_SAMPLES[2][1].split())
    syllable_rng = random.Random(1)
    random_syllables = "".join(chr(syllable_rng.randrange(0xAC00, 0xD7A4)) for _ in range(80))
    cases = [
        ("RFC (H) 문장 앞부분", hangul_sentence * 2),
        ("'가' 반복", "가" * 80),
        ("무작위 한글 음절", random_syllables),
        ("영문 소문자", "a" * 80),
    ]
    for name, source in cases:
        best = 0
        for count in range(1, len(source) + 1):
            if len("xn--" + encode(source[:count])) <= 63:
                best = count
            else:
                break
        # 전부 ASCII 면 IDNA 는 xn-- 를 붙이지 않고 그대로 쓴다
        is_ascii = all(ord(c) < 0x80 for c in source[:best + 1])
        if is_ascii:
            best = 63
        encoded = source[:best] if is_ascii else "xn--" + encode(source[:best])
        print(f"    {name:<16} {best:>2}자 -> {len(encoded)}자  UTF-8 {len(source[:best].encode('utf-8'))}바이트")

    print("\n[5] idna 코덱(IDNA 2003 nameprep)이 퓨니코드 전에 바꾸는 것")
    for text in ["Bücher", "BÜCHER", "straße", "ＡＢＣ한국", "한국"]:
        raw = text.encode("punycode").decode("ascii")
        try:
            via_idna = text.encode("idna").decode("ascii")
        except UnicodeError as exc:
            via_idna = f"오류: {exc}"
        print(f"    {text!r:<12} punycode 코덱 '{raw}'  idna 코덱 '{via_idna}'")

    print("\n[6] 디코더에 넣은 이상한 입력 — 대문자, 끊긴 정수, 숫자가 아닌 문자")
    for bad in ["3E0BK47BR7K", "ihqwcrb4cv8a8dqg056pqjy", "a-#"]:
        try:
            print(f"    {bad!r}: 받아들임 -> {decode(bad)!r}")
        except ValueError as exc:
            print(f"    {bad!r}: 거부 — {exc}")
        try:
            print(f"      코덱: 받아들임 -> {bad.encode('ascii').decode('punycode')!r}")
        except (UnicodeError, ValueError) as exc:
            print(f"      코덱: 거부 — {type(exc).__name__}")


if __name__ == "__main__":
    main()
