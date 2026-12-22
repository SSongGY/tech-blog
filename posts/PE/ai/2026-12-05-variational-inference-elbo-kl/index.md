---
title: "변분 추론과 ELBO — KL 발산으로 사후분포를 근사하는 원리"
date: 2026-12-05
categories: [PE]
subcategory: ai
track: pe
tags: [정보관리기술사, ai, variational-inference, elbo, 개념정리]
description: "변분 추론을 사후분포와의 KL 발산을 최소화하는 최적화 문제로 정의하고, log p(x) = ELBO + KL 분해, 구성요소 4가지와 절차 3단계를 정리했다. 가우시안 모형에서 분해가 1e-15 안에서 맞는 것, 상관 0.9인 사후분포를 평균장으로 근사하면 분산이 1.00에서 0.19로 줄어드는 것, 점수 함수 기울기의 분산이 재매개변수화의 약 7배인 것을 직접 계산했다."
difficulty: 중급
feature: variational-inference
environment: ["Python 3.13.5", "Blei, Kucukelbir, McAuliffe, Variational Inference: A Review for Statisticians, arXiv:1601.00670 (JASA 2017)"]
verification: executed
verified: true
topic_id: pe-329
---

> 정의와 식 번호는 Blei 외(2017) 리뷰 논문, Kingma·Welling(2019) 해설서, Ranganath 외(2014)를 직접 읽고 따랐다.
> 표의 수치는 전부 [`code/elbo_check.py`](code/elbo_check.py)로 계산해 [`code/output.txt`](code/output.txt)에 남긴 값이다.

## 들어가며

이번 글에서는 직접 계산할 수 없는 확률분포를 다루기 쉬운 분포로 바꿔 찾는 **변분 추론**과, 그 목적 함수인 ELBO를 다룬다.

다음 상황을 가정해 보자. 이상 탐지용 VAE(변분 오토인코더) 학습 코드를 넘겨받은 엔지니어가 손실 함수에서 "재구성 오차 + KL"이라는
두 항을 본다. KL(두 분포가 얼마나 다른지 재는 값) 항이 왜 있는지 적혀 있지 않아, 복원 품질을 높이려고 이 항을 지웠다가
가중치를 바꿔 가며 학습을 되풀이한다. 두 항이 어디서 나왔는지 모르니 어떤 결과가 맞는지 판단할 기준도 없다. 답은 관측값이 주어졌을 때
숨은 변수의 분포(사후분포)를 근사하는 식에 있다. 시험에서는 VAE 같은 생성 모델 문항에서 이 손실이 유도되는 근거를 묻는다.

## 정의

**변분 추론(Variational Inference, VI)은 계산할 수 없는 사후분포 p(z | x)를 다루기 쉬운 분포 가족 Q 안에서
KL 발산 KL(q ‖ p(z | x))가 가장 작은 q\*로 근사하는 최적화 기법이다.**

Blei 외 리뷰는 이 문제를 q\* = argmin<sub>q∈Q</sub> KL(q(z) ‖ p(z | x))로 적는다(식 1, 식 10). KL 안에 계산할 수 없는
p(z | x)가 들어 있으므로 실제로는 같은 문제를 **ELBO(Evidence Lower BOund, 증거 하한) 최대화**로 바꿔 푼다.

```text
ELBO(q) = E_q[ log p(z, x) ] − E_q[ log q(z) ]                (Blei 식 13)
log p(x) = KL( q(z) ‖ p(z|x) ) + ELBO(q)                       (Blei 식 14, Kingma 식 2.8)
```

log p(x)는 q와 무관한 상수다. 그래서 **ELBO를 키우는 것과 KL을 줄이는 것이 같은 일**이고, KL ≥ 0이므로 ELBO는
log p(x)의 하한이 된다. VAE 손실은 이 ELBO를 E_q[log p(x | z)] − KL(q(z | x) ‖ p(z))로 다시 묶은 것이다.

## 등장 배경

베이지안 추론의 핵심은 사후분포 p(z | x) = p(x, z) / p(x)인데, 분모 **증거 p(x) = ∫ p(x, z) dz**가 잠재 변수가 많으면
적분되지 않는다. 기존에는 MCMC(마르코프 연쇄 몬테카를로)로 사후분포에서 표본을 뽑아 근사했다. Blei 외는 MCMC가
표본을 충분히 뽑으면 정확한 분포에 다가가는 대신 큰 데이터에서 느리고, 변분 추론은 정확성 보장을 내주는 대신 빠르고
큰 데이터로 넓히기 쉽다고 비교한다(1절). 적분 문제를 **최적화 문제**로 바꾼 것이 출발점이다.

## 구성요소 4가지와 절차 3단계

| 구성요소 | 내용 | 근거 |
|---|---|---|
| ① 확률 모형 | 결합분포 p(x, z) = p(z) p(x │ z). 이것만 계산할 수 있으면 된다 | Blei 2.1절 |
| ② 변분 가족 Q | 근사에 쓸 분포의 범위. 대표가 **평균장 가족** q(z) = Π<sub>j</sub> q<sub>j</sub>(z<sub>j</sub>) | Blei 식 15, 2.3절 |
| ③ 목적 함수 ELBO | E_q[log p(x, z)] − E_q[log q(z)]. 최대화하면 KL이 최소화된다 | Blei 식 13·14 |
| ④ 최적화 알고리즘 | **CAVI**(좌표 상승, 인자마다 q<sub>j</sub>\* ∝ exp{E<sub>−j</sub>[log p(z<sub>j</sub>, z<sub>−j</sub>, x)]}) 또는 **확률적 경사**(점수 함수·재매개변수화 기울기) | Blei 2.4절 식 17·18, Ranganath 식 2, Kingma 2.4절 |

절차는 **① 가족 정하기 → ② ELBO 최대화 → ③ q\*를 사후분포 대신 쓰기**의 3단계다. 아래 도식 하단이 이 절차다.

## 도식

![q를 바꿔도 log p(x)는 그대로이고 ELBO와 KL이 나눠 갖는다](fig/elbo-kl-gap.svg)

> **출처**: [Blei, Kucukelbir, McAuliffe, Variational Inference: A Review for Statisticians §2.2 The evidence lower bound, §2.3 The mean-field variational family (arXiv:1601.00670)](https://arxiv.org/abs/1601.00670) — 식 13·14·15, 수직선의 값은 실습 [1]

답안지에는 수직선 하나에 점선(log p(x))을 긋고, q마다 ELBO 점과 거기서 점선까지의 간격(KL)을 그린 뒤 아래에 3단계
상자를 붙인다. "점선은 고정, 점이 오른쪽으로 갈수록 간격이 준다"가 요지다.

## 직접 계산 — 가우시안 모형

전체 소스: [`code/`](code/) · 실행 기록: [`code/output.txt`](code/output.txt)

z ~ N(0, 1), x | z ~ N(z, 1)에서 x = 2를 관측하면 증거 p(x) = N(2; 0, 2), 사후분포 N(1, 0.5)가 닫힌 식으로 나온다.
정답을 알고 있으니 변분 추론의 각 주장을 숫자로 대조할 수 있다.

**[1] 분해는 어떤 q에서든 성립한다.**

```text
        m   s^2        ELBO         KL     ELBO+KL         차이
      0.0   1.0   -3.418939   1.153426   -2.265512    0.0e+00
      1.0   0.5   -2.265512   0.000000   -2.265512    0.0e+00
      1.5   0.2   -2.673657   0.408145   -2.265512   -4.4e-16
     -1.0   2.0   -7.072365   4.806853   -2.265512    1.3e-15
```

q가 사후분포에서 멀수록 ELBO는 작아지고 KL이 그만큼 커진다. 합은 늘 log p(x) = −2.265512이고, 남은 차이는
부동소수 반올림 크기다. q가 사후분포 N(1, 0.5)와 같아지면 KL이 0이 되고 ELBO가 log p(x)에 닿는다.

**[2] ELBO는 표본으로 추정할 수 있다.** 실제 모형에서는 ELBO도 닫힌 식이 없어 q에서 표본을 뽑아 평균을 낸다.
q = N(0, 1)에서 표본 10개는 −2.84, 10만 개는 −3.4194로 닫힌 식 −3.4189에 모였다.

**[3] 평균장 근사(변수끼리 독립이라고 두는 근사)는 분산을 작게 잡는다.** 상관계수 0.9인 2차원 정규 사후분포(주변 분산 1)를 대각 공분산 q로
근사하고 KL을 최소화하는 분산을 격자 탐색으로 찾았다.

```text
    참 사후분포의 주변 분산            = 1.00
    KL(q||p) 최소 (변분 추론의 방향)   = 0.19   (1 - rho^2 = 0.19)
    KL(p||q) 최소 (반대 방향)          = 1.00
```

변분 추론의 방향인 KL(q ‖ p)는 분산을 5분의 1 아래로 줄였다. Blei 외도 평균장 근사의 주변 분산이 실제보다 작게
나온다고 적고(2.3절), 그 이유로 이 KL이 p의 질량이 적은 곳에 q가 질량을 두는 것을 벌한다는 점을 든다.
방향을 뒤집은 KL(p ‖ q)는 주변 분산 1을 그대로 맞췄다.

**[4] 기울기 추정량의 분산이 다르다.** q = N(m, 1), m = 0에서 dELBO/dm의 정답은 x − 2m = 2다. 표본 1개짜리
추정을 2만 번 반복했다.

```text
    재매개변수화   평균  1.9908 (정답 2.0)  분산    3.979
    점수 함수    평균  1.9725 (정답 2.0)  분산   28.529
```

둘 다 평균은 정답에 모이지만(불편), 점수 함수 추정량의 분산이 약 7배다. Ranganath 외는 점수 함수 기울기(식 2)를
그대로 쓰면 분산이 너무 커 쓸모가 없을 수 있다고 적고 3절 전체를 분산 줄이기에 쓴다. Kingma·Welling도
재매개변수화를 기울기 분산을 줄이는 재구성으로 소개한다(1.1절, 2.9.1절).

## 비교

**변분 추론과 MCMC**(Blei 외 1절)

| 항목 | 변분 추론 | MCMC |
|---|---|---|
| 접근 | 최적화 — q의 매개변수를 고친다 | 표본 추출 — 마르코프 연쇄를 돌린다 |
| 결과 | 분포 q\* (닫힌 식) | 사후분포의 표본 |
| 정확성 | 가족 Q 밖으로 못 나가 KL이 남는다 | 표본을 늘리면 정확한 분포에 다가간다 |
| 규모 | 빠르고 큰 데이터로 넓히기 쉽다 | 느리고 큰 데이터에서 비싸다 |

**ELBO 기울기를 구하는 두 방법**

| 항목 | 점수 함수 (REINFORCE) | 재매개변수화 |
|---|---|---|
| 식 | E_q[∇log q(z) · (log p(x, z) − log q(z))] (Ranganath 식 2) | z = g(ε, φ), ∇E_p(ε)[f(g(ε, φ))] (Kingma 식 2.20~2.24) |
| 요구 조건 | q에서 표본 추출, log q의 기울기 | log p(x, z)를 z로 미분 가능, q를 ε의 변환으로 쓸 수 있어야 한다 |
| 분산 | 크다 — 실습 [4]에서 28.5 | 작다 — 실습 [4]에서 4.0 |
| 쓰는 곳 | 블랙박스 VI, 이산 잠재 변수 | VAE |

**KL의 두 방향**(실습 [3])

| | KL(q ‖ p) | KL(p ‖ q) |
|---|---|---|
| 쓰는 방법 | 변분 추론 | 기대값 전파(EP)가 이 방향에서 착안했다(Blei 5.4절) |
| 벌하는 것 | p가 작은 곳에 q가 있는 것 | p가 큰 곳에 q가 없는 것 |
| 평균장 결과 | 분산 0.19 — 좁게 잡는다 | 분산 1.00 — 주변 분산을 맞춘다 |

## 적용 시 고려사항

**① 가족 Q가 오차의 하한을 정한다.** 최적화를 끝까지 해도 Q 안에 사후분포가 없으면 KL이 남는다. 실습 [3]처럼
변수 사이 상관이 강하면 평균장 가족은 불확실성을 작게 보고한다. 예측 구간이나 위험 판단에 사후 분산을 쓰는 시스템이면
전체 공분산이나 더 유연한 가족을 검토한다.

**② ELBO 값은 모형 비교에 그대로 쓰지 않는다.** ELBO는 log p(x)보다 KL만큼 작다. 두 모형의 ELBO 차이에는 증거 차이와
근사 오차 차이가 섞여 있다. VAE 원 논문도 실험에서 변분 하한과 따로 추정한 주변 우도를 함께 보고했다.

**③ 기울기 추정량은 모형 구조로 고른다.** 잠재 변수가 연속이고 미분 가능하면 재매개변수화가 분산이 작다.
이산 변수라 미분할 수 없으면 점수 함수를 쓰되, Ranganath 외처럼 제어 변량 같은 분산 감소 장치를 붙인다.

**④ 수렴은 국소 최적이다.** Blei 외는 ELBO가 일반적으로 볼록 함수가 아니어서 CAVI가 국소 최적까지만 수렴을 보장한다고 적는다(2.5절 초기화).
초기값을 여러 개 두고 가장 큰 ELBO를 고르는 운영이 필요하다.

> 기출 답안: [기출문제 — VAE(Variational AutoEncoder)](../../exam/2026-12-04-variational-autoencoder-elbo-reparameterization/index.md)

> 함께 보기: [오토인코더 기반 이상 탐지](../../data-analysis/2026-10-07-autoencoder-reconstruction-anomaly-detection/index.md)

## 정리

- **정의**: 사후분포를 가족 Q 안에서 KL(q ‖ p(z | x))가 최소인 q\*로 근사하는 최적화.
- **핵심 식**: log p(x) = ELBO + KL. log p(x)가 고정이라 ELBO 최대화 = KL 최소화.
- **4·3·2** — 구성요소 4(모형·가족·ELBO·최적화), 절차 3(가족→최대화→대체), 기울기 2(점수 함수·재매개변수화).
- **함정 2가지** — 평균장은 분산을 작게 잡는다(0.19 vs 1.00), ELBO는 하한일 뿐 증거가 아니다.
- 암기: "**증거는 고정, ELBO가 오르면 KL이 내려간다**".

## 참고 자료

- [D. M. Blei, A. Kucukelbir, J. D. McAuliffe, Variational Inference: A Review for Statisticians, arXiv:1601.00670 (JASA 112(518), 2017)](https://arxiv.org/abs/1601.00670) — 1절 MCMC와의 비교, 2.1절 근사 추론 문제와 식 1·10, 2.2절 ELBO 식 13·14, 2.3절 평균장 가족 식 15와 분산 과소 추정, 2.4절 CAVI 알고리즘 1과 식 17·18, 2.5절 비볼록성과 국소 최적, 5.4절 반대 방향 KL과 EP
- [D. P. Kingma, M. Welling, An Introduction to Variational Autoencoders, arXiv:1906.02691 (Foundations and Trends in ML 12(4), 2019)](https://arxiv.org/abs/1906.02691) — 2.2절 식 2.8~2.12 ELBO 분해, 2.4절 재매개변수화 식 2.20~2.24와 불편성, 2.9.1절 점수 함수 추정량 식 2.72와 분산
- [R. Ranganath, S. Gerrish, D. M. Blei, Black Box Variational Inference, AISTATS 2014, arXiv:1401.0118](https://arxiv.org/abs/1401.0118) — 2절 식 1·2 ELBO와 점수 함수 기울기, 3절 분산 제어
- [D. P. Kingma, M. Welling, Auto-Encoding Variational Bayes, arXiv:1312.6114](https://arxiv.org/abs/1312.6114) — 실험에서 변분 하한과 추정 주변 우도를 함께 보고
- 전체 소스: [`code/elbo_check.py`](code/elbo_check.py) · 실행 기록: [`code/output.txt`](code/output.txt)
