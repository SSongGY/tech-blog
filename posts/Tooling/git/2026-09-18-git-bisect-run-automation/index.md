---
title: "git bisect로 버그가 들어온 커밋을 자동으로 찾기"
date: 2026-09-18
categories: [Tooling]
subcategory: git
track: general
tags: [git, bisect, debugging, automation]
description: "커밋 64개 중 버그가 들어온 하나를 git bisect run으로 찾는다. 빌드가 깨진 커밋을 만났을 때의 exit 125 처리까지 실제로 돌려 확인했다."
difficulty: 중급
verified: true
feature: git-bisect
environment: ["git 2.54.0.windows.1", "Python 3.13.5"]
verification: executed
topic_id: tool-002
---

## 들어가며

이번 글에서는 버그가 들어온 커밋을 `git bisect`로 찾아내는 방법을 다룬다.

다음 상황을 가정해 보자. 월요일 아침, QA에서 "지난주까지 되던 내보내기 기능이 안 된다"는 제보가 올라온다. 마지막 정상 배포 이후 쌓인 커밋은 60개가 넘고, 배포 로그를 봐도 범인이 특정되지 않는다. 이때 대부분은 최근 커밋부터 하나씩 되돌려 가며 눈으로 훑기 시작하는데, 이건 최악의 경우 60번을 봐야 하는 선형 탐색이다.

`git bisect`는 이 문제를 이분 탐색으로 바꿔 60번을 6번 정도로 줄인다. `git bisect run`까지 쓰면 판정도 스크립트가 대신하는데, 이때 **빌드조차 안 되는 커밋**을 어떻게 처리하느냐에 따라 엉뚱한 커밋이 지목될 수 있다.

## 개념

`git bisect`는 커밋 히스토리를 대상으로 하는 이분 탐색이다. 전제는 하나뿐이다.

> 어떤 시점을 기준으로 **이전은 전부 good, 이후는 전부 bad**다.

이 전제가 성립하면 커밋 N개에서 범인을 찾는 데 `log2(N)`번의 테스트면 충분하다. 커밋 64개면 6번, 1,000개면 10번, 100만 개면 20번이다.

`git bisect run <명령>`은 여기서 한 걸음 더 나아간다. 매 후보마다 사람이 `git bisect good`/`bad`를 입력하는 대신, **명령의 종료 코드로 판정을 대신한다.**

## 구조

![이분 탐색으로 후보가 줄어드는 과정](fig/bisect-narrowing.svg)

> **출처**: [git-bisect-lk2009 — 이분 탐색 알고리즘 설명](https://git-scm.com/docs/git-bisect-lk2009).
> 후보 수는 커밋이 일직선으로 이어진 경우의 값이다. 머지가 섞이면 실제 후보 수는 달라진다.

종료 코드와 git의 판정은 이렇게 대응한다.

![종료 코드와 bisect 판정의 대응](fig/exit-codes.svg)

> **출처**: [git-bisect 매뉴얼](https://git-scm.com/docs/git-bisect)의 "Bisect run" 절.
> 문서는 테스트 명령이 good/old이면 0으로, bad/new이면 125를 제외한 1~127로 끝나야 한다고 명시한다.
> 126과 127은 POSIX 셸이 "실행 불가"와 "명령 없음"에 쓰는 값이라, 그보다 낮으면서 가장 큰 값인
> 125가 skip 용도로 선택됐다.

**125가 핵심이다.** 실제 히스토리에는 의존성이 깨져 빌드가 안 되거나, 마이그레이션이 덜 돼 실행이 안 되는 커밋이 섞여 있다. 그 커밋을 `bad`로 판정해 버리면 탐색 범위가 엉뚱하게 좁혀져 **잘못된 범인을 지목한다.** 125를 돌려주면 git이 그 커밋을 건너뛰고 이웃을 대신 테스트한다.

## 동작 원리

판정 스크립트는 이 규약만 지키면 된다.

```python
"""git bisect run이 호출하는 판정 스크립트.

종료 코드 규약:
    0   = good  (버그 없음)
    1   = bad   (버그 있음)
    125 = skip  (판정 불가 — 빌드/임포트 실패)
"""

import sys

sys.path.insert(0, ".")

try:
    import stats
except SyntaxError:
    sys.exit(125)          # 이 커밋은 애초에 테스트할 수 없다

try:
    assert stats.percentile([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 50) == 5
    assert stats.percentile([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 100) == 10
except (AssertionError, IndexError):
    sys.exit(1)            # bad

sys.exit(0)                # good
```

**이 스크립트는 저장소 밖에 둬야 한다.** bisect는 커밋을 옮겨 다니며 작업 트리를 통째로 교체한다. 스크립트가 저장소 안에 있으면 과거 커밋으로 이동한 순간 사라지거나 옛 버전으로 되돌아간다.

실행은 네 줄이다.

```bash
git bisect start
git bisect bad HEAD
git bisect good <확실히 정상이던 커밋>
git bisect run python /경로/밖에_있는/check_commit.py
```

## 실습 예제

전체 소스: [`code/bisect_demo.py`](code/bisect_demo.py)

예제는 파이썬 표준 라이브러리와 git만 있으면 돌아간다.

임시 저장소에 커밋 64개를 만들고, `r041`에서 퍼센타일 구현을 잘못된 버전으로 바꾼다.

```python
# good (r000 ~ r040)
rank = math.ceil(len(sorted_values) * q / 100)
return sorted_values[max(rank - 1, 0)]

# bad (r041 ~ r063) — p50이 한 칸 밀리고 p100에서 IndexError가 난다
rank = int(len(sorted_values) * q / 100)
return sorted_values[rank]
```

그리고 `r039`, `r043`, `r047` 세 커밋은 `stats.py`에 콜론을 빠뜨려 import 자체가 실패하게 만든다. 판정 불가 상황을 일부러 탐색 경로 위에 심은 것이다.

저장소를 만드는 코드는 다음과 같다. `git()`은 `git -C <저장소>`를 실행하는 도우미 함수이고, `GOOD_PERCENTILE`·`BAD_PERCENTILE`·`BROKEN_SOURCE`는 위 세 가지 `stats.py` 내용을 담은 문자열이다. 커밋 해시는 날짜까지 넣어 계산하므로 `git()`이 커밋 날짜를 고정한다. 그래야 다시 돌려도 해시와 탐색 순서가 같다.

```python
TOTAL_COMMITS = 64
BUG_COMMIT_INDEX = 41      # 이 커밋에서 percentile 구현이 잘못된 버전으로 바뀐다
# import 자체가 깨져 테스트할 수 없는 커밋.
# bisect가 실제로 밟는 지점에 심어야 skip(125) 경로가 동작하는 걸 확인할 수 있다.
BROKEN_COMMIT_INDEXES = (39, 43, 47)


def source_for(commit_index: int) -> str:
    if commit_index in BROKEN_COMMIT_INDEXES:
        return BROKEN_SOURCE
    return BAD_PERCENTILE if commit_index >= BUG_COMMIT_INDEX else GOOD_PERCENTILE


def build_repo(repo_dir: Path) -> list[str]:
    """커밋 64개짜리 저장소를 만들고 각 커밋 해시를 순서대로 돌려준다."""
    repo_dir.mkdir(parents=True)
    git(repo_dir, "init", "--quiet", "--initial-branch", "main")
    git(repo_dir, "config", "user.email", "demo@example.com")
    git(repo_dir, "config", "user.name", "bisect demo")
    git(repo_dir, "config", "core.autocrlf", "false")

    commit_hashes = []
    for commit_index in range(TOTAL_COMMITS):
        # 줄바꿈이 OS마다 다르면 커밋 해시도 달라지므로 바이트로 쓴다
        (repo_dir / "stats.py").write_bytes(source_for(commit_index).encode("utf-8"))
        # 커밋마다 내용이 실제로 바뀌도록 무관한 파일도 함께 건드린다
        changelog = f"# 변경 이력\n\n- r{commit_index:03d} 수정\n"
        (repo_dir / "CHANGELOG.md").write_bytes(changelog.encode("utf-8"))
        git(repo_dir, "add", ".")
        git(repo_dir, "commit", "--quiet", "-m", f"r{commit_index:03d}: 일상적인 수정")
        commit_hashes.append(git(repo_dir, "rev-parse", "HEAD").strip())
    return commit_hashes
```

예제를 돌리는 명령은 한 줄이다. 저장소 생성부터 `git bisect run`, 임시 저장소 삭제까지 한 번에 수행한다.

```bash
python bisect_demo.py
```

**실행 결과**

```text
커밋 64개 생성 · 버그 유입 지점 r041 (4b3da675)
판정 불가 커밋: r039, r043, r047
이론상 필요한 테스트 횟수: 약 log2(64) = 6회

==== 1. 판정 불가 커밋에 125를 돌려준다 ====
Bisecting: 31 revisions left to test after this (roughly 5 steps)
[2f5d6af62b3029bc1d2b6d68ed02a39b7a999b84] r031: 일상적인 수정
running 'python' '../check_commit.py'
Bisecting: 15 revisions left to test after this (roughly 4 steps)
[d361b66a72aba51679cf28e7d2c150bad23a2829] r047: 일상적인 수정
running 'python' '../check_commit.py'
Bisecting: 15 revisions left to test after this (roughly 4 steps)
[0380069194b30ecf2793172438c903ec5eb2a97d] r061: 일상적인 수정
running 'python' '../check_commit.py'
Bisecting: 14 revisions left to test after this (roughly 4 steps)
[4487ce67dc02213a942510908e716eb73b79e52c] r046: 일상적인 수정
running 'python' '../check_commit.py'
Bisecting: 6 revisions left to test after this (roughly 3 steps)
[4187aab0c9b949a46fe889f61676e5164b172df4] r039: 일상적인 수정
running 'python' '../check_commit.py'
Bisecting: 6 revisions left to test after this (roughly 3 steps)
[f6cfcf622d78af63eea7f749a3b4c0b8a8794270] r038: 일상적인 수정
running 'python' '../check_commit.py'
Bisecting: 3 revisions left to test after this (roughly 2 steps)
[94cbfa24e0403e28536e37a5db275e96de0b77d9] r042: 일상적인 수정
running 'python' '../check_commit.py'
Bisecting: 1 revision left to test after this (roughly 1 step)
[7f5fc241b07baf35e08aa47a9da736a7f5647c37] r040: 일상적인 수정
running 'python' '../check_commit.py'
Bisecting: 0 revisions left to test after this (roughly 0 steps)
[4b3da675e6407e12018ad0753e0a44dd9248aebc] r041: 일상적인 수정
running 'python' '../check_commit.py'
```

이어서 결론이 나온다.

**실행 결과**

```text
4b3da675e6407e12018ad0753e0a44dd9248aebc is the first bad commit
commit 4b3da675e6407e12018ad0753e0a44dd9248aebc
Author: bisect demo <demo@example.com>
Date:   Fri Sep 18 09:00:00 2026 +0900

    r041: 일상적인 수정

 CHANGELOG.md | 2 +-
 stats.py     | 4 ++--
 2 files changed, 3 insertions(+), 3 deletions(-)
bisect found first bad commit
----------------------------------------------------------------------
찾은 커밋   : r041 4b3da675
실제 버그   : r041 4b3da675
일치 여부   : 일치
테스트 횟수 : 9회 (전수 조사라면 64회)
```

읽어야 할 것은 두 가지다.

**첫째, 9회로 끝났다.** 전수 조사 64회 대비 7분의 1이다. 이론값 6회보다 3회 많은데, 2회는 skip된 `r047`과 `r039`를 테스트하는 데 쓰였다. 두 커밋 모두 125를 받은 뒤에도 남은 수가 15와 6 그대로다. 탐색 범위가 줄지 않은 것이다. 나머지 1회는 `r047`을 건너뛴 다음에 생겼다. git이 가운데에서 멀리 떨어진 `r061`을 골랐고, 이 커밋의 판정으로는 남은 수가 15에서 14로 하나만 줄었다. **skip은 공짜가 아니라 한 단계 이상을 소모한다.**

**둘째, skip이 두 번 있었는데도 답이 정확하다.** 그럼 125 대신 1(bad)을 돌려주면 어떻게 될까. 같은 예제가 이어서 판정 스크립트의 125만 1로 바꾼 `check_no_skip.py`로 한 번 더 탐색한다.

```python
(workspace / "check_no_skip.py").write_text(
    CHECK_SCRIPT.replace("sys.exit(125)", "sys.exit(1)"), encoding="utf-8"
)
```

**실행 결과**

```text
==== 2. 판정 불가 커밋에 1을 돌려준다 ====
Bisecting: 31 revisions left to test after this (roughly 5 steps)
[2f5d6af62b3029bc1d2b6d68ed02a39b7a999b84] r031: 일상적인 수정
running 'python' '../check_no_skip.py'
Bisecting: 15 revisions left to test after this (roughly 4 steps)
[d361b66a72aba51679cf28e7d2c150bad23a2829] r047: 일상적인 수정
running 'python' '../check_no_skip.py'
Bisecting: 7 revisions left to test after this (roughly 3 steps)
[4187aab0c9b949a46fe889f61676e5164b172df4] r039: 일상적인 수정
running 'python' '../check_no_skip.py'
Bisecting: 3 revisions left to test after this (roughly 2 steps)
[53616cfe912131fdf38da0141d85a77872d920f3] r035: 일상적인 수정
running 'python' '../check_no_skip.py'
Bisecting: 1 revision left to test after this (roughly 1 step)
[c227b84f53c2429ccf961ace85a9ea5e85529b4b] r037: 일상적인 수정
running 'python' '../check_no_skip.py'
Bisecting: 0 revisions left to test after this (roughly 0 steps)
[f6cfcf622d78af63eea7f749a3b4c0b8a8794270] r038: 일상적인 수정
running 'python' '../check_no_skip.py'
```

6회 만에 끝나지만 지목한 커밋이 다르다.

**실행 결과**

```text
4187aab0c9b949a46fe889f61676e5164b172df4 is the first bad commit
commit 4187aab0c9b949a46fe889f61676e5164b172df4
Author: bisect demo <demo@example.com>
Date:   Fri Sep 18 09:00:00 2026 +0900

    r039: 일상적인 수정

 CHANGELOG.md |  2 +-
 stats.py     | 11 ++---------
 2 files changed, 3 insertions(+), 10 deletions(-)
bisect found first bad commit
----------------------------------------------------------------------
찾은 커밋   : r039 4187aab0
실제 버그   : r041 4b3da675
일치 여부   : 불일치
테스트 횟수 : 6회 (전수 조사라면 64회)
```

import조차 안 되는 `r039`가 bad로 확정되면서 탐색 범위가 그 앞쪽으로 잘렸고, 실제 버그 커밋보다 두 칸 앞을 범인으로 지목했다. 더 나쁜 건 이 과정에서 **에러도 경고도 나지 않는다**는 점이다. bisect는 성공적으로 끝났다고 보고하고, 무고한 커밋의 diff를 들여다보며 시간을 쓰게 된다.

판정 불가와 실패를 구분하는 것이 정확도를 지킨다.

> 이 절의 출력은 [`code/output.txt`](code/output.txt)에 수행 기록으로 남아 있다.

## 실무에서 주의할 점

- **판정 스크립트를 저장소 밖에 둔다.** 저장소 안에 두면 체크아웃마다 사라지거나 옛 버전으로 덮인다. `git bisect run bash /abs/path/check.sh`처럼 절대 경로를 쓴다.
- **빌드 실패와 테스트 실패를 반드시 구분한다.** 대부분의 오탐은 여기서 나온다. 컴파일·의존성 설치·마이그레이션 실패는 전부 125다. 셸 스크립트라면 `make build || exit 125`가 첫 줄이 된다.
- **스크립트가 부작용을 남기지 않게 한다.** bisect는 같은 코드를 여러 번 오간다. DB에 데이터를 남기거나 전역 캐시를 오염시키면 뒤 단계 판정이 흔들린다. 매번 초기화하거나 격리된 환경에서 돌린다.
- **생성물이 남아 판정을 오염시키는 걸 막는다.** 체크아웃해도 `.pyc`, `node_modules`, 빌드 산출물은 그대로 남는다. 필요하면 스크립트 첫머리에 `git clean -xdf`를 넣되, 지워지면 안 되는 파일이 있는지 먼저 확인한다.
- **버그가 아닌 것도 찾을 수 있다.** "언제 느려졌나", "언제 고쳐졌나"처럼 good/bad가 어색한 경우 `git bisect start --term-old=fast --term-new=slow`로 용어를 바꿔 쓴다. 성능 회귀는 스크립트에서 임계값을 재고 초과 시 1을 돌려주면 된다.
- **머지가 많은 히스토리에서는 `--first-parent`를 고려한다.** 토픽 브랜치 내부 커밋까지 파고들면 후보가 불필요하게 늘어난다. 메인라인만 따라가면 "어느 PR이 범인인가"가 먼저 나온다.
- **중간에 틀렸으면 되돌릴 수 있다.** `git bisect log`로 진행 기록을 남기고, 판정을 잘못 입력했다면 로그를 고쳐 `git bisect replay`로 다시 돌린다. 처음부터 하지 않아도 된다.

## 정리

- `git bisect`는 커밋 히스토리 이분 탐색이다. 커밋 N개에서 `log2(N)`번이면 범인을 찾는다.
- `git bisect run`은 종료 코드로 판정을 자동화한다. 0=good, 1~124/126/127=bad, **125=skip**, 128 이상=중단.
- 빌드 불가 커밋에 125를 돌려주는 것이 정확도의 핵심이다. 1을 돌려주면 엉뚱한 커밋을 범인으로 지목한다.
- 실측: 커밋 64개 + skip 2회 → 테스트 9회로 정확한 커밋 특정. 전수 조사 대비 7분의 1이다.
- 판정 스크립트는 저장소 밖에 두고, 부작용을 남기지 않게 만든다.

## 참고 자료

- [git-bisect 매뉴얼](https://git-scm.com/docs/git-bisect)
- [git-bisect-lk2009 — 이분 탐색 알고리즘 설명](https://git-scm.com/docs/git-bisect-lk2009)
- [Pro Git — 7.10 Debugging with Git](https://git-scm.com/book/en/v2/Git-Tools-Debugging-with-Git)
