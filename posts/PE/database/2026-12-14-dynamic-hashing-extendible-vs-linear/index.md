---
title: "동적 해싱 — 확장성 해싱과 선형 해싱이 저장 공간을 늘리는 방식의 차이"
date: 2026-12-14
categories: [PE]
subcategory: database
track: pe
tags: [정보관리기술사, database, dynamic-hashing, linear-hashing, 개념정리]
description: "확장성 해싱과 선형 해싱을 디렉터리 유무·분할 대상·넘침 처리·성장 모양 4가지로 대비했다. 교재 예제를 그대로 재현해 검산하고, 같은 키 2만 개를 넣어 보니 선형 해싱은 분할을 넘침과 떼어 놓은 대가로 오버플로 페이지가 주 페이지의 31%였고, 같은 해시값 40개는 확장성 해싱의 디렉터리를 8,192칸에서 65,536칸으로 키웠다."
difficulty: 중급
environment: ["Ramakrishnan & Gehrke DBMS 11장 강의 슬라이드 (2002)", "NIST DADS linear hashing (2006-07-25 수정)", "PostgreSQL 16 hash index README", "Python 3.13.5"]
verification: executed
verified: true
topic_id: pe-352
---

## 들어가며

이번 글에서는 데이터가 늘어날 때 해시 색인의 버킷(bucket, 해시값이 같은 자리로 모인 항목을 담는 칸)을 조금씩 늘리는 두 방법, 확장성 해싱과 선형 해싱을 다룬다.

다음 상황을 가정해 보자. 회원 번호로 한 건씩 찾는 파일을 버킷 수를 정해 두고 만들었는데, 회원이 늘면서 칸마다 넘친
항목이 길게 이어져 조회가 느려진다. 버킷 수를 2배로 늘리면 풀리지만, 그러면 모든 키의 주소가 바뀌어 파일 전체를 읽고
다시 써야 하고 회원이 늘 때마다 이 작업을 또 해야 한다. 두 방법은 한 번에 버킷 하나만 나누는 대신 치르는 비용이 서로 다르다.
확장성 해싱의 구조는 [기출 답안](../../exam/2026-12-11-extendible-hashing-split-overflow/index.md)에서 다뤘으므로, 이 글은 선형 해싱의
주소 계산과 **두 기법이 각각 어떤 상황에서 비용을 치르는지**에 집중한다. 시험에서도 둘의 차이를 표로 묻는다.

> 교재 예제 재현과 비교 수치는 Python 3.13.5로 두 기법을 그대로 구현해 센 결과다. 소스는 [`code/`](code/),
> 실행 기록 전체는 [`code/output.txt`](code/output.txt)에 있다. 디스크 I/O를 잰 것이 아니라 페이지 수를 센 것이다.
> 원 논문(Litwin 1980)은 본문을 구하지 못해 NIST 사전의 인용과 Ramakrishnan·Gehrke 교재 슬라이드를 근거로 했다.

## 정의

> **동적 해싱**은 데이터 양에 맞춰 버킷 수를 전체 재구성 없이 늘리고 줄이는 해싱 기법이다.
> **확장성 해싱**은 해시값의 하위 비트를 색인으로 쓰는 디렉터리(directory, 해시값마다 버킷 위치를 적어 둔 표)를 두고 넘친 버킷만 분할하며, **선형 해싱**은 디렉터리 없이
> 해시 함수족 h<sub>i</sub>(k) = h(k) mod 2<sup>i</sup>N 과 분할 포인터(Next)로 버킷을 **하나씩 차례대로** 분할한다.
> (Ramakrishnan·Gehrke 11장 슬라이드, NIST DADS)

NIST 사전은 선형 해싱을 "한 칸씩 커지는 동적 해시 표"로 정의하고 **점진적 해싱**(incremental hashing)이라는 다른 이름도 싣는다.

## 등장 배경

| 이전 방식 | 문제 | 동적 해싱의 답 |
|---|---|---|
| 정적 해싱 | 버킷 수 고정, 오버플로 체인이 길어진다 | 버킷을 늘린다 |
| 버킷 수 2배 재구성 | 모든 페이지를 읽고 다시 쓴다 | 한 번에 **버킷 하나**만 나눈다 |
| 확장성 해싱 | 디렉터리가 2배씩 뛰고, 해시값이 몰리면 크게 자란다 | 선형 해싱은 디렉터리를 없앤다 |

교재 슬라이드는 선형 해싱이 **디렉터리 없이** 긴 오버플로 체인 문제를 다루고 중복도 처리한다고 소개한다.

## 구성요소 / 절차

### 가. 선형 해싱 구성요소 — 5가지

| 구성요소 | 역할 |
|---|---|
| ① 해시 함수족 h<sub>0</sub>, h<sub>1</sub>, … | h<sub>i+1</sub>은 h<sub>i</sub>의 범위를 2배로 넓힌다. N = 2<sup>d0</sup>이면 하위 d0+i 비트를 보는 것과 같다 |
| ② Level | 현재 라운드 번호. 이번 라운드의 기본 함수는 h<sub>Level</sub> |
| ③ Next | 다음에 나눌 버킷 번호. 0 ~ Next−1은 이번 라운드에 이미 나뉘었다 |
| ④ 주 페이지(버킷) | 번호 순서대로 할당되므로 i번째 버킷을 계산으로 찾는다. 이것이 디렉터리를 없애는 근거다 |
| ⑤ 오버플로 페이지 | 차례가 오기 전에 넘친 항목을 받는다 |

### 나. 연산 절차 — 3단계

1. **조회**: b = h<sub>Level</sub>(k). b < Next 면 이미 나뉜 버킷이므로 b = h<sub>Level+1</sub>(k)로 다시 계산한다.
2. **삽입**: 위와 같이 버킷을 찾는다. 차 있으면 오버플로 페이지에 넣고, **넘친 버킷과 상관없이** Next 버킷을 h<sub>Level+1</sub>로 나눈 뒤 Next를 1 늘린다.
3. **라운드 종료**: Next가 라운드 시작 때의 버킷 수에 닿으면 Level을 1 올리고 Next를 0으로 돌린다.

교재는 분할을 일으키는 기준을 **고를 수 있다**고 적는다. 넘칠 때마다 나눌 수도, 적재율(load factor, 칸이 찬 정도)이 기준을 넘을 때 나눌 수도 있다.

## 도식

![선형 해싱의 라운드 중간 상태 — Next 포인터, 짝 버킷, 넘침 페이지](fig/linear-hashing-round.svg)

> **출처**: [Ramakrishnan & Gehrke, Database Management Systems Ch.11 Hash-Based Indexes 슬라이드 — Linear Hashing (Contd.), Overview of LH File, Example of Linear Hashing](https://cs.cornell.edu/courses/cs432/2002fa/slides/Chapter11.pdf) · [NIST DADS, linear hashing](https://xlinux.nist.gov/dads/HTML/linearHashing.html). 버킷 내용은 실습 1에서 슬라이드 예제의 키를 43·37·29·22까지 넣은 상태다.

답안에는 위 줄(라운드 시작 버킷), 아래 줄(짝 버킷), Next 화살표, 넘침 페이지 하나만 그리면 된다.

## 검산 — 교재 예제와 같은 키 2만 개

슬라이드 예제(버킷 4개, 용량 4)에 43·37·29·22·66·34·50을 차례로 넣었다.

```text
  LH: insert 43 -> 버킷 3  (버킷 0 분할 → 0·4)  Level 0, Next 1
  LH: insert 29 -> 버킷 1  (버킷 1 분할 → 1·5)  Level 0, Next 2
  LH: insert 22 -> 버킷 2  (버킷 2 분할 → 2·6)  Level 0, Next 3
  LH: insert 50 -> 버킷 2  (버킷 3 분할 → 3·7, 라운드 끝: Level 1, Next 0)  Level 1, Next 0
```

43은 버킷 3에 넘쳤는데 나뉜 것은 버킷 0이다. 마지막 상태(Level 1, Next 0, 버킷 2에 넘친 50, 버킷 3이 35·11·43과 31·7로 갈림)가
슬라이드 "End of a Round" 그림과 같았다. 확장성 해싱도 슬라이드대로 20을 넣자 디렉터리가 8칸이 되고 버킷 A가 32·16과 4·12·20으로 갈렸다.

같은 키를 두 기법에 넣어 센 결과다(용량 4).

| 상황 | 기법 | 주 페이지 | 오버플로 | 디렉터리 | 조회 평균 |
|---|---|---|---|---|---|
| 고른 해시값 20,000개 | 확장성 | 7,712 | 0 | 8,192칸 | 2.000쪽(디렉터리 포함) |
| | 선형(넘칠 때마다) | 6,055 | 1,887 | 없음 | 1.094쪽 |
| 같은 해시값 40개 섞음 | 확장성 | 7,675 | 10 | **65,536칸** | 2.000쪽 |
| | 선형(넘칠 때마다) | 6,039 | 1,889 | 없음 | 1.095쪽 |

예상과 달랐던 것은 두 가지다. 첫째, 선형 해싱의 체인은 가장 길어도 2쪽이었지만 **오버플로 페이지 수는 주 페이지의 31%**였다.
차례가 올 때까지 넘침을 오버플로로 받는 설계의 대가다. 둘째, 같은 해시값 40개 때문에 확장성 해싱은 디렉터리를 상한(전역 깊이 16)까지
14번 2배로 늘렸는데, 그 버킷은 결국 11쪽짜리 체인이 됐다. 선형 해싱도 같은 버킷이 11쪽이었다. **같은 해시값은 어느 기법으로도 갈라지지
않고**, 차이는 디렉터리를 키우느냐 마느냐뿐이었다. 분할 기준을 적재율 0.8·0.9로 바꿔도 이용률은 0.628~0.634로 거의 같았다.

## 비교

| 비교 항목 | 확장성 해싱 (Fagin 외 1979) | 선형 해싱 (Litwin 1980) |
|---|---|---|
| ① 디렉터리 | 있다. 2<sup>전역 깊이</sup>칸 | 없다. 버킷 번호를 계산한다 |
| ② 분할 대상 | **넘친 버킷** | 넘친 버킷과 무관하게 **Next 버킷**(라운드 로빈) |
| ③ 넘침 처리 | 분할. 같은 해시값만 오버플로 | 일단 오버플로 페이지, 차례가 오면 분할 |
| ④ 성장 모양 | 디렉터리가 2배씩 뛴다 | 버킷이 하나씩 는다 |
| 조회 | 디렉터리 + 버킷(디렉터리가 메모리에 있으면 1쪽) | 버킷 + 오버플로 체인 |
| 해시값이 몰릴 때 | 디렉터리가 크게 자란다 | 그 버킷의 체인이 길어진다 |

교재는 선형 해싱을 "확장성 해싱의 변형"으로도 설명한다. 디렉터리를 한 번에 2배로 만드는 대신 **나뉜 버킷의 칸만 하나씩** 만들고,
버킷을 번호 순서로 할당하면 디렉터리 자체가 필요 없어진다는 것이다.

## 적용 시 고려사항

| 고려사항 | 판단할 것 |
|---|---|
| ① 메모리 | 확장성 해싱은 디렉터리가 메모리에 들어가야 1쪽 조회가 된다. 해시값이 몰리면 디렉터리가 키 수와 무관하게 커진다 |
| ② 해시 분포와 중복 | 같은 해시값은 두 기법 모두 체인으로 남는다. 중복이 많은 컬럼은 해시 색인 대신 B+트리를 쓴다 |
| ③ 분할 기준 | 선형 해싱은 넘칠 때·적재율 초과 등 기준을 고른다. 이 예제에서는 기준을 바꿔도 이용률 차이가 0.006 안이었다 |
| ④ 축소 | PostgreSQL 16 해시 색인은 적재율 목표를 넘기면 기존 버킷 하나를 나누고 오버플로 페이지를 쓰지만, **버킷 병합이 없어** 버킷 수가 줄지 않는다(README) |

## 정리

- **두 가지 동적 해싱**: 디렉터리로 넘친 버킷만 나누는 확장성, 디렉터리 없이 Next 버킷을 차례로 나누는 선형.
- **선형 해싱 5요소**: 해시 함수족 · Level · Next · 주 페이지 · 오버플로 페이지. 조회는 "h<sub>Level</sub>, Next보다 작으면 h<sub>Level+1</sub>".
- **비교 4축**: 디렉터리 · 분할 대상 · 넘침 처리 · 성장 모양.
- 같은 해시값은 어느 쪽도 못 가른다. 확장성은 디렉터리를, 선형은 오버플로 페이지를 비용으로 낸다.

> 기출 답안: [기출문제 — 확장성 해싱(Extendible Hashing)의 구성요소와 충돌회피 기법](../../exam/2026-12-11-extendible-hashing-split-overflow/index.md) · 개념 정리: [인덱스 구조 비교 — B+트리, 해시, 비트맵은 각각 어떤 조회에 맞는가](../2026-10-26-index-structure-comparison/index.md)

## 참고 자료

- [Ramakrishnan, R. & Gehrke, J., Database Management Systems, Ch.11 Hash-Based Indexes 강의 슬라이드 (Cornell CS432, 2002)](https://cs.cornell.edu/courses/cs432/2002fa/slides/Chapter11.pdf) — Linear Hashing, Overview of LH File, Example of Linear Hashing, End of a Round, LH Described as a Variant of EH, Summary
- [NIST Dictionary of Algorithms and Data Structures, linear hashing (Paul E. Black, 2006-07-25 수정)](https://xlinux.nist.gov/dads/HTML/linearHashing.html) — 정의, 점진적 해싱이라는 별칭, Litwin 1980(VLDB 6차 학술대회 212–223쪽) 인용
- [NIST DADS, extendible hashing (2021-08-17 수정)](https://xlinux.nist.gov/dads/HTML/extendibleHashing.html) — 디렉터리 분할·2배
- [PostgreSQL 16 src/backend/access/hash/README](https://raw.githubusercontent.com/postgres/postgres/REL_16_STABLE/src/backend/access/hash/README) — 적재율 목표 초과 시 버킷 하나 분할, 오버플로 페이지, 버킷 병합 없음
