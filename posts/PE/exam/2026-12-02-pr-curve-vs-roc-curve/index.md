---
title: "기출문제 — PR 곡선과 ROC 곡선 비교"
date: 2026-12-02
categories: [PE]
subcategory: exam
track: exam
exam_kind: short
tags: [정보관리기술사, 기출문제, roc-curve, pr-curve, evaluation-metrics]
description: "PR 곡선과 ROC 곡선을 축·기준선·면적 지표·클래스 불균형 반응으로 비교했다. 같은 점수의 모델에 음성만 10배 늘리면 ROC-AUC는 0.83 그대로이고 AP는 0.85에서 0.55로 떨어지는 것을 분수 계산으로 확인했다. 두 곡선은 같은 혼동행렬에서 나오므로 점 단위로 대응하지만, FPR은 음성끼리 나누고 정밀도는 분모에 FP를 넣는다는 차이가 불균형 데이터에서 둘을 가른다."
difficulty: 중급
environment: ["Python 3.13.5", "Saito·Rehmsmeier, PLoS ONE 10(3) e0118432 (2015)", "scikit-learn 1.9.1 문서", "Fawcett, Pattern Recognition Letters 27(8) (2006)"]
verification: executed
verified: true
---

기출문제에서 PR(Precision-Recall) 곡선과 ROC(Receiver Operating Characteristic) 곡선을 비교하라고 묻는다.
두 곡선 모두 **임계값을 바꿔 가며 혼동행렬을 여러 장 만들고 그 점들을 이은 것**이라는 공통점을 먼저 세우고,
축이 무엇이 다르기에 불균형 데이터에서 결론이 갈리는지를 보여야 점수가 난다.
아래 수치는 전부 [`code/curves.py`](code/curves.py)를 분수로 계산해 [`code/output.txt`](code/output.txt)에 남긴 값이다.
곡선의 정의와 해석은 참고 자료의 문서 근거다.

---

## Ⅰ. 정의

### 가. ROC 곡선

**분류 임계값을 바꿀 때마다 얻는 (거짓 양성률 FPR, 참 양성률 TPR) 점을 이은 곡선**이다.
TPR = TP/(TP+FN)은 재현율과 같고, FPR = FP/(FP+TN)은 실제 음성 중 양성으로 잘못 판정한 비율이다.
곡선 아래 면적 **ROC-AUC**는 무작위로 뽑은 양성 하나가 음성 하나보다 높은 점수를 받을 확률과 같다.

### 나. PR 곡선

**같은 임계값 변화에서 (재현율, 정밀도) 점을 이은 곡선**이다. 정밀도 = TP/(TP+FP)는 양성으로 판정한 것 중
실제 양성의 비율이다. 면적 지표로는 **평균 정밀도(AP)** 를 쓴다.

## Ⅱ. 구성요소 비교

### 가. 두 곡선의 차이 — 5가지

![같은 모델에서 음성만 10배로 늘렸을 때의 ROC·PR 곡선](fig/roc-vs-pr.svg)

> **출처**: [Saito·Rehmsmeier, PLoS ONE 10(3) e0118432 (2015) — ROC·PRC 기준선 절](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0118432) · 곡선 좌표는 [`code/output.txt`](code/output.txt)의 계산값

| 구분 | ROC 곡선 | PR 곡선 |
|---|---|---|
| ① 축 | x: FPR, y: TPR(재현율) | x: 재현율, y: 정밀도 |
| ② 혼동행렬에서 쓰는 칸 | 네 칸 전부 (TN 포함) | TP·FP·FN (**TN 없음**) |
| ③ 무작위 분류기 기준선 | 대각선, AUC **0.5** 고정 | 수평선 y = **P/(P+N)**, 클래스 비율에 따라 움직임 |
| ④ 면적 지표·점 사이 보간 | ROC-AUC, **직선 보간** | AP, 직선 보간이 성립하지 않아 **계단 합** |
| ⑤ 클래스 불균형 반응 | 비율이 바뀌어도 곡선 **그대로** | 음성이 늘면 곡선이 **아래로** |

③은 Saito·Rehmsmeier가 PR 기준선을 P/(P+N)으로, ROC 무작위 분류기를 (0,0)–(1,1) 대각선·AUC 0.5로 정리한 것을 따랐다.
④는 같은 논문이 Davis·Goadrich(2006)를 인용해 두 곡선이 **점 단위로 일대일 대응하지만 보간(점과 점 사이의 값을 채우는 계산) 방식은 다르다**고 적은 부분이다.

### 나. 계산으로 본 ⑤ — 음성만 10배

양성 10건·음성 10건의 모델 점수에서 음성을 같은 점수로 10번 복제했다. 모델이 음성을 다루는 방식은 바뀌지 않고
클래스 비율만 1:1에서 1:10이 된다.

```text
[균형] 양성 10 : 음성 10
ROC-AUC            0.8300   (무작위 기준선 0.5000)
AP (PR 면적)        0.8513   (무작위 기준선 P/(P+N) = 0.5000)

[음성 10배] 양성 10 : 음성 100
ROC-AUC            0.8300   (무작위 기준선 0.5000)
AP (PR 면적)        0.5505   (무작위 기준선 P/(P+N) = 0.0909)
```

같은 임계값 0.75에서 재현율 0.40·FPR 0.10은 두 데이터에서 같다. 정밀도만 0.800에서 **0.286**으로 떨어진다.
FP가 1건에서 10건이 되었는데 FPR은 분모 TN+FP도 10배가 되어 비율이 그대로이고, 정밀도는 분모 TP+FP에서
TP는 그대로라 FP 증가가 그대로 드러나기 때문이다.

```text
   임계값    재현율    FPR      정밀도(균형)      정밀도(음성10배)
  0.75   0.40   0.10        0.800           0.286
  0.50   0.70   0.30        0.700           0.189
  0.20   1.00   0.60        0.625           0.143
```

## Ⅲ. 활용 및 고려사항

### 가. 어느 곡선을 쓰는가 — 3가지

① **클래스가 고르거나 두 클래스 모두 중요하면 ROC.** TN을 포함하므로 음성을 잘 거르는 능력도 반영되고,
기준선이 0.5로 고정이라 데이터셋끼리 AUC를 비교하기 쉽다.

② **양성이 드물고 양성 판정의 정확성이 중요하면 PR.** 사기 탐지·희귀 질환 선별처럼 음성이 압도적이면
FPR 0.01도 FP 수천 건이 될 수 있는데, ROC는 이것을 작은 x값으로만 보여 준다. PR은 그 FP가 정밀도를 끌어내리는 것을
바로 드러낸다. Saito·Rehmsmeier는 불균형 데이터에서 PR 그림이 더 많은 정보를 준다고 결론지었다.

③ **둘을 함께 낸다.** 두 곡선은 같은 혼동행렬 집합에서 나오므로 대립하는 도구가 아니다. ROC로 순위 매기는 능력을,
PR로 운영 비율에서의 오경보 부담을 본다.

### 나. 해석할 때 주의할 점 — 3가지

① **AP는 기준선과 함께 읽는다.** 위 예에서 AP 0.55는 낮아 보이지만 무작위 기준선 0.09의 6배다.
기준선이 다른 데이터셋끼리 AP 숫자만 나란히 놓으면 안 된다.

② **PR 점 사이를 직선으로 잇지 않는다.** 정밀도는 재현율에 대해 선형으로 변하지 않으므로 사다리꼴 면적은
값을 부풀린다. 계단 합(AP = Σ(Rₙ−Rₙ₋₁)·Pₙ)이나 비선형 보간을 쓴다.

③ **곡선은 임계값을 정해 주지 않는다.** 운영할 임계값은 FN과 FP의 업무 비용, 그리고 실제 운영 데이터의
클래스 비율로 정한다. 학습 데이터를 균형 맞춰 샘플링했다면 PR 곡선은 운영 비율로 다시 그려야 한다 —
위 계산처럼 비율만 바뀌어도 같은 임계값의 정밀도가 달라진다.

> 개념 정리: [머신러닝 모델 평가 지표 — 정확도가 높아도 쓸모없는 모델을 정밀도와 재현율로 가려내는 법](../../emerging-tech/2026-09-30-ml-evaluation-metrics-confusion-matrix/index.md)

> 개념 정리: [평균 정밀도(AP)와 PR 곡선 보간 — 직선으로 잇지 않는 이유](../../data-analysis/2026-12-03-average-precision-pr-curve-interpolation/index.md)

> 함께 보기: [기출문제 — 혼동행렬로 정확도·정밀도·재현율·F1 계산과 해석](../2026-11-28-confusion-matrix-accuracy-precision-recall-f1/index.md)

끝

## 답안 작성 메모

- **먼저 쓸 것**: 두 곡선의 축 정의(FPR·TPR / 재현율·정밀도)와 각 축의 분수식. 식이 있어야 ⑤의 이유가 한 줄로 설명된다.
- **점수가 갈리는 지점**: ① 기준선 차이(0.5 고정 vs P/(P+N))를 쓰는가, ② "PR은 TN을 쓰지 않는다"는 구조를 짚는가,
  ③ 불균형에서 ROC가 낙관적으로 보이는 이유를 **분모**로 설명하는가. "PR이 불균형에 좋다"만 쓰면 근거가 빠진다.
- **모식도**: 두 사각형 안에 ROC는 대각선과 볼록 곡선 하나, PR은 기준선 두 줄과 곡선 두 개. 3분이면 그린다.
- **시간이 모자라면**: Ⅱ-나의 수치를 버리고 "음성 10배 시 FPR 불변·정밀도 하락" 한 줄만 남긴다. 비교표 5행은 남긴다.
- **쓰지 말 것**: "AUC 0.8 이상이면 우수" 같은 근거 없는 기준선, PR 점을 직선으로 이은 그림.

## 참고 자료

- [T. Saito, M. Rehmsmeier, "The Precision-Recall Plot Is More Informative than the ROC Plot When Evaluating Binary Classifiers on Imbalanced Datasets", *PLoS ONE* 10(3): e0118432 (2015)](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0118432) — ROC·PR 무작위 기준선, 보간 방식 차이, 불균형 데이터 권고
- [J. Davis, M. Goadrich, "The Relationship Between Precision-Recall and ROC Curves", ICML 2006](https://doi.org/10.1145/1143844.1143874) — ROC 공간과 PR 공간의 점 대응, PR 공간 보간
- [T. Fawcett, "An introduction to ROC analysis", *Pattern Recognition Letters* 27(8), 861–874 (2006)](https://doi.org/10.1016/j.patrec.2005.10.010) — ROC 곡선 정의와 클래스 분포 변화에 대한 성질
- [scikit-learn 1.9.1 — Metrics and scoring: Receiver operating characteristic (ROC)](https://scikit-learn.org/stable/modules/model_evaluation.html#receiver-operating-characteristic-roc) — ROC·PR 곡선과 평균 정밀도 계산
- [Google Machine Learning Crash Course — Classification: ROC and AUC](https://developers.google.com/machine-learning/crash-course/classification/roc-and-auc) — ROC-AUC의 확률적 해석
- 전체 소스: [`code/curves.py`](code/curves.py) · 실행 기록: [`code/output.txt`](code/output.txt)
