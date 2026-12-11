"""UTF-8 디코더가 거르는 바이트열을 파이썬 3.13 과 SQLite 3.49 로 실측한다.

1) 경계 코드 포인트의 인코딩 — RFC 3629 표의 행이 바뀌는 자리
2) strict 디코딩: 과잉 길이·서로게이트·범위 초과·잘림·홀로 선 후속 바이트의 오류 메시지
3) 비트 모양만 보는 디코더(검사 없음)가 같은 바이트를 무엇으로 읽는가
4) RFC 3629 보안 절의 경로 예시 — 바이트 필터를 통과한 '2F C0 AE 2E 2F'
5) errors='replace' 가 넣는 U+FFFD 개수를 유니코드 표준 표 3-8~3-11 과 맞춰 본다
6) 다른 오류 처리기 — ignore, surrogatepass, surrogateescape 왕복
7) SQLite 에 잘못된 UTF-8 을 TEXT 로 넣으면
"""
import codecs
import sqlite3
import sys

BOUNDARY_CODE_POINTS = [0x7F, 0x80, 0x7FF, 0x800, 0xFFFF, 0x10000, 0x10FFFF]

INVALID_SAMPLES = [
    # (설명, 바이트)
    ("과잉 길이 2바이트 NUL", "C0 80"),
    ("과잉 길이 2바이트 '/'", "C0 AF"),
    ("과잉 길이 3바이트 '/'", "E0 80 AF"),
    ("과잉 길이 4바이트 '/'", "F0 80 80 AF"),
    ("서로게이트 U+D800", "ED A0 80"),
    ("서로게이트 U+DFFF", "ED BF BF"),
    ("범위 초과 U+110000", "F4 90 80 80"),
    ("쓰이지 않는 선두 F5", "F5 80 80 80"),
    ("쓰이지 않는 바이트 FF", "FF"),
    ("홀로 선 후속 바이트", "80"),
    ("잘린 3바이트", "E1 80"),
]

# 유니코드 표준 3.9.6 절의 표 3-8 ~ 3-11 입력과 표가 적은 출력(U+FFFD 개수, 남는 글자)
STANDARD_TABLES = [
    ("표 3-8 과잉 길이", "C0 AF E0 80 BF F0 81 82 41", "8 × FFFD + A"),
    ("표 3-9 서로게이트", "ED A0 80 ED BF BF ED AF 41", "8 × FFFD + A"),
    ("표 3-10 기타", "F4 91 92 93 FF 41 80 BF 42", "5 × FFFD + A + 2 × FFFD + B"),
    ("표 3-11 잘림", "E1 80 E2 F0 91 92 F1 BF 41", "4 × FFFD + A"),
]


def to_bytes(hex_text: str) -> bytes:
    return bytes.fromhex(hex_text)


def describe(text: str) -> str:
    """U+FFFD 는 연속 개수로, 나머지는 글자 그대로 적는다."""
    parts = []
    run = 0
    for char in text:
        if char == "�":
            run += 1
            continue
        if run:
            parts.append(f"{run} × FFFD")
            run = 0
        parts.append(char)
    if run:
        parts.append(f"{run} × FFFD")
    return " + ".join(parts)


def naive_decode(data: bytes) -> list:
    """선두 바이트의 비트 모양으로 길이만 정하고 값을 조립한다. 범위 검사는 하지 않는다."""
    code_points = []
    index = 0
    while index < len(data):
        lead = data[index]
        if lead < 0x80:
            length, value = 1, lead
        elif lead >> 5 == 0b110:
            length, value = 2, lead & 0x1F
        elif lead >> 4 == 0b1110:
            length, value = 3, lead & 0x0F
        elif lead >> 3 == 0b11110:
            length, value = 4, lead & 0x07
        else:
            code_points.append(None)
            index += 1
            continue
        for offset in range(1, length):
            value = (value << 6) | (data[index + offset] & 0x3F)
        code_points.append(value)
        index += length
    return code_points


def main() -> None:
    print(f"Python {sys.version.split()[0]} / SQLite {sqlite3.sqlite_version}")
    print()

    print("[1] 경계 코드 포인트의 UTF-8 바이트")
    for code_point in BOUNDARY_CODE_POINTS:
        encoded = chr(code_point).encode("utf-8")
        print(f"    U+{code_point:04X}  {len(encoded)}바이트  {encoded.hex(' ').upper()}")
    print()

    print("[2] strict 디코딩 — 오류 위치와 이유")
    for label, hex_text in INVALID_SAMPLES:
        data = to_bytes(hex_text)
        try:
            data.decode("utf-8")
            print(f"    {hex_text:12s} {label:22s} 통과")
        except UnicodeDecodeError as error:
            print(f"    {hex_text:12s} {label:22s} {error.start}~{error.end}바이트: {error.reason}")
    print()

    cp949_bytes = "가나".encode("cp949")
    print(f"[2-1] CP949 로 저장된 '가나' ({cp949_bytes.hex(' ').upper()}) 를 UTF-8 로 읽으면")
    try:
        cp949_bytes.decode("utf-8")
    except UnicodeDecodeError as error:
        print(f"    {error.start}~{error.end}바이트: {error.reason}")
    print()

    euro = "a€b".encode("utf-8")
    chunks = [euro[:2], euro[2:]]
    print(f"[2-2] '{euro.hex(' ').upper()}' 를 {[chunk.hex(' ').upper() for chunk in chunks]} 두 조각으로 읽으면")
    try:
        "".join(chunk.decode("utf-8") for chunk in chunks)
    except UnicodeDecodeError as error:
        print(f"    조각마다 decode    {error.start}~{error.end}바이트: {error.reason}")
    decoder = codecs.getincrementaldecoder("utf-8")()
    pieces = [decoder.decode(chunks[0]), decoder.decode(chunks[1], final=True)]
    print(f"    증분 디코더        {pieces!r}")
    print()

    print("[3] 비트 모양만 보는 디코더가 읽은 값")
    for label, hex_text in INVALID_SAMPLES[:7]:
        values = naive_decode(to_bytes(hex_text))
        shown = ", ".join("거부" if value is None else f"U+{value:04X}" for value in values)
        print(f"    {hex_text:12s} {label:22s} {shown}")
    print()

    print("[4] RFC 3629 보안 절의 예시 — '/../' 를 바이트로 막는 필터")
    attack = to_bytes("2F C0 AE 2E 2F")
    print(f"    입력 바이트          {attack.hex(' ').upper()}")
    print(f"    b'/../' 가 들어 있나  {b'/../' in attack}")
    print(f"    검사 없는 디코더      {''.join(chr(value) for value in naive_decode(attack))!r}")
    print(f"    파이썬 replace        {attack.decode('utf-8', 'replace')!r}")
    print()

    print("[5] errors='replace' 의 U+FFFD 개수 — 유니코드 표준 표와 비교")
    for label, hex_text, expected in STANDARD_TABLES:
        got = describe(to_bytes(hex_text).decode("utf-8", "replace"))
        print(f"    {label}")
        print(f"        입력   {hex_text}")
        print(f"        표     {expected}")
        print(f"        파이썬 {got}   일치={got == expected}")
    print()

    sample = to_bytes("61 C0 AF 62 ED A0 80 63")
    print("[6] 다른 오류 처리기 — 입력 61 C0 AF 62 ED A0 80 63")
    print(f"    ignore           {sample.decode('utf-8', 'ignore')!r}")
    try:
        sample.decode("utf-8", "surrogatepass")
    except UnicodeDecodeError as error:
        print(f"    surrogatepass    {error.start}~{error.end}바이트: {error.reason}")
    print(f"    surrogatepass    {to_bytes('61 ED A0 80 63').decode('utf-8', 'surrogatepass')!r}"
          "  (입력 61 ED A0 80 63)")
    escaped = sample.decode("utf-8", "surrogateescape")
    restored = escaped.encode("utf-8", "surrogateescape")
    print(f"    surrogateescape  {escaped!r}")
    print(f"    다시 인코딩      {restored.hex(' ').upper()}  원본과 같음={restored == sample}")
    try:
        escaped.encode("utf-8")
    except UnicodeEncodeError as error:
        print(f"    strict 로 인코딩 {error.start}~{error.end}글자: {error.reason}")
    print()

    print("[7] SQLite — CAST(X'...' AS TEXT) 로 넣은 값")
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE note (note_id INTEGER PRIMARY KEY, body TEXT)")
    conn.execute("INSERT INTO note (body) VALUES (CAST(X'61E282AC62' AS TEXT))")   # a€b
    conn.execute("INSERT INTO note (body) VALUES (CAST(X'61C0AF62' AS TEXT))")     # a?b
    conn.execute("INSERT INTO note (body) VALUES (CAST(X'61EDA08062' AS TEXT))")   # a?b
    rows = conn.execute(
        "SELECT note_id, typeof(body), hex(body), length(body), "
        "hex(substr(body, 2, 1)), hex(upper(body)) FROM note").fetchall()
    print("    (note_id, typeof, hex, length, hex(substr(body,2,1)), hex(upper))")
    for row in rows:
        print(f"    {row}")
    try:
        conn.execute("SELECT body FROM note WHERE note_id = 2").fetchone()
    except sqlite3.OperationalError as error:
        print(f"    파이썬으로 2번 행 읽기: OperationalError: {error}")
    conn.text_factory = bytes
    raw = conn.execute("SELECT body FROM note WHERE note_id = 2").fetchone()[0]
    print(f"    text_factory=bytes 로 읽기: {raw!r}")
    conn.close()


if __name__ == "__main__":
    main()
