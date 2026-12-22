---
title: "기출문제 — 요구사항 추적표(RTM)의 추적 방향과 활용"
date: 2026-12-02
categories: [PE]
subcategory: exam
track: exam
exam_kind: short
tags: [정보관리기술사, 기출문제, requirements-traceability, rtm, verification]
description: "요구사항 추적표를 요구사항 하나를 상위 출처·설계·코드·시험·위험 분석까지 잇는 표로 정의하고, 순방향·역방향·양방향 추적과 V모델 단계별 추적 쌍을 NASA 시스템공학 핸드북과 FDA 소프트웨어 밸리데이션 지침으로 정리했다. 활용은 누락 탐지·금도금 탐지·변경 영향 분석, 고려사항은 갱신 비용과 추적 단위다."
difficulty: 중급
environment: ["NASA Systems Engineering Handbook §6.2 (웹판, 2023-07-26 갱신)", "FDA General Principles of Software Validation V2.0 (2002-01)"]
verification: manual-only
verified: true
---

기출문제에서 요구사항 추적표(RTM, Requirements Traceability Matrix)를 묻는다.
표의 모양을 그리는 것으로 끝내면 반쪽이다. **무엇과 무엇을, 어느 방향으로 잇는지**와
그 링크가 실제로 무엇을 잡아내는지를 써야 점수가 난다.

> 실행 검증 없음. 정의와 추적 쌍은 NASA 시스템공학 핸드북 요구사항 관리 절(§6.2)과
> FDA 소프트웨어 밸리데이션(validation, 사용 목적에 맞는지 확인하는 일) 일반 원칙(2002)의 단계별 작업 목록(§5.2.2~§5.2.5)을 근거로 했다.
> 표 안의 요구사항·모듈 ID는 설명용으로 만든 가상 값이다.

---

## Ⅰ. 정의

### 가. 요구사항 추적표

**요구사항 하나하나를 행으로 두고, 그 요구사항의 상위 출처와 그것을 구현·검증한 설계·코드·시험 산출물을 열로 연결해 기록한 표**다.
NASA 핸드북은 요구사항 추적 관계를 보통 요구사항 매트릭스나 요구사항 모델링 도구로 기록한다고 적는다(§6.2.1.2.3).

### 나. 바탕 개념 — 추적성

NASA 핸드북은 추적성을 요구사항·시스템 요소·검증·작업 같은 둘 이상의 대상 사이에 식별 가능한 연관으로,
**양방향 추적성**을 어떤 요구사항이든 그 부모 요구사항과 할당된 자식 요구사항 양쪽으로 따라갈 수 있는 능력으로 정의한다(§6.2 용어 정의).
RTM은 이 연관을 **눈으로 셀 수 있는 표**로 만든 산출물이다.

## Ⅱ. 구성요소

### 가. 추적 방향 — 3가지

![요구사항 추적표가 잇는 산출물과 추적 방향](fig/rtm-trace-links.svg)

> **출처**: [NASA Systems Engineering Handbook §6.2 Requirements Management — Bidirectional traceability](https://www.nasa.gov/reference/6-2-requirements-management/) · [FDA General Principles of Software Validation §5.2.2~§5.2.5 Typical Tasks — Traceability Analysis](https://www.fda.gov/regulatory-information/search-fda-guidance-documents/general-principles-software-validation)

| 방향 | 따라가는 길 | 답하는 질문 |
|---|---|---|
| ① 순방향(Forward) | 요구사항 → 설계 → 코드 → 시험 | 모든 요구사항이 구현되고 시험됐는가 |
| ② 역방향(Backward) | 시험 → 코드 → 설계 → 요구사항 | 모든 산출물에 근거 요구사항이 있는가 |
| ③ 양방향(Bidirectional) | ①과 ②를 함께 유지 | 누락과 근거 없는 추가를 동시에 잡는가 |

FDA 지침은 단계마다 "A to B (and vice versa)"로 적어 양방향 분석을 요구한다.

### 나. 단계별 추적 쌍 — 4개 단계

FDA 지침이 단계별 작업 목록에 넣은 추적 분석을 모으면 RTM의 열이 정해진다.

| 단계 | 추적 쌍 |
|---|---|
| ① 요구사항 | SW 요구사항 ↔ 시스템 요구사항, SW 요구사항 → 위험 분석 |
| ② 설계 | 설계 명세 ↔ SW 요구사항 |
| ③ 구현 | 소스 코드 ↔ 설계 명세, 시험 케이스 → 소스 코드·설계 명세 |
| ④ 시험 | 단위 시험 → 상세 설계, 통합 시험 → 상위 설계, 시스템 시험 → SW 요구사항 |

④는 V모델의 좌우 대응과 같다. 시험 단계가 짝을 이루는 설계 수준으로 거슬러 올라간다.

### 다. 표의 모양 — 예시

| 요구사항 ID | 상위 요구사항 | 설계 요소 | 소스 모듈 | 시험 케이스 | 위험 항목 | 검증 상태 |
|---|---|---|---|---|---|---|
| SR-010 | SYS-03 | D-AUTH-01 | auth/login | ST-021, UT-104 | HZ-02 | 통과 |
| SR-011 | SYS-03 | D-AUTH-02 | auth/lockout | (없음) | HZ-02 | **미검증** |
| SR-015 | (없음) | D-UI-07 | ui/theme | ST-040 | — | **근거 확인** |

빈칸이 곧 결함 신호다. SR-011은 순방향에서 시험이 비었고, SR-015는 역방향에서 상위 출처가 비었다.

## Ⅲ. 활용 및 고려사항

### 가. 활용 — 4가지

① **누락 탐지** — 순방향 칸이 빈 요구사항은 구현이나 시험이 빠진 것이다. NASA는 검증·확인 결과를 요구사항 데이터베이스에 매핑해 모든 요구사항의 검증을 목표로 둔다(§6.2.1.1).

② **금도금(Gold plating, 요구하지 않은 기능을 덧붙이는 일) 탐지** — NASA는 부모가 없는 요구사항을 자체 파생 요구사항이나 금도금 후보로 보고 처리하라고 한다(§6.2.1.2.3). 표의 역방향 칸이 이를 드러낸다.

③ **변경 영향 분석** — 요구사항 하나가 바뀌면 같은 행의 설계·코드·시험이 영향 범위다. FDA 지침은 회귀 분석을 요구사항·설계 명세·소스·시험 문서를 검토해 돌릴 회귀 시험을 고르는 일로 정의한다.

④ **감사·인증 증적** — 의료기기·항공우주처럼 규제받는 분야에서 시험이 요구사항과 위험을 덮었다는 근거로 제출된다.

### 나. 고려사항 — 3가지

① **갱신 비용** — 변경마다 행을 고치지 않으면 표가 실제와 어긋나 오히려 잘못된 확신을 준다. 형상관리와 같은 기준선으로 묶는다.

② **추적 단위** — 요구사항을 너무 크게 잡으면 한 칸에 시험 수십 개가 들어가 빈칸이 드러나지 않는다. 시험 하나로 판정할 수 있는 크기로 쪼갠다.

③ **도구화** — 산출물이 늘면 스프레드시트로는 링크 정합성을 지키기 어렵다. 요구사항 관리 도구나 이슈 트래커의 링크로 관리하고 RTM은 그 결과를 뽑아 낸 보고서로 둔다.

> 개념 정리: [요구공학 — 도출부터 검증까지 4단계](../../software-engineering/2026-09-18-requirements-engineering-four-phases/index.md)

> 개념 정리: [요구사항 추적성 — 순방향 점검과 역방향 점검이 찾아내는 결함의 차이](../../software-engineering/2026-12-03-requirements-traceability-forward-backward-links/index.md)

> 함께 보기: [기출문제 — 불명확한 요구사항이 만드는 품질저하를 기술부채·코드스멜·리팩토링으로 설명하기](../2026-10-16-unclear-requirements-debt-smell-refactoring/index.md)

끝

## 답안 작성 메모

- **먼저 쓸 것**: 정의 한 줄과 순방향·역방향·양방향 3가지 표. 방향마다 "무엇을 잡는가"를 붙여야 개념을 안다는 표시가 된다.
- **점수가 갈리는 지점**: ① 추적 대상을 요구사항–시험 두 칸이 아니라 상위 요구사항·설계·코드·위험까지 넓히는가, ② V모델 시험 수준과 설계 수준의 짝(단위–상세 설계, 통합–상위 설계, 시스템–요구사항)을 쓰는가, ③ 빈칸이 무엇을 뜻하는지(미검증·금도금) 해석하는가.
- **모식도**: 박스 다섯 개를 가로로 놓고 위쪽 화살표는 순방향, 아래쪽은 역방향, 밑에 위험 분석 박스 하나. 2분이면 그린다.
- **시간이 모자라면**: Ⅱ-다의 예시 표를 버리고 "빈칸 = 누락 또는 근거 없는 산출물" 한 줄만 남긴다.
- **쓰지 말 것**: 근거 없는 효과 수치("결함 n% 감소"), 순방향·역방향의 정의를 서로 바꿔 쓰는 실수.

## 참고 자료

- [NASA Systems Engineering Handbook — 6.2 Requirements Management](https://www.nasa.gov/reference/6-2-requirements-management/) — 추적성·양방향 추적성 정의, 부모 없는 요구사항 처리, 요구사항 매트릭스, 검증 결과 매핑
- [U.S. FDA, General Principles of Software Validation; Final Guidance for Industry and FDA Staff, Version 2.0 (2002-01)](https://www.fda.gov/regulatory-information/search-fda-guidance-documents/general-principles-software-validation) — 요구사항·설계·구현·시험 단계별 추적 분석 작업 목록(§5.2.2~§5.2.5), 회귀 분석 정의
