---
title: "기출문제 — 다차원 색인 구조의 개념, 유형, 활용 사례"
date: 2026-12-26
categories: [PE]
subcategory: exam
track: exam
exam_kind: essay
tags: [정보관리기술사, 기출문제, multidimensional-index, r-tree, kd-tree, spatial-index]
description: "B-tree와 해시가 여러 차원에 걸린 영역 검색을 못 받는 이유에서 출발해, 다차원 색인 구조를 공간 분할·데이터 분할·선형화·근사 네 유형으로 나누고 k-d 트리·그리드 파일·R-tree의 구조와 PostgreSQL 16·MySQL 8.4·SQLite의 구현 사례까지 정리한 논술형 답안."
difficulty: 중급
environment: ["Guttman, R-Trees, SIGMOD 1984", "Bentley, CACM 18(9), 1975", "Nievergelt et al., ACM TODS 9(1), 1984", "Weber et al., VLDB 1998", "PostgreSQL 16 문서 11.2절·68장·69장 (2026-12-26 확인)", "MySQL 8.4 Reference Manual 13.4.10 (2026-12-26 확인)", "SQLite R*Tree Module 문서 (2026-12-26 확인)"]
verification: manual-only
verified: true
---

> **실행 검증 없음.** 구조와 성질은 원 논문(Guttman 1984, Bentley 1975, Nievergelt 외 1984,
> Weber 외 1998)에, 제품 동작은 PostgreSQL 16·MySQL 8.4·SQLite·Delta Lake·pgvector 공식 문서에
> 적힌 내용을 근거로 썼다. R-tree를 SQLite에서 실제로 돌린 결과는
> [기간이 겹치는 예약을 빠르게 찾는 방법 — SQLite R*Tree](../../../Database/sql-basics/2026-11-03-rtree-overlapping-ranges/index.md)에 있다.

이번 기출문제는 다차원 색인 구조의 **개념, 유형, 활용 사례** 세 가지를 묻는다. 구조 이름을
나열하는 것으로는 유형을 설명한 것이 되지 않는다. 점수는 **무엇을 기준으로 유형을 나누는지**를
먼저 세우고, 유형마다 대표 구조 하나의 동작을 적은 뒤, 그 구조가 실제 DBMS의 어느 색인으로
구현돼 있는지까지 잇는 데서 갈린다.

---

## Ⅰ. 다차원 색인 구조의 개념

### 가. 정의

**다차원 색인 구조**(multidimensional index structure)는 둘 이상의 속성(차원)으로 이뤄진 키
공간에서, **여러 차원에 동시에 걸린 조건**(영역·부분 일치·최근접 이웃)을 만족하는 레코드를
전체를 읽지 않고 찾도록 공간이나 데이터를 나눠 저장한 접근 구조이다.

> 표준이 정한 정의는 없다. Guttman(1984)이 초록에서 든 요구(공간 위치에 따라 데이터 항목을
> 빠르게 찾는 색인)와 Bentley(1975)가 초록에서 든 요구(k개 키를 가진 레코드의 연관 검색)를
> 합쳐 한 문장으로 적었다.

### 나. 1차원 색인으로 처리하지 못하는 이유 — 2가지

Guttman은 서론(1절)에서 기존 색인이 다차원 공간 검색에 맞지 않는 이유를 구조별로 적는다.

| 기존 구조 | 못 받는 이유 |
|---|---|
| 해시 테이블 | 값이 정확히 일치해야 찾는다. 영역(범위) 검색이 필요한 곳에 쓸 수 없다 |
| B-tree·ISAM | 키를 한 줄로 세운 순서에 기대는데, 탐색 공간이 다차원이라 그 순서가 없다 |

`(x, y)` 결합 색인을 B-tree로 만들어도 사정은 같다. 앞 컬럼 `x`로만 정렬 범위가 좁혀지고
`y` 조건은 그 범위 안을 전부 읽으며 걸러야 한다.

### 다. 처리하는 질의 — 4가지

- ① **영역 질의**: 주어진 사각형과 겹치는 객체를 전부 찾는다 (Guttman 3.1절)
- ② **부분 일치 질의**: k개 키 중 t개만 지정해 찾는다 (Bentley 초록)
- ③ **최근접 이웃 질의**: 질의 점에서 가장 가까운 레코드를 찾는다 (Bentley 초록)
- ④ **포함 질의**: 질의 영역에 완전히 들어가는 객체, 또는 질의 영역을 포함하는 객체를 찾는다
  (Guttman 3.4절)

## Ⅱ. 다차원 색인 구조의 유형

### 가. 분류 기준 — 2가지

- ① **대상 데이터**: 크기가 없는 **점**인가, 넓이를 가진 **영역 객체**인가. Guttman은 지도의
  행정 구역처럼 넓이가 있는 객체는 점 위치로 잘 표현되지 않는다고 적고, 점 전용 구조와
  구분한다(1절)
- ② **나누는 대상**: **공간**을 나누는가, **데이터**를 묶는가. Weber 외(1998)는 서론(1절)에서
  데이터 분포와 무관하게 정해진 선으로 공간을 나누는 **공간 분할**(space-partitioning) 방식과,
  들어온 객체의 분포에 따라 나누는 **데이터 분할**(data-partitioning) 방식으로 가른다

여기에 다차원 키를 한 줄로 바꾸는 **선형화** 방식과, 고차원에서 정확한 탐색을 포기하는
**근사** 방식을 더해 4가지 유형으로 정리한다.

![공간 분할과 데이터 분할의 차이](fig/space-vs-data-partitioning.svg)

> **출처**: [J. L. Bentley, *Multidimensional Binary Search Trees Used for Associative Searching*, CACM 18(9), 1975 — Fig. 1](https://doi.org/10.1145/361002.361007) · [A. Guttman, *R-Trees: A Dynamic Index Structure for Spatial Searching*, 1984 — Figure 2.1, 3.1절](https://www2.eecs.berkeley.edu/Pubs/TechRpts/1983/205.html) · [R. Weber et al., VLDB 1998 — 1절](https://www.vldb.org/conf/1998/p194.pdf)

### 나. 공간 분할 방식 — 대표 구조 3가지

**① k-d 트리** (Bentley 1975)

- 레코드 하나가 노드 하나인 이진 탐색 트리다. 노드마다 **판별자**(discriminator, 그 노드가
  비교에 쓰는 키의 번호)가 있고, 왼쪽 서브트리는 그 키 값이 작은 쪽, 오른쪽은 큰 쪽이다(2절)
- 같은 단계의 노드는 판별자가 같다. 루트는 0번 키, 그 자식은 1번 키로 내려가다 k번째
  단계 다음에 다시 0번으로 돌아온다. `NEXTDISC(i) = (i + 1) mod k`
- 초록에 적힌 비용: 삽입 평균 `O(log n)`, t개 키를 지정한 부분 일치 질의 최대
  `O(n^((k-t)/k))`, 최근접 이웃 질의는 실험으로 관찰한 평균 `O(log n)`
- 한계: Guttman은 쿼드 트리와 k-d 트리가 **보조 기억 장치의 페이지 단위 입출력을 고려하지
  않는다**고 짚는다(1절). 이를 페이지 단위로 옮긴 K-D-B 트리는 점 데이터에만 쓸 수 있다

**② 쿼드 트리**

- 내부 노드가 중심점(centroid)을 기준으로 공간을 나눈다. PostgreSQL의 SP-GiST 구현 설명은
  쿼드 트리의 내부 튜플이 중심점을, k-d 트리의 내부 튜플이 좌표 하나를 담는다고 적는다
- 균형을 맞추는 동작이 없어 가지마다 깊이가 다를 수 있다

**③ 그리드 파일** (Nievergelt 외 1984)

- 트리가 아니라 **격자 디렉터리**로 찾는다. 디렉터리는 2가지로 이뤄진다(3.1절)
  - **격자 배열**(grid array): k차원 배열. 칸 하나가 데이터 버킷 주소 하나를 가리킨다
  - **선형 눈금**(linear scales): 차원마다 하나씩 있는 1차원 배열. 그 차원을 어디서 끊었는지 적는다
- 눈금은 작아서 주기억 장치에 두고, 격자 배열과 버킷은 디스크에 둔다. 모든 키를 지정한
  단건 조회는 **디스크 접근 2회 이하**(격자 배열 1회, 버킷 1회)로 끝난다(3.2절)
- 여러 칸이 한 버킷을 같이 쓸 수 있되 그 칸들의 합이 직사각형이어야 한다

### 다. 데이터 분할 방식 — R-tree

**R-tree** (Guttman 1984)는 B-tree처럼 높이 균형을 유지하면서, 키 자리에 **객체를 감싸는
최소 사각형**을 둔다. 노드 하나가 디스크 페이지 하나에 대응한다.

- 리프 엔트리: `(I, 튜플 식별자)` — `I`는 객체를 감싸는 n차원 사각형
- 내부 엔트리: `(I, 자식 포인터)` — `I`는 자식 노드의 사각형 전부를 감싸는 사각형

노드에 들어가는 엔트리 최대 수를 `M`, 최소 수를 `m ≤ M/2`라 할 때 **6가지 성질**을
만족한다(2절).

| # | 성질 |
|---|---|
| 1 | 루트가 아닌 리프 노드는 `m`개 이상 `M`개 이하의 색인 레코드를 가진다 |
| 2 | 리프 엔트리의 사각형은 그 객체를 공간적으로 포함하는 가장 작은 사각형이다 |
| 3 | 루트가 아닌 내부 노드는 `m`개 이상 `M`개 이하의 자식을 가진다 |
| 4 | 내부 엔트리의 사각형은 자식 노드의 사각형들을 포함하는 가장 작은 사각형이다 |
| 5 | 루트는 리프가 아니면 자식을 2개 이상 가진다 |
| 6 | 모든 리프는 같은 단계에 있다 |

- **탐색**: 루트에서 내려가며 질의 사각형과 겹치는 엔트리의 서브트리를 **전부** 탐색한다.
  사각형끼리 겹칠 수 있어 한 노드에서 둘 이상의 서브트리로 내려갈 수 있고, 그래서 최악
  성능을 보장하지 못한다(3.1절)
- **삽입**: 넣을 사각형을 포함하는 데 **넓이가 가장 적게 늘어나는** 자식을 골라 내려간다.
  노드가 넘치면 분할하고 분할이 위로 전파된다(3.2절)
- **분할 알고리즘 3가지**: 전수(exhaustive), 2차 비용(quadratic), 선형 비용(linear)(3.5절)
- **변형**: R+-tree, R\*-tree, X-tree 등. SQLite의 R-tree 모듈은 R\*-tree로 구현돼 있다

### 라. 선형화 방식과 근사 방식

- **선형화**: 다차원 키를 1차원 순서(Z-순서)로 바꿔 정렬하고, 기존 1차원 구조를 그대로
  쓴다. Delta Lake의 Z-Ordering은 관련된 값을 가진 행을 같은 파일 묶음에 모으고, 그 배치를
  파일 건너뛰기에 쓴다. 컬럼을 추가할 때마다 모이는 정도가 떨어진다고 문서가 적는다
- **근사**: 차원이 수십~수천인 벡터에서는 정확한 답 대신 가까운 답을 빨리 찾는다.
  pgvector의 HNSW·IVFFlat 색인이 여기에 든다. Weber 외는 근사값으로 순차 탐색을 빠르게 하는
  VA-file을 제안했다

### 마. 유형 비교

| 구분 | 공간 분할 | 데이터 분할 | 선형화 | 근사 |
|---|---|---|---|---|
| 나누는 대상 | 공간(분포와 무관한 선) | 데이터(객체 묶음) | 나누지 않고 순서를 바꾼다 | 군집·그래프 |
| 대표 구조 | k-d 트리, 쿼드 트리, 그리드 파일 | R-tree, R\*-tree | Z-순서 정렬 | HNSW, IVFFlat |
| 영역 겹침 | 없다 | 있다 | 해당 없음 | 해당 없음 |
| 맞는 데이터 | 점 | 점·영역 객체 | 점(컬럼 값) | 고차원 벡터 |
| 균형 | 구조에 따라 불균형 | 높이 균형 | 기반 구조를 따른다 | 해당 없음 |
| 결과 | 정확 | 정확(사각형 기준 후보) | 정확 | 근사 |

> 대표 구조의 분류는 Weber 외(1998) 1절을, 균형 여부는 Guttman(1984) 2절과 PostgreSQL 16
> 문서 69.1절(SP-GiST는 균형을 맞추지 않는 구조를 다룬다)을 따랐다.

## Ⅲ. 다차원 색인 구조의 활용 사례

### 가. DBMS 구현 사례 — 6가지

| 제품 | 색인 | 내부 구조 | 문서에 적힌 특징 |
|---|---|---|---|
| PostgreSQL 16 | GiST | 균형 트리 틀. R-tree 등을 그 위에 구현 | 2차원 기하 자료형 연산자 클래스 기본 제공. `ORDER BY 위치 <-> 점`으로 최근접 탐색 |
| PostgreSQL 16 | SP-GiST | 쿼드 트리·k-d 트리·기수 트리 | 점 자료형에 `quad_point_ops`(기본)와 `kd_point_ops` 제공 |
| MySQL 8.4 | `SPATIAL INDEX` | R-tree | InnoDB·MyISAM. 컬럼이 `NOT NULL`이어야 한다. 옵티마이저는 SRID를 제한한 컬럼에 만든 공간 색인을 쓸 수 있다 |
| SQLite | R\*Tree 모듈 | R\*-tree | 1~5차원. 범위 질의용 가상 테이블 |
| Delta Lake 2.0.0 이상 | `OPTIMIZE ... ZORDER BY` | Z-순서 정렬 | 파일 건너뛰기에 사용. 통계가 없는 컬럼에는 효과가 없다 |
| pgvector | HNSW·IVFFlat | 근사 최근접 이웃 색인 | `vector` 자료형은 2,000차원까지 색인 |

### 나. 업무 사례 — 4가지

- ① **위치 기반 검색**: "이 지점에서 반경 안에 있는 매장", "지도 화면에 보이는 영역 안의
  시설". Guttman이 서론에서 든 지리 데이터 응용이다. 색인이 돌려주는 것은 **사각형이 겹치는
  후보**이므로, 실제 도형끼리 겹치는지는 후보에 대해 다시 판정한다
- ② **설계 데이터 검색**: 회로·기계 설계(CAD)에서 한 영역에 걸친 부품을 찾는다. Guttman의
  서론과 SQLite 문서가 모두 CAD를 응용으로 든다
- ③ **시간 구간 겹침**: 예약·이력처럼 시작과 끝이 있는 행에서 주어진 기간과 겹치는 행을
  찾는다. 구간은 1차원 사각형이므로 R-tree로 받는다. SQLite 문서가 든 사례다
- ④ **유사도 검색**: 문서·이미지를 특징 벡터로 바꾸고 가까운 벡터를 찾는다. Weber 외는
  멀티미디어·의사결정 지원·데이터 마이닝을 응용 분야로 든다. 생성형 AI의 검색 증강 생성(RAG)에
  쓰는 벡터 검색이 같은 구조다

## Ⅳ. 적용 시 고려사항

- ① **차원 수를 먼저 본다.** Weber 외(1998)는 분할 기반 구조가 고차원에서 선형 복잡도로
  떨어지고, **차원 수가 10 안팎을 넘으면 평균적으로 단순 순차 탐색보다 느리다**는 것을
  분석과 실험으로 보였다. 저차원(위치·시간)에는 R-tree 계열, 고차원(임베딩)에는 근사 색인을 쓴다
- ② **데이터가 점인지 영역인지 본다.** 점 전용 구조(k-d 트리, K-D-B 트리)에는 넓이가 있는
  객체를 그대로 넣을 수 없다
- ③ **갱신 빈도를 본다.** R-tree는 삽입·삭제를 탐색과 섞어 수행할 수 있고 주기적 재구성이
  필요 없다(Guttman 2절). 칸 경계를 미리 정하는 방식은 동적 데이터에 맞지 않는다(1절)
- ④ **최악 성능이 보장되지 않는다.** R-tree는 사각형이 많이 겹칠수록 탐색 경로가 늘어난다.
  데이터가 몰린 영역에서 응답 시간이 어떻게 변하는지 실제 분포로 재야 한다
- ⑤ **제품 제약을 확인한다.** MySQL의 `NOT NULL`·SRID 조건, SQLite의 5차원 상한, pgvector의
  색인 가능 차원 수처럼 제품마다 조건이 다르다

## Ⅴ. 결론

다차원 색인 구조는 한 줄로 세울 수 없는 키 공간에서 영역·부분 일치·최근접 질의를 받기 위한
접근 구조이며, 공간을 나누는 k-d 트리·쿼드 트리·그리드 파일과 데이터를 최소 사각형으로 묶는
R-tree가 두 축을 이룬다. 위치·시간 구간 같은 저차원 데이터는 PostgreSQL의 GiST·SP-GiST, MySQL의
`SPATIAL INDEX`, SQLite의 R\*Tree로 이미 제품에 들어와 있고, 차원 수가 10 안팎을 넘는 임베딩
벡터에서는 분할 기반 구조가 순차 탐색보다 느려지므로 근사 색인으로 넘어간다. 따라서 설계자는
차원 수, 데이터가 점인지 영역인지, 갱신 빈도 세 가지로 유형을 고르고, 선택한 제품의 색인
제약을 스키마 설계 단계에서 반영해야 한다.

> 개념 정리: [인덱스 구조 비교 — B+트리, 해시, 비트맵은 각각 어떤 조회에 맞는가](../../database/2026-10-26-index-structure-comparison/index.md)
>
> 개념 정리: [근사 최근접 이웃 탐색과 HNSW 색인 — 고차원 벡터에서 정확한 탐색 대신 근사를 쓰는 이유](../../database/2026-09-22-approximate-nearest-neighbor-hnsw/index.md)
>
> 관련 답안: [벡터 데이터베이스가 가까운 벡터를 찾는 방법: HNSW와 IVF 색인의 동작 원리](../2026-11-16-vector-db-hnsw-ivf-search-principles/index.md)

끝

## 답안 작성 메모

- **먼저 쓸 것**: Ⅱ-가의 분류 기준 2가지와 Ⅱ-마 비교표, 그리고 모식도. 유형을 묻는 문항에서
  기준 없이 구조 이름만 나열하면 채점자가 분류로 읽지 않는다
- **점수가 갈리는 지점**:
  - Ⅰ-나에서 **B-tree와 해시가 왜 안 되는지**를 적는지. 다차원 색인이 따로 필요한 이유가 된다
  - R-tree의 **6가지 성질**과 "겹침 때문에 여러 서브트리를 탐색한다"를 같이 쓰는지
  - 활용 사례를 업무 이름만이 아니라 **제품의 색인 이름**(GiST, SP-GiST, `SPATIAL INDEX`)에 잇는지
  - **고차원에서 분할 기반 구조가 순차 탐색보다 느려진다**는 한계와 근사 색인으로의 전환을 짚는지
- **시간이 모자라면**: Ⅱ-나의 쿼드 트리와 Ⅱ-라를 한 줄씩으로 줄이고, Ⅲ-가 표를 PostgreSQL·MySQL
  두 행으로 줄인다. R-tree 성질 표와 비교표는 남긴다
- 모식도는 왼쪽에 사각형 하나와 분할선 3개·점 6개, 오른쪽에 겹친 사각형 2개와 점선 질의
  영역 하나만 그리면 3분 안에 끝난다
- R-tree의 높이 상한(색인 레코드 N개일 때 최대 `⌈log_m N⌉ − 1`, Guttman 2절)은 시간이 남을
  때 Ⅱ-다에 한 줄로 덧붙인다

## 참고 자료

- [A. Guttman, *R-Trees: A Dynamic Index Structure for Spatial Searching*, SIGMOD 1984, pp.47–57](https://www2.eecs.berkeley.edu/Pubs/TechRpts/1983/205.html) — 링크는 같은 내용의 UC Berkeley 기술 보고서(UCB/ERL M83/64, 1983) 목록 쪽이다. 1절 기존 구조의 한계, 2절 구조와 6가지 성질, 3.1절 탐색, 3.2절 삽입, 3.5절 노드 분할
- [J. L. Bentley, *Multidimensional Binary Search Trees Used for Associative Searching*, Communications of the ACM 18(9), 1975, pp.509–517](https://doi.org/10.1145/361002.361007) — 초록의 비용, 2절 판별자와 `NEXTDISC`
- [J. Nievergelt, H. Hinterberger, K. C. Sevcik, *The Grid File: An Adaptable, Symmetric Multikey File Structure*, ACM TODS 9(1), 1984, pp.38–71](https://doi.org/10.1145/348.318586) — 3.1절 격자 디렉터리의 구성, 3.2절 디스크 접근 2회 원칙
- [R. Weber, H.-J. Schek, S. Blott, *A Quantitative Analysis and Performance Study for Similarity-Search Methods in High-Dimensional Spaces*, VLDB 1998, pp.194–205](https://www.vldb.org/conf/1998/p194.pdf) — 초록의 차원 수 10 안팎 한계와 VA-file, 1절 공간 분할·데이터 분할 구분
- [PostgreSQL 16 — 11.2 Index Types](https://www.postgresql.org/docs/16/indexes-types.html) — 11.2.3 GiST, 11.2.4 SP-GiST
  - [68.1 GiST Introduction](https://www.postgresql.org/docs/16/gist-intro.html) — 균형 트리 틀, B-tree·R-tree를 구현할 수 있다는 설명
  - [69.1 SP-GiST Introduction](https://www.postgresql.org/docs/16/spgist-intro.html) · [69.2 Built-in Operator Classes](https://www.postgresql.org/docs/16/spgist-builtin-opclasses.html) — 균형을 맞추지 않는 분할 구조, `quad_point_ops`·`kd_point_ops`
  - [SP-GiST README (REL_16_STABLE)](https://github.com/postgres/postgres/blob/REL_16_STABLE/src/backend/access/spgist/README) — 쿼드 트리·k-d 트리 내부 튜플의 내용, 균형 제어가 없다는 설명
- [MySQL 8.4 Reference Manual — 13.4.10 Creating Spatial Indexes](https://dev.mysql.com/doc/refman/8.4/en/creating-spatial-indexes.html) — R-tree 색인, `NOT NULL`, SRID 제한 컬럼
- [SQLite — The SQLite R\*Tree Module](https://www.sqlite.org/rtree.html) — 1절 용도, 3절 컬럼 수와 차원 상한
- [Delta Lake — Optimizations: Z-Ordering (multi-dimensional clustering)](https://docs.delta.io/latest/optimizations-oss.html) — Delta Lake 2.0.0 이상, 컬럼 추가 시 효과 감소
- [pgvector README](https://github.com/pgvector/pgvector) — HNSW·IVFFlat, 색인 가능한 차원 수 (2026-12-26 확인)
