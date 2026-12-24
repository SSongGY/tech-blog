"""점근 표기 유형별 연산 횟수를 계산하고, 실제 알고리즘의 비교 횟수와 맞춰 본다.

시간은 재지 않는다. 장비마다 달라지는 값이라 답안의 근거가 되지 못한다.
대신 입력 크기만으로 정해지는 연산 횟수를 센다.
"""
import math
import random

# 가정: 기본 연산 1억 번에 1초. 횟수를 시간으로 옮겨 보기 위한 환산 기준일 뿐이다.
OPS_PER_SECOND = 100_000_000

# (표기, n 에 대한 log10(연산 횟수)) — 2^n, n! 은 정수로 두면 자릿수가 넘쳐 로그로 다룬다
GROWTH_TYPES = [
    ("O(1)", lambda n: 0.0),
    ("O(log n)", lambda n: math.log10(math.log2(n))),
    ("O(n)", lambda n: math.log10(n)),
    ("O(n log n)", lambda n: math.log10(n * math.log2(n))),
    ("O(n^2)", lambda n: 2 * math.log10(n)),
    ("O(n^3)", lambda n: 3 * math.log10(n)),
    ("O(2^n)", lambda n: n * math.log10(2)),
    ("O(n!)", lambda n: math.lgamma(n + 1) / math.log(10)),
]

SIZES = [10, 20, 50, 100, 1000]


def format_count(log10_value: float) -> str:
    """10^15 미만은 정수로, 그 이상은 가수와 지수로 찍는다."""
    if log10_value < 15:
        return f"{round(10 ** log10_value):,}"
    exponent = math.floor(log10_value)
    mantissa = 10 ** (log10_value - exponent)
    return f"{mantissa:.2f}e+{exponent}"


def format_duration(log10_seconds: float) -> str:
    years_log = log10_seconds - math.log10(365 * 86400)
    if years_log >= 6:
        # 10 의 거듭제곱을 실수로 만들면 넘치므로 로그 그대로 가수와 지수를 뽑는다
        exponent = math.floor(years_log)
        return f"{10 ** (years_log - exponent):.2f}e+{exponent} 년"
    seconds = 10 ** log10_seconds
    if seconds < 1e-6:
        return f"{seconds * 1e9:.0f} ns"
    if seconds < 1e-3:
        return f"{seconds * 1e6:.1f} us"
    if seconds < 1:
        return f"{seconds * 1e3:.1f} ms"
    if seconds < 60:
        return f"{seconds:.1f} 초"
    if seconds < 3600:
        return f"{seconds / 60:.1f} 분"
    if seconds < 86400:
        return f"{seconds / 3600:.1f} 시간"
    if seconds < 365 * 86400:
        return f"{seconds / 86400:.1f} 일"
    return f"{10 ** years_log:,.0f} 년"


def print_table(title: str, cell) -> None:
    print(f"==== {title} ====")
    print(f"{'type':<10}" + "".join(f"{'n=' + str(n):>14}" for n in SIZES))
    for name, log_ops in GROWTH_TYPES:
        print(f"{name:<10}" + "".join(f"{cell(log_ops(n)):>14}" for n in SIZES))
    print()


def linear_search(items: list[int], target: int) -> int:
    comparisons = 0
    for item in items:
        comparisons += 1
        if item == target:
            break
    return comparisons


def binary_search(items: list[int], target: int) -> int:
    comparisons = 0
    low, high = 0, len(items) - 1
    while low <= high:
        mid = (low + high) // 2
        comparisons += 1
        if items[mid] == target:
            break
        if items[mid] < target:
            low = mid + 1
        else:
            high = mid - 1
    return comparisons


def bubble_sort(items: list[int]) -> int:
    values = items[:]
    comparisons = 0
    for end in range(len(values) - 1, 0, -1):
        for i in range(end):
            comparisons += 1
            if values[i] > values[i + 1]:
                values[i], values[i + 1] = values[i + 1], values[i]
    assert values == sorted(items)
    return comparisons


def merge_sort(items: list[int]) -> tuple[list[int], int]:
    if len(items) <= 1:
        return items, 0
    mid = len(items) // 2
    left, left_count = merge_sort(items[:mid])
    right, right_count = merge_sort(items[mid:])
    merged, comparisons = [], left_count + right_count
    i = j = 0
    while i < len(left) and j < len(right):
        comparisons += 1
        if left[i] <= right[j]:
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1
    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged, comparisons


def main() -> None:
    print_table("1. 유형별 연산 횟수", format_count)

    rate_log = math.log10(OPS_PER_SECOND)
    print_table(
        "2. 유형별 연산 시간 (가정: 1초에 100,000,000번)",
        lambda log_ops: format_duration(log_ops - rate_log),
    )

    print("==== 3. 입력이 2배가 되면 연산 횟수는 몇 배가 되는가 (n=1000 -> 2000) ====")
    for name, log_ops in GROWTH_TYPES:
        ratio_log = log_ops(2000) - log_ops(1000)
        ratio = f"{10 ** ratio_log:.2f}" if ratio_log < 6 else format_count(ratio_log)
        print(f"{name:<11}{ratio:>12} 배")
    print()

    print("==== 4. 탐색: 최악의 경우 비교 횟수 (마지막 원소를 찾는다) ====")
    print(f"{'n':>10}{'linear':>12}{'binary':>10}{'log2(n)':>10}")
    for size in (1_000, 1_000_000):
        items = list(range(size))
        target = size - 1
        print(
            f"{size:>10,}{linear_search(items, target):>12,}"
            f"{binary_search(items, target):>10,}{math.log2(size):>10.2f}"
        )
    print()

    print("==== 5. 정렬: 비교 횟수 (무작위 배열, seed=42) ====")
    print(f"{'n':>6}{'bubble':>12}{'n(n-1)/2':>12}{'merge':>10}{'n*log2(n)':>12}")
    random.seed(42)
    for size in (500, 1_000, 2_000):
        items = random.sample(range(size * 10), size)
        merged, merge_count = merge_sort(items)
        assert merged == sorted(items)
        print(
            f"{size:>6,}{bubble_sort(items):>12,}{size * (size - 1) // 2:>12,}"
            f"{merge_count:>10,}{size * math.log2(size):>12,.0f}"
        )


if __name__ == "__main__":
    main()
