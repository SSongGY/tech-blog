---
title: "기출문제 — SIEM과 SOAR 비교"
date: 2026-12-03
categories: [PE]
subcategory: exam
track: exam
exam_kind: short
tags: [정보관리기술사, 기출문제, security, siem, soar]
description: "SIEM과 SOAR를 목적·입력·처리·출력·사람의 역할로 비교했다. SIEM은 여러 출처의 로그를 모아 무슨 일이 일어났는지 판단해 경보를 만들고, SOAR는 그 경보를 받아 미리 정한 조치를 수행한다. SIEM의 출력이 SOAR의 입력이므로 둘은 대체재가 아니며, NIST SP 800-61r3이 자동 조치를 권고가 아닌 고려 사항으로 둔 점까지 정리했다."
difficulty: 중급
environment: ["NIST SP 800-61r3 (2025-04)", "NIST SP 800-92 (2006-09)", "NIST CSF 2.0 (2024-02)", "ASD·CISA Implementing SIEM and SOAR Platforms (2025-05-27)"]
verification: manual-only
verified: true
---

> **실행 검증 없음.** 표준·공식 문서를 근거로 쓴 답안이다. 출력·측정값은 싣지 않는다.

기출문제에서 SIEM(Security Information and Event Management)과
SOAR(Security Orchestration, Automation and Response)를 비교하라고 묻는다.
두 도구를 "탐지 도구와 대응 도구"로만 나누면 절반만 쓴 것이다.
**SIEM이 만든 경보가 SOAR의 입력이 된다**는 연결 관계를 먼저 세우고, 그 위에서 무엇이 다른지를 표로 보여야 점수가 난다.

---

## Ⅰ. 정의

### 가. SIEM

**여러 종류의 로그를 한곳에 모아 관리하고, 그 로그를 분석해 보안 이벤트를 찾아내는 체계**다.
NIST 용어집은 SIEM을 여러 유형의 로그에 대해 중앙 집중 로깅 기능을 제공하는 프로그램으로 정의한다(NIST SP 800-92 인용).

### 나. SOAR

**보안 도구들을 연결하고(Orchestration), 반복되는 분석·조치 작업을 미리 정한 절차대로 수행하며(Automation),
사고 대응 과정을 관리하는(Response) 도구군**이다.

SOAR는 **표준 문서에 정의가 없다.** NIST 용어집에는 약어 항목만 있고, NIST SP 800-61r3은 이상 이벤트 분석 항목(DE.AE-02)에서
SIEM과 나란히 도구의 예로 이름을 들 뿐이다. 그래서 위 정의는 이름의 세 단어가 가리키는 기능으로 서술한 것이다.

## Ⅱ. SIEM과 SOAR 비교

### 가. 두 도구가 놓이는 자리

![로그에서 조치까지 SIEM과 SOAR가 맡는 구간](fig/siem-soar-flow.svg)

> **출처**: [NIST SP 800-61r3 §3 Table 3 (DE.AE-02 · DE.AE-03 · DE.AE-08 · RS.MI-01)](https://doi.org/10.6028/NIST.SP.800-61r3) · [NIST CSRC Glossary — security information and event management](https://csrc.nist.gov/glossary/term/security_information_and_event_management)

### 나. 항목별 비교 — 7가지

| 구분 | SIEM | SOAR |
|---|---|---|
| ① 목적 | 무슨 일이 일어났는지 **판단**한다 | 판단된 일에 대해 **조치를 수행**한다 |
| ② 입력 | 방화벽·서버·단말·클라우드가 보낸 **로그 이벤트** | SIEM 등 탐지 도구가 만든 **경보** |
| ③ 핵심 처리 | 수집, 형식 통일, 여러 출처 **상관 분석** | 경보 분류, 도구 간 연계, **정해 둔 절차 수행** |
| ④ 출력 | 경보, 대시보드, 감사·규제 대응 보고서 | 수행된 조치, 처리 내역, 사고 기록 |
| ⑤ 직접 조치 | 하지 않는 것이 기본 | 한다 (차단·격리·계정 잠금 요청) |
| ⑥ 사람의 역할 | 탐지 규칙을 만들고 오탐을 줄인다 | 절차를 설계하고 위험한 조치를 승인한다 |
| ⑦ CSF 2.0 위치 | Detect (DE.CM ~ DE.AE) | Detect 후반 ~ Respond (DE.AE ~ RS.MI) |

③에서 SOAR가 따르는 절차를 업계에서는 플레이북(playbook)이라 부른다.
⑦은 NIST SP 800-61r3이 사고 대응을 CSF 2.0(NIST 사이버보안 프레임워크)의 Function(기능 분류)에 맞춰 배열한 표에 두 도구가 놓이는 자리다.

### 다. 둘의 관계 — 3가지

① **순서 관계다.** SIEM의 출력(경보)이 SOAR의 입력이다. 수집·분석 없이 SOAR만 두면 자동화할 경보가 없다.

② **대체재가 아니라 보완재다.** SIEM만 두면 경보가 쌓이고 사람이 하나씩 처리한다.
NIST SP 800-61r3은 분석할 이벤트의 양이 많으므로 사람이 볼 수 있는 크기로 걸러 주는 기술적 수단에 의존하라고 권고한다(DE.AE R1).
SIEM이 거르고, 거른 뒤에도 남는 반복 작업을 SOAR가 맡는다.

③ **품질이 이어진다.** 경보가 부정확하면 SOAR는 틀린 조치를 빠르게 수행한다. SOAR의 효과는 SIEM의 탐지 정확도를 넘지 못한다.

## Ⅲ. 도입 시 고려사항

① **SIEM을 먼저 안정시킨다.** 어떤 로그를 우선 수집할지 정하고 오탐·미탐을 운영 중에 조정한다.
NIST SP 800-61r3은 지속 모니터링 기술을 수용 가능한 수준까지 튜닝하라고 권고한다(DE.CM R2).

② **자동 조치의 범위를 정한다.** 같은 문서는 봉쇄 조치의 자동 수행을 권고가 아니라 **고려 사항**으로 둔다(RS.MI-01 C1).
단말 격리나 계정 잠금은 오탐 한 번이 업무 중단이 되므로, 자동으로 할 조치와 분석가가 승인할 조치를 미리 나눈다.

③ **도입으로 끝나지 않는다.** 호주 ASD와 미국 CISA 등이 함께 낸 SIEM·SOAR 도입 지침(2025-05-27)은
두 플랫폼의 효과가 올바른 구축과 지속적인 유지 관리에 달려 있다고 밝힌다. 탐지 규칙과 절차를 고칠 인력과 예산을 운영 계획에 넣는다.

④ **자동화 바깥을 남겨 둔다.** 자동 감시로 다루기 어려운 대상은 로그를 정기적으로 수동 검토하라는 권고가 따로 있다(DE.AE-02 R3).

> 개념 정리: [보안 관제 체계 — SIEM, SOAR, EDR의 역할 분담](../../security/2026-10-30-security-operations-siem-soar-edr/index.md)

끝

## 답안 작성 메모

- **먼저 쓸 것**: 두 약어의 원어와 한 줄 정의, 그리고 "SIEM의 경보 → SOAR의 입력"이라는 화살표 하나. 이 화살표가 비교표 전체의 기준이 된다.
- **점수가 갈리는 지점**: ① 입력이 다르다는 점(로그 대 경보)을 쓰는가, ② 보완 관계를 쓰는가,
  ③ 자동 조치의 위험(오탐 → 업무 중단)과 승인 절차를 쓰는가. "SOAR가 SIEM의 진화형"이라고만 쓰면 ①·②가 빠진다.
- **모식도**: 상자 넷을 가로로 놓고(로그 출처 → SIEM → SOAR → 조치 대상) 위에 분석가 상자 하나. 3분이면 그린다.
- **시간이 모자라면**: Ⅲ을 ①·② 두 줄로 줄인다. 비교표 7행과 Ⅱ-다의 순서 관계는 남긴다.
- **쓰지 말 것**: "대응 시간 n% 단축" 같은 근거 없는 수치, 특정 제품 이름. SOAR에 표준 정의가 있는 것처럼 단정하는 문장도 피한다.

## 참고 자료

- [NIST SP 800-61r3, Incident Response Recommendations and Considerations for Cybersecurity Risk Management (2025-04)](https://doi.org/10.6028/NIST.SP.800-61r3) — DE.AE-02의 도구 예시, DE.AE R1, DE.CM R2, RS.MI-01 C1
- [NIST CSRC Glossary — security information and event management](https://csrc.nist.gov/glossary/term/security_information_and_event_management) — SIEM 정의 (NIST SP 800-92 인용)
- [NIST CSRC Glossary — security orchestration, automation, and response](https://csrc.nist.gov/glossary/term/security_orchestration_automation_and_response) — 정의 없이 약어 항목만 있음
- [NIST SP 800-92, Guide to Computer Security Log Management (2006-09)](https://doi.org/10.6028/NIST.SP.800-92) — 중앙 집중 로그 관리와 SIEM 소프트웨어
- [NIST CSWP 29, The NIST Cybersecurity Framework (CSF) 2.0 (2024-02)](https://doi.org/10.6028/NIST.CSWP.29) — Detect·Respond Function
- [CISA, Guidance for SIEM and SOAR Implementation (2025-05-27)](https://www.cisa.gov/resources-tools/resources/guidance-siem-and-soar-implementation) — ASD's ACSC와 공동 발간한 지침 3종의 안내
- [Canadian Centre for Cyber Security, 공동 지침 요약 (2025-05-27)](https://cyber.gc.ca/en/news-events/executive-summary-joint-guidance-security-information-event-management-security-orchestration-automation-response) — 구축과 지속 유지 관리에 관한 요약. 지침 본문은 이번에 열지 못해 발간 기관의 요약 페이지를 근거로 했다
