---
title: "IT 균형성과표(IT BSC) — 4관점으로 IT 성과를 재고 사업 전략과 잇는 방법"
date: 2026-12-20
categories: [PE]
subcategory: it-management
track: pe
tags: [정보관리기술사, it-management, it-bsc, balanced-scorecard, it-governance, 개념정리]
description: "IT BSC를 Van Grembergen 원 논문 기준으로 4관점(사업 기여·사용자 지향·운영 우수성·미래 지향)과 관점별 질문·미션·전략, 결과 지표와 성과 동인의 인과 사슬, 사업 BSC·IT 전략·IT 개발·IT 운영 BSC 4장의 캐스케이드로 정리하고, 원래 BSC와 관점을 대응시켜 비교한다."
difficulty: 중급
feature: it-balanced-scorecard
environment: ["Van Grembergen, The Balanced Scorecard and IT Governance (Information Systems Control Journal 2000 Vol.2)", "ISACA Journal 2021 Vol.3 (Routsis)"]
verification: manual-only
verified: true
topic_id: pe-366
---

> 실행 검증 없음. 계산할 대상이 없는 개념 글이라 원 논문을 근거로 정리했다.
>
> 근거는 IT BSC를 제안한 Van Grembergen이 ISACA(당시 ITGI) 학회지에 실은 논문의 재게재본 4쪽 전체다.
> 이 재게재본에는 발행 연도가 찍혀 있지 않다. 참고문헌의 최신이 1999년이고 저자 소개가 2000년 IRMA 학회를
> 앞으로 맡을 일로 적고 있어, 검색에서 확인한 ISACA Journal 2000년 제2권 게재를 따랐다.

## 들어가며

이번 글에서는 IT 부서의 성과를 네 관점의 지표로 재고 그 지표를 회사 전략과 잇는 IT BSC를 다룬다.

다음 상황을 가정해 보자. IT 부서장이 연말 이사회에서 서버 교체와 네트워크 선정 결과를 한 시간 동안 보고했다.
이사 한 명이 "그래서 사업에는 무엇이 좋아졌느냐"고 묻자 답할 숫자가 없다. 흔히 다음 보고부터 가동률이나 처리 건수 같은
지표를 더 많이 늘어놓지만, 지표끼리의 관계가 없으니 같은 질문이 해마다 되풀이된다. 시험에서는 IT 거버넌스의 효과를
어떻게 재는지를 물을 때 자주 나오며, 4관점 이름에 더해 **관점끼리의 인과**와 **사업 카드와 IT 카드를 잇는
캐스케이드(cascade, 위 카드의 전략을 아래 카드의 지표로 이어 내리는 구조)**까지 써야 한다.

## 정의

**IT BSC는 Kaplan·Norton의 균형성과표(Balanced Scorecard)를 IT 조직에 적용해, IT의 성과를 사업 기여·사용자 지향·
운영 우수성·미래 지향의 4관점 지표로 측정하고 그 지표를 사업 BSC와 연결하는 성과 관리 체계다.**

원 논문은 BSC를 "측정과 추적으로 전략을 이끄는 성과 관리 체계"로 소개하고, IT BSC를 사업 BSC와 이어
IT·사업 거버넌스와 정렬을 지원하는 도구로 놓는다(Van Grembergen 2000, 첫 쪽 요약).

## 등장 배경

Kaplan·Norton(1992)의 출발점은 **조직 평가를 재무 지표에만 맡기지 말자**는 것이었다. 고객 만족, 내부 프로세스,
혁신 역량의 지표를 더해야 미래의 재무 결과가 보장된다는 주장이다. 원 논문은 이 네 관점을 균형 있게 유지하면서
조직을 전략 목표 쪽으로 이끄는 것이 BSC의 기본 생각이라고 요약한다.

Gold(1992·1994)와 Willcocks(1995)가 BSC를 IT 기능에 적용하는 개념을 제시했고, Van Grembergen·Van Bruggen(1997)과
Van Grembergen·Timmerman(1998)이 관점과 지표를 IT에 맞게 다시 짰다. 원 논문은 기업 지배구조의 질문을 IT로 옮겨
IT BSC가 답해야 할 **거버넌스 질문 3가지**를 든다.

| 번호 | 경영진의 질문 |
|---|---|
| 1 | CIO와 IT 조직이 사업 가치를 돌려주게 하려면 어떻게 하는가 |
| 2 | IT 조직이 자본을 잘못된 프로젝트에 쓰지 않게 하려면 어떻게 하는가 |
| 3 | 경영진은 CIO와 IT 조직을 어떻게 통제하는가 |

## 구성요소 — 4관점, 3층, 지표 2종, 카드 4장

### 가. 4관점

원 논문 그림 1의 표준 IT BSC다. 각 관점은 **질문 → 미션 → 전략**의 3층으로 되어 있다.

| 관점 | 질문 | 미션 | 전략 (원 논문의 항목) |
|---|---|---|---|
| ① 사업 기여 | 경영진은 IT 부서를 어떻게 보는가 | IT 투자의 합리적인 사업 기여 | IT 비용 통제, IT 프로젝트의 사업 가치, 새 사업 역량 제공 |
| ② 사용자 지향 | 사용자는 IT 부서를 어떻게 보는가 | 정보시스템의 선호 공급자 | 애플리케이션·운영의 선호 공급자, 출처를 가리지 않는 최적 해법 제안, 사용자와의 협력, 사용자 만족 |
| ③ 운영 우수성 | IT 프로세스는 효과적·효율적인가 | 효과적·효율적인 애플리케이션과 서비스 제공 | 효율적·효과적 개발, 효율적·효과적 운영 |
| ④ 미래 지향 | 미래 요구에 대비돼 있는가 | 미래 과제에 답할 기회 개발 | IT 인력 교육·훈련, IT 인력 전문성, 신기술 연구, 애플리케이션 포트폴리오의 사용 연수 |

원 논문 서론은 BSC의 층을 미션·목표·지표로 설명하고, 그림 1은 두 번째 층을 "전략(Strategies)"으로 적는다.
답안에는 **미션 → 목표(전략) → 지표**로 쓰고 지표 층은 조직이 채운다고 밝히면 둘 다 맞춘다.

### 나. 지표 2종과 인과 사슬

원 논문은 IT BSC 안에서 **결과 지표(outcome measure)** 와 **성과 동인(performance driver)** 을 섞고 둘의 인과를
밝히는 것을 "매우 핵심"이라고 적는다.

| 종류 | 원 논문의 예 | 하나만 있을 때의 문제 |
|---|---|---|
| 결과 지표 | 프로그래머 생산성(1인당 월 기능 점수) | 결과를 어떻게 얻을지 알려 주지 못한다 |
| 성과 동인 | IT 인력 교육(1인당 연간 교육 일수) | 투자했는데 효과가 있었는지 확인할 수 없다 |

인과 사슬은 그림 2에 4단계로 나온다. 미래 지향(인력 전문성 향상) → 운영 우수성(개발 시스템 품질 향상) →
사용자 지향(사용자 기대 충족) → 사업 기여(사업 프로세스 지원 강화). 아래 관점이 위 관점의 동인이다.

### 다. 스코어카드 캐스케이드 4장

표준 IT BSC는 **사업 기여 관점 하나로** 사업과 이어진다. 원 논문은 이 연결을 더 분명히 하려고 카드를 층층이 쌓는다.

| 카드 | 다루는 것 | 무엇의 동인인가 |
|---|---|---|
| ① 사업 BSC | 기업 전체의 전략 | — |
| ② IT 전략 BSC | IT 전략 수립 | 사업 BSC |
| ③ IT 개발 BSC | 시스템 개발 프로세스 | IT 전략 BSC |
| ④ IT 운영 BSC | 시스템 운영 프로세스 | IT 전략 BSC |

## 도식

![IT BSC 4관점의 인과 사슬과 스코어카드 캐스케이드](fig/it-bsc-perspectives-cascade.svg)

> **출처**: [Van Grembergen, W., The Balanced Scorecard and IT Governance — Figure 1 Standard IT balanced scorecard, Figure 2 Cause-and-effect relationships, Figure 3 IT balanced scorecard as a business enabler (ITGI 재게재본, 제3자 전재)](https://basukirahmad.staff.telkomuniversity.ac.id/wp-content/uploads/sites/116/2014/01/The-Balanced-Scorecard-and-IT-Governance.pdf)

답안지에는 왼쪽 4칸을 세로로 쌓고 위쪽 화살표 3개, 오른쪽에 카드 4장을 삼각형으로 그리면 된다.
원 논문 그림 4의 은행 사례가 이 캐스케이드의 쓰임을 보인다. 사업 BSC가 새 유통 채널로 고객을 넓히는 전략을 세우자
IT 전략 BSC에 웹사이트 기술이, IT 개발 BSC에 빠른 웹사이트 개발이 들어갔다. 반대로 이사회가 인터넷 뱅킹을 택했는데
IT 개발 BSC에 그 기술 역량이 없다면, 카드끼리 맞춰 볼 때 그 장애물이 미리 드러난다.

## 비교

### 원래 BSC와 IT BSC

원 논문 그림 4는 사업 BSC와 IT 카드의 관점을 같은 줄에 나란히 놓는다. 그 대응을 정리하면 다음과 같다.

| 원래 BSC 관점 | IT BSC 관점 | 바뀐 이유 |
|---|---|---|
| 재무 | 사업 기여 | IT의 가치는 IT 부서 손익이 아니라 사업이 얻은 가치로 잰다 |
| 고객 | 사용자 지향 | IT의 고객은 주로 내부 사용자다. 은행 사례는 외부 사용자(소비자·기업)도 함께 둔다 |
| 내부 프로세스 | 운영 우수성 | IT의 내부 프로세스는 개발과 운영이다 |
| 혁신(학습·성장) | 미래 지향 | 인력 전문성과 신기술, 노후 애플리케이션 교체가 미래 역량이다 |

### IT BSC와 이웃 개념

| 구분 | IT BSC | KPI 대시보드 | COBIT 2019 |
|---|---|---|---|
| 무엇인가 | 관점별 지표 + 인과 + 카드 연결 | 지표 모음 | 거버넌스·관리 목표 체계 |
| 지표 사이의 관계 | 동인 → 결과 인과를 명시 | 명시하지 않음 | 목표 캐스케이드로 연결 |
| 사업과의 연결 | 사업 기여 관점, 카드 캐스케이드 | 설계에 따라 다름 | 기업 목표 → 정렬 목표 |
| 함께 쓰는 법 | COBIT의 목표를 IT BSC 4관점에 분류해 다층 카드를 만든다(Routsis 2021) | | |

## 적용 시 고려사항

- **결과 지표와 동인 지표를 짝으로 고른다.** 생산성만 재면 달성 방법이 보이지 않고, 교육 일수만 재면 투자 효과를
  확인할 수 없다. 관점마다 둘을 함께 두고 인과를 문장으로 적어 둔다.
- **목표값과 비교 대상을 먼저 정한다.** 원 논문은 측정을 주기적으로 반복하고, 미리 정한 목표와 벤치마킹 수치에
  비추라고 한다. 측정 뒤에 기준을 정하면 숫자가 좋게 읽히도록 기준이 바뀐다.
- **사업 기여 관점 하나로 연결을 끝내지 않는다.** IT 카드 한 장만 있으면 사업 전략이 바뀌어도 IT 지표는 그대로다.
  사업 BSC의 전략 항목이 IT 전략 BSC와 개발·운영 BSC까지 내려오는지 캐스케이드로 확인한다.
- **지표가 자동으로 모이게 한다.** 개발 생산성은 프로젝트 관리 시스템, 운영 지표는 ITSM(IT 서비스 관리) 도구, IT 비용은 재무
  시스템에서 나온다. 원천 시스템을 연계하지 않고 분기마다 손으로 모으면 이사회 보고가 사후 확인에 그친다.

## 정리

- **4관점**: 사업 기여 · 사용자 지향 · 운영 우수성 · 미래 지향. 원래 BSC의 재무 · 고객 · 내부 프로세스 · 혁신에 대응
- **3층**: 미션 → 목표(전략) → 지표
- **지표 2종**: 결과 지표와 성과 동인. 인과는 미래 → 운영 → 사용자 → 사업 순
- **카드 4장**: 사업 BSC ← IT 전략 BSC ← IT 개발 BSC · IT 운영 BSC
- **거버넌스 질문 3가지**: 가치 반환, 잘못된 투자 방지, 통제

> 관련 답안: [기출문제 — IT 거버넌스의 구성요소, 효과 측정 지표와 측정 방법론](../../exam/2026-12-20-it-governance-components-metrics-assessment/index.md)

## 참고 자료

- [Van Grembergen, W., *The Balanced Scorecard and IT Governance*, Information Systems Control Journal (2000), ITGI 재게재본 (제3자 전재)](https://basukirahmad.staff.telkomuniversity.ac.id/wp-content/uploads/sites/116/2014/01/The-Balanced-Scorecard-and-IT-Governance.pdf) — 4관점(그림 1), 인과 관계(그림 2), 캐스케이드(그림 3), 은행 사례(그림 4), 거버넌스 질문 3가지
- [ISACA Journal 2021 Vol.3, Routsis — Lost in the Woods: COBIT 2019 and the IT Balanced Scorecard (2021-05-26)](https://www.isaca.org/resources/isaca-journal/issues/2021/volume-3/lost-in-the-woods-cobit-2019-and-the-it-balanced-scorecard) — COBIT 2019 목표를 IT BSC 관점에 분류하는 다층 설계
- Kaplan, R. and Norton, D., "The balanced scorecard — measures that drive performance," *Harvard Business Review*, January-February 1992, pp. 71-79 — 원래 BSC (Van Grembergen 2000의 참고문헌으로 확인, 원문은 읽지 못했다)
