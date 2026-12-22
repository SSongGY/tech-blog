---
title: "기출문제 — 실루엣 계수로 군집이 잘 나뉘었는지 재는 방법"
date: 2026-12-03
categories: [PE]
subcategory: exam
track: exam
exam_kind: short
tags: [정보관리기술사, 기출문제, silhouette, clustering, evaluation-metrics]
description: "실루엣 계수를 군집 내 평균 거리 a와 가장 가까운 다른 군집까지의 평균 거리 b로 정의하고, 1차원 점 7개를 네 가지로 나눠 직접 계산했다. 같은 점 하나가 어느 군집에 들어가느냐에 따라 0.25, −0.25, 0으로 바뀌고, 전체 평균은 0.68에서 0.35까지 갈린다. 볼록한 군집에서 높게 나오는 성질과 계산량까지 고려사항으로 정리했다."
difficulty: 중급
environment: ["Python 3.13.5", "scikit-learn 1.9.1 문서", "R cluster 2.1.8.1 문서", "Rousseeuw, J. Comput. Appl. Math. 20 (1987)"]
verification: executed
verified: true
---

기출문제에서 실루엣 계수(Silhouette Coefficient)가 무엇인지 묻는다.
군집 분석은 정답 레이블이 없어 "잘 나뉘었는가"를 따로 재야 하고, 실루엣 계수는 그 물음에
**개체 하나 단위로** 답하는 지표다. 식 하나와 값의 범위, 그리고 군집 수를 고를 때 어떻게 쓰는지를 보여야 점수가 난다.
아래 수치는 전부 [`code/silhouette.py`](code/silhouette.py)로 계산해 [`code/output.txt`](code/output.txt)에 남긴 값이다.
정의와 해석은 참고 자료의 문서 근거다.

---

## Ⅰ. 정의

**군집화 결과에서 각 개체가 자기 군집에 얼마나 잘 속해 있는지를, 같은 군집 안의 평균 거리 a와
가장 가까운 다른 군집까지의 평균 거리 b로 계산한 −1에서 +1 사이의 값**이다.

- 식: **s(i) = (b(i) − a(i)) / max(a(i), b(i))**
- 정답 레이블 없이 군집 결과와 개체 간 거리만으로 계산하는 **내부 평가 지표**다.
- Rousseeuw가 1987년 논문에서 제안했다.

용어는 출처마다 조금 다르다. R의 `cluster` 패키지 문서는 개체별 값 s(i)를 **실루엣 폭**(silhouette width),
그 평균을 평균 실루엣 폭이라 부른다. scikit-learn 문서는 개체별 값을 실루엣 계수라 부르고
`silhouette_score`가 전체 개체의 평균을 돌려준다. 답안에서는 **개체별 s(i)와 전체 평균**을 구분해 쓰면 된다.

## Ⅱ. 계산 절차와 해석

### 가. 계산 절차 — 4단계

![점 5의 a와 b를 구해 실루엣 값을 계산하는 과정](fig/silhouette-a-b.svg)

> **출처**: [R cluster 2.1.8.1 — silhouette, Details 절](https://stat.ethz.ch/R-manual/R-devel/library/cluster/html/silhouette.html) · [scikit-learn 1.9.1 — sklearn.metrics.silhouette_score](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.silhouette_score.html) · 수치는 [`code/output.txt`](code/output.txt)의 계산값

| 단계 | 계산 | 뜻 |
|---|---|---|
| ① a(i) | 개체 i와 **같은 군집의 다른 개체들** 사이 평균 거리 | 응집도. 작을수록 군집 안에서 가깝다 |
| ② b(i) | 다른 군집마다 평균 거리를 구해 그중 **최솟값** | 분리도. 가장 가까운 이웃 군집과의 거리 |
| ③ s(i) | (b − a) / max(a, b) | 두 값의 차이를 큰 쪽으로 나눠 −1~+1로 맞춘다 |
| ④ 평균 | 군집별 평균, 전체 평균 | 군집 하나, 분할 전체의 품질 |

개체가 **혼자서 군집 하나를 이루면** a(i)를 구할 수 없다. R `cluster` 문서는 이 경우 s(i)를 0으로 둔다고 적는다.

### 나. 값의 해석 — 3구간

| s(i) | 상태 | 조치 |
|---|---|---|
| +1에 가깝다 (a ≪ b) | 자기 군집에 잘 속해 있다 | 그대로 둔다 |
| 0 근처 (a ≈ b) | 두 군집 사이 경계에 있다 | 군집 수나 경계를 다시 본다 |
| 음수 (a > b) | 다른 군집에 더 가깝다. 잘못 배정됐을 가능성이 크다 | 해당 개체의 배정을 다시 본다 |

### 다. 계산으로 본 차이 — 같은 점, 다른 배정

1차원 점 `1, 2, 3, 5, 8, 9, 10`을 네 가지로 나눴다. 거리는 절댓값 차이다.

```text
분할별 평균 실루엣
  가  k=2  0.6843  k=2, 5를 왼쪽 군집에
  나  k=2  0.5881  k=2, 5를 오른쪽 군집에
  다  k=3  0.4988  k=3, 5를 혼자 둔다
  라  k=4  0.3500  k=4, 왼쪽을 한 번 더 쪼갠다
가장 큰 값: 분할 가 (k=2)
```

점 5 하나만 따라가면 세 구간이 모두 나온다.

| 분할 | a(5) | b(5) | s(5) | 읽는 법 |
|---|---|---|---|---|
| 가 | 3.00 | 4.00 | 0.25 | 왼쪽 군집이 더 가깝다. 양수이지만 경계에 가깝다 |
| 나 | 4.00 | 3.00 | −0.25 | 더 먼 군집에 넣었다. 음수 |
| 다 | 없음 | 3.00 | 0.00 | 혼자인 군집. 0으로 둔다 |

값은 `output.txt`의 분할별 표에서 점 5의 행을 옮긴 것이다. 분할 나는 군집 수가 분할 가와 같은데도 평균이 0.10 낮다.
점 5를 3만큼 떨어진 군집 대신 4만큼 떨어진 군집에 넣었고, 그 점을 받은 오른쪽 군집의 a도 함께 커졌기 때문이다.
군집을 더 잘게 쪼갠 분할 다·라는 군집 안 거리 a는 줄지만 이웃 군집이 가까워져 b가 더 크게 줄고, 평균이 내려간다.

## Ⅲ. 활용 및 고려사항

### 가. 활용 — 3가지

① **군집 수 k 선택.** k를 바꿔 가며 군집화하고 전체 평균이 가장 큰 k를 고른다. R `cluster` 문서의 예제가
k별 평균 실루엣 폭을 구해 최댓값의 k를 택하는 방식이다.

② **알고리즘·파라미터 비교.** 같은 데이터에 k-평균, 계층적 군집, 거리 척도를 바꿔 가며 적용한 결과를 한 숫자로 견준다.

③ **개체 단위 진단.** 평균이 아니라 s(i)를 군집별로 늘어놓으면 어느 군집이 느슨한지, 어느 개체가 음수인지 보인다.
고객 세분화라면 음수인 고객이 다른 세그먼트에 더 가깝다는 뜻이므로 배정을 다시 볼 대상이 된다.

### 나. 고려사항 — 4가지

① **볼록한 군집에서 높게 나온다.** scikit-learn 문서는 이 값이 볼록한 군집에서 대체로 더 높고,
DBSCAN이 찾는 밀도 기반 군집 같은 개념에는 그렇지 않다고 적는다. 초승달·고리 모양 군집을 잘 찾은 결과가
낮은 점수를 받을 수 있으므로, 군집 모양을 모르는 데이터에서 이 값만으로 알고리즘 우열을 정하지 않는다.

② **계산할 수 있는 군집 수에 범위가 있다.** scikit-learn은 레이블 수가 2 이상, 개체 수 − 1 이하일 때만 정의한다.
군집이 하나면 b를 구할 이웃 군집이 없다. "군집으로 나누지 않는 편이 낫다"는 결론은 이 지표로 내릴 수 없다.

③ **계산량이 개체 수의 제곱으로 늘어난다.** 모든 개체 쌍의 거리가 필요하기 때문이다. 대용량 데이터에서는
`silhouette_score`의 `sample_size`처럼 표본을 뽑아 계산하고, 표본에 따라 값이 흔들린다는 점을 함께 보고한다.

④ **평균 하나로 결론 내지 않는다.** 평균이 같아도 한 군집이 전부 0 근처일 수 있다. 군집별 평균과 음수 개체 수를
같이 보고, Davies-Bouldin 지수·Calinski-Harabasz 지수 같은 다른 내부 지표나 업무상 해석 가능성과 맞춰 본다.
거리 척도를 바꾸면 값이 달라지므로 군집화에 쓴 척도와 같은 것을 쓴다.

> 함께 보기: [DBSCAN — 군집 개수를 정하지 않고 군집과 이상치를 함께 찾는 방법](../../data-analysis/2026-10-25-dbscan-density-based-clustering-definitions/index.md)

> 함께 보기: [기출문제 — 빅데이터 분석기법: 클러스터링, 필터링, 이상치 탐지](../2026-10-21-bigdata-clustering-filtering-outlier-detection/index.md)

> 개념 정리: [군집 타당성 지표 — 실루엣·Davies-Bouldin·Calinski-Harabasz·엘보로 군집 수를 정하는 방법과 한계](../../data-analysis/2026-12-04-cluster-validity-indices-elbow/index.md)

끝

## 답안 작성 메모

- **먼저 쓸 것**: 식 s(i) = (b − a) / max(a, b)와 a·b의 뜻. 식이 맞으면 값의 범위와 해석이 그 식에서 따라 나온다.
- **점수가 갈리는 지점**: ① b가 "다른 군집 전체"가 아니라 **가장 가까운 군집 하나**와의 평균 거리라는 점,
  ② a에서 **자기 자신을 빼고** 평균한다는 점, ③ 음수의 뜻(잘못 배정)을 쓰는가, ④ 한계를 하나라도 쓰는가.
- **모식도**: 수직선에 점 7개, 군집 두 개를 타원으로 묶고 한 점에서 a·b 두 구간만 표시한다. 3분이면 그린다.
- **시간이 모자라면**: Ⅱ-다의 수치 표를 버리고 "같은 점이 배정에 따라 0.25 / −0.25 / 0" 한 줄만 남긴다.
- **쓰지 말 것**: "0.7 이상이면 강한 구조" 같은 구간 기준. 원 출처를 확인하지 못한 기준선은 쓰지 않는다.
  엘보 기법과 섞어 쓰는 것도 피한다 — 엘보는 군집 내 제곱합을 보는 다른 방법이다.

## 참고 자료

- [P. J. Rousseeuw, "Silhouettes: A graphical aid to the interpretation and validation of cluster analysis", *J. Comput. Appl. Math.* 20, 53–65 (1987)](https://doi.org/10.1016/0377-0427%2887%2990125-7) — 실루엣을 제안한 원 논문. 이 글은 논문 본문을 직접 열지 못해, 아래 두 공식 문서가 이 논문을 근거로 적은 정의를 따랐다
- [R cluster 패키지 — silhouette 도움말, Details 절](https://stat.ethz.ch/R-manual/R-devel/library/cluster/html/silhouette.html) — a(i)·b(i)·s(i) 정의, 혼자인 군집의 처리, 값의 해석. 도움말 표기 버전 2.1.8.1 (원 논문 저자가 패키지 저자에 포함된다)
- [R cluster 패키지 — pam.object 도움말, Examples](https://stat.ethz.ch/R-manual/R-devel/library/cluster/html/pam.object.html) — 평균 실루엣 폭으로 군집 수를 고르는 예
- [scikit-learn 1.9.1 — sklearn.metrics.silhouette_score](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.silhouette_score.html) — 식, 레이블 수 범위, `sample_size`
- [scikit-learn 1.9.1 — Clustering: Silhouette Coefficient](https://scikit-learn.org/stable/modules/clustering.html#silhouette-coefficient) — 장점과 볼록 군집 편향
- 전체 소스: [`code/silhouette.py`](code/silhouette.py) · 실행 기록: [`code/output.txt`](code/output.txt)
