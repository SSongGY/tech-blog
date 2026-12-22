---
title: "기출문제 — 범용 인공지능(AGI) 측면에서 본 특화 인공지능(ANI)의 필요성"
date: 2026-12-04
categories: [PE]
subcategory: exam
track: exam
exam_kind: short
tags: [정보관리기술사, 기출문제, agi, narrow-ai, levels-of-agi, tool-use]
description: "AGI와 ANI를 ISO/IEC 22989 용어 정의로 구분하고, 성능·범용성 두 축의 AGI 수준 분류로 현 위치를 짚은 뒤, AGI를 지향하는 쪽에서 ANI가 필요한 이유 5가지(현재 가치·구성요소·성능 보완·평가 단위·통제)를 정리한 단답형 답안."
difficulty: 중급
environment: ["ISO/IEC 22989:2022 3.1.14·3.1.24", "Morris et al., Levels of AGI for Operationalizing Progress on the Path to AGI, ICML 2024 (arXiv:2311.02462v5, 2025-09)", "Shen et al., HuggingGPT, arXiv:2303.17580v4 (2023-12)", "Schick et al., Toolformer, arXiv:2302.04761v1 (2023-02)"]
verification: manual-only
verified: true
---

기출문제에서 AGI와 비교해 ANI가 왜 필요한지를 묻는다. "AGI는 아직 멀었으니 당장은 ANI를 쓴다"고만
쓰면 시간 순서만 말한 것이다. 점수는 두 개념을 **표준 용어로 정의**하고, AGI를 **성능과
범용성 두 축**으로 놓아 ANI가 어디에 있는지 보인 뒤, ANI가 AGI의 **대체물이 아니라 구성요소이자
평가 단위**라는 점까지 쓰는 데서 난다.

> **실행 검증 없음.** 개념 문제이므로 ISO/IEC 22989:2022의 용어 정의, Google DeepMind의
> AGI 수준 분류 논문(ICML 2024), 범용 모형이 전문 모형을 호출하는 구조를 다룬 원 논문 2편을
> 근거로 정리했다.

---

## Ⅰ. 정의

| 용어 | ISO/IEC 22989:2022 정의(요지) |
|---|---|
| **AGI**(Artificial General Intelligence, 범용 인공지능, general AI) | **넓은 범위의 과업**을 만족할 만한 성능으로 처리하는 AI 시스템 (3.1.14) |
| **ANI**(Artificial Narrow Intelligence, 특화 인공지능, narrow AI) | **정해진 과업**에 집중해 특정 문제를 푸는 AI 시스템 (3.1.24) |

같은 표준은 AGI가 **사람이 할 수 있는 모든 과업**을 수행한다는 더 강한 뜻으로도 자주 쓰인다는
주석을 달아, 정의가 하나로 굳지 않았음을 밝힌다. 개념 절의 제목도 "강한·약한 AI에서 범용·특화
AI로"(5.2)여서, 의식 유무를 따지던 강/약 구분 대신 **과업 범위**로 구분하는 쪽을 택했다.

Morris 외(ICML 2024)는 AGI를 두 축으로 나눈다. **성능**은 과업 하나에서 사람과 비교한 깊이,
**범용성**은 목표 성능에 도달한 과업의 넓이다. ANI와 AGI는 범용성 축의 양 끝이다.

## Ⅱ. 성능·범용성 축에서 본 ANI와 AGI

| 성능 단계(Morris 외 표 1) | 기준 | 특화(Narrow) 예 | 범용(General) 예 |
|---|---|---|---|
| 0 AI 없음 | — | 계산기 소프트웨어, 컴파일러 | 사람이 개입하는 컴퓨팅 |
| 1 초기(Emerging) | 비숙련자와 같거나 조금 낫다 | 규칙 기반 시스템 | ChatGPT·Gemini 등 당시 대형 언어 모형 |
| 2 유능(Competent) | 숙련 성인 상위 50% 이상 | 음성 비서, 유해 표현 탐지기 | **미달성** |
| 3 전문가(Expert) | 상위 10% 이상 | 문법 검사기, 이미지 생성 모형 | 미달성 |
| 4 탁월(Exceptional) | 상위 1% 이상 | Deep Blue, AlphaGo | 미달성 |
| 5 초인(Superhuman) | 모든 사람보다 낫다 | **AlphaFold**, AlphaZero, Stockfish | 인공 초지능(ASI), 미달성 |

표가 보이는 사실은 하나다. **특화 쪽은 이미 초인 단계에 있고, 범용 쪽은 초기 단계에 머문다.**
논문은 공개된 어떤 시스템도 아직 유능 AGI에 이르지 못했다고 적는다(작성 시점 기준).

![범용 모형이 계획하고 특화 모형이 수행하는 구조](fig/agi-controller-ani-experts.svg)

> **출처**: [Shen et al., HuggingGPT §3 그림 2 — 과업 계획·모델 선택·과업 실행·응답 생성](https://arxiv.org/abs/2303.17580) · [Schick et al., Toolformer §3 도구 5종](https://arxiv.org/abs/2302.04761)

## Ⅲ. AGI 측면에서 ANI의 필요성 — 5가지

① **지금의 가치를 만드는 것은 ANI다.** 위 표처럼 범용 시스템이 유능 단계에 못 미치는 동안,
단백질 구조 예측(AlphaFold)처럼 사람을 넘는 성과는 특화 시스템이 낸다. AGI를 기다리며 투자를
미루면 이미 달성 가능한 성과를 놓친다.

② **AGI의 구성요소가 된다.** HuggingGPT는 언어 모형을 **제어기**로 두고, 요청을 과업으로 쪼갠 뒤
(과업 계획) 과업마다 공개 저장소의 전문 모형을 골라(모델 선택) 실행시키고(과업 실행) 결과를
묶어 답한다(응답 생성). 논문은 이 방식을 AGI로 가는 한 경로로 제시한다. 범용성은 하나의 거대
모형만이 아니라 **범용 제어기 + 특화 모형의 조합**으로도 얻을 수 있다.

③ **범용 모형의 약한 곳을 보완한다.** Toolformer 논문은 언어 모형이 산술이나 사실 조회 같은
기본 기능에 약하고, 그 일은 **더 작고 단순한 모형이 잘한다**는 문제에서 출발한다. 그래서 모형이
계산기·질의응답·위키백과 검색·번역·달력 5가지 도구를 **언제, 무엇을, 어떤 인자로** 부를지를
스스로 학습하게 했다. 정확도가 중요한 하위 과업은 특화 도구에 맡기는 편이 맞다.

④ **AGI를 재는 단위다.** 범용성의 정의가 "목표 성능에 도달한 과업의 범위"이므로, AGI 수준은
결국 **과업별 특화 평가를 여러 개 모은 결과**로 판정된다. 정해진 과업을 갖는 ANI는 성능
기준을 세우고 검증하기 쉬워, 범용 시스템을 평가할 과업 목록과 기준선을 제공한다.

⑤ **통제 범위를 좁힐 수 있다.** Morris 외의 자율성 단계(표 2)에서 "도구로서의 AI"·"자문가로서의
AI" 단계는 특화 AI 수준에서 열리고, "에이전트로서의 AI"처럼 완전 자율로 갈수록 오정렬(misalignment, AI의
목표가 사람의 의도와 어긋나는 것)·권력 집중 같은 위험이 함께 거론된다. 과업을 한정한 ANI는 **사람이 통제권을 쥔 단계**에서 쓰기 쉽다.

**적용 시 고려사항**

- 특화 모형을 붙일수록 **연계 지점**이 늘어난다. 범용 제어기가 어떤 모형을 어떤 인자로 호출했는지
  기록하고, 실패 시 대체 경로를 둔다
- ANI가 초인 수준이라도 **과업 밖에서는 성능을 보장하지 않는다.** 입력 분포가 학습 범위를
  벗어나는지 감시한다
- AGI의 정의가 출처마다 다르므로, 도입 계획에서 "AGI 수준"을 말할 때는 어느 정의·분류를 따르는지
  명시한다

> 개념 정리: [기출문제 — 에이전틱 AI(Agentic AI)의 정의와 구성요소, 위험과 통제 방안](../2026-11-19-agentic-ai-components-autonomy-governance/index.md) · [에이전트의 행동 공간과 자율성 — 사람 관여 4단계와 승인 지점 설계](../../emerging-tech/2026-11-21-agent-action-space-autonomy-approval-points/index.md) · [AGI 수준 분류 — 성능·범용성·자율성 세 축](../../ai/2026-12-06-levels-of-agi-performance-generality-autonomy/index.md)

끝

## 답안 작성 메모

- **먼저 쓸 것**: ISO/IEC 22989의 두 정의를 표 한 줄씩. "넓은 범위의 과업" 대 "정해진 과업"이
  대비되도록 쓴다. 이어서 성능·범용성 두 축을 한 문장으로.
- **점수가 갈리는 지점**: ① ANI를 AGI의 **이전 단계**로만 보지 않고 **구성요소·평가 단위**로
  쓰는지(②④), ② 표준 정의를 출처와 함께 쓰는지, ③ "특화는 초인, 범용은 초기"라는 현 위치를
  구체 예(AlphaFold)로 보이는지.
- **시간이 모자라면**: Ⅱ의 표를 0·1·2·5단계만 남기고, 필요성은 ①②④ 세 개로 줄인다. 모식도는
  가운데 제어기 하나와 특화 모형 세 개를 화살표로 잇기만 해도 된다.
- **쓰지 않은 것**: AGI 도래 시점 전망과 시장 규모는 1차 자료로 확인할 수 없어 쓰지 않았다.
  특화 모형이 범용 모형보다 몇 배 싸다는 비용 비교도 근거 수치를 찾지 못해 넣지 않았다.

## 참고 자료

- [ISO/IEC 22989:2022 Information technology — Artificial intelligence — Artificial intelligence concepts and terminology (iTeh 미리보기)](https://standards.iteh.ai/catalog/standards/iso/c86ee148-a050-4bec-b1eb-7300c53a275b/iso-iec-22989-2022) — 3.1.14 general AI(AGI)와 주석 2, 3.1.24 narrow AI, 목차의 5.2절 제목
- [M. R. Morris et al., Position: Levels of AGI for Operationalizing Progress on the Path to AGI, ICML 2024, arXiv:2311.02462v5 (2025-09-24)](https://arxiv.org/abs/2311.02462) — 3절 원칙 6가지, 4절 성능·범용성 정의와 표 1, 6.2절 자율성 단계 표 2
- [Y. Shen et al., HuggingGPT: Solving AI Tasks with ChatGPT and its Friends in Hugging Face, arXiv:2303.17580v4 (2023-12-03)](https://arxiv.org/abs/2303.17580) — 3절 과업 계획·모델 선택·과업 실행·응답 생성 4단계, 초록의 AGI 언급
- [T. Schick et al., Toolformer: Language Models Can Teach Themselves to Use Tools, arXiv:2302.04761v1 (2023-02-09)](https://arxiv.org/abs/2302.04761) — 초록의 문제 설정, 3절 도구 5종과 자기 지도 학습 절차
