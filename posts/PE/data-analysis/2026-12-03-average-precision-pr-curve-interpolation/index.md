---
title: "평균 정밀도(AP)와 PR 곡선 보간 — 직선으로 잇지 않는 이유"
date: 2026-12-03
categories: [PE]
subcategory: data-analysis
track: pe
tags: [정보관리기술사, data-analysis, average-precision, pr-curve, evaluation-metrics, 개념정리]
description: "PR 곡선 아래 면적을 구하는 세 가지 방법(계단 합 AP, 직선 보간, 개수 보간)을 같은 두 점에서 계산해 비교한다. 양성 20·음성 2000 데이터의 한 구간에서 직선 보간은 개수 보간보다 면적이 1.17배 크게 나오고, 점이 하나뿐인 곡선에서는 17배까지 벌어진다. 정밀도의 분모에 FP가 들어가 재현율에 대해 직선으로 변하지 않기 때문이다."
difficulty: 중급
feature:
environment: ["Python 3.13.5", "scikit-learn 1.9.1 문서", "Davis·Goadrich, ICML 2006 (제23회)"]
verification: executed
verified: true
topic_id: pe-321
---

> 계산 문제이므로 직접 계산해 검산했다. 아래 수치는 전부 [`code/pr_interpolation.py`](code/pr_interpolation.py)를
> 돌린 기록 [`code/output.txt`](code/output.txt)에서 가져왔다. 정의와 보간식은 참고 자료의 문서 근거다.

## 들어가며

이번 글에서는 정밀도-재현율(PR) 곡선의 면적을 구할 때 점 사이를 직선으로 이으면 값이 부풀려지는 이유를 다룬다.

다음 상황을 가정해 보자. 모델을 재학습한 담당자가 지난 버전과 성능을 비교하는데, 데이터도 점수도 그대로인 지난
버전의 PR 면적이 보고서에는 0.38, 새로 계산하니 0.21로 나온다. 데이터가 섞였는지 의심해 평가를 처음부터 다시
돌리지만 결과는 같다. 보고서는 ROC 곡선에 쓰던 사다리꼴 함수에 재현율·정밀도 배열을 그대로 넣었고, 새 계산은
평균 정밀도(AP, Average Precision)를 썼기 때문이다. 시험에서는 PR 곡선의 면적 지표와 계산할 때 유의할 점을
묻고, 답은 **PR 공간에서는 점 사이를 직선으로 이을 수 없다**는 것과 그 이유다.

## 정의

**평균 정밀도(AP)**: 임계값마다 얻은 정밀도를, 직전 임계값에서 늘어난 재현율만큼 가중해 더한 값이다.

```text
AP = Σ (Rₙ − Rₙ₋₁) · Pₙ        Pₙ, Rₙ: n번째 임계값의 정밀도와 재현율
```

scikit-learn 1.9.1의 `average_precision_score` 문서가 이 식을 정의로 쓰고, 이 구현이 **보간(점 사이의 값을 채워 넣는 일)하지 않는다**는 점과
사다리꼴 공식으로 구한 PR 곡선 면적과는 다른 값이라는 점을 함께 적는다.

**PR 공간의 보간**: PR 곡선의 인접한 두 점 사이에 있을 점을 정하는 방법이다. Davis·Goadrich(2006)는
정밀도가 아니라 **TP와 FP의 개수를 선형으로 늘린 뒤 정밀도를 다시 계산**해야 한다고 정리했다.

## 등장 배경

ROC 공간에서는 두 점을 직선으로 이어도 된다. Davis·Goadrich는 두 끝점의 분류기 중 하나를 가중 동전으로 골라 쓰면
그 직선 위의 어떤 성능이든 얻을 수 있다고 설명한다. TPR(양성을 맞힌 비율)과 FPR(음성을 양성으로 잘못 판정한 비율)의 분모(전체 양성, 전체 음성)가 고정이어서
TP와 FP가 선형으로 섞이면 두 축도 선형으로 움직인다.

PR 공간은 그렇지 않다. 재현율 = TP/전체 양성은 분모가 고정이지만, 정밀도 = TP/(TP+FP)는 **분모에 FP가 들어 있어**
TP와 FP가 선형으로 늘어도 정밀도는 직선으로 변하지 않는다. 같은 논문은 이 경우 직선 보간이 성능을 지나치게
낙관적으로 추정하는 잘못이라고 적는다. 그런데도 ROC용 사다리꼴 계산을 PR 곡선에 그대로 쓰는 일이 흔했고,
이것이 계단 합 방식의 AP와 개수 보간이 따로 정리된 배경이다.

## 구성요소 / 절차

### 면적을 구하는 방법 — 3가지

1. **계단 합(AP)** — 구간마다 오른쪽 끝점의 정밀도 Pₙ으로 채운다. 점 사이에 아무것도 가정하지 않는다
2. **개수 보간** — TP·FP 개수를 선형으로 늘려 중간 점을 만들고 그 곡선의 면적을 구한다
3. **직선 보간(사다리꼴)** — 두 점의 정밀도를 직선으로 잇는다. PR 공간에서는 성립하지 않는 가정이다

### 개수 보간 절차 — 4단계

두 점 A(TP_A, FP_A)와 B(TP_B, FP_B)가 있을 때 다음 순서로 계산한다.

1. **국소 편향 계산** — s = (FP_B − FP_A) / (TP_B − TP_A). 양성 1건을 더 맞힐 때 따라오는 음성의 수다
2. **TP를 1씩 늘린다** — TP_A + x, x = 1, 2, …, TP_B − TP_A − 1
3. **FP를 편향만큼 늘린다** — FP_A + s·x
4. **정밀도를 다시 계산한다** — (TP_A + x) / (TP_A + x + FP_A + s·x). 이 점들로 면적을 구한다

## 도식

Davis·Goadrich가 든 예(양성 20, 음성 2000, A는 TP 5·FP 5, B는 TP 10·FP 30)를 다시 계산했다.

![PR 공간의 두 점 사이를 잇는 세 가지 방법과 구간 면적](fig/pr-interpolation-three-ways.svg)

> **출처**: [Davis·Goadrich, "The Relationship Between Precision-Recall and ROC Curves", ICML 2006 — §4 Interpolation and AUC, Table 1](https://ftp.cs.wisc.edu/machine-learning/shavlik-group/davis.icml06.pdf) · 면적은 [`code/output.txt`](code/output.txt)의 계산값

```text
[1] 두 점 사이 — 양성 20, 음성 2000, A(TP 5, FP 5), B(TP 10, FP 30)
국소 편향 = (30-5)/(10-5) = 5  (양성 1건을 더 맞히는 데 음성 5건이 따라온다)
  TP   FP    재현율     개수 보간     직선 보간      차이
   5    5     0.25       0.500       0.500    +0.000
   6   10     0.30       0.375       0.450    +0.075
   7   15     0.35       0.318       0.400    +0.082
   8   20     0.40       0.286       0.350    +0.064
   9   25     0.45       0.265       0.300    +0.035
  10   30     0.50       0.250       0.250    +0.000
구간 면적  계단 합 0.06250  개수 보간 0.08017  직선 보간 0.09375
개수 보간을 중간 점 4개의 사다리꼴로 더하면 0.08093
직선 보간 / 개수 보간 = 1.169
```

개수 보간 열은 논문 표 1의 정밀도와 소수 셋째 자리까지 같다. 재현율 0.30에서 직선은 0.450을 주지만
실제로 얻을 수 있는 정밀도는 0.375다. TP가 5에서 6으로 20% 늘 때 FP는 5에서 10으로 두 배가 되기 때문이다.
개수 보간의 정밀도는 TP를 t로 두면 t / ((1+s)·t + c), c = FP_A − s·TP_A 꼴의 분수함수다.
이 구간처럼 **정밀도가 내려가는 구간(c < 0)에서는 곡선이 직선 아래로 휘어** 직선 보간이 면적을 크게 잡는다.

## 비교

### 세 방법

| 항목 | 계단 합(AP) | 개수 보간 | 직선 보간 |
|---|---|---|---|
| 점 사이 가정 | 없음. 끝점 값만 쓴다 | TP·FP 개수가 선형 | 정밀도가 재현율에 선형 |
| 구간 면적 식 | (R_B − R_A)·P_B | ∫ t/((1+s)t+c) dt ÷ 전체 양성 | (R_B − R_A)·(P_A + P_B)/2 |
| 위 구간의 값 | 0.0625 | 0.0802 | 0.0938 |
| 정밀도가 내려가는 구간 | 작게 잡는다 | 기준 | 크게 잡는다 |
| 근거 | scikit-learn `average_precision_score` | Davis·Goadrich 2006 | ROC-AUC 계산 방식의 전용 |

### 점이 드물수록 벌어진다

같은 논문의 그림 6 설정(양성 433, 음성 56,164, 재현율 0.02·정밀도 1인 점 하나)을 다시 계산했다.
논문이 TP 개수를 적지 않아 0.02에 가까운 정수 8과 9를 모두 넣었다.

```text
점                 재현율    계단 합    개수 보간    (사다리꼴)    직선 보간    직선/개수
(TP 8, FP 0)     0.0185     0.026       0.027       0.028       0.513       19.0
(TP 9, FP 0)     0.0208     0.028       0.029       0.030       0.514       17.4
```

논문은 올바른 보간 0.031, 직선 연결 0.50으로 적었다. 다시 계산한 값은 0.028~0.030과 0.51로,
정확히 같지는 않지만 직선 보간이 17배 이상 크게 나온다는 결론은 같다.

이번에는 기출 답안에서 쓴 점수(양성 10, 음성 100)로 임계값 개수만 줄였다. 직선 보간은 scikit-learn의
`precision_recall_curve`처럼 재현율 0에 정밀도 1을 두고 시작했다.

```text
                                  계단 합    개수 보간    직선 보간
임계값 20개 (점수마다)            0.5505      0.5422      0.5420
임계값 3개 (0.75, 0.50, 0.20)     0.2139      0.2293      0.3782
임계값 2개 (0.75, 0.20)           0.2000      0.2217      0.3857
```

임계값을 점수마다 두면 세 값의 차이는 0.01 안쪽이다. 폭이 있는 구간이 모두 TP만 1 늘고 FP는 그대로인 구간이라
정밀도가 올라가고, 계단 합은 그 오른쪽 끝(높은 쪽) 값을 쓰므로 셋 중 가장 크다. 임계값을 3개로 줄이면
세 값 모두 0.55에서 멀어지고, 직선 보간은 개수 보간의 1.65배가 된다. **보간 방식의 차이는 점이 드물 때 커진다.**

## 적용 시 고려사항

- **면적을 적을 때 계산 방식을 함께 적는다.** "PR-AUC 0.38"과 "AP 0.21"은 위 표처럼 같은 점에서 나올 수 있다.
  평가 보고서와 모델 레지스트리에 지표 이름만 남기지 말고 계단 합인지 사다리꼴인지를 기록해야 버전 간 비교가 성립한다.
- **임계값은 점수마다 둔다.** 점이 촘촘하면 어느 방식이든 값이 모인다. 대용량 평가에서 임계값을 구간화(binning)해
  점을 줄이면 보간 방식에 따라 값이 달라지므로, 구간 수를 고정해 기록하거나 계단 합을 쓴다.
- **재현율 0의 시작점은 관례다.** scikit-learn 문서는 `precision_recall_curve`의 마지막 정밀도·재현율 값 1과 0에
  대응하는 임계값이 없다고 적는다. TP와 FP가 모두 0이면 정밀도가 0/0이라 값을 정해 넣은 것이다. 사다리꼴로 더하면
  이 점이 면적에 들어가고, 계단 합에서는 폭이 0이라 영향이 없다.
- **ROC-AUC가 높아도 PR 면적이 높다는 보장은 없다.** Davis·Goadrich는 양성 20·음성 2000 예에서 ROC-AUC가
  0.813과 0.875인 두 곡선의 PR 면적이 0.514와 0.038로 순서가 뒤집히는 반례를 든다. 모델 선택 기준을 정할 때
  어느 면적을 최적화할지 먼저 정한다.
- **기준선과 함께 읽는다.** PR 공간의 무작위 기준선은 양성 비율이므로 면적 값만으로 데이터셋끼리 비교하지 않는다.

> 관련 개념: [머신러닝 모델 평가 지표 — 정확도가 높아도 쓸모없는 모델을 정밀도와 재현율로 가려내는 법](../../emerging-tech/2026-09-30-ml-evaluation-metrics-confusion-matrix/index.md)
>
> 관련 개념: [매튜스 상관계수(MCC) — 불균형 데이터에서 F1과 정확도가 놓치는 것을 재는 방법](../2026-11-29-matthews-correlation-coefficient-imbalanced-evaluation/index.md)

## 정리

- PR 면적 계산 **3가지** — 계단 합(AP) · 개수 보간 · 직선 보간. 앞의 둘만 쓴다.
- AP = Σ(Rₙ − Rₙ₋₁)·Pₙ. 보간하지 않고 오른쪽 끝점의 정밀도로 채운다.
- 개수 보간 **4단계** — 국소 편향 s · TP +1 · FP +s · 정밀도 재계산. "편·T·F·정".
- 직선이 안 되는 이유는 한 줄이다. **정밀도의 분모에 FP가 있어 재현율에 대해 직선으로 변하지 않는다.**
- 차이는 점이 드물고 국소 편향이 클 때 커진다. 예제 구간 1.17배, 점 하나짜리 곡선 17배.

> 기출 답안: [기출문제 — PR 곡선과 ROC 곡선 비교](../../exam/2026-12-02-pr-curve-vs-roc-curve/index.md)

## 참고 자료

- [J. Davis, M. Goadrich, "The Relationship Between Precision-Recall and ROC Curves", Proceedings of the 23rd International Conference on Machine Learning (ICML 2006)](https://ftp.cs.wisc.edu/machine-learning/shavlik-group/davis.icml06.pdf) — §4 Interpolation and AUC(국소 편향, 중간 점 식, 표 1, 그림 6), §5 Optimizing Area Under the Curve(ROC-AUC와 PR 면적의 순서가 뒤집히는 반례) · [DOI](https://doi.org/10.1145/1143844.1143874)
- [scikit-learn 1.9.1 — sklearn.metrics.average_precision_score](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.average_precision_score.html) — AP 정의식, 보간하지 않는 구현, 사다리꼴 공식과의 차이
- [scikit-learn 1.9.1 — sklearn.metrics.precision_recall_curve](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.precision_recall_curve.html) — 마지막 정밀도·재현율 값 1과 0, 대응하는 임계값 없음
- [scikit-learn 1.9.1 — sklearn.metrics.auc](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.auc.html) — 곡선 위 점으로 면적을 구하는 범용 함수, PR 곡선 요약은 `average_precision_score` 참조
- 전체 소스: [`code/pr_interpolation.py`](code/pr_interpolation.py) · 실행 기록: [`code/output.txt`](code/output.txt)
