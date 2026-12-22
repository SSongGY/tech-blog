---
title: "기출문제 — 멀티모달 LLM의 구성요소와 학습 단계"
date: 2026-12-02
categories: [PE]
subcategory: exam
track: exam
exam_kind: short
tags: [정보관리기술사, 기출문제, multimodal-llm, vision-language, llm]
description: "멀티모달 LLM을 모달리티 인코더·연결부·사전학습 LLM·선택적 생성기 4요소로 정리하고, 연결부를 토큰 수준(선형·MLP, Q-Former)과 특징 수준(교차 어텐션)으로 나눠 LLaVA·BLIP-2·Flamingo에 대응시켰다. 학습은 사전학습·지시 튜닝·정렬 튜닝 3단계이고, 새로 학습하는 부분이 주로 연결부라는 점이 기존 비전-언어 모델과 갈리는 지점이다."
difficulty: 중급
environment: ["Yin et al., arXiv:2306.13549v4 (2024-11-29, National Science Review 게재)", "Liu et al., LLaVA, arXiv:2304.08485v2 (NeurIPS 2023)", "Alayrac et al., Flamingo, arXiv:2204.14198v2 (NeurIPS 2022)", "Li et al., BLIP-2, arXiv:2301.12597v3 (2023-06)", "Radford et al., CLIP, arXiv:2103.00020v1 (2021-02)"]
verification: manual-only
verified: true
---

> 실행 검증 없음. 정의와 구성은 아래 참고 자료의 논문 근거다.

기출문제에서 멀티모달 LLM(Multimodal Large Language Model, MLLM)을 설명하라고 묻는다.
단답형이므로 정의 한 줄, 구성요소의 개수, 그리고 이 구조가 왜 효율적인지를 짚으면 된다.
점수가 갈리는 곳은 **"이미지도 이해하는 LLM"에서 멈추지 않고, 무엇을 고정하고 무엇을 새로 학습하는지**를 쓰는 부분이다.

---

## Ⅰ. 정의

### 가. 정의

**멀티모달 LLM은 대규모 언어 모델(LLM)을 두뇌로 삼아 텍스트 외의 이미지·음성·영상 정보를 입력받아
추론하고, 그 결과를 텍스트나 다른 모달리티(modality, 이미지·음성 같은 정보의 형태)로 출력하는 모델이다.** Yin 외의 MLLM 조사 논문이
LLM 기반으로 멀티모달 정보를 받고·추론하고·출력하는 모델로 정의한다.

### 나. 등장 배경 — 2가지

① **LLM은 텍스트만 본다.** 추론·지시 수행 능력은 뛰어나지만 이미지를 직접 받을 수 없다.

② **비전 모델은 추론하지 못한다.** CLIP처럼 이미지와 텍스트를 같은 공간에 대응시키는 모델은
이미지-캡션 4억 쌍으로 대조 학습(맞는 쌍은 가깝게, 틀린 쌍은 멀게 놓는 학습)을 해 인식 능력은 높지만, 여러 단계의 질의응답이나 지시 수행은 하지 못한다.
MLLM은 **이미 학습된 두 모델을 가벼운 연결부로 이어** 양쪽 능력을 합친다.

## Ⅱ. 구성요소

### 가. 아키텍처 — 4가지

![멀티모달 LLM의 구성](fig/mllm-architecture.svg)

> **출처**: [Yin et al., A Survey on Multimodal Large Language Models, arXiv:2306.13549v4 §II Architecture](https://arxiv.org/abs/2306.13549) · [Liu et al., Visual Instruction Tuning, arXiv:2304.08485v2 §4.1 Architecture](https://arxiv.org/abs/2304.08485)

| 구성요소 | 역할 | 예 | 학습 여부 |
|---|---|---|---|
| ① 모달리티 인코더 | 이미지·음성을 특징 벡터로 변환 | CLIP ViT-L/14 | 사전학습 모델, 보통 고정 |
| ② 연결부(모달리티 인터페이스) | 인코더 특징을 LLM이 읽는 형태로 변환 | 선형 투영, Q-Former | **주로 새로 학습** |
| ③ 사전학습 LLM | 시각 토큰과 텍스트 토큰을 함께 받아 추론·응답 | Vicuna | 고정 또는 일부 조정 |
| ④ 생성기 (선택) | 이미지·음성 등 텍스트 외 출력 생성 | 확산 모델 | 출력이 텍스트뿐이면 없음 |

### 나. 연결부 방식 — 2가지

| 방식 | 동작 | 대표 모델 |
|---|---|---|
| **토큰 수준 결합** | 시각 특징을 LLM 단어 임베딩 공간의 토큰으로 바꿔 텍스트 토큰 앞에 붙인다 | LLaVA(선형 투영 행렬 하나), BLIP-2(학습 가능한 질의로 특징을 뽑는 Q-Former) |
| **특징 수준 결합** | LLM 층 사이에 교차 어텐션 층을 끼워 넣어 텍스트가 시각 특징을 참조한다 | Flamingo(고정된 LM 층 사이의 게이트 교차 어텐션, 게이트를 0으로 시작해 처음엔 원래 LM과 같은 출력) |

### 다. 학습 단계 — 3가지

| 단계 | 목적 | LLaVA의 예 |
|---|---|---|
| ① 사전학습 | 시각 특징과 텍스트 임베딩을 정렬 | 인코더·LLM 고정, 투영층만 학습 (이미지-텍스트 59.5만 쌍) |
| ② 지시 튜닝 | 사람의 지시를 따르는 대화 형식 학습 | 인코더 고정, 투영층+LLM 학습 (지시 데이터 15.8만 건) |
| ③ 정렬 튜닝 | 사람 선호에 맞추고 환각을 줄임 | (LLaVA 원 논문에는 없음, 조사 논문의 분류) |

## Ⅲ. 활용 및 고려사항

### 가. 활용 — 3가지

① **문서·화면 이해**: 스캔 문서·표·차트 이미지를 읽고 질의에 답한다. OCR 결과를 별도 파이프라인으로 넘기던 구조를 줄인다.

② **시각 질의응답과 에이전트**: 화면 캡처를 보고 다음 조작을 정하는 GUI 에이전트, 현장 사진 기반 점검 보고.

③ **검색·분류**: 이미지와 텍스트를 함께 색인해 상품 검색·콘텐츠 분류에 쓴다.

### 나. 고려사항 — 3가지

① **멀티모달 환각**: 이미지에 없는 객체나 속성을 있다고 답한다. Yin 외는 환각을 별도 장(§VI)으로 다루며
평가·완화 방법을 정리한다. 업무 적용 시 근거 영역 표시나 사람 검토 단계를 둔다.

② **시각 토큰 비용**: 토큰 수준 결합에서는 이미지 한 장이 여러 개의 시각 토큰이 되어 컨텍스트와 추론 비용을 차지한다.
Flamingo의 Perceiver Resampler가 가변 개수의 특징을 64개 토큰으로 고정하는 것처럼, 연결부 설계가 곧 비용 설계다.

③ **보안·개인정보**: 이미지 안의 글자로 지시를 숨기는 간접 프롬프트 주입, 사진 속 얼굴·문서의 개인정보 노출을
입력 단계에서 걸러야 한다.

> 함께 보기: [기출문제 — 트랜스포머와 전문가 혼합(MoE)의 구성요소, 토큰당 연산량이 달라지는 이유](../2026-11-08-transformer-and-mixture-of-experts/index.md)

> 함께 보기: [RLHF(사람 피드백 강화학습) — 사람의 선호를 모델에 학습시키는 SFT·보상 모델·PPO 3단계](../../emerging-tech/2026-10-13-rlhf-sft-reward-model-ppo/index.md)

> 개념 정리: [멀티모달 LLM에서 이미지 인코더와 LLM을 잇는 방법 — 선형 투영·Q-Former·게이트 교차 어텐션](../../emerging-tech/2026-12-02-multimodal-llm-connector-projection-qformer-gated-xattn/index.md)

끝

## 답안 작성 메모

- **먼저 쓸 것**: 정의 한 줄과 4요소 모식도. 인코더 → 연결부 → LLM 화살표 세 개면 답안의 뼈대가 선다.
- **점수가 갈리는 지점**: ① 연결부를 **토큰 수준·특징 수준 2가지**로 나누고 대표 모델을 붙이는가,
  ② "두 사전학습 모델은 고정하고 연결부만 학습한다"는 효율의 근거를 쓰는가, ③ 학습 3단계를 개수와 함께 쓰는가.
- **시간이 모자라면**: 활용 3가지를 한 줄로 줄이고 등장 배경을 버린다. 4요소 표와 연결부 2가지는 남긴다.
- **쓰지 말 것**: 특정 상용 모델의 성능 수치, 근거 없는 "GPT 대비 n% 향상" 같은 비교.

## 참고 자료

- [S. Yin et al., "A Survey on Multimodal Large Language Models", arXiv:2306.13549v4 (2024-11-29), *National Science Review* 게재](https://arxiv.org/abs/2306.13549) — MLLM 정의, 3모듈+생성기 구조, 연결부 분류, 학습 3단계, 환각
- [H. Liu et al., "Visual Instruction Tuning" (LLaVA), arXiv:2304.08485v2, NeurIPS 2023](https://arxiv.org/abs/2304.08485) — CLIP ViT-L/14 + 선형 투영 + Vicuna, 2단계 학습, 지시 데이터 15.8만 건
- [J.-B. Alayrac et al., "Flamingo: a Visual Language Model for Few-Shot Learning", arXiv:2204.14198v2, NeurIPS 2022](https://arxiv.org/abs/2204.14198) — Perceiver Resampler, 게이트 교차 어텐션 층
- [J. Li et al., "BLIP-2: Bootstrapping Language-Image Pre-training with Frozen Image Encoders and Large Language Models", arXiv:2301.12597v3](https://arxiv.org/abs/2301.12597) — Q-Former, 고정된 인코더·LLM 사이 2단계 사전학습
- [A. Radford et al., "Learning Transferable Visual Models From Natural Language Supervision" (CLIP), arXiv:2103.00020](https://arxiv.org/abs/2103.00020) — 이미지-텍스트 4억 쌍 대조 학습
