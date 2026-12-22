---
title: "기출문제 — 프롬프트 엔지니어링의 기술 요소와 활용 방안"
date: 2026-12-08
categories: [PE]
subcategory: exam
track: exam
exam_kind: essay
tags: [정보관리기술사, 기출문제, prompt-engineering, llm, chain-of-thought]
description: "프롬프트 엔지니어링을 프롬프트 구성요소 6가지, 기법 5개 범주, 답 추출 3요소, 운영 요소(평가·버전 관리·보안)로 나눠 쓰고, 업무 유형별 활용 방안과 파인튜닝·RAG와의 선택 기준을 정보시스템 관점으로 정리한 답안."
difficulty: 중급
environment: ["The Prompt Report arXiv:2406.06608v6 (2025-02)", "Wei et al., NeurIPS 2022 (arXiv:2201.11903)", "Wang et al., ICLR 2023 (arXiv:2203.11171)", "Yao et al., ICLR 2023 (arXiv:2210.03629)", "OWASP Top 10 for LLM Applications 2025 (2024-11-18)", "Claude Docs · OpenAI API Docs · Gemini API Docs 프롬프트 가이드 (2026-12-08 열람)"]
verification: manual-only
verified: true
---

> 실행 검증 없음. 개념 문제이므로 문서 근거만으로 정리했다. 용어와 분류는 프롬프트 기법을
> 체계적으로 정리한 서베이 논문 The Prompt Report(arXiv:2406.06608v6)를 뼈대로 쓰고, 운영 요소는
> Anthropic·OpenAI·Google의 공식 프롬프트 가이드, 보안은 OWASP LLM Top 10 2025로 보강했다.

프롬프트 엔지니어링의 기술 요소와 활용 방안을 묻는 문제다. "역할을 주고, 예시를 넣고, 단계적으로
생각하게 한다" 같은 요령 나열로 쓰면 점수가 낮다. 정보관리기술사 답안의 축은 **프롬프트를 소프트웨어
산출물로 다루는 체계** — 무엇으로 구성되고, 어떻게 평가·버전 관리하고, 어떤 시스템 구조 안에 놓이는가 —
이다.

---

## Ⅰ. 개요

### 가. 정의

**프롬프트 엔지니어링** 은 The Prompt Report의 정의로 **프롬프팅 기법을 바꿔 가며 프롬프트를 개발하는
반복 과정**이다. 같은 논문은 용어를 다음과 같이 나눈다.

| 용어 | 뜻 |
|---|---|
| 프롬프트 | 생성형 AI 모델의 출력을 이끌기 위해 넣는 입력. 텍스트·이미지·음성 모두 해당 |
| 프롬프트 템플릿 | 변수를 가진 함수. 변수에 값을 채우면 프롬프트가 된다 |
| 프롬프팅 기법 | 프롬프트 하나, 또는 여러 프롬프트의 흐름을 구성하는 설계 방식 |
| 프롬프트 엔지니어링 | 기법을 바꿔 가며 템플릿을 개발하는 반복 과정 |

### 나. 등장 배경과 필요성

- **모델을 다시 학습하지 않고 동작을 바꾼다.** 대규모 언어 모델(LLM)은 입력 안의 지시와 예시만으로
  새 작업을 수행한다(문맥 내 학습). 파인튜닝은 데이터·연산·시간이 들지만, 프롬프트 변경은 배포 한 번이다.
- **같은 모델도 입력에 따라 결과가 크게 갈린다.** The Prompt Report는 정렬(alignment, 모델의 출력을 사람의 의도에 맞추는 일) 문제의 하나로
  **프롬프트 민감도** — 문구·예시 순서·형식의 작은 차이가 출력을 바꾸는 현상 — 를 든다.
- **업무 시스템에 붙이려면 출력이 재현 가능해야 한다.** 자유 문장으로는 후속 시스템이 처리할 수 없으므로
  출력 형식과 추출 규칙까지 설계 대상이 된다.

---

## Ⅱ. 프롬프트 엔지니어링의 기술 요소

기술 요소를 **4개 층**으로 나눈다 — 프롬프트를 이루는 **구성요소**, 추론을 이끄는 **기법**, 출력에서
답을 꺼내는 **답 추출**, 이를 지속 관리하는 **운영 요소**.

![프롬프트 템플릿의 구성요소 6가지와 추론·답 추출·평가·수정의 반복 루프](fig/prompt-engineering-loop.svg)

> **출처**: [The Prompt Report §1.2.1 Components of a Prompt, §1.2.2 Prompting Terms (Figure 1.4), §2.5 Answer Engineering](https://arxiv.org/abs/2406.06608)

### 가. 프롬프트 구성요소 — 6가지

| 번호 | 구성요소 | 역할 | 예 |
|---|---|---|---|
| ① | 지시 (Directive) | 수행할 작업 자체 | "다음 민원을 부서별로 분류하라" |
| ② | 예시 (Examples, shots) | 입력-출력 쌍으로 작업을 보여 준다 | 분류된 민원 3건 |
| ③ | 출력 형식 (Output Formatting) | 후속 시스템이 읽을 형태를 정한다 | JSON 스키마, CSV, 표 |
| ④ | 스타일 지시 (Style Instructions) | 어조·길이·문체 | "공문체로 3문장 이내" |
| ⑤ | 역할 (Role, persona) | 관점과 전문성의 범위를 지정 | "세무 상담 담당자로서" |
| ⑥ | 추가 정보 (Additional Information) | 작업에 필요한 배경 자료 | 검색한 규정 문단, 사용자 정보 |

The Prompt Report는 ⑥을 흔히 "컨텍스트"라 부르지만 그 말이 여러 뜻으로 쓰여 권하지 않는다고 적는다.
**⑥을 어디서 채우느냐가 시스템 구조를 정한다** — 검색 시스템이 채우면 RAG, 도구 호출 결과가 채우면
에이전트가 된다.

### 나. 프롬프팅 기법 — 5개 범주

The Prompt Report는 텍스트 프롬프팅 기법 **58가지**를 정리하고 본문에서 5개 절로 묶는다(퓨샷과 제로샷은
문맥 내 학습 절 안에서 나뉜다).

| 범주 | 무엇을 하는가 | 대표 기법 | 호출 수 |
|---|---|---|---|
| ① 문맥 내 학습 (ICL) | 예시·역할로 작업을 알려 준다 | 퓨샷(Few-Shot), 제로샷의 역할 부여(Role Prompting) | 1회 |
| ② 사고 생성 (Thought Generation) | 답 전에 추론 과정을 쓰게 한다 | 사고의 사슬(Chain-of-Thought), Step-Back | 1회 |
| ③ 분해 (Decomposition) | 문제를 하위 문제로 쪼갠다 | Least-to-Most, Plan-and-Solve, Tree-of-Thought | 여러 회 |
| ④ 앙상블 (Ensembling) | 여러 번 생성해 답을 모은다 | 자기 일관성(Self-Consistency) | 여러 회 |
| ⑤ 자기 비판 (Self-Criticism) | 모델이 자기 출력을 검토·수정한다 | Self-Refine, Chain-of-Verification | 여러 회 |

- **사고의 사슬** 은 예시에 중간 추론 단계를 함께 넣어 산술·상식 추론 성능을 높인 기법이다(Wei 외, NeurIPS 2022).
- **자기 일관성** 은 같은 질문에 추론 경로를 여러 개 생성한 뒤 가장 많이 나온 답을 고른다(Wang 외, ICLR 2023).
- ③~⑤는 **호출 수가 늘어 비용과 지연이 커진다.** 기법 선택은 품질과 비용의 교환이다.

### 다. 답 추출 (Answer Engineering) — 3요소

모델 출력에서 정확한 답을 꺼내는 알고리즘을 설계하는 과정이다. The Prompt Report는 프롬프트
엔지니어링과 구별되지만 밀접하다고 본다.

| 요소 | 뜻 | 예 |
|---|---|---|
| 답의 형태 (Answer Shape) | 출력의 물리적 형태 | 토큰 하나, 구간, 이미지 |
| 답 공간 (Answer Space) | 답이 가질 수 있는 값의 범위 | {민원, 세무, 복지, 기타} |
| 추출기 (Answer Extractor) | 출력에서 최종 답을 뽑는 규칙 | 정규식, 별도 LLM, 버벌라이저 |

Google Gemini 가이드는 복잡한 JSON은 프롬프트로 형식을 지시하기보다 **구조화 출력 기능**을 쓰라고 권한다.
형식 보장을 문구가 아닌 API 기능으로 옮기는 것이다.

### 라. 운영 요소 — 4가지

| 요소 | 내용 | 근거 |
|---|---|---|
| ① 성공 기준과 평가 | 프롬프트를 고치기 전에 성공 기준과 그것을 시험할 방법을 먼저 정한다 | Claude Docs 개요의 사전 조건 |
| ② 버전 관리 | 운영 프롬프트를 애플리케이션 코드에 두고, 바꾸기 전에 고정 입력·테스트·평가 검사를 붙인다 | OpenAI 가이드 "Version prompts in code" |
| ③ 모델 고정 | 운영 환경은 특정 모델 스냅숏에 고정하고, 모델을 올릴 때 같은 평가를 다시 돌린다 | OpenAI 가이드 |
| ④ 보안 통제 | 프롬프트 인젝션·시스템 프롬프트 유출을 전제로 프롬프트 밖에 통제를 둔다 | OWASP LLM01·LLM07 (2025) |

평가 자체를 LLM에 맡기는 방법(LLM 평가자)도 The Prompt Report의 평가 절에 정리돼 있다. 이 경우 평가
프롬프트 역시 같은 반복 루프로 관리해야 한다.

---

## Ⅲ. 프롬프트 엔지니어링의 활용 방안

### 가. 업무 유형별 활용

| 업무 유형 | 주로 쓰는 요소·기법 | 정보시스템 설계 포인트 |
|---|---|---|
| 분류·추출 (민원 분류, 문서 항목 추출) | 퓨샷 + 출력 형식 + 답 공간 제한 | 구조화 출력으로 스키마 강제, 답 공간 밖 값은 "기타"로 보내 사람이 처리 |
| 요약·초안 작성 (보고서, 공문) | 역할 + 스타일 지시 + 추가 정보 | 원문 근거 문단을 함께 보존해 검토자가 대조 |
| 질의응답 (규정·매뉴얼) | 추가 정보를 검색으로 채움 (RAG) | 검색 결과에 접근 권한을 적용한 뒤 프롬프트에 넣는다 |
| 다단계 추론 (분석, 계획) | 사고의 사슬, 분해, 자기 일관성 | 호출 수 증가에 따른 비용·지연 상한 설정 |
| 산술·최신 사실 | 프롬프트보다 도구 연결 | 계산은 코드 실행, 최신 사실은 검색 근거 연결 (Gemini 가이드) |
| 업무 처리 자동화 (에이전트) | 추론-행동 반복 (ReAct), 도구 명세 | 도구 권한 최소화, 되돌릴 수 없는 행위는 사람 승인 |

ReAct는 추론 단계와 행동(도구 호출) 단계를 번갈아 생성하게 하는 방식이다(Yao 외, ICLR 2023). 에이전트에서
프롬프트는 도구 명세와 결과 관찰까지 포함하는 흐름이 된다.

### 나. 파인튜닝·RAG와의 선택 기준

| 구분 | 프롬프트 엔지니어링 | RAG | 파인튜닝 |
|---|---|---|---|
| 바꾸는 것 | 입력 문자열 | 입력에 넣을 외부 지식 | 모델 가중치 |
| 반영 속도 | 배포 즉시 | 문서 갱신 즉시 | 재학습 후 |
| 비용 | 낮음 (호출 비용만) | 색인·검색 인프라 | 학습 데이터·연산 |
| 해결하는 문제 | 작업 지시·형식·어조 | 모델이 모르는 기관 지식 | 반복되는 형식·전문 어휘 |
| 근거 제시 | 어려움 | 가능 | 어려움 |

실무 순서는 **프롬프트로 시작 → 지식이 부족하면 RAG → 형식이 끝내 안 맞으면 파인튜닝**이다. 세 가지는
대체 관계가 아니며, RAG와 파인튜닝도 결국 프롬프트 템플릿을 통해 동작한다.

### 다. 조직 차원의 활용 — 프롬프트 자산화

- **프롬프트 저장소**: 템플릿·평가 데이터셋·평가 결과를 함께 버전 관리해 누가 언제 왜 바꿨는지 남긴다.
- **평가 파이프라인**: 프롬프트나 모델이 바뀌면 같은 데이터셋으로 자동 평가를 돌려 회귀(고치는 과정에서 되던 것이 깨지는 일)를 막는다.
  소프트웨어의 CI(지속적 통합)와 같은 자리에 둔다.
- **공통 템플릿**: 기관 공통 역할·스타일·금지 사항을 표준 템플릿으로 두고 업무별 지시만 덧붙인다.

---

## Ⅳ. 적용 시 고려사항

| 고려사항 | 위험 | 대응 |
|---|---|---|
| ① 프롬프트는 통제 수단이 아니다 | 사용자 입력이 개발자 지시를 덮어쓰는 프롬프트 인젝션(LLM01) | 권한 검사·출력 검증을 프롬프트 밖 코드에 둔다 |
| ② 시스템 프롬프트에 비밀을 넣지 않는다 | 시스템 프롬프트 유출(LLM07) 시 자격증명·내부 규칙 노출 | 비밀은 서버 측 설정으로, 프롬프트는 공개돼도 되는 내용만 |
| ③ 모든 실패가 프롬프트 문제는 아니다 | 문구만 고치다 비용·지연 문제를 놓친다 | Claude Docs 개요의 지적대로 지연·비용은 모델 교체가 더 쉬울 수 있다 |
| ④ 민감도와 재현성 | 작은 문구 변화로 결과가 갈린다 | 평가 데이터셋 기반 회귀 시험, 모델 버전 고정 |

The Prompt Report는 프롬프트 기반 방어(지시 문구로 막기)만으로는 프롬프트 해킹이 해결되지 않았다고 적는다.
정보시스템 설계에서 프롬프트는 **품질을 높이는 수단**이고 **보안 경계**는 아니다.

---

## Ⅴ. 결론

프롬프트 엔지니어링은 문구를 다듬는 요령이 아니라 **구성요소 6가지로 템플릿을 짜고, 기법 5개 범주에서
비용에 맞는 것을 고르고, 답 추출 규칙으로 출력을 시스템이 읽을 형태로 만들고, 평가·버전 관리로 반복
개선하는 개발 과정**이다. 활용 측면에서는 모델을 다시 학습하지 않고 가장 먼저 시도할 수 있는 수단이며,
지식이 부족하면 RAG, 업무 처리가 필요하면 에이전트로 확장된다. 다만 프롬프트는 모델이 따르기를 기대하는
지시일 뿐 강제가 아니므로, 권한·검증·비밀 관리는 프롬프트 밖의 시스템이 맡아야 한다.

> 개념 정리: [프롬프트 엔지니어링 — 구성요소 6가지와 기법 6개 범주, 범주마다 다른 호출 비용](../../emerging-tech/2026-12-10-prompt-engineering-components-technique-taxonomy/index.md)
>
> 개념 정리: [컨텍스트 엔지니어링 — AI 모델에 매번 무엇을 넣고 무엇을 뺄지 고르는 방법](../../emerging-tech/2026-09-29-context-engineering-token-curation/index.md)
>
> 개념 정리: [하네스 엔지니어링 — AI 에이전트를 통제하려고 모델 바깥에 두는 장치](../../emerging-tech/2026-09-28-harness-engineering-guides-sensors/index.md)
>
> 개념 정리: [RAG 구성요소와 검색 품질 지표 — Recall@k·Precision@k·MRR·nDCG가 재는 것](../../emerging-tech/2026-10-14-rag-components-retrieval-metrics/index.md)
>
> 개념 정리: [프롬프트 인젝션 방어 설계 — 신뢰 경계와 최소권한](../../security/2026-11-02-prompt-injection-defense-design/index.md)
>
> 개념 정리: [시스템 프롬프트 유출(System Prompt Leakage) — 프롬프트를 보안 통제로 쓰지 않는 설계](../../security/2026-12-01-system-prompt-leakage-controls-outside-llm/index.md)
>
> 개념 정리: [ReAct — 추론과 행동을 번갈아 생성하는 LLM 에이전트 패턴](../../emerging-tech/2026-12-09-react-reasoning-acting-agent-pattern/index.md)
>
> 관련 답안: [기출문제 — 프롬프트 엔지니어링과 하네스 엔지니어링 비교](../2026-09-28-prompt-vs-harness-engineering/index.md)
>
> 관련 답안: [기출문제 — 프롬프트 인젝션이 생기는 이유와 대응 방안](../2026-10-27-prompt-injection/index.md)

끝

---

## 답안 작성 메모

- **먼저 쓸 것**: 정의 한 줄과 "4개 층(구성요소·기법·답 추출·운영)"이라는 틀. 이 틀이 있어야 Ⅱ가
  요령 나열이 아니라 체계로 읽힌다.
- **외우기 단서**: 구성요소 6가지는 **"지·예·형·스·역·추"**(지시·예시·출력 형식·스타일·역할·추가 정보),
  기법 5범주는 **"문·사·분·앙·자"**(문맥 내 학습·사고 생성·분해·앙상블·자기 비판).
- **점수가 갈리는 지점**: Ⅱ-라 운영 요소(평가·버전 관리·모델 고정)와 Ⅳ-①의 "프롬프트는 보안 경계가
  아니다". 이 두 가지가 정보관리기술사 답안과 사용 요령 글을 가른다.
- **시간이 모자라면**: Ⅱ-다 답 추출 표를 한 문장("답의 형태·답 공간·추출기 3요소")으로 줄이고,
  Ⅲ-다 자산화를 버린다. 모식도, Ⅱ-나 기법 표, Ⅲ-나 비교표는 지킨다.
- 기법 개수 "58가지"는 The Prompt Report v6 초록의 값이다. 버전에 따라 범주를 6개(퓨샷·제로샷을 따로
  셈)로 그리는 자료도 있으므로, 답안에는 범주를 쓰되 "대표 범주"라고 적는 편이 안전하다.
- 모식도는 상자 6개(입력 변수, 템플릿, LLM 추론, 답 추출, 평가, 템플릿 수정)와 되돌아가는 화살표
  하나다. 템플릿 상자 안에 구성요소 6가지를 줄로 적으면 Ⅱ-가와 모식도가 한 번에 해결된다.
- 기법별 성능 향상 폭(몇 %p 올랐다)은 데이터셋·모델마다 달라 싣지 않았다.

---

## 참고 자료

- [Schulhoff et al., The Prompt Report: A Systematic Survey of Prompt Engineering Techniques, arXiv:2406.06608v6 (2025-02)](https://arxiv.org/abs/2406.06608) — §1.2.1 Components of a Prompt, §1.2.2 Prompting Terms, §2.2 Text-Based Techniques, §2.5 Answer Engineering, §4.1 Agents, §4.2 Evaluation, §5.1 Security, §5.2 Alignment
- [Wei et al., Chain-of-Thought Prompting Elicits Reasoning in Large Language Models, NeurIPS 2022 (arXiv:2201.11903)](https://arxiv.org/abs/2201.11903)
- [Wang et al., Self-Consistency Improves Chain of Thought Reasoning in Language Models, ICLR 2023 (arXiv:2203.11171)](https://arxiv.org/abs/2203.11171)
- [Yao et al., ReAct: Synergizing Reasoning and Acting in Language Models, ICLR 2023 (arXiv:2210.03629)](https://arxiv.org/abs/2210.03629)
- [Anthropic, Prompt engineering overview — Claude Docs](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/overview) — 사전 조건(성공 기준·시험 방법), 프롬프트로 풀지 않는 문제
- [OpenAI, Prompt engineering — OpenAI API Docs](https://developers.openai.com/api/docs/guides/prompt-engineering) — 모델 스냅숏 고정, Version prompts in code
- [Google, Prompt design strategies — Gemini API Docs](https://ai.google.dev/gemini-api/docs/prompting-strategies) — 구조화 출력, 근거 연결과 코드 실행
- [OWASP Top 10 for LLM Applications 2025 (2024-11-18)](https://owasp.org/www-project-top-10-for-large-language-model-applications/assets/PDF/OWASP-Top-10-for-LLMs-v2025.pdf) — [LLM01:2025 Prompt Injection](https://genai.owasp.org/llmrisk/llm01-prompt-injection/), [LLM07:2025 System Prompt Leakage](https://genai.owasp.org/llmrisk/llm072025-system-prompt-leakage/)
