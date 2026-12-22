---
title: "기출문제 — 머신러닝 성능지표: 분류·회귀·군집별 지표와 고르는 기준"
date: 2026-12-16
categories: [PE]
subcategory: exam
track: exam
exam_kind: short
tags: [정보관리기술사, 기출문제, evaluation-metrics, regression-metrics, clustering-metrics]
description: "머신러닝 성능지표를 과업 유형 3가지(분류·회귀·군집)로 나눠 정리한 단답형 답안. 정확도·F1이 같은 두 분류 모델이 AUC 0.933 대 0.733으로, MAE가 2로 같은 두 회귀 모델이 RMSE 2.000 대 4.899로 갈리는 것을 직접 계산해 '지표 하나로 결론짓지 않는다'를 근거로 보였다."
difficulty: 중급
environment: ["Python 3.13.5", "scikit-learn 1.10.0 문서 (2026-12-16 열람)"]
verification: executed
verified: true
---

기출문제에서 머신러닝 성능지표를 단답형으로 묻는다. 범위를 정해 주지 않았으므로 정밀도·재현율만 쓰면
분류 문제 하나만 답한 셈이 된다. 점수는 **과업 유형에 따라 지표 체계가 갈린다는 구조**를 먼저 세우고,
그 안에서 **지표 하나만 보면 놓치는 것**을 짚는 데서 난다.
아래 수치는 [`code/metrics_by_task.py`](code/metrics_by_task.py)를 돌려 [`code/output.txt`](code/output.txt)에
남긴 값이다. 지표의 정의는 scikit-learn 1.10.0 문서의 평가 지표 절을 근거로 했다.

---

## Ⅰ. 정의

**머신러닝 성능지표**는 **학습된 모델의 예측이 실제값(또는 데이터의 구조)과 얼마나 맞는지를 과업 유형에
맞는 척도로 수치화한 값**이다. 학습에 쓰지 않은 검증·시험 데이터에서 계산해야 일반화 성능을 나타낸다.

지표는 모델 비교, 하이퍼파라미터(학습 전에 사람이 정하는 설정값) 선택, 운영 중 성능 저하 감시의 공통 기준이 된다. 같은 모델이라도
어떤 지표를 고르느냐에 따라 "더 나은 모델"이 바뀌므로, **지표 선택이 곧 업무 요구사항의 정의**다.

## Ⅱ. 구성요소 — 과업 유형별 3가지

![과업 유형별 머신러닝 성능지표 체계](fig/metrics-by-task.svg)

> **출처**: [scikit-learn 1.10.0 — Metrics and scoring §Classification metrics·§Regression metrics](https://scikit-learn.org/stable/modules/model_evaluation.html#classification-metrics) · [scikit-learn 1.10.0 — Clustering performance evaluation](https://scikit-learn.org/stable/modules/clustering.html#clustering-performance-evaluation)

### 가. 분류 지표 — 혼동행렬 기반

| 구분 | 지표 | 정의 | 보는 것 |
|---|---|---|---|
| ① 임계값 하나 | 정확도·정밀도·재현율·F1 | 혼동행렬 칸의 비율. F1 = 2TP/(2TP+FP+FN) | 특정 임계값에서의 판정 품질 |
| ② 임계값 전체 | ROC-AUC, PR-AUC | 임계값을 바꿔 가며 그린 곡선의 아래 면적 | 순위를 매기는 능력 |
| ③ 확률 자체 | 로그 손실 | −[y·log p + (1−y)·log(1−p)]의 평균 | 예측 확률이 얼마나 맞는지 |

같은 판정 결과라도 확률이 다르면 ②·③에서 갈린다. 실제 레이블이 양성 3건·음성 5건일 때
임계값 0.5로 자른 결과가 똑같은 두 모델을 계산했다.

```text
[분류 — 임계값 0.5]
  모델 P       TP=2 FP=1 FN=1 TN=4  정확도=0.750  정밀도=0.667  재현율=0.667  F1=0.667  AUC=0.933  LogLoss=0.369
  모델 Q       TP=2 FP=1 FN=1 TN=4  정확도=0.750  정밀도=0.667  재현율=0.667  F1=0.667  AUC=0.733  LogLoss=0.648
```

모델 Q는 모든 점수를 0.45와 0.55에만 몰아 두어 양성과 음성을 거의 구분하지 못한다. 정확도·F1만 보면
이 차이가 보이지 않는다.

### 나. 회귀 지표 — 오차 e = ŷ − y 기반

| 구분 | 지표 | 정의 | 성질 |
|---|---|---|---|
| ① 절대 오차 | MAE | \|e\|의 평균 | 단위가 원래 값과 같고 모든 오차를 같은 무게로 센다 |
| ② 제곱 오차 | MSE, RMSE | e²의 평균, 그 제곱근 | 제곱하므로 **큰 오차 하나가 크게 반영**된다 |
| ③ 상대 척도 | R², MAPE | 1 − Σe²/Σ(y−ȳ)², \|e\|/\|y\|의 평균 | R²는 평균만 예측하면 0, 그보다 나쁘면 음수. MAPE는 \|y\|가 0에 가까우면 커진다 |

```text
[회귀 — MAE 가 같은 두 모델]
  모델 A       오차=[2, -2, 2, -2, 2, -2]  MAE=2.000  MSE=4.000  RMSE=2.000  R2=0.841  MAPE=7.8%
  모델 B       오차=[0, 0, 0, 0, 0, 12]  MAE=2.000  MSE=24.000  RMSE=4.899  R2=0.048  MAPE=5.7%
  평균 예측      오차=[6.67, 4.67, 1.67, -3.33, -1.33, -8.33]  MAE=4.333  MSE=25.222  RMSE=5.022  R2=0.000  MAPE=16.8%
```

MAE는 둘 다 2다. 한 점에서 12를 틀린 모델 B는 RMSE가 두 배를 넘고, R²는 평균만 예측한 기준(0.000)과
거의 같다. 반대로 MAPE는 B가 더 낮다. **어느 지표를 고르느냐에 따라 순위가 뒤집힌다.**

### 다. 군집 지표 — 정답 유무로 2갈래

| 구분 | 지표 | 정의 | 범위 |
|---|---|---|---|
| ① 내부 지표 (정답 불필요) | 실루엣 계수 | 점마다 (b−a)/max(a,b). a는 같은 군집, b는 가장 가까운 다른 군집까지의 평균 거리 | −1~+1, 클수록 좋다 |
| | Davies-Bouldin / Calinski-Harabasz | 군집 내 퍼짐과 군집 간 거리의 비 | DB는 작을수록, CH는 클수록 좋다 |
| ② 외부 지표 (정답 필요) | 조정 랜드 지수(ARI) | 두 레이블링이 점 쌍을 같은 군집으로 묶는지의 일치도를 우연 기대값으로 보정 | −0.5~1, 무작위면 0 근처 |

```text
[군집 — 정답 없이(실루엣) / 정답과 비교(ARI)]
  군집 X       레이블=[0, 0, 0, 1, 1, 1]  실루엣=0.850  ARI=1.000
  군집 Y       레이블=[0, 0, 1, 1, 1, 1]  실루엣=0.466  ARI=0.324
  군집 Z       레이블=[0, 1, 0, 1, 0, 1]  실루엣=-0.111  ARI=-0.111
```

좌표 [1, 2, 3, 10, 11, 12]에서 두 무리를 그대로 나눈 X가 두 지표 모두 가장 높고, 무리를 섞은 Z는
실루엣이 음수다. 운영에서는 정답이 없는 경우가 대부분이므로 내부 지표로 고르고, 정답 일부가 있으면
외부 지표로 검증한다.

## Ⅲ. 활용 시 고려사항 — 4가지

| 고려사항 | 판단할 것 | 이 답안의 근거 |
|---|---|---|
| ① 오류 비용 | 놓침(FN)과 오경보(FP), 큰 오차 하나와 작은 오차 여럿 중 무엇이 비싼가 | 비용이 비대칭이면 재현율·F_β, 큰 오차가 치명적이면 RMSE |
| ② 데이터 분포 | 클래스 불균형, 0 근처의 실제값, 이상치가 있는가 | 불균형이면 정확도 대신 PR-AUC·MCC, 0 근처 값이 있으면 MAPE를 피한다 |
| ③ 기준 모델 | 다수 클래스만 답하는 모델, 평균만 예측하는 모델보다 나은가 | R²=0이 평균 예측의 점수다. 기준선 없이 낸 점수는 해석할 수 없다 |
| ④ 지표 묶음 | 지표 하나로 결론짓지 않는다 | 판정 지표 + 순위 지표(AUC) + 확률 지표(로그 손실)처럼 성격이 다른 것을 함께 낸다 |

실제값이 0.5인 점이 하나 섞이면 그 점의 백분율 오차가 200%가 되어 MAPE 전체가 53.1%로 뛴다.
나머지 세 점은 3~5%다.

```text
[회귀 — 실제값이 0 근처일 때 MAPE]
  실제값 [0.5, 20, 25, 30]  예측값 [1.5, 21, 26, 31]
  점별 백분율 오차 [200.0, 5.0, 4.0, 3.3]
  MAE=1.000  MAPE=53.1%
```

정보시스템 관점에서는 지표를 **모델 개발 단계의 선택 기준**에 그치지 않고 **운영 감시 항목**으로 등록한다.
배포 후 같은 지표를 같은 방식으로 계속 계산해야 데이터 분포가 바뀌어 성능이 떨어지는 것을 잡을 수 있다.

> 개념 정리: [머신러닝 모델 평가 지표 — 정확도가 높아도 쓸모없는 모델을 정밀도와 재현율로 가려내는 법](../../emerging-tech/2026-09-30-ml-evaluation-metrics-confusion-matrix/index.md)
>
> 개념 정리: [군집 타당성 지표 — 실루엣·Davies-Bouldin·Calinski-Harabasz·엘보로 군집 수를 정하는 방법과 한계](../../data-analysis/2026-12-04-cluster-validity-indices-elbow/index.md)
>
> 개념 정리: [회귀 모델 평가 지표 — MAE·RMSE·R²·MAPE가 서로 다른 모델을 고르는 이유](../../data-analysis/2026-12-17-regression-metrics-mae-rmse-r2-mape/index.md)
>
> 함께 보기: [기출문제 — 혼동행렬로 정확도·정밀도·재현율·F1 계산과 해석](../2026-11-28-confusion-matrix-accuracy-precision-recall-f1/index.md)
>
> 함께 보기: [기출문제 — PR 곡선과 ROC 곡선 비교](../2026-12-02-pr-curve-vs-roc-curve/index.md)

끝

## 답안 작성 메모

- **먼저 쓸 것**: Ⅱ의 3갈래 체계도. 루트 아래 분류·회귀·군집 세 상자를 두고 상자마다 지표 이름 두세 개만
  적어도 구조 점수가 선다. 문항이 범위를 열어 두었으므로 분류만 쓰면 3분의 1만 답한 것이 된다.
- **점수가 갈리는 지점**: ① 분류에서 임계값 하나·임계값 전체·확률 세 층을 나누는가, ② 회귀에서 MAE와
  RMSE의 차이(큰 오차 가중)를 말하는가, ③ 군집에서 정답 유무로 내부·외부 지표를 가르는가.
  공식 나열만으로는 중간 점수다.
- **숫자 예시는 하나만**: 답안지에는 "MAE가 같아도 RMSE가 다를 수 있다"를 오차 [2,2,2,2,2,2]와
  [0,0,0,0,0,12] 두 줄로 보이면 충분하다. 분류·군집 예시는 시간이 남을 때만 쓴다.
- **시간이 모자라면**: Davies-Bouldin·Calinski-Harabasz, MAPE 함정, 운영 감시 문단을 버린다.
  고려사항 4가지 중 ①오류 비용과 ③기준 모델은 남긴다.
- **쓰지 말 것**: "F1 0.9 이상이면 우수", "R² 0.7 이상이면 양호" 같은 근거 없는 기준선. 적정 수준은
  과업과 데이터마다 다르다.

## 참고 자료

- [scikit-learn 1.10.0 — Metrics and scoring: quantifying the quality of predictions](https://scikit-learn.org/stable/modules/model_evaluation.html) — §Classification metrics(로그 손실, ROC), §Regression metrics(MAE, MSE·RMSE, R²의 음수 가능성과 평균 예측 0.0, MAPE의 ε 처리)
- [scikit-learn 1.10.0 — Clustering performance evaluation](https://scikit-learn.org/stable/modules/clustering.html#clustering-performance-evaluation) — 정답이 필요한 지표(ARI·상호정보량·V-measure)와 필요 없는 지표(실루엣·Calinski-Harabasz·Davies-Bouldin), 실루엣 식과 범위, ARI 범위
- [T. Fawcett, "An introduction to ROC analysis", *Pattern Recognition Letters* 27(8), 861–874 (2006)](https://doi.org/10.1016/j.patrec.2005.10.010) — AUC가 양성·음성 쌍의 순위 비교 확률과 같다는 해석
- [P. J. Rousseeuw, "Silhouettes: a graphical aid to the interpretation and validation of cluster analysis", *J. Comput. Appl. Math.* 20, 53–65 (1987)](https://doi.org/10.1016/0377-0427%2887%2990125-7) — 실루엣 계수 원 논문
- 전체 소스: [`code/metrics_by_task.py`](code/metrics_by_task.py) · 실행 기록: [`code/output.txt`](code/output.txt)
