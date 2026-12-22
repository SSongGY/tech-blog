---
title: "가비지 컬렉션 알고리즘 — 참조 계수·마크 앤 스윕·복사·세대별 수집"
date: 2026-11-29
categories: [PE]
subcategory: system
track: pe
tags: [정보관리기술사, system, garbage-collection, memory-management, 개념정리]
description: "가비지 컬렉션을 도달할 수 없는 객체를 런타임이 찾아 회수하는 자동 메모리 관리로 정의하고, 참조 계수·마크 앤 스윕·복사·세대별 수집 4가지가 순환 참조·단편화·훑는 범위에서 무엇을 얻고 잃는지 정리했다. CPython에서 순환이 참조 계수로 회수되지 않고 gc.collect()가 2개를 찾는 것을 확인하고, 16칸 가상 힙에서 스윕 뒤 빈 칸 9개로도 크기 4를 못 놓는 단편화를 직접 계산했다."
difficulty: 중급
feature: garbage-collection
environment: ["Python 3.13.5", "CPython InternalDocs garbage_collector.md (main, 2026-11 열람)", "Oracle JDK 25 HotSpot GC Tuning Guide"]
verification: executed
verified: true
topic_id: pe-310
---

> 정의는 Oracle GC 튜닝 가이드, CPython의 순환 탐지 절차와 세대 구성은 CPython 설계 문서와 `gc` 모듈 문서,
> HotSpot의 세대 구조와 수집기 목록은 JDK 25 GC 튜닝 가이드에서 확인했다. 네 방식의 원 논문은 Crossref로
> 서지 정보만 확인했고 본문은 읽지 않았다. 동작 비교는 [`code/gc_demo.py`](code/gc_demo.py)로 계산해
> [`code/output.txt`](code/output.txt)에 남긴 값이다.

## 들어가며

이번 글에서는 가비지 컬렉션 방식 4가지가 무엇으로 쓰지 않는 객체를 판단하고, 그 대가로 무엇을 잃는지를 다룬다.

다음 상황을 가정해 보자. Python으로 만든 서비스의 지연을 줄이려고 담당자가 순환 수집기를 껐다. 처음에는 문제가
없었지만 며칠이 지나자 메모리 사용량이 계속 늘어난다. 흔히 메모리를 늘리거나 매일 새벽 프로세스를 재시작해
버티는데, 부모와 자식이 서로를 가리키는 객체가 회수되지 않고 쌓이는 원인은 그대로 남는다. 참조 수를 세는 방식은 서로
가리키는 객체를 회수하지 못한다는 점을 알아야 원인에 닿는다. 시험에서는 메모리 누수의 언어별 해결 방안을 물으며 GC
방식의 차이를 설명하게 한다.

## 정의

**가비지 컬렉션(GC)은 프로그램이 더 이상 참조로 닿을 수 없는 객체를 런타임이 찾아내 그 메모리를 회수하는 자동
메모리 관리 방식이다.**

Oracle의 GC 튜닝 가이드는 가비지 컬렉터의 일을 운영체제에서 메모리를 얻어 애플리케이션에 나눠 주고, 그중 어느
부분이 아직 쓰이는지 판단해 나머지를 회수하는 것으로 적는다(What Is a Garbage Collector?). 핵심은 "아직 쓰이는지"를
**참조로 닿을 수 있는지(도달 가능성)** 로 바꿔 판단한다는 점이다. 프로그래머가 다시 쓰지 않을 객체라도 참조가
남아 있으면 GC는 회수하지 않는다.

## 등장 배경

수동 해제(`malloc`/`free`)에는 두 종류의 실수가 따른다. 해제를 빠뜨리면 누수, 아직 쓰는 객체를 해제하면 해제 후
사용(use-after-free)이다. 리스트처럼 여러 곳에서 같은 구조를 공유하는 프로그램에서는 "언제 마지막 사용자가
사라지는가"를 사람이 추적하기 어렵다. 1960년 LISP 구현을 다룬 McCarthy의 논문과 같은 해 Collins의 논문이 각각
추적 방식과 참조 계수 방식의 출발점으로 꼽히고, 이후 Cheney(1970)의 복사 수집, Lieberman·Hewitt(1983)와
Ungar(1984)의 수명 기반 세대 수집이 앞 방식들의 약점을 보완하며 나왔다.

## 구성요소 — 공통 3요소와 방식 4가지

어느 방식이든 **3가지**를 정해야 한다.

| 요소 | 뜻 |
|---|---|
| ① 루트 집합 | 무조건 살아 있다고 보는 출발점. 스택의 지역 변수, 전역 변수, 레지스터 |
| ② 도달 가능성 판단 | 루트에서 참조를 따라 닿는가. 직접 세거나(계수) 따라가 본다(추적) |
| ③ 회수와 배치 | 죽은 객체 자리를 빈 목록에 넣을지, 산 객체를 옮겨 모을지 |

판단 방법과 배치 방법의 조합으로 방식은 **4가지**로 나뉜다.

| 방식 | 판단 | 회수 절차 | 얻는 것 | 잃는 것 |
|---|---|---|---|---|
| ① 참조 계수 | 객체마다 자기를 가리키는 참조 수를 센다 | 계수가 0이 되는 순간 해제 | 즉시 회수, 정지가 짧다 | **순환 참조를 못 잡는다**, 대입마다 계수 갱신 |
| ② 마크 앤 스윕 | 루트에서 추적해 산 것에 표시 | 힙 전체를 훑어 표시 없는 것을 빈 목록에 | 순환도 회수, 객체를 옮기지 않는다 | **단편화**, 스윕이 힙 크기에 비례 |
| ③ 복사 | 루트에서 추적 | 산 것만 다른 공간으로 옮기고 원래 공간을 통째로 비움 | 빈 공간이 연속, 일이 산 객체 수에 비례 | 옮길 공간을 비워 둬야 한다, 객체 주소가 바뀐다 |
| ④ 세대별 | 추적, 단 젊은 세대만 자주 | 젊은 세대에서 살아남으면 오래된 세대로 승격 | 짧게 사는 객체가 많으면 훑는 양이 준다 | 오래된 세대 → 젊은 세대 참조를 따로 기록해야 한다 |

④는 ②·③과 같은 층위가 아니라 그 위에 얹는 전략이다. HotSpot은 젊은 세대를 eden(새 객체가 놓이는 곳)과 survivor(수집에서 살아남은 객체를 옮겨 두는 곳) 공간 2개로 나누고,
젊은 세대가 차면 minor 수집을, 힙 전체를 대상으로는 major 수집을 한다(JDK 25 튜닝 가이드, Generations).
근거는 대부분의 객체가 짧게만 산다는 **약한 세대 가설**이다.

## 도식

![GC 방식의 분류 — 참조 계수와 추적, 그리고 세대별 수집](fig/gc-algorithm-families.svg)

> **출처**: [Oracle JDK 25 GC Tuning Guide — Garbage Collector Implementation (Generations)](https://docs.oracle.com/en/java/javase/25/gctuning/garbage-collector-implementation.html), [CPython InternalDocs — Garbage collector design (Identifying reference cycles, Optimization: generations)](https://github.com/python/cpython/blob/main/InternalDocs/garbage_collector.md)

답안지에는 위의 판단 방식 두 갈래와 그 아래 ②·③, 맨 아래 ④를 그리고, 점선 상자로 CPython이 ①과 추적을 섞어
쓴다는 것을 덧붙인다.

## 직접 확인 — CPython과 16칸 가상 힙

전체 소스: [`code/`](code/) · 실행 기록: [`code/output.txt`](code/output.txt)

**참조 계수와 순환.** Python 3.13.5에서 객체 하나를 지우면 바로 회수됐다. 서로를 가리키는 두 객체는 `del` 뒤에도
남았고, `gc.collect()`가 도달 불가 객체 2개를 찾아 회수했다.

```text
Python 3.13.5  gc.get_threshold() = (2000, 10, 10)
  del 직후 x 회수 여부: False  (서로를 가리켜 계수가 1로 남는다)
  gc.collect() 가 찾은 도달 불가 객체 수: 2, x 회수 여부: True
```

CPython 설계 문서가 밝힌 순환 탐지 절차는 **5단계**다. ① 컨테이너 객체의 참조 계수를 `gc_ref`로 복사하고, ② 각
객체가 가리키는 대상의 `gc_ref`를 1씩 빼 집합 안쪽 참조를 지운다. ③ `gc_ref > 0`인 객체는 바깥에서 참조되므로 산
것이다. ④ `gc_ref == 0`인 객체를 잠정 도달 불가 목록으로 옮기고, ⑤ 산 객체에서 닿는 것을 되돌린 뒤 남은 것을
회수한다. ②·③에서 참조 계수로부터 안쪽 참조를 빼 바깥 참조를 알아내므로, 루트를 따로 나열하지 않고도
바깥에서 닿는 객체를 가려낸다.

**세 방식이 남기는 힙.** 루트는 A·G, D는 아무도 가리키지 않고 E·F는 서로만 가리킨다.

```text
  수집 전            AADDBEECCFFGG...
  참조 계수          AA..BEECCFFGG...   남은 객체 ['A', 'B', 'C', 'E', 'F', 'G']  <- E·F 순환이 남는다
  마크 앤 스윕       AA..B..CC..GG...   표시 4개, 스윕이 훑은 객체 7개, 빈 구멍 [2, 2, 2, 3]
  복사 (Cheney)      AAGGBCC.........   복사 4개 = 살아 있는 것만, 빈 공간 [9]
  마크 앤 스윕: 빈 칸 합 9, 가장 큰 구멍 3 -> 실패 (단편화)
  복사       : 빈 칸 합 9, 가장 큰 구멍 9 -> 성공
```

빈 칸은 둘 다 9개인데 마크 앤 스윕은 구멍이 넷으로 흩어져 크기 4를 놓지 못한다. 복사는 산 4개만 옮기고 끝났지만,
마크 앤 스윕의 스윕은 죽은 것까지 7개를 다 훑었다. 복사 결과의 순서 A·G·B·C는 Cheney 방식의 너비 우선 탐색 순서다.

**세대별.** 주기마다 100개를 만들고 5개만 오래 살린 20주기에서, 매번 전체를 훑으면 2,950개, 젊은 세대만 훑으면
2,000개를 봤다. 가설이 맞는 만큼 차이가 커지고, 오래 사는 비율이 높으면 줄어든다.

## 비교 — 같은 런타임 안의 조합

| 구분 | CPython (기본 빌드) | CPython (free-threaded) | HotSpot JVM |
|---|---|---|---|
| 주 방식 | 참조 계수 | 참조 계수 | 추적 |
| 순환 처리 | 순환 수집기(보충) | 순환 수집기 | 추적이므로 따로 없음 |
| 세대 | 3세대 (0·1·2) | **세대 없이 힙 전체** | young(eden + survivor 2) · old |
| 근거 | 설계 문서 Optimization: generations | 같은 절 | 튜닝 가이드 Generations |

HotSpot 안에서도 수집기를 고른다. JDK 25 튜닝 가이드는 Serial, Parallel, G1, ZGC를 들고, 대부분의 하드웨어·OS
구성에서 G1이 기본으로 선택된다고 적는다(Available Collectors). CPython의 `gc` 문서는 3.14에서 세 번째 임곗값을
무시하도록 바꿨다가 3.14.5에서 3.13 동작으로 되돌렸다고 기록한다. **같은 언어라도 판과 빌드에 따라 GC가 다르다.**

## 적용 시 고려사항

**① GC가 있어도 누수는 남는다.** GC는 도달 불가만 회수한다. 캐시·리스너 목록·정적 컬렉션이 참조를 쥐고 있으면
다시 쓰지 않을 객체도 살아 있다. 이런 참조는 약한 참조(가리키고 있어도 회수를 막지 않는 참조)로 바꾸거나 수명을 명시적으로 끊는다.

**② 순환을 만드는 구조를 알고 쓴다.** 참조 계수 기반 런타임에서 부모·자식이 서로를 가리키는 트리, 콜백이 자신을
쥔 객체를 다시 가리키는 구조는 순환 수집기가 돌 때까지 남는다. 계산에서 `gc.collect()` 전까지 회수되지 않은
것이 그것이다. 순환 수집기를 끄는 최적화는 이런 구조가 없다고 확신할 때만 한다.

**③ 무엇을 줄일지 먼저 정한다.** 정지 시간, 처리량, 메모리 사용량은 함께 좋아지지 않는다. 복사는 산 객체만큼만
일하지만 옮길 공간을 비워 둬야 하고, 마크 앤 스윕은 공간을 아끼지만 단편화를 남긴다. 수집기와 힙 크기를
고르기 전에 서비스가 어느 쪽을 더 견디지 못하는지 정한다.

**④ 객체 수명 분포를 측정한다.** 세대별 수집은 가설이 맞을 때만 이득이다. 오래 사는 객체를 대량으로 만드는
배치 작업에서는 젊은 세대에서 승격되는 비용만 는다. GC 로그나 `gc.get_count()`로 실제 분포를 보고 판단한다.

> 기출 답안: [기출문제 — 동적 메모리 할당의 필요성, 메모리 누수의 문제, 언어별 해결 방안](../../exam/2026-11-28-dynamic-memory-allocation-leak-solutions/index.md)

## 정리

- **정의**: 참조로 닿을 수 없는 객체를 런타임이 찾아 회수하는 자동 메모리 관리.
- **공통 3요소** — 루트 집합, 도달 가능성 판단, 회수와 배치. "**루·판·회**".
- **4방식** — 참조 계수(순환 못 잡음), 마크 앤 스윕(단편화), 복사(공간 예비), 세대별(가설 의존). "**계·마·복·세**".
- **판단 방식은 2갈래** — 직접 세기(계수)와 따라가기(추적). 세대별은 추적 위에 얹는 전략이다.
- CPython은 참조 계수 + 순환 수집기, HotSpot은 세대별 추적. 판과 빌드마다 다르다.

## 참고 자료

- [Oracle Java SE 21 GC Tuning Guide — Introduction to Garbage Collection Tuning (What Is a Garbage Collector?)](https://docs.oracle.com/en/java/javase/21/gctuning/introduction-garbage-collection-tuning.html) — 가비지 컬렉터의 일
- [Oracle JDK 25 GC Tuning Guide — Garbage Collector Implementation](https://docs.oracle.com/en/java/javase/25/gctuning/garbage-collector-implementation.html) — 약한 세대 가설, eden + survivor 2개, minor·major 수집
- [Oracle JDK 25 GC Tuning Guide — Available Collectors](https://docs.oracle.com/en/java/javase/25/gctuning/available-collectors.html) — Serial·Parallel·G1·ZGC, G1 기본 선택
- [CPython InternalDocs — Garbage collector design (main 브랜치)](https://github.com/python/cpython/blob/main/InternalDocs/garbage_collector.md) — 순환 탐지 절차(Identifying reference cycles), 3세대와 free-threaded 빌드(Optimization: generations)
- [Python 3.13 Library — gc: Garbage Collector interface](https://docs.python.org/3.13/library/gc.html) — 임곗값의 뜻, 3.14·3.14.5 변경 이력은 [최신판 문서](https://docs.python.org/3/library/gc.html)
- [J. McCarthy, "Recursive functions of symbolic expressions and their computation by machine, Part I", *CACM* 3(4), 184–195 (1960)](https://doi.org/10.1145/367177.367199)
- [G. E. Collins, "A method for overlapping and erasure of lists", *CACM* 3(12), 655–657 (1960)](https://doi.org/10.1145/367487.367501)
- [C. J. Cheney, "A nonrecursive list compacting algorithm", *CACM* 13(11), 677–678 (1970)](https://doi.org/10.1145/362790.362798)
- [H. Lieberman, C. Hewitt, "A real-time garbage collector based on the lifetimes of objects", *CACM* 26(6), 419–429 (1983)](https://doi.org/10.1145/358141.358147)
- [D. Ungar, "Generation Scavenging: A non-disruptive high performance storage reclamation algorithm", SDE 1, 157–167 (1984)](https://doi.org/10.1145/800020.808261)
- 같은 저장소: [기출문제 — 동적 메모리 할당의 필요성, 메모리 누수의 문제, 언어별 해결 방안](../../exam/2026-11-28-dynamic-memory-allocation-leak-solutions/index.md), [동적 메모리 할당기의 구조 — brk·mmap과 아레나](../2026-11-04-dynamic-memory-allocator-brk-mmap-arena/index.md)
