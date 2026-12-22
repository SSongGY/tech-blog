---
title: "같은 두 파일인데 git diff와 파이썬 difflib의 결과가 다른 이유 — Myers 알고리즘과 비교"
date: 2026-12-03
categories: [Tooling]
subcategory: diff
track: general
tags: [diff, algorithm, lcs, python]
description: "Myers 1986의 O(ND) 탐욕 알고리즘을 논문 그림 2 그대로 구현해 논문 예제 D=5를 재현하고, 무작위 2,000쌍에서 동적 계획법 최솟값과 전부 일치함을 확인했다. 같은 쌍에서 파이썬 difflib는 26%가 최소보다 긴 편집을 냈고, 줄 종류가 적은 300줄 파일에서는 자동 정크 휴리스틱 때문에 3줄 차이를 601줄 교체로 냈다."
difficulty: 중급
feature: diff-algorithm
environment: ["Python 3.13.5", "git 2.54.0.windows.1"]
verification: executed
verified: true
topic_id: gen-055
---

## 들어가며

이번 글에서는 diff 도구가 두 파일에서 바뀐 줄을 찾는 방식과, 도구마다 결과가 달라지는 이유를 다룬다.

다음 상황을 가정해 보자. 운영과 스테이징의 설정 파일을 비교하는 작은 도구를 파이썬 `difflib`로 만들었다.
표준 라이브러리에 있고 `unified_diff` 한 줄이면 `git diff`와 비슷한 모양이 나온다. 그런데 결과를 `git diff`와
나란히 놓으니 줄 수가 다르다. 같은 두 파일인데 한쪽은 "2줄 바뀜", 다른 쪽은 "4줄 바뀜"이라고 한다. 대개는 어느
쪽이 틀렸는지 따지지 않고 보기 좋은 쪽을 쓰는데, 줄 종류가 몇 가지 안 되는 파일에서는 difflib가 3줄 차이를
**601줄 교체**로 내놓기도 한다. 두 도구가 "바뀐 곳"을 찾는 방식이 다르기 때문이다.

## 개념

diff는 두 서열 A(길이 N)와 B(길이 M) 사이의 **최단 편집 스크립트**(SES, shortest edit script), 즉 삭제와
삽입만으로 A를 B로 바꾸는 가장 짧은 명령 목록을 찾는 문제다. 이것은 **최장 공통 부분열**(LCS) 문제와
같다. 공통 부분열 길이가 L이면 편집 수 D는 N + M − 2L이다. LCS를 구하는 교과서 방법은 N × M 칸 표를 채우는
동적 계획법이라 O(NM)이다.

Myers(1986)는 실제 diff에서 **작은 것은 N이 아니라 D**라는 점에 주목했다. 코드 한 파일을 고칠 때 바뀐 줄은
전체의 일부다. 그래서 D에 비례해 일하는 O(ND) 알고리즘을 냈고, 논문은 이것이 UNIX diff의 새 구현 바탕이
됐다고 적는다. 지금의 `git diff`도 기본 알고리즘 이름이 `myers`다.

파이썬 `difflib.SequenceMatcher`는 출발점이 다르다. 문서는 Ratcliff/Obershelp의 "게슈탈트 패턴 매칭"을
조금 다듬은 방식이라고 설명한다. **가장 긴 연속 일치 구간**을 먼저 찾고, 그 왼쪽과 오른쪽에 같은 일을
되풀이한다. 사람 눈에 "덩어리째 같다"로 보이는 결과를 내지만, 편집 수가 최소라는 보장은 목표에 없다.

## 구조

![논문 예제 A=abcabba, B=cbabac의 편집 그래프와 D=5 최단 경로](fig/edit-graph-paper-example.svg)

> **출처**: [E. W. Myers, "An O(ND) Difference Algorithm and Its Variations", Algorithmica 1(1986) §2 Edit Graphs, Fig. 1](https://publications.mpi-cbg.de/Myers_1986_6330.pdf), 경로는 실습 [1]

**편집 그래프**는 (0,0)에서 (N,M)까지의 격자다. 가로 변은 A의 글자 하나를 지우는 것, 세로 변은 B의 글자 하나를
넣는 것이고 비용이 1이다. a_x = b_y인 칸에는 대각선 변이 있고 비용이 0이다. 그러면 SES는 **가로·세로 변이
가장 적은 경로**다. 이 그림의 경로는 가로 3개·세로 2개로 D = 5이고, 지나간 대각선 네 칸이 공통 부분열
c·a·b·a다. 논문 그림 1의 트레이스 (3,1)(4,3)(5,4)(7,5)와 같다.

## 동작 원리

논문은 두 가지 관찰로 탐색 범위를 줄인다. **대각선 k = x − y**라 하면, 가로·세로 변을 D개 쓴 경로(D-경로)는
대각선 −D, −D+2, …, D 중 하나에서 끝난다(보조정리 1). 그리고 대각선 k에서 **가장 멀리 간** D-경로는,
k−1 또는 k+1에서 가장 멀리 간 (D−1)-경로에 변 하나를 붙이고 대각선을 끝까지 따라가면 얻어진다(보조정리 2).
대각선을 끝까지 따라가는 구간을 논문은 **뱀**(snake)이라 부른다.

그래서 D = 0, 1, 2, …로 늘려 가며 대각선마다 "가장 멀리 간 x" 하나만 배열 V에 남기면 된다. (N,M)에 처음
닿는 D가 답이다. 아래는 논문 그림 2를 옮긴 핵심이다.

```python
def myers_trace(a, b, counter=None):
    n, m = len(a), len(b)
    v = {1: 0}
    trace = []
    for d in range(n + m + 1):
        trace.append(dict(v))
        for k in range(-d, d + 1, 2):
            # 위(k+1)에서 내려오면 삽입, 왼쪽(k-1)에서 오면 삭제. 더 멀리 간 쪽을 고른다
            if k == -d or (k != d and v[k - 1] < v[k + 1]):
                x = v[k + 1]
            else:
                x = v[k - 1] + 1
            y = x - k
            while x < n and y < m and a[x] == b[y]:   # 뱀
                x, y = x + 1, y + 1
            v[k] = x
            if x >= n and y >= m:
                return d, trace
```

V만으로는 길이만 알 수 있으므로, 경로를 되짚으려고 D마다 V 사본(`trace`)을 남긴다. 논문은 이 방법에 O(D²)
공간이 든다고 적고, 선형 공간 변형(양 끝에서 동시에 탐색해 가운데 뱀을 찾는 분할 정복)을 따로 제시한다.

## 실습 예제

전체 소스: [`code/`](code/) · 실행 기록: [`code/output.txt`](code/output.txt)

```text
[1] 논문 예제 A=abcabba (N=7), B=cbabac (M=6)
    D = 5, 공통 부분열 = caba (길이 4), N+M-2L = 5
    편집 스크립트: -a -b =c +b =a =b -b =a +c
    difflib 편집 수 = 7

[2] 무작위 2,000쌍 (글자 a·b·c, 길이 4~12, 시드 1986) — Myers D 와 DP 최솟값
    D 가 N+M-2·LCS 와 다른 쌍: 0
```

편집 스크립트는 논문의 "1D, 2D, 3IB, 6D, 7IC"(1번·2번 삭제, 3번 뒤에 b 삽입, 6번 삭제, 7번 뒤에 c 삽입)와 같다.
무작위 2,000쌍에서 Myers의 D는 O(NM) 동적 계획법 값과 한 쌍도 어긋나지 않았다. difflib는 같은 예제에서 7을 냈다.

## 실무에서 주의할 점

**① difflib의 편집은 최소가 아니다 — 무작위 쌍의 26%.**

```text
[3] 같은 2,000쌍 — difflib 편집 수 - 최소 편집 수
    초과 0:  1479쌍
    초과 2:   383쌍
    초과 4:   103쌍
    초과 6:    29쌍
    초과 8:     6쌍
    초과가 있는 가장 짧은 쌍: A=caca, B=cbca
      Myers  D=2: =c -a +b =c =a
      difflib 4: insert(→cb) equal(ca) delete(ca→)
      difflib 가 처음 고른 가장 긴 연속 일치 블록: Match(a=0, b=2, size=2)
```

521쌍(26%)에서 difflib가 더 긴 편집을 냈다. `caca`→`cbca`는 a 하나를 b로 바꾸면 되는데(D = 2), difflib는
가장 긴 연속 일치인 `ca`를 A의 앞(0번)과 B의 뒤(2번)에 맞춰 버렸다. 그 블록을 기준으로 양쪽을 나누면 왼쪽엔
넣을 것만, 오른쪽엔 지울 것만 남아 4가 된다. 처음 고른 블록이 이후를 전부 정한다. 패치 크기나 "몇 줄
바뀌었나" 지표를 difflib로 세면 값이 부풀 수 있다.

**② 200줄을 넘으면 자동 정크 휴리스틱(너무 자주 나오는 줄을 비교 후보에서 빼는 어림 규칙)이 끼어든다.** 문서는 두 번째 서열이 200개 이상이면 1%를 넘게 나오는
항목을 정크로 본다고 적는다(3.2에서 `autojunk` 인자 추가).

```text
[4-1] 자동 정크 — 300줄 파일, 빈 줄이 매 5줄마다(20%), 가운데 3줄을 고침
    difflib autojunk=True : 편집 수   6, 정크로 본 줄 ['']
[4-2] 자동 정크 — 줄 종류가 5가지뿐인 300줄 파일, 삭제·삽입 3번 (시드 3)
    Myers D = 3  (A 300줄, B 301줄)
    difflib autojunk=True : 편집 수 601, 정크로 본 줄 ['', 'return x;', 'x++;', '{', '}']
    difflib autojunk=False: 편집 수   3, 정크로 본 줄 []
```

빈 줄 하나가 정크가 된 [4-1]은 결과가 그대로였다. 정크 줄은 일치를 시작하지 못할 뿐, 옆의 일치에 이어 붙을
수는 있기 때문이다. 그런데 줄 종류가 다섯 가지뿐인 [4-2]는 **다섯 가지가 전부 정크**가 되어 일치를 하나도
시작하지 못했고, 300줄 삭제 + 301줄 삽입을 냈다. 괄호·빈 줄·로그 한 줄처럼 반복이 많은 입력이면
`autojunk=False`를 준다.

**③ Myers의 일은 N·M이 아니라 D를 따른다.**

```text
[5] 일의 양 — N=2,000줄(서로 다른 줄), 삭제·삽입 e번 (시드 7)
        e      D       대각선 계산     뱀 전진 칸   (D+1)(D+2)/2          N·M
        1      1            3      1,999              3    3,998,000
      100     98        4,898      1,954          4,950    4,012,000
      500    470      110,933      1,753        111,156    3,952,000
```

대각선 계산 수는 논문이 안쪽 반복의 상한으로 든 (D+1)(D+2)/2에 붙어 늘었고, 뱀으로 전진한 칸 수는 D와
상관없이 약 N에 머물렀다. 논문이 기대 시간을 O(M + N + D²)로 적은 것(§4)과 같은 모양이다. 거꾸로 두 파일이 통째로 다르면 D가 N + M에 가까워져
O(NM)보다 나을 것이 없다. 자동 생성 파일이나 정렬 순서만 바뀐 파일이 그런 경우다.

**④ git의 알고리즘들도 같은 답을 내지 않는다.**

```text
[6] git diff --no-index --numstat — 추가+삭제 줄 수
    경우                             우리 Myers D      myers    minimal   patience  histogram
    논문 예제(글자 한 줄씩)                          5          5          5          5          7
    [3]의 가장 짧은 쌍                            2          2          2          2          2
    [4-2] 줄 종류 5가지                          3          3          3          3          3
    흔한 줄 5종 3,000줄, 400번 고침               368        368        368        368        368
```

git 2.54의 `myers`·`minimal`·`patience`는 다섯 경우 모두 최솟값을 냈고, `histogram`만 논문 예제에서 7을 냈다.
git 문서는 `histogram`을 patience 알고리즘을 "드물게 나오는 공통 요소"까지 다루도록 넓힌 것으로 설명하며, 최소를 약속하지 않는다. 같은 문서는 `minimal`을
"가장 작은 diff를 위해 시간을 더 쓴다"고 설명하므로, 기본 `myers`가 언제나 최소라는 보장은 아니다. 다만
이번 입력들에서는 둘이 갈리는 경우를 만들지 못했다. 리뷰용 diff와 크기 측정용 diff는 목적이 다르므로
알고리즘을 명시해 고정한다.

## 정리

- diff는 최단 편집 스크립트 문제이고, 편집 수 D = N + M − 2·LCS다.
- Myers는 대각선마다 가장 멀리 간 끝점만 남겨 D를 0부터 늘리며, 일이 D에 비례한다. 무작위 2,000쌍에서 DP 최솟값과 전부 일치했다.
- difflib는 가장 긴 연속 블록부터 고정하는 방식이라 26%의 쌍에서 최소보다 긴 편집을 냈다.
- 200줄 이상에서는 자동 정크가 반복 줄을 일치 후보에서 빼고, 줄 종류가 적으면 3줄 차이가 601줄 교체가 된다.
- git도 `histogram`은 최소가 아닌 답을 낼 수 있다. 수치를 비교할 때는 알고리즘을 고정한다.

## 참고 자료

- [E. W. Myers, "An O(ND) Difference Algorithm and Its Variations", Algorithmica 1(1986)](https://publications.mpi-cbg.de/Myers_1986_6330.pdf) — 편집 그래프(§2, 그림 1), 보조정리 1·2와 탐욕 알고리즘(§3, 그림 2), 기대 시간 O(N+D²)과 선형 공간 변형(§4)
- [Python 3.13 — difflib: SequenceMatcher](https://docs.python.org/3.13/library/difflib.html#difflib.SequenceMatcher) — Ratcliff/Obershelp 기반 설명, `autojunk` 인자와 200·1% 규칙
- [Python 3.13 — difflib: get_opcodes](https://docs.python.org/3.13/library/difflib.html#difflib.SequenceMatcher.get_opcodes) — replace·delete·insert·equal 튜플 정의
- [git-diff 문서 — --diff-algorithm](https://git-scm.com/docs/git-diff#Documentation/git-diff.txt---diff-algorithmpatienceminimalhistogrammyers) — myers·minimal·patience·histogram 설명 (웹 문서는 git 2.56 기준, 실습은 2.54.0)
