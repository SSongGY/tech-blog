"""KWIC 두 분할에 Parnas(1972)의 변경 후보를 적용해 수정 범위를 센다.

각 변경 폴더에는 '그 변경을 하려고 고친 모듈 파일'만 들어 있다.
기준(base) 모듈 위에 그 파일을 덮어 실행하고, 출력이 기준과 같은지로
변경이 올바른지 확인한다. 바뀐 모듈 수와 줄 수는 파일 비교로 센다.
"""

import difflib
import importlib.util
import itertools
import platform
from pathlib import Path

ROOT = Path(__file__).parent
TEXT = "Clouds are white\nPittsburgh is a city\nModules hide design decisions\n"
TEXT_SEMICOLON = "Clouds are white; Pittsburgh is a city; Modules hide design decisions"

CHANGES = [
    ("c1_input_format", "① 입력 형식"),
    ("c3_storage_format", "③ 줄 저장 형식"),
    ("c4_store_shifts", "④ 순환 이동을 저장"),
    ("c5_lazy_sort", "⑤ 필요할 때 정렬"),
]
_serial = itertools.count()


def load(split, change=None, skip=()):
    """기준 모듈을 읽고, 변경 폴더의 파일(skip 제외)로 덮는다. 매번 새로 읽어 상태를 섞지 않는다."""
    paths = {p.stem: p for p in sorted((ROOT / split / "base").glob("*.py"))}
    if change:
        for p in (ROOT / split / change).glob("*.py"):
            if p.stem not in skip:
                paths[p.stem] = p
    mods = {}
    for name, path in paths.items():
        spec = importlib.util.spec_from_file_location(f"{name}_{next(_serial)}", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mods[name] = mod
    return mods


def run(split, change=None, skip=()):
    text = TEXT_SEMICOLON if change == "c1_input_format" else TEXT
    mods = load(split, change, skip)
    try:
        return mods["master"].run(text, mods)
    except Exception as e:  # 깨지는 모양 자체가 결과다
        return f"예외 {type(e).__name__}: {e}"


def changed_lines(split, change, name):
    old = (ROOT / split / "base" / f"{name}.py").read_text(encoding="utf-8").splitlines()
    new = (ROOT / split / change / f"{name}.py").read_text(encoding="utf-8").splitlines()
    diff = list(difflib.unified_diff(old, new, lineterm="", n=0))
    plus = sum(1 for d in diff if d.startswith("+") and not d.startswith("+++"))
    minus = sum(1 for d in diff if d.startswith("-") and not d.startswith("---"))
    return plus, minus


def main():
    print(f"[환경] Python {platform.python_version()}")
    print("[입력] 줄 3개")
    for line in TEXT.splitlines():
        print(f"    {line}")

    expected = run("m1")
    assert expected == run("m2"), "두 분할의 기준 출력이 다르다"
    print(f"\n[기준 출력] 순환 이동 {len(expected)}개, 두 분할이 같다")
    for line in expected:
        print(f"    {line}")

    totals = {s: len(list((ROOT / s / "base").glob("*.py"))) for s in ("m1", "m2")}
    print(f"\n[수정 범위] 분할 1 모듈 {totals['m1']}개 · 분할 2 모듈 {totals['m2']}개")
    print(f"    {'변경':<14}{'분할':<6}{'고친 모듈':<44}{'수':>3}{'+줄':>5}{'-줄':>5}  출력")
    for change, label in CHANGES:
        for split in ("m1", "m2"):
            names = sorted(p.stem for p in (ROOT / split / change).glob("*.py"))
            plus = minus = 0
            for name in names:
                p, m = changed_lines(split, change, name)
                plus, minus = plus + p, minus + m
            ok = "기준과 같음" if run(split, change) == expected else "다름"
            print(f"    {label:<12}{split:<6}{', '.join(names):<44}{len(names):>3}{plus:>5}{minus:>5}  {ok}")

    print("\n[필요성 확인] 분할 1에서 고친 모듈 중 하나만 옛 것으로 두면")
    for change, label in CHANGES:
        names = sorted(p.stem for p in (ROOT / "m1" / change).glob("*.py"))
        if len(names) < 2:
            continue
        for name in names:
            result = run("m1", change, skip=(name,))
            if isinstance(result, list):
                result = "기준과 같음" if result == expected else "출력이 기준과 다름"
            print(f"    {label} · {name} 만 그대로 → {result}")


if __name__ == "__main__":
    main()
