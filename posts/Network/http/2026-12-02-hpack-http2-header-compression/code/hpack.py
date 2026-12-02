"""RFC 7541(HPACK) 의 정수 표현·정적 표·동적 표를 구현한다. 허프만 부호화는 넣지 않았다.

문자열은 항상 H=0(원문 그대로)으로 내보내고, 복호화기는 H=1 을 만나면 에러를 낸다.
부록 C.3·C.5(허프만 없는 예제)를 바이트 단위로 재현하는 데 필요한 범위만 담았다.
"""

# RFC 7541 부록 A — 정적 표. 색인은 1부터다
STATIC_TABLE = [
    (":authority", ""), (":method", "GET"), (":method", "POST"), (":path", "/"),
    (":path", "/index.html"), (":scheme", "http"), (":scheme", "https"),
    (":status", "200"), (":status", "204"), (":status", "206"), (":status", "304"),
    (":status", "400"), (":status", "404"), (":status", "500"), ("accept-charset", ""),
    ("accept-encoding", "gzip, deflate"), ("accept-language", ""), ("accept-ranges", ""),
    ("accept", ""), ("access-control-allow-origin", ""), ("age", ""), ("allow", ""),
    ("authorization", ""), ("cache-control", ""), ("content-disposition", ""),
    ("content-encoding", ""), ("content-language", ""), ("content-length", ""),
    ("content-location", ""), ("content-range", ""), ("content-type", ""), ("cookie", ""),
    ("date", ""), ("etag", ""), ("expect", ""), ("expires", ""), ("from", ""), ("host", ""),
    ("if-match", ""), ("if-modified-since", ""), ("if-none-match", ""), ("if-range", ""),
    ("if-unmodified-since", ""), ("last-modified", ""), ("link", ""), ("location", ""),
    ("max-forwards", ""), ("proxy-authenticate", ""), ("proxy-authorization", ""),
    ("range", ""), ("referer", ""), ("refresh", ""), ("retry-after", ""), ("server", ""),
    ("set-cookie", ""), ("strict-transport-security", ""), ("transfer-encoding", ""),
    ("user-agent", ""), ("vary", ""), ("via", ""), ("www-authenticate", ""),
]
STATIC_COUNT = len(STATIC_TABLE)
ENTRY_OVERHEAD = 32          # 4.1절: 항목 크기 = 이름 길이 + 값 길이 + 32

# 표현 방식 — (첫 옥텟의 고정 비트, 접두 비트 수)
INDEXED = (0x80, 7)              # 6.1
INCREMENTAL = (0x40, 6)          # 6.2.1 동적 표에 넣는다
WITHOUT_INDEXING = (0x00, 4)     # 6.2.2 넣지 않는다
NEVER_INDEXED = (0x10, 4)        # 6.2.3 넣지 않고, 중계 구간도 넣지 못하게 한다
TABLE_SIZE_UPDATE = (0x20, 5)    # 6.3


class HpackError(Exception):
    pass


def encode_integer(value, prefix_bits, flags=0):
    """5.1절의 의사코드 그대로다."""
    limit = (1 << prefix_bits) - 1
    if value < limit:
        return bytes([flags | value])
    out = bytearray([flags | limit])
    value -= limit
    while value >= 128:
        out.append(value % 128 + 128)
        value //= 128
    out.append(value)
    return bytes(out)


def decode_integer(data, pos, prefix_bits):
    limit = (1 << prefix_bits) - 1
    value = data[pos] & limit
    pos += 1
    if value < limit:
        return value, pos
    shift = 0
    while True:
        octet = data[pos]
        pos += 1
        value += (octet & 127) << shift
        shift += 7
        if not octet & 128:
            return value, pos


def encode_string(text):
    raw = text.encode("utf-8")
    return encode_integer(len(raw), 7) + raw      # H 비트 0


def decode_string(data, pos):
    if data[pos] & 0x80:
        raise HpackError("허프만 문자열(H=1)은 이 예제가 다루지 않는다")
    length, pos = decode_integer(data, pos, 7)
    return data[pos:pos + length].decode("utf-8"), pos + length


class DynamicTable:
    """새 항목은 맨 앞에 들어가고, 넘치면 맨 뒤(가장 오래된 것)부터 나간다 (4.4절)."""

    def __init__(self, max_size=4096):
        self.max_size = max_size
        self.entries = []        # entries[0] 이 가장 새 항목 = 색인 62
        self.size = 0
        self.evicted = []        # 이번 add 에서 밀려난 항목 (관찰용)

    @staticmethod
    def entry_size(name, value):
        return len(name.encode("utf-8")) + len(value.encode("utf-8")) + ENTRY_OVERHEAD

    def _evict_until(self, limit):
        while self.size > limit and self.entries:
            name, value = self.entries.pop()
            self.size -= self.entry_size(name, value)
            self.evicted.append((name, value))

    def add(self, name, value):
        self.evicted = []
        needed = self.entry_size(name, value)
        self._evict_until(self.max_size - needed)
        if needed <= self.max_size:
            self.entries.insert(0, (name, value))
            self.size += needed

    def resize(self, max_size):
        self.evicted = []
        self.max_size = max_size
        self._evict_until(max_size)

    def lookup(self, index):
        """1 ~ 61 은 정적 표, 62 부터 동적 표다 (2.3.3절)."""
        if 1 <= index <= STATIC_COUNT:
            return STATIC_TABLE[index - 1]
        offset = index - STATIC_COUNT - 1
        if 0 <= offset < len(self.entries):
            return self.entries[offset]
        raise HpackError(f"색인 {index} 에 해당하는 항목이 없다")

    def find(self, name, value):
        """(이름·값이 모두 맞는 색인, 이름만 맞는 색인). 낮은 색인을 먼저 고른다."""
        full_index = name_index = 0
        candidates = list(enumerate(STATIC_TABLE, 1))
        candidates += list(enumerate(self.entries, STATIC_COUNT + 1))
        for index, (entry_name, entry_value) in candidates:
            if entry_name != name:
                continue
            if entry_value == value:
                full_index = index
                break
            if not name_index:
                name_index = index
        return full_index, name_index


class Encoder:
    def __init__(self, max_table_size=4096):
        self.table = DynamicTable(max_table_size)

    def encode_field(self, name, value, mode=INCREMENTAL):
        full_index, name_index = self.table.find(name, value)
        if full_index and mode is not NEVER_INDEXED:
            return encode_integer(full_index, INDEXED[1], INDEXED[0])
        flags, prefix_bits = mode
        out = encode_integer(name_index, prefix_bits, flags)
        if not name_index:
            out += encode_string(name)
        out += encode_string(value)
        if mode is INCREMENTAL:
            self.table.add(name, value)
        return out

    def encode(self, headers, mode_for=None):
        """mode_for(name) 가 표현 방식을 고른다. 없으면 전부 INCREMENTAL 이다."""
        block = bytearray()
        for name, value in headers:
            mode = mode_for(name) if mode_for else INCREMENTAL
            block += self.encode_field(name, value, mode)
        return bytes(block)


class Decoder:
    def __init__(self, max_table_size=4096):
        self.table = DynamicTable(max_table_size)

    def decode(self, block):
        headers = []
        pos = 0
        while pos < len(block):
            first = block[pos]
            if first & 0x80:
                index, pos = decode_integer(block, pos, 7)
                headers.append(self.table.lookup(index))
                continue
            if first & 0xE0 == 0x20:
                new_size, pos = decode_integer(block, pos, 5)
                self.table.resize(new_size)
                continue
            incremental = bool(first & 0x40)
            index, pos = decode_integer(block, pos, 6 if incremental else 4)
            if index:
                name = self.table.lookup(index)[0]
            else:
                name, pos = decode_string(block, pos)
            value, pos = decode_string(block, pos)
            headers.append((name, value))
            if incremental:
                self.table.add(name, value)
        return headers


def hex_dump(data):
    """RFC 부록 C 와 같은 모양 — 두 옥텟씩 묶는다."""
    text = data.hex()
    return " ".join(text[i:i + 4] for i in range(0, len(text), 4))
