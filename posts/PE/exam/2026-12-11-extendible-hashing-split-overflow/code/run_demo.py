import platform

from extendible_hash import BUCKET_CAPACITY, MAX_BITS, ExtendibleHash


def main():
    print(f"Python {platform.python_version()}, 버킷 용량 {BUCKET_CAPACITY}, "
          f"해시 {MAX_BITS}비트, 디렉터리 색인은 하위 비트")

    print("\n== 1. 삽입: 분할과 디렉터리 2배 ==")
    table = ExtendibleHash()
    for h in (0b000100, 0b001010, 0b000111):
        table.insert(h)
    table.show()
    print("-- 010000: 버킷 A가 차 있고 지역 깊이 = 전역 깊이")
    table.insert(0b010000)
    table.show()
    table.insert(0b001011)
    print("-- 000101: 버킷 B가 차 있지만 지역 깊이 < 전역 깊이")
    table.insert(0b000101)
    table.show()
    print("-- 100000: 버킷 A가 다시 차 있고 지역 깊이 = 전역 깊이")
    table.insert(0b100000)
    table.show()

    print("\n== 2. 조회: 디렉터리 1쪽 + 버킷 1쪽 ==")
    bucket = table.lookup(0b001011)
    print(f"  lookup 001011 -> 버킷 {bucket.name}, 읽은 페이지 {table.page_reads}")

    print("\n== 3. 삭제: 빈 버킷 병합과 디렉터리 절반 ==")
    table.delete(0b000100)
    table.show()

    print("\n== 4. 같은 해시값 3개 (버킷 용량 2) ==")
    same = ExtendibleHash()
    for _ in range(3):
        same.insert(0b010101)
    buckets = {id(b) for b in same.directory}
    print(f"  결과: 전역 깊이 {same.global_depth}, 디렉터리 {len(same.directory)}칸, "
          f"버킷 {len(buckets)}개 중 키가 든 버킷 1개")
    bucket = same.lookup(0b010101)
    print(f"  lookup 010101 -> 버킷 {bucket.name} 기본 {len(bucket.keys)}건 + "
          f"오버플로 {len(bucket.overflow)}건")


if __name__ == "__main__":
    main()
