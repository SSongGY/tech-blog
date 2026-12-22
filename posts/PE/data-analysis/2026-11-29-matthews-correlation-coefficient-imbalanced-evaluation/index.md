---
title: "매튜스 상관계수(MCC) — 불균형 데이터에서 F1과 정확도가 놓치는 것을 재는 방법"
date: 2026-11-29
categories: [PE]
subcategory: data-analysis
track: pe
tags: [정보관리기술사, data-analysis, mcc, evaluation-metrics, 개념정리]
description: "매튜스 상관계수를 혼동행렬 네 칸을 모두 쓰는 예측·실제 간 상관계수로 정의하고, 행 방향 지표(BM)와 열 방향 지표(MK)의 기하평균이라는 구조로 정리했다. F1이 같은데 MCC가 −0.05에서 0.94까지 갈리는 경우, 양성·음성 이름을 바꾸면 F1만 달라지는 경우, 균형 정확도 0.95인데 MCC가 0.38인 경우를 직접 계산했다."
difficulty: 중급
feature: matthews-correlation-coefficient
environment: ["Python 3.13.5", "scikit-learn 1.9.1 User Guide", "Chicco·Jurman, BMC Genomics 21:6 (2020)", "Chicco·Tötsch·Jurman, BioData Mining 14:13 (2021)"]
verification: executed
verified: true
topic_id: pe-309
---

> 정의와 범위는 Matthews(1975)를 인용한 scikit-learn 1.9.1 사용자 안내서와 Chicco·Jurman(2020)에서,
> MCC = ±√(BM×MK) 관계와 균형 정확도와의 관계는 Chicco·Tötsch·Jurman(2021)에서 확인했다. 두 논문은
> PubMed Central 본문으로 읽었다. 표의 수치는 전부 [`code/mcc_demo.py`](code/mcc_demo.py)로 계산해
> [`code/output.txt`](code/output.txt)에 남긴 값이다.

## 들어가며

이번 글에서는 한쪽 클래스가 아주 드문 데이터에서 분류 모델을 평가하는 매튜스 상관계수(MCC)를 다룬다.

다음 상황을 가정해 보자. 사기 거래 탐지 모델을 만든 두 팀이 같은 예측 결과를 놓고 성적을 보고했는데, 한 팀은
F1이 0.67이라 하고 다른 팀은 0.98이라 한다. 확인해 보니 한쪽은 사기를, 다른 쪽은 정상을 양성으로 두고 계산했다.
흔히 정확도로 바꿔 통일하지만, 사기가 전체의 1%면 전부 정상이라고 답하는 모델도 정확도 99%를 받는다. MCC는
혼동행렬의 네 칸을 모두 쓰므로 양성과 음성의 이름을 바꿔도 값이 같다. 시험에서는 혼동행렬로 지표를 계산하게 한
뒤, 불균형 데이터에서 그 값을 어떻게 **해석**하는지를 묻는다.

## 정의

**매튜스 상관계수(MCC)는 이진 분류에서 실제 클래스와 예측 클래스 사이의 상관을 혼동행렬 네 칸으로 계산한
값으로, −1(완전히 반대로 예측)에서 +1(완벽한 예측) 사이에 있고 무작위 예측이면 0이다.**

```
MCC = (TP·TN − FP·FN) / √((TP+FP)(TP+FN)(TN+FP)(TN+FN))
```

B. W. Matthews가 1975년 단백질 2차 구조 예측을 평가하며 썼고, scikit-learn 안내서의 MCC 절(§3.4.4.13)이
이 식과 범위를 그대로 싣는다. 실제와 예측을 0·1 변수로 두고 계산한 피어슨 상관계수와 같은 값이다
(통계학에서는 파이 계수라 부른다). Chicco·Jurman은 MCC가 **네 칸 모두에서 좋은 결과를 낼 때만 높게
나온다**고 정리한다(Abstract).

## 등장 배경

정확도는 다수 클래스에 끌린다. 이를 피하려고 쓰는 F1은 정밀도와 재현율, 즉 양성 쪽만 본다. Chicco·Jurman이
지적한 F1의 약점은 두 가지다(Background, Notation). 첫째, **TN을 쓰지 않는다.** 둘째, **어느 쪽을 양성으로
부르느냐에 따라 값이 바뀐다.** 같은 모델, 같은 예측을 두고도 "사기"를 양성으로 정하면 0.67, "정상"을
양성으로 정하면 0.98이 나올 수 있다. 정확도도 F1도 무작위 분류기의 값이 양성 비율에 따라 달라서, 숫자만
보고 쓸모없는 모델인지 판단할 수 없다. 상관계수는 이 세 문제를 한꺼번에 피한다.

## 구성요소 — 4칸, 2방향, 1식

MCC는 **혼동행렬 4칸**을 **2방향**으로 읽은 두 지표를 **1식**으로 묶은 것이다. Chicco·Tötsch·Jurman은 이를
식 28로 적고, MCC가 BM과 MK의 기하평균이라는 것은 Powers가 앞서 보였다고 밝힌다.

| 구분 | 무엇 | 식 | 묻는 것 |
|---|---|---|---|
| ① 4칸 | TP·FN·FP·TN | — | 실제 × 예측 조합별 건수 |
| ② 행 방향 | 정보도 BM (bookmaker informedness) | TPR + TNR − 1 | 실제 클래스별로 얼마나 맞혔나 |
| ③ 열 방향 | 표지도 MK (markedness) | PPV + NPV − 1 | 예측 결과를 얼마나 믿을 수 있나 |
| ④ 결합 | MCC | ±√(BM × MK) | 두 방향이 모두 좋은가 |

TPR은 재현율, TNR은 특이도, PPV는 정밀도, NPV는 음성 예측도다. BM과 MK는 0이면 무작위, 1이면 완벽이다.
균형 정확도는 (BM+1)/2로 BM과 같은 정보를 담는다(Chicco·Tötsch·Jurman 식 15). 즉 **균형 정확도는 행 방향만,
MCC는 두 방향을 다** 본다. 이것이 둘을 가르는 지점이다.

## 도식

![혼동행렬 네 칸에서 BM·MK를 거쳐 MCC로](fig/mcc-informedness-markedness.svg)

> **출처**: [Chicco·Tötsch·Jurman, BioData Mining 14:13 (2021) — Relationship between MCC and BA, BM, MK](https://doi.org/10.1186/s13040-021-00244-z) (식 7·15·25·28), [scikit-learn 1.9.1 §3.4.4.13 Matthews correlation coefficient](https://scikit-learn.org/stable/modules/model_evaluation.html#matthews-corrcoef)

답안지에는 2×2 표 하나와 그 왼쪽·오른쪽 상자, 아래의 MCC 상자로 옮긴다. 점선 상자 두 개는 비교용이다.

## 직접 계산 — 네 가지 경우

전체 소스: [`code/`](code/) · 실행 기록: [`code/output.txt`](code/output.txt)

**① F1이 같아도 MCC는 갈린다.** TP 90, FP 5, FN 5를 고정하고 TN만 바꿨다.

```text
  경우                        TP    FP    FN     TN      정확도     F1    특이도   균형정확    MCC
  TN=0                      90     5     5      0    0.900  0.947  0.000  0.474 -0.053
  TN=5                      90     5     5      5    0.905  0.947  0.500  0.724  0.447
  TN=100                    90     5     5    100    0.950  0.947  0.952  0.950  0.900
  TN=900                    90     5     5    900    0.990  0.947  0.994  0.971  0.942
```

F1은 네 줄 모두 0.947이다. 음성을 하나도 못 맞힌 첫 줄도 같다. MCC는 −0.053에서 0.942까지 움직인다.
Chicco·Jurman의 사용 사례 A1(TP 90, FN 1, TN 0, FP 9)도 계산하면 정확도 0.900, F1 0.947, MCC −0.032다.

**② 양성 이름을 바꾸면 F1만 바뀐다.**

```text
  원래 (양성=사기)                30    20    10    940    0.970  0.667  0.979  0.865  0.656
  뒤집음 (양성=정상)              940    10    20     30    0.970  0.984  0.750  0.865  0.656
```

같은 예측인데 F1은 0.667과 0.984로 갈리고, 균형 정확도와 MCC는 그대로다. Chicco·Tötsch·Jurman도 MCC·BA·BM·MK가
F1과 달리 클래스 이름 교환에 불변이라고 적는다.

**③ 균형 정확도가 놓치는 것.** 양성 1%(100건), 재현율과 특이도가 둘 다 0.95인 모델이다.

```text
  TPR 0.95, TNR 0.95        95   495     5   9405    0.950  0.275  0.950  0.950  0.380
  정밀도 0.161  (양성 판정 590건 중 95건만 진짜)
```

균형 정확도는 0.95다. 그러나 양성이라고 판정한 590건 중 495건이 오경보라 정밀도는 0.161이다. BM은 0.90인데
MK가 0.16이어서 MCC는 √(0.90×0.16) = 0.380이 된다. 실행 기록 [5]에서 세 경우 모두 √(BM×MK)와 MCC가
소수 넷째 자리까지 같은 것을 확인했다.

**④ 무작위 분류기는 MCC 0.** 실제 클래스와 무관하게 절반을 양성이라 찍는 분류기를 양성 비율 50%·10%·1%에서
계산했다. F1은 0.500·0.167·0.020으로 움직이지만 MCC는 세 경우 모두 0.000이다.

## 비교

| 구분 | 정확도 | F1 | 균형 정확도 | MCC |
|---|---|---|---|---|
| 쓰는 칸 | 4칸 (합만) | TP·FP·FN | 4칸 (행 방향) | 4칸 (행·열 방향) |
| 범위 | 0 ~ 1 | 0 ~ 1 | 0 ~ 1 | −1 ~ +1 |
| 무작위 분류기 | 양성 비율에 따라 다름 | 양성 비율에 따라 다름 | 0.5 | 0 |
| 양성·음성 이름 교환 | 불변 | **바뀜** | 불변 | 불변 |
| 불균형에서 약점 | 다수 클래스에 끌림 | 음성 성능을 못 봄 | 정밀도 붕괴를 못 봄 | 분모가 0이면 정의 안 됨 |
| 쓸 때 | 클래스가 고를 때 | 양성 탐지만 중요할 때 | 데이터셋 간 비교 | 두 클래스 모두 중요할 때 |

Chicco·Tötsch·Jurman은 MCC가 +1에 가깝다는 것이 다른 혼동행렬 지표가 모두 높다는 뜻이고 균형 정확도는
그렇지 않다고 적는다(Abstract). 다만 같은 논문은 **BM이 분류기가 무작위 추측과 얼마나 다른지를 재는 유일한
지표**이고, 양성 비율이 다른 데이터셋 사이의 비교에는 BM이 맞고 MCC는 그렇지 않다는 사용 사례(UC4)도 든다.
어느 한쪽이 우월한 것이 아니라 묻는 질문이 다르다.

## 적용 시 고려사항

**① 분모가 0인 경우를 먼저 정한다.** 한 클래스로만 예측하면 (TP+FP) 또는 (TN+FN)이 0이 되어 식이 정의되지
않는다. 실행 기록 [2]의 "전부 양성" 줄이 그렇다. Chicco·Jurman은 극한을 취해 이 경우를 0으로 둔다. 도구마다
처리가 다를 수 있으므로 보고서에 그 규칙을 적는다.

**② MCC 하나로 끝내지 않는다.** MCC가 0.38이라는 것만으로는 재현율이 문제인지 정밀도가 문제인지 알 수 없다.
계산 ③처럼 BM과 MK, 또는 재현율·특이도·정밀도를 함께 내야 무엇을 고칠지 정해진다.

**③ 임계값 하나의 값이다.** MCC도 혼동행렬 하나에서 나온다. 확률을 내는 모델이면 임계값을 바꿔 가며 MCC를
보거나 PR·ROC 곡선을 같이 본다. 업무에서 놓침과 오경보의 비용이 크게 다르면 MCC 최대 지점이 최적이 아닐 수 있다.

**④ 다중 클래스에서는 범위가 달라진다.** scikit-learn 안내서는 레이블이 셋 이상이면 최솟값이 −1과 0 사이가
되고 최댓값은 +1로 남는다고 적는다. 이진 분류의 값과 그대로 비교하지 않는다.

> 기출 답안: [기출문제 — 혼동행렬로 정확도·정밀도·재현율·F1 계산과 해석](../../exam/2026-11-28-confusion-matrix-accuracy-precision-recall-f1/index.md)

## 정리

- **정의**: 실제와 예측의 상관. 네 칸 모두 사용, −1 ~ +1, 무작위 0.
- **구조 4·2·1** — 4칸을 행 방향(BM)과 열 방향(MK) 2방향으로 읽어 1식 MCC = ±√(BM×MK)로 묶는다.
- **F1과 다른 3가지** — TN을 쓴다, 클래스 이름 교환에 불변이다, 무작위 기준이 0으로 고정이다.
- **균형 정확도와 다른 1가지** — 균형 정확도는 행 방향만 보므로 저유병률(양성의 비율이 아주 낮은 상태)에서 정밀도 붕괴를 놓친다.
- 암기: "**네 칸, 두 방향, 기하평균**".

## 참고 자료

- [B. W. Matthews, "Comparison of the predicted and observed secondary structure of T4 phage lysozyme", *Biochimica et Biophysica Acta* 405(2), 442–451 (1975)](https://doi.org/10.1016/0005-2795%2875%2990109-9) — MCC의 원 출처
- [scikit-learn 1.9.1 User Guide §3.4.4.13 Matthews correlation coefficient](https://scikit-learn.org/stable/modules/model_evaluation.html#matthews-corrcoef) — 이진 식, 범위와 +1·0·−1의 뜻, 다중 클래스에서의 범위. 같은 문서의 균형 정확도 절(§3.4.4.4)은 균형 정확도와 정보도(Youden J)의 관계
- [D. Chicco, G. Jurman, "The advantages of the Matthews correlation coefficient (MCC) over F1 score and accuracy in binary classification evaluation", *BMC Genomics* 21:6 (2020-01-02)](https://doi.org/10.1186/s12864-019-6413-7) — 네 칸 모두 좋아야 높게 나온다, F1의 클래스 교환 비대칭, 사용 사례 A1. 본문: [PMC6941312](https://pmc.ncbi.nlm.nih.gov/articles/PMC6941312/)
- [D. Chicco, N. Tötsch, G. Jurman, "The Matthews correlation coefficient (MCC) is more reliable than balanced accuracy, bookmaker informedness, and markedness in two-class confusion matrix evaluation", *BioData Mining* 14:13 (2021-02-04)](https://doi.org/10.1186/s13040-021-00244-z) — BM·MK 정의(식 7·25), BA = (BM+1)/2(식 15), MCC = ±√(MK·BM)(식 28), 사용 사례 UC1~UC4. 본문: [PMC7863449](https://pmc.ncbi.nlm.nih.gov/articles/PMC7863449/)
- 같은 저장소: [머신러닝 모델 평가 지표 — 정확도가 높아도 쓸모없는 모델을 정밀도와 재현율로 가려내는 법](../../emerging-tech/2026-09-30-ml-evaluation-metrics-confusion-matrix/index.md), [기출문제 — 혼동행렬로 정확도·정밀도·재현율·F1 계산과 해석](../../exam/2026-11-28-confusion-matrix-accuracy-precision-recall-f1/index.md)
