---
title: "군집 타당성 지표 — 실루엣·Davies-Bouldin·Calinski-Harabasz·엘보로 군집 수를 정하는 방법과 한계"
date: 2026-12-04
categories: [PE]
subcategory: data-analysis
track: pe
tags: [정보관리기술사, data-analysis, clustering, evaluation-metrics, 개념정리]
description: "정답 레이블 없이 군집 결과를 재는 내부 지표 세 가지를 응집도와 분리도를 묶는 방식으로 정리하고, 군집 내 제곱합만 보는 엘보 기법과 비교했다. 볼록한 군집에서는 네 방법이 모두 k=3을 가리키지만, 군집이 없는 균등 난수에서도 엘보처럼 보이는 꺾임이 생기고, 동심원 고리에서는 세 지표 모두 정답 분할보다 k-평균 분할에 점수를 더 준다는 것을 직접 계산했다."
difficulty: 중급
feature: cluster-validity-index
environment: ["Python 3.13.5", "scikit-learn 1.9.1 User Guide", "R cluster 2.1.8.1 문서"]
verification: executed
verified: true
topic_id: pe-324
---

> 식과 지표별 장단점은 scikit-learn 1.9.1 사용자 안내서의 군집 평가 절(2.3.11.5~2.3.11.7)과 R `cluster` 2.1.8.1
> 도움말에서 확인했다. 표의 수치는 전부 [`code/cluster_validity.py`](code/cluster_validity.py)로 계산해
> [`code/output.txt`](code/output.txt)에 남긴 값이다. 난수 시드를 고정했고 표준 라이브러리만 썼다.

## 들어가며

이번 글에서는 정답이 없는 군집 분석에서 데이터를 몇 개로 나눌지 정하는 지표들과 그 한계를 다룬다.

다음 상황을 가정해 보자. 마케팅 팀의 요청으로 고객을 몇 개 그룹으로 나눠야 하는데 몇 개가 맞는지 아무도 모른다.
분석 담당자는 군집 수를 하나씩 늘려 가며 오차 곡선을 그리고, 꺾여 보이는 자리를 눈으로 골라 네 그룹으로
보고한다. 보는 사람마다 꺾인 자리가 다르고, 고르게 흩어져 나눌 이유가 없는 데이터에서도 곡선은 꺾여 보인다.
이렇게 정한 그룹이 그대로 쿠폰 발송 기준이 되면 근거 없는 구분이 업무 규칙이 된다. 시험에서는 각 지표가
**무엇을 재료로 식을 만드는지**, 그리고 **공통으로 틀리는 경우가 무엇인지**를 묻는다.

## 정의

**군집 타당성 지표(cluster validity index)는 정답 레이블 없이 데이터와 군집 배정만으로 군집화 결과의 품질을
수치로 나타내는 내부 평가 지표로, 군집 안의 응집도와 군집 사이의 분리도를 하나의 값으로 묶는다.**

scikit-learn 안내서는 실루엣·Calinski-Harabasz·Davies-Bouldin을 모두 "정답 레이블을 모를 때" 쓰는 지표로 소개하고,
세 지표가 모두 군집이 촘촘하고 서로 잘 떨어져 있을 때 좋은 값을 준다고 적는다. 엘보 기법은 이와 성격이 다르다.
지표가 아니라 **k를 바꿔 가며 군집 내 제곱합(WSS)을 그리고 곡선이 꺾이는 지점을 고르는 판단 방법**이다.
엘보 기법은 Thorndike(1953)가 기원으로 흔히 인용되지만, 이 글은 그 원문을 직접 확인하지 못했다.

## 등장 배경

k-평균이 최소화하는 값은 WSS(scikit-learn의 inertia)다. 이 값은 **k가 늘면 항상 줄고**, 점마다 군집 하나를 주면
0이 된다. 그래서 WSS 자체를 최소로 하는 k를 고를 수는 없다. 안내서도 inertia가 정규화된 지표가 아니라서
"작을수록 좋고 0이 최적"이라는 것 말고는 알 수 없다고 적는다. 엘보 기법은 이 단조 감소 곡선에서 **줄어드는 폭이
갑자기 작아지는 지점**을 눈으로 고르는 방식으로 이 문제를 피했다. 그러나 눈으로 고르는 만큼 사람마다 갈린다.

내부 지표는 여기에 **분리도**를 더했다. 응집도만 보면 잘게 쪼갤수록 좋아지지만, 잘게 쪼개면 이웃 군집도
가까워진다. 둘을 함께 넣으면 k가 늘어나는 것에 벌점이 생겨 최댓값이나 최솟값이 생긴다.

## 구성요소 — 재료 2가지, 지표 3가지, 판단 방법 1가지

| 구분 | 식 (scikit-learn 1.9.1) | 단위 | 범위·방향 |
|---|---|---|---|
| 재료 ① 응집도 | a(i), s_i, tr(W_k) | — | 작을수록 촘촘하다 |
| 재료 ② 분리도 | b(i), d_ij, tr(B_k) | — | 클수록 떨어져 있다 |
| 지표 ① 실루엣 | s(i) = (b − a) / max(a, b)의 평균 | 점 하나 | −1 ~ +1, 클수록 좋다 |
| 지표 ② Davies-Bouldin | (1/k) Σᵢ maxⱼ≠ᵢ (s_i + s_j) / d_ij | 군집 쌍 | 0 이상, 작을수록 좋다 |
| 지표 ③ Calinski-Harabasz | tr(B_k)/tr(W_k) × (n − k)/(k − 1) | 분할 전체 | 0 이상, 클수록 좋다 |
| 판단 방법 엘보 | WSS(k) = tr(W_k) 곡선의 꺾임 | 분할 전체 | 지표값이 아니다 |

- **실루엣**의 a(i)는 같은 군집의 다른 점까지 평균 거리, b(i)는 가장 가까운 다른 군집의 점들까지 평균 거리다.
  개체 하나마다 값이 나오므로 어느 점이 잘못 배정됐는지까지 보인다.
- **Davies-Bouldin**의 s_i는 군집 i의 점들이 중심에서 떨어진 평균 거리(군집 지름), d_ij는 두 중심 사이 거리다.
  군집마다 **가장 닮은(겹치는) 이웃 하나**와의 비율을 구해 평균한다. 안내서는 0이 가능한 최솟값이라고 적는다.
- **Calinski-Harabasz**는 군집 간 분산 tr(B_k)와 군집 내 분산 tr(W_k)의 비에 자유도 보정을 곱한다. 안내서는
  분산비 기준(Variance Ratio Criterion)이라고도 부른다. 분산분석의 F 통계량과 같은 꼴이다.

## 도식

![응집도와 분리도에서 세 지표와 엘보 기법으로](fig/cohesion-separation-indices.svg)

> **출처**: [scikit-learn 1.9.1 User Guide §2.3.11.5~2.3.11.7 Silhouette Coefficient · Calinski-Harabasz Index · Davies-Bouldin Index](https://scikit-learn.org/stable/modules/clustering.html#clustering-performance-evaluation), [§2.3.2 K-means (inertia)](https://scikit-learn.org/stable/modules/clustering.html#k-means)

답안지에는 왼쪽 상자 두 개와 오른쪽 상자 네 개, 화살표 일곱 개로 옮긴다. 엘보로 가는 화살표가 응집도에서만
나온다는 점이 이 그림의 요지다.

## 직접 계산 — 세 가지 데이터

전체 소스: [`code/`](code/) · 실행 기록: [`code/output.txt`](code/output.txt)

**① 볼록한 군집 3개 — 네 방법이 같은 답을 낸다.** 2차원 정규분포 덩어리 셋(각 50점)에 k-평균을 돌렸다.

```text
   k        WSS   WSS(k)/WSS(k-1)   실루엣    DB      CH
   1     1970.0                 -       -       -        -
   2      996.2             0.506    0.530   0.715    144.7
   3      186.2             0.187    0.747   0.354    704.3
   4      154.7             0.831    0.623   0.674    571.1
   5      137.3             0.887    0.470   0.979    484.0
```

WSS는 k=3에서 이전 값의 19%로 줄고 그 뒤로는 83~89%에 머문다. 꺾임이 분명하다. 실루엣 최대, DB 최소,
CH 최대도 모두 k=3이다. 군집이 볼록하고 잘 떨어져 있으면 어느 방법을 써도 같은 답이 나온다.

**② 균등 난수 — 군집이 없는데도 꺾인다.** 정사각형 안에 점 150개를 고르게 뿌렸다.

```text
   k        WSS   WSS(k)/WSS(k-1)   실루엣    DB      CH
   2     1584.5             0.614    0.351   1.171     93.0
   3      986.6             0.623    0.386   0.868    118.7
   4      625.9             0.634    0.416   0.758    151.9
   5      499.5             0.798    0.409   0.764    151.0
   6      401.6             0.804    0.413   0.789    156.2
```

줄어드는 비율이 k=4까지 0.61~0.63이다가 k=5에서 0.80으로 바뀐다. 곡선만 보면 k=4가 엘보처럼 보인다.
실루엣과 DB도 k=4를 고르고, CH는 k=6에서 가장 크다. 구조가 없는 데이터인데 실루엣 평균이 0.35~0.42로 모두 양수다.
**어떤 지표도 "나누지 않는 편이 낫다"고 말하지 않았다.** 실루엣·DB·CH는 k=1에서 정의되지 않기 때문이다.

**③ 동심원 고리 — 정답보다 k-평균에 점수를 준다.** 반지름 1과 4의 고리에 점을 100개씩 놓았다.

```text
  분할                 실루엣    DB      CH
  정답(안쪽/바깥쪽)         0.243   9.018      1.8
  k-평균 k=2           0.322   1.222    103.8

  k-평균 분할이 정답 분할과 일치하는 점: 125/200
```

k-평균은 고리를 좌우로 자른 분할을 냈고, 정답과 일치하는 점은 200개 중 125개다. 그런데 세 지표 모두 이 분할을
더 좋다고 평가했다. 정답 분할은 두 고리의 **중심이 같은 자리(원점)** 에 있어 d_ij가 0에 가깝고, 그래서 DB가 9.0까지
커지고 CH의 tr(B_k)가 작아진다. scikit-learn 안내서가 세 지표 모두의 단점으로 "볼록한 군집에서 대체로 높게 나오고
DBSCAN 같은 밀도 기반 군집에서는 그렇지 않다"고 적은 것이 이 경우다.

## 비교

| 구분 | 실루엣 | Davies-Bouldin | Calinski-Harabasz | 엘보 기법 |
|---|---|---|---|---|
| 성격 | 내부 지표 | 내부 지표 | 내부 지표 | 판단 방법 |
| 분리도 사용 | 가장 가까운 군집의 점들 | 가장 닮은 군집의 중심 | 전체 중심 대비 군집 중심 | 쓰지 않음 |
| 좋은 값 | 최대 | 최소 | 최대 | 꺾이는 점 |
| 계산량 | 모든 점 쌍의 거리 (n²) | 중심까지 거리 (n·k) | 중심까지 거리 (n·k) | k-평균의 WSS 그대로 |
| 거리 척도 | 임의 척도 가능 | 중심 거리라 유클리드 공간 | 제곱합이라 유클리드 공간 | 유클리드 제곱합 |
| 개체 단위 진단 | 된다 | 안 된다 | 안 된다 | 안 된다 |
| k=1 | 정의 안 됨 | 정의 안 됨 | 정의 안 됨 | 값은 있으나 비교 대상 없음 |
| 원 출처 | Rousseeuw (1987) | Davies·Bouldin (1979) | Caliński·Harabasz (1974) | Thorndike (1953) 인용 |

scikit-learn 안내서는 DB가 실루엣보다 계산이 단순하고, CH가 계산이 빠르다고 적는다. DB에는 중심 거리를 쓰기 때문에
거리 척도가 유클리드 공간으로 제한된다는 단점이 추가로 붙어 있다. 외부 지표(정답 레이블과 비교하는 지표)와 헷갈리지
않게 한다. 정답이 있으면 조정 랜드 지수(점 쌍의 묶임이 정답과 일치하는 정도에서 우연분을 뺀 값) 같은 외부 지표를 쓰고, 이 네 가지는 정답이 없을 때 쓴다.

## 적용 시 고려사항

**① 군집 모양을 먼저 가정한다.** 계산 ③처럼 세 지표와 엘보 모두 중심 주변에 모인 볼록한 군집을 전제한다.
k-평균 안내서도 inertia가 군집이 볼록하고 등방적(모든 방향으로 비슷하게 퍼진 상태)이라고 가정한다고 적는다. DBSCAN처럼 밀도로 묶는 알고리즘의 결과를
이 지표로 k-평균과 견주면 밀도 기반 결과가 부당하게 낮은 점수를 받는다.

**② "군집이 없다"는 결론은 따로 확인한다.** 계산 ②에서 구조 없는 데이터도 엘보처럼 보이는 꺾임과 양수 실루엣을 냈다.
이 질문에는 k=1을 포함해 기준 분포와 비교하는 방법이 필요하다. R `cluster` 패키지의 `clusGap`은 log W(k)를 균등 분포에서
뽑은 기준 데이터의 기댓값과 비교하는 갭 통계량(Tibshirani·Walther·Hastie 2001)을 계산한다.

**③ 지표끼리 엇갈리면 하나를 고르지 말고 이유를 본다.** 계산 ②에서 CH만 k=6을 골랐다. 지표마다 분리도를 재는 방식이
달라 같은 데이터에서도 답이 갈린다. 한 지표로 k를 정하고 끝내지 말고, 후보 k 두세 개를 놓고 업무상 해석이 되는지,
군집별 실루엣에 음수 개체가 몰려 있는지를 함께 본다.

**④ 척도와 계산량을 맞춘다.** 변수 단위가 다르면 큰 단위의 변수가 거리를 지배하므로 표준화한 뒤 계산한다.
실루엣은 점 쌍의 거리를 모두 구하므로 대용량에서는 표본을 뽑아 계산하고, DB·CH는 중심만 쓰므로 전수 계산이 가능하다.

> 기출 답안: [기출문제 — 실루엣 계수로 군집이 잘 나뉘었는지 재는 방법](../../exam/2026-12-03-silhouette-coefficient/index.md)

> 함께 보기: [DBSCAN — 군집 개수를 정하지 않고 군집과 이상치를 함께 찾는 방법](../2026-10-25-dbscan-density-based-clustering-definitions/index.md)

## 정리

- **정의**: 정답 없이 응집도와 분리도를 한 값으로 묶어 군집 품질을 재는 내부 지표.
- **재료 2·지표 3·방법 1** — 응집도·분리도로 실루엣(점 단위, 최대), DB(군집 쌍, 최소), CH(분할 전체, 최대)를 만들고,
  엘보는 응집도(WSS)만 본다.
- **공통 한계 2가지** — 볼록한 군집 편향, k=1(군집 없음)을 판정하지 못함.
- 암기: "**실·최대, DB·최소, CH·최대, 엘보·꺾임**" — 엘보만 분리도를 안 쓴다.

## 참고 자료

- [scikit-learn 1.9.1 User Guide §2.3.11 Clustering performance evaluation](https://scikit-learn.org/stable/modules/clustering.html#clustering-performance-evaluation) — 실루엣(2.3.11.5)·Calinski-Harabasz(2.3.11.6)·Davies-Bouldin(2.3.11.7)의 식, 좋은 값의 방향, 볼록 군집 편향, DB의 유클리드 제한
- [scikit-learn 1.9.1 User Guide §2.3.2 K-means](https://scikit-learn.org/stable/modules/clustering.html#k-means) — inertia(군집 내 제곱합)의 정의, 볼록·등방 가정, 정규화되지 않은 지표라는 점
- [scikit-learn 1.9.1 — sklearn.metrics.davies_bouldin_score](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.davies_bouldin_score.html), [calinski_harabasz_score](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.calinski_harabasz_score.html) — 함수 정의와 원 논문 인용
- [R cluster 2.1.8.1 — clusGap 도움말](https://stat.ethz.ch/R-manual/R-devel/library/cluster/html/clusGap.html) — 갭 통계량의 계산과 k 선택 규칙
- [R cluster 2.1.8.1 — silhouette 도움말](https://stat.ethz.ch/R-manual/R-devel/library/cluster/html/silhouette.html) — a(i)·b(i)·s(i) 정의
- [P. J. Rousseeuw, "Silhouettes: A graphical aid to the interpretation and validation of cluster analysis", *J. Comput. Appl. Math.* 20, 53–65 (1987)](https://doi.org/10.1016/0377-0427%2887%2990125-7) — 실루엣의 원 논문 (본문 미확인, 위 문서들의 인용으로 정의를 확인)
- [D. L. Davies, D. W. Bouldin, "A Cluster Separation Measure", *IEEE TPAMI* PAMI-1(2), 224–227 (1979)](https://doi.org/10.1109/TPAMI.1979.4766909) — DB의 원 논문 (본문 미확인)
- T. Caliński, J. Harabasz, "A dendrite method for cluster analysis", *Communications in Statistics* 3(1), 1–27 (1974) — CH의 원 논문 (본문 미확인)
- [R. L. Thorndike, "Who belongs in the family?", *Psychometrika* 18, 267–276 (1953)](https://doi.org/10.1007/BF02289263) — 엘보 기법의 기원으로 흔히 인용되는 논문 (본문 미확인)
- 전체 소스: [`code/cluster_validity.py`](code/cluster_validity.py) · 실행 기록: [`code/output.txt`](code/output.txt)
