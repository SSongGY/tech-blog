"""hpack.py 를 RFC 7541 부록 C 와 대조하고, 한 연결에서 요청이 거듭될 때의 바이트 수를 잰다.

1) 정수 표현 — 부록 C.1 의 세 예제
2) 요청 3개 — 부록 C.3 의 바이트와 일치하는지
3) 응답 3개, 동적 표 256옥텟 — 부록 C.5 의 바이트·밀려난 항목과 일치하는지
4) API 요청 30개 — 동적 표 크기와 색인 정책에 따라 헤더 블록이 몇 바이트인지
   (4-2: 300개로 늘려 오래된 항목이 밀려나는 주기를 본다)
5) 복호화기가 헤더 블록 하나를 건너뛰면
"""
import random
import sys

from hpack import (INCREMENTAL, NEVER_INDEXED, WITHOUT_INDEXING, Decoder, Encoder,
                   HpackError, encode_integer, hex_dump)

REQUEST_COUNT = 30
LONG_REQUEST_COUNT = 300
TABLE_SIZES = (4096, 512, 256, 0)
VOLATILE_FIELDS = {":path", "x-request-id"}      # 요청마다 값이 바뀌는 헤더
SENSITIVE_FIELDS = {"authorization"}

# RFC 7541 부록 C.3 — 허프만 없는 요청 예제
RFC_REQUESTS = [
    ([(":method", "GET"), (":scheme", "http"), (":path", "/"),
      (":authority", "www.example.com")],
     "8286 8441 0f77 7777 2e65 7861 6d70 6c65 2e63 6f6d"),
    ([(":method", "GET"), (":scheme", "http"), (":path", "/"),
      (":authority", "www.example.com"), ("cache-control", "no-cache")],
     "8286 84be 5808 6e6f 2d63 6163 6865"),
    ([(":method", "GET"), (":scheme", "https"), (":path", "/index.html"),
      (":authority", "www.example.com"), ("custom-key", "custom-value")],
     "8287 85bf 400a 6375 7374 6f6d 2d6b 6579 0c63 7573 746f 6d2d 7661 6c75 65"),
]

# RFC 7541 부록 C.5 — 허프만 없는 응답 예제, SETTINGS_HEADER_TABLE_SIZE = 256
DATE_1 = "Mon, 21 Oct 2013 20:13:21 GMT"
DATE_2 = "Mon, 21 Oct 2013 20:13:22 GMT"
COOKIE = "foo=ASDJKHQKBZXOQWEOPIUAXQWEOIU; max-age=3600; version=1"
RFC_RESPONSES = [
    ([(":status", "302"), ("cache-control", "private"), ("date", DATE_1),
      ("location", "https://www.example.com")],
     "4803 3330 3258 0770 7269 7661 7465 611d 4d6f 6e2c 2032 3120 4f63 7420 3230 3133 "
     "2032 303a 3133 3a32 3120 474d 546e 1768 7474 7073 3a2f 2f77 7777 2e65 7861 6d70 "
     "6c65 2e63 6f6d"),
    ([(":status", "307"), ("cache-control", "private"), ("date", DATE_1),
      ("location", "https://www.example.com")],
     "4803 3330 37c1 c0bf"),
    ([(":status", "200"), ("cache-control", "private"), ("date", DATE_2),
      ("location", "https://www.example.com"), ("content-encoding", "gzip"),
      ("set-cookie", COOKIE)],
     "88c1 611d 4d6f 6e2c 2032 3120 4f63 7420 3230 3133 2032 303a 3133 3a32 3220 474d "
     "54c0 5a04 677a 6970 7738 666f 6f3d 4153 444a 4b48 514b 425a 584f 5157 454f 5049 "
     "5541 5851 5745 4f49 553b 206d 6178 2d61 6765 3d33 3630 303b 2076 6572 7369 6f6e "
     "3d31"),
]


def plain_size(headers):
    """HTTP/1.1 식으로 'name: value\\r\\n' 을 이어 붙였을 때의 바이트 수."""
    return sum(len(name) + len(value) + 4 for name, value in headers)


def show_table(table):
    if not table.entries:
        print("      (비어 있음)")
    for offset, (name, value) in enumerate(table.entries):
        size = table.entry_size(name, value)
        print(f"      [{62 + offset}] (s = {size:>3}) {name}: {value}")
    print(f"      표 크기: {table.size} / {table.max_size}")


def replay(label, vectors, max_table_size):
    """RFC 예제를 부호화해 바이트를 대조하고, 따로 둔 복호화기로 되돌려 본다."""
    encoder = Encoder(max_table_size)
    decoder = Decoder(max_table_size)
    all_match = True
    for number, (headers, expected_hex) in enumerate(vectors, 1):
        evicted_now = []
        block = bytearray()
        for name, value in headers:
            block += encoder.encode_field(name, value)
            evicted_now += encoder.table.evicted
            encoder.table.evicted = []
        block = bytes(block)
        matches = hex_dump(block) == expected_hex
        round_trip = decoder.decode(block) == headers
        all_match = all_match and matches and round_trip
        print(f"  {label} {number}: {len(block)}옥텟 (HTTP/1.1 식 {plain_size(headers)}바이트)"
              f" · RFC 와 일치={matches} · 복호화 일치={round_trip}")
        print(f"      {hex_dump(block)}")
        for name, value in evicted_now:
            print(f"      밀려남: {name}: {value}")
        show_table(encoder.table)
    return all_match


def build_requests(count, seed=7):
    rng = random.Random(seed)
    requests = []
    for number in range(count):
        request_id = f"{rng.getrandbits(128):032x}"
        requests.append([
            (":method", "GET"),
            (":scheme", "https"),
            (":authority", "api.example.com"),
            (":path", f"/v1/orders/{1000 + number}"),
            ("accept", "application/json"),
            ("accept-encoding", "gzip, deflate"),
            ("user-agent", "example-client/2.4.1 (linux; x86_64)"),
            ("authorization", "Bearer 3f9a1c7e5b2d4086a1c3e5f7092b4d6e8a0c2e4f"),
            ("x-request-id", request_id),
        ])
    return requests


def index_everything(_name):
    return INCREMENTAL


def skip_volatile(name):
    return WITHOUT_INDEXING if name in VOLATILE_FIELDS else INCREMENTAL


def skip_volatile_protect_sensitive(name):
    if name in SENSITIVE_FIELDS:
        return NEVER_INDEXED
    return skip_volatile(name)


POLICIES = [
    ("A. 전부 색인에 넣는다", index_everything),
    ("B. 매번 바뀌는 값은 넣지 않는다", skip_volatile),
    ("C. B + authorization 은 never-indexed", skip_volatile_protect_sensitive),
]


def measure(requests, policy, max_table_size):
    encoder = Encoder(max_table_size)
    decoder = Decoder(max_table_size)
    sizes = []
    evictions = 0
    for headers in requests:
        block = bytearray()
        for name, value in headers:
            block += encoder.encode_field(name, value, policy(name))
            evictions += len(encoder.table.evicted)
            encoder.table.evicted = []
        if decoder.decode(bytes(block)) != headers:
            raise HpackError("복호화 결과가 원본과 다르다")
        sizes.append(len(block))
    return sizes, evictions


def main():
    print(f"Python {sys.version.split()[0]} · 허프만 부호화 없음(H=0)\n")

    print("[1] 정수 표현 — 부록 C.1")
    for value, prefix_bits in ((10, 5), (1337, 5), (42, 8)):
        print(f"  {value:>5} 를 {prefix_bits}비트 접두로 → {encode_integer(value, prefix_bits).hex(' ')}")

    print("\n[2] 요청 3개 — 부록 C.3 (동적 표 4096옥텟)")
    requests_ok = replay("요청", RFC_REQUESTS, 4096)

    print("\n[3] 응답 3개 — 부록 C.5 (동적 표 256옥텟)")
    responses_ok = replay("응답", RFC_RESPONSES, 256)
    print(f"\n  부록 C.3·C.5 여섯 블록 전부 일치: {requests_ok and responses_ok}")

    requests = build_requests(REQUEST_COUNT)
    plain = plain_size(requests[0])
    print(f"\n[4] API 요청 {REQUEST_COUNT}개를 한 연결로 — 요청 1개는 HTTP/1.1 식으로 {plain}바이트")
    for name, value in requests[0]:
        print(f"      {name}: {value}")
    print(f"\n  {'정책':<34} {'표 크기':>6} {'첫 요청':>7} {'2번째 이후 평균':>14} "
          f"{'30개 합계':>9} {'원문 대비':>8} {'밀려난 항목':>10}")
    for label, policy in POLICIES:
        for max_table_size in TABLE_SIZES:
            sizes, evictions = measure(requests, policy, max_table_size)
            later = sum(sizes[1:]) / (len(sizes) - 1)
            ratio = sum(sizes) / (plain * len(sizes)) * 100
            print(f"  {label:<34} {max_table_size:>6} {sizes[0]:>7} {later:>14.1f} "
                  f"{sum(sizes):>9,} {ratio:>7.1f}% {evictions:>10}")

    long_requests = build_requests(LONG_REQUEST_COUNT)
    print(f"\n[4-2] 같은 요청을 {LONG_REQUEST_COUNT}개로 늘리면 — 동적 표 4096옥텟")
    print(f"  {'정책':<34} {'2번째 이후 평균':>14} {'가장 큰 블록':>10} {'100옥텟 넘는 블록':>14} {'밀려난 항목':>10}")
    for label, policy in POLICIES[:2]:
        sizes, evictions = measure(long_requests, policy, 4096)
        later = sizes[1:]
        print(f"  {label:<34} {sum(later) / len(later):>14.1f} {max(later):>10} "
              f"{sum(1 for size in later if size > 100):>14} {evictions:>10}")

    print("\n[5] 복호화기가 헤더 블록 하나를 건너뛰면")
    encoder = Encoder()
    blocks = [encoder.encode(headers) for headers in (
        [("x-tenant", "alpha"), ("x-region", "seoul")],
        [("x-trace", "on")],
        [("x-region", "seoul")],
        [("x-tenant", "alpha")],
    )]
    in_order = Decoder()
    print("  순서대로 받은 복호화기:")
    for block in blocks:
        print(f"      {hex_dump(block):<52} → {in_order.decode(block)}")
    skipped = Decoder()
    print("  두 번째 블록을 못 받은 복호화기:")
    for number, block in enumerate(blocks, 1):
        if number == 2:
            print("      (건너뜀)")
            continue
        try:
            print(f"      {hex_dump(block):<52} → {skipped.decode(block)}")
        except HpackError as exc:
            print(f"      {hex_dump(block):<52} → HpackError: {exc}")


if __name__ == "__main__":
    main()
