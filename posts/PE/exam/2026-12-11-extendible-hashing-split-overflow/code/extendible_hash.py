"""확장성 해싱의 분할·디렉터리 2배·병합·오버플로를 한 단계씩 찍는다.

해시값을 키로 그대로 쓴다(h(k) = k). 해시 함수의 품질과 무관하게
구조가 어떻게 움직이는지만 보이려는 것이다.
디렉터리 색인은 해시값의 하위 비트(least significant bits)로 정한다.
"""

BUCKET_CAPACITY = 2
MAX_BITS = 6  # 해시값 길이. 지역 깊이가 이 값에 닿으면 더 나눌 비트가 없다


class Bucket:
    def __init__(self, name, local_depth):
        self.name = name
        self.local_depth = local_depth
        self.keys = []
        self.overflow = []  # 같은 해시값이 용량을 넘을 때만 쓴다


class ExtendibleHash:
    def __init__(self):
        self.global_depth = 1
        self.next_name = ord("A")
        self.directory = [self._new_bucket(1), self._new_bucket(1)]
        self.page_reads = 0

    def _new_bucket(self, local_depth):
        bucket = Bucket(chr(self.next_name), local_depth)
        self.next_name += 1
        return bucket

    def _index(self, h):
        return h & ((1 << self.global_depth) - 1)

    def insert(self, h):
        bucket = self.directory[self._index(h)]
        if len(bucket.keys) < BUCKET_CAPACITY:
            bucket.keys.append(h)
            print(f"  insert {h:0{MAX_BITS}b} -> 버킷 {bucket.name}")
            return
        if bucket.local_depth == MAX_BITS:
            bucket.overflow.append(h)
            print(f"  insert {h:0{MAX_BITS}b} -> 버킷 {bucket.name} 오버플로 페이지"
                  f" (지역 깊이 {MAX_BITS}, 더 나눌 비트 없음)")
            return
        if bucket.local_depth == self.global_depth:
            # 디렉터리를 그대로 이어 붙이면 새 상위 비트가 0인 칸과 1인 칸이
            # 같은 버킷을 가리키게 되므로, 데이터 페이지는 하나도 건드리지 않는다
            self.directory = self.directory + self.directory
            self.global_depth += 1
            print(f"  디렉터리 2배: 전역 깊이 {self.global_depth - 1} -> "
                  f"{self.global_depth}, 항목 {len(self.directory)}개")
        self._split(bucket)
        self.insert(h)

    def _split(self, bucket):
        bucket.local_depth += 1
        image = self._new_bucket(bucket.local_depth)
        bit = 1 << (bucket.local_depth - 1)
        moved = [k for k in bucket.keys if k & bit]
        bucket.keys = [k for k in bucket.keys if not k & bit]
        image.keys = moved
        for i, target in enumerate(self.directory):
            if target is bucket and i & bit:
                self.directory[i] = image
        print(f"  분할: 버킷 {bucket.name} -> {bucket.name}+{image.name}, "
              f"지역 깊이 {bucket.local_depth}, {image.name}로 옮긴 키 "
              f"{[f'{k:0{MAX_BITS}b}' for k in moved]}")

    def lookup(self, h):
        self.page_reads = 1  # 디렉터리 페이지
        bucket = self.directory[self._index(h)]
        self.page_reads += 1  # 버킷 페이지
        if h not in bucket.keys and bucket.overflow:
            self.page_reads += 1
        return bucket

    def delete(self, h):
        idx = self._index(h)
        bucket = self.directory[idx]
        bucket.keys.remove(h)
        print(f"  delete {h:0{MAX_BITS}b} <- 버킷 {bucket.name}")
        if bucket.keys or bucket.local_depth == 1:
            return
        buddy = self.directory[idx ^ (1 << (bucket.local_depth - 1))]
        if buddy.local_depth != bucket.local_depth:
            return
        for i, target in enumerate(self.directory):
            if target is bucket:
                self.directory[i] = buddy
        buddy.local_depth -= 1
        print(f"  병합: 빈 버킷 {bucket.name}를 짝 버킷 {buddy.name}에 합침, "
              f"지역 깊이 {buddy.local_depth}")
        while self.global_depth > 1 and all(
                b.local_depth < self.global_depth for b in self.directory):
            half = len(self.directory) // 2
            self.directory = self.directory[:half]
            self.global_depth -= 1
            print(f"  디렉터리 절반: 전역 깊이 {self.global_depth + 1} -> "
                  f"{self.global_depth}, 항목 {len(self.directory)}개")

    def show(self):
        print(f"  [전역 깊이 {self.global_depth}, 디렉터리 {len(self.directory)}칸]")
        for i, b in enumerate(self.directory):
            keys = [f"{k:0{MAX_BITS}b}" for k in b.keys]
            extra = f" +오버플로{len(b.overflow)}" if b.overflow else ""
            print(f"    {i:0{self.global_depth}b} -> {b.name}"
                  f"(지역 {b.local_depth}) {keys}{extra}")
