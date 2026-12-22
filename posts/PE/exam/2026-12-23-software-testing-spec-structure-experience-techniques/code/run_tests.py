"""배송비 명세 하나에 명세 기반·구조 기반·경험 기반 케이스를 따로 만들어
서로 다른 결함을 심은 구현 셋에 돌리고, 분기 커버리지를 함께 잰다."""

import importlib
import platform
import sys
from pathlib import Path

import coverage

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

IMPLEMENTATIONS = [
    ("M1 요구사항 누락", "fee_omission"),
    ("M2 명세에 없는 갈래", "fee_extra_branch"),
    ("M3 빈 입력 미처리", "fee_missing_input"),
]

# 결정 테이블 규칙 4개. 금액은 경계값 49999·50000 을 쓴다.
SPEC_SUITE = [
    ("S1", 49999, "서울", 3000),
    ("S2", 49999, "제주", 6000),
    ("S3", 50000, "서울", 0),
    ("S4", 50000, "제주", 3000),
]

# 구조 기반 케이스는 코드에서 나오므로 구현마다 다르다.
# 각 구현의 분기를 전부 밟는 데 필요한 만큼만 고르고, 기대값은 명세에서 정한다.
STRUCTURE_SUITES = {
    "fee_omission": [
        ("W1", 10000, "서울", 3000),
        ("W2", 60000, "서울", 0),
    ],
    "fee_extra_branch": [
        ("W1", 10000, "서울", 3000),
        ("W2", 400000, "제주", 3000),
    ],
    "fee_missing_input": [
        ("W1", 10000, "서울", 3000),
        ("W2", 60000, "제주", 3000),
    ],
}

# 오류 추정 목록: 값이 빠진 입력, 빈 문자열, 0.
# 지역을 고르지 않으면 추가 요금이 없다고 가정하고 기대값을 정했다.
EXPERIENCE_SUITE = [
    ("G1", 10000, None, 3000),
    ("G2", 10000, "", 3000),
    ("G3", 0, "서울", 3000),
]


def run_suite(module, suite):
    failures = []
    for case_id, amount, region, expected in suite:
        try:
            actual = module.shipping_fee(amount, region)
        except Exception as error:
            actual = type(error).__name__
        if actual != expected:
            failures.append(f"{case_id} ({amount}, {region!r}) 기대 {expected} 실제 {actual}")
    return failures


def measure(module_name, suite):
    """실패 목록과 분기 커버리지(밟은 분기, 전체 분기)를 돌려준다."""
    path = HERE / f"{module_name}.py"
    cov = coverage.Coverage(data_file=None, branch=True, include=[str(path)])
    cov.start()
    module = importlib.reload(importlib.import_module(module_name))
    failures = run_suite(module, suite)
    cov.stop()
    numbers = cov._analyze(str(path)).numbers
    return failures, numbers.n_executed_branches, numbers.n_branches


def main():
    print(f"Python {platform.python_version()}, coverage {coverage.__version__}")
    for label, module_name in IMPLEMENTATIONS:
        print()
        print(f"[{label}]")
        for technique, suite in [
            ("명세 기반", SPEC_SUITE),
            ("구조 기반", STRUCTURE_SUITES[module_name]),
            ("경험 기반", EXPERIENCE_SUITE),
        ]:
            failures, executed, total = measure(module_name, suite)
            verdict = "검출" if failures else "통과(놓침)"
            print(f"  {technique} {len(suite)}건  분기 {executed}/{total}  {verdict}")
            for failure in failures:
                print(f"    {failure}")


if __name__ == "__main__":
    main()
