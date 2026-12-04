"""파이썬 표준 라이브러리 소스의 주석에서 자기 인정 기술 부채(SATD) 신호를 센다.

패턴 기반 탐지(Potdar·Shihab 2014 방식)를 작게 흉내 낸다.
- 주석만 뽑는다: tokenize 의 COMMENT 토큰
- 패턴: 작업 예약어 todo·fixme·xxx (Maldonado·Shihab 2015 가 거르지 않고 남긴 단어)
        + Sierra 등(2019) 서베이가 Potdar·Shihab 의 62개 패턴 예로 든 문구
1) 파일·주석 수
2) 패턴별로 걸린 주석 수
3) SATD 주석이 하나라도 있는 파일의 비율 — 테스트 코드와 나머지
4) 파일 전체 텍스트를 grep 하면 — 주석만 볼 때와 차이
5) 걸린 주석 표본 (경로 정렬, 앞에서부터)
"""
import io
import re
import sys
import sysconfig
import tokenize
from pathlib import Path

TASK_TAGS = ["todo", "fixme", "xxx"]
SURVEY_PATTERNS = [
    "hack", "is problematic", "this isn't very solid", "probably a bug",
    "hope everything will work", "fix this crap",
]
PATTERNS = TASK_TAGS + SURVEY_PATTERNS
PATTERN_RE = {p: re.compile(r"\b" + re.escape(p) + r"\b", re.IGNORECASE) for p in PATTERNS}


def stdlib_files() -> list[Path]:
    lib = Path(sysconfig.get_paths()["stdlib"])
    files = []
    for path in sorted(lib.rglob("*.py")):
        rel = path.relative_to(lib)
        if rel.parts[0] == "site-packages":
            continue                                  # 사용자가 설치한 패키지는 뺀다
        files.append(path)
    return files


def is_test(rel: Path) -> bool:
    return any(part in ("test", "tests", "idle_test") for part in rel.parts)


def comments_of(source: str) -> list[str]:
    out = []
    try:
        for tok in tokenize.generate_tokens(io.StringIO(source).readline):
            if tok.type == tokenize.COMMENT:
                out.append(tok.string)
    except (tokenize.TokenError, SyntaxError, IndentationError):
        pass                                          # 일부러 깨진 시험용 파일이 있다
    return out


def matched(text: str) -> list[str]:
    return [p for p in PATTERNS if PATTERN_RE[p].search(text)]


def main() -> None:
    lib = Path(sysconfig.get_paths()["stdlib"])
    print(f"Python {sys.version.split()[0]} 표준 라이브러리 (site-packages 제외)")

    files = stdlib_files()
    comment_total = 0
    pattern_hits = {p: 0 for p in PATTERNS}
    satd_files = {"test": 0, "other": 0}
    file_count = {"test": 0, "other": 0}
    grep_files = {"test": 0, "other": 0}
    samples = []
    for path in files:
        rel = path.relative_to(lib)
        group = "test" if is_test(rel) else "other"
        file_count[group] += 1
        source = path.read_text(encoding="utf-8", errors="replace")
        comments = comments_of(source)
        comment_total += len(comments)
        has_satd = False
        for c in comments:
            hits = matched(c)
            for p in hits:
                pattern_hits[p] += 1
            if hits:
                has_satd = True
                if group == "other":
                    samples.append((rel.as_posix(), c.strip()[:90]))
        if has_satd:
            satd_files[group] += 1
        if matched(source):
            grep_files[group] += 1

    print()
    print("[1] 파일과 주석")
    print(f"    파일 {len(files):,}개 (테스트 {file_count['test']:,} · 나머지 {file_count['other']:,})")
    print(f"    주석 {comment_total:,}개")

    print()
    print("[2] 패턴별로 걸린 주석 수 (한 주석이 여러 패턴에 걸리면 각각 센다)")
    for p in PATTERNS:
        print(f"    {p!r:<30} {pattern_hits[p]:>6,}")

    print()
    print("[3] SATD 주석이 하나라도 있는 파일")
    for group, label in (("other", "테스트 아닌 파일"), ("test", "테스트 파일")):
        ratio = satd_files[group] / file_count[group]
        print(f"    {label:<10} {satd_files[group]:>5,} / {file_count[group]:>5,} = {ratio:.1%}")

    print()
    print("[4] 주석만 볼 때와 파일 전체를 grep 할 때 — 패턴이 걸린 파일 수")
    for group, label in (("other", "테스트 아닌 파일"), ("test", "테스트 파일")):
        print(f"    {label:<10} 주석만 {satd_files[group]:>5,}  전체 텍스트 {grep_files[group]:>5,}")

    print()
    print(f"[5] 걸린 주석 표본 — 테스트 아닌 파일, 경로 순 앞 12건 (전체 {len(samples):,}건)")
    for rel, text in samples[:12]:
        print(f"    {rel}: {text}")

    print()
    print("[6] 'hack' 이 걸린 주석 — 테스트 아닌 파일, 앞 6건")
    for rel, text in [s for s in samples if PATTERN_RE["hack"].search(s[1])][:6]:
        print(f"    {rel}: {text}")


if __name__ == "__main__":
    main()
