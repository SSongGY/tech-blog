---
title: "프로젝트 포트폴리오 관리(PPM) — 사업 선별·우선순위·균형"
date: 2026-12-10
categories: [PE]
subcategory: it-management
track: pe
tags: [정보관리기술사, it-management, portfolio-management, 개념정리]
description: "프로젝트 포트폴리오 관리를 영국 정부 표준 GovS 002의 6단계 실무와 ISO 21504:2022의 관리 절로 정리하고, Cooper 등이 든 세 가지 목표(가치 극대화·균형·전략 정렬)와 IT 투자 사업 선별 기준, PPM 도구가 모아야 할 데이터를 답안에 쓸 수 있게 묶었다."
difficulty: 중급
environment: ["GovS 002 Project Delivery v2.1 (UK Government, 2025-09)", "ISO 21504:2022", "The Standard for Portfolio Management 4th Edition (PMI, 2017-11)", "Cooper·Edgett·Kleinschmidt (1997) Research-Technology Management 40(5)·40(6)"]
verification: manual-only
verified: true
topic_id: pe-343
---

> 실행 검증 없음. 정의와 6단계는 영국 정부 기능 표준 GovS 002(v2.1) 본문을, 관리 절의
> 구성은 ISO 21504:2022의 공개 목차를 직접 읽어 정리했다. PMI 포트폴리오 관리 표준은
> 유료 간행물이고 발행처 사이트가 자동 열람을 막아 원문을 보지 못했다. PMI 쪽 항목은
> 2차 자료로 확인한 범위만 싣고 그렇다고 표시했다. (§10)

## 들어가며

정보화 예산을 편성하는 자리에서는 사업 제안이 예산보다 늘 많다. 제안서마다 기대 효과가
적혀 있고 하나씩 보면 모두 타당해 보인다. 문제는 사업을 하나씩 심사하면 서로 겹치는
사업, 전략과 무관한 사업, 같은 인력을 동시에 요구하는 사업을 걸러낼 수 없다는 점이다.
프로젝트 포트폴리오 관리(PPM)는 사업을 묶음으로 놓고 고르는 방법이고, 시험에서는
프로젝트·프로그램 관리와의 차이, 선별 기준, 관리 절차를 함께 묻는다.

## 정의

**프로젝트 포트폴리오 관리는 조직이 목표를 이루는 데 필요한 투자(프로그램·프로젝트·관련
업무)의 묶음을 전략에 맞춰 선별·우선순위화하고, 자원과 위험을 고려해 균형을 잡으며,
그 성과를 주기적으로 검토해 구성을 다시 짜는 관리 활동**이다.

정의의 뼈대는 GovS 002의 포트폴리오 정의(§3.3)다. 이 표준은 포트폴리오를 "조직 목표
달성에 필요한 투자의 전부 또는 일부"로 정한다. 포트폴리오 관리의 목적 절(§5.1)은
단기·장기 목표를 함께 다루도록 **균형**을 잡고, 자금과 자원 사용을 **최적화**하며,
포트폴리오 **전체**가 실현하는 편익을 극대화하라고 적는다. 개별 사업의 성공이 아니라
묶음 전체의 결과가 성공 기준이라는 점이 핵심이다.

## 등장 배경

PPM의 원형은 신제품 개발 분야에서 나왔다. Cooper·Edgett·Kleinschmidt(1997)는 기업의
포트폴리오 관리 실무를 조사해 목표가 **세 가지**로 모인다고 정리했다.

| 목표 | 무엇을 보는가 | 논문이 든 도구 |
|---|---|---|
| ① 가치 극대화 | 묶음 전체의 기대 가치 | 기대 상업 가치, 생산성 지수, 점수 모형 |
| ② 균형 | 위험·기간·유형의 분포 | 버블 다이어그램 |
| ③ 전략 정렬 | 지출이 전략 우선순위를 따르는가 | 전략 버킷(하향식 예산 배분) |

이전 방식은 사업을 하나씩 승인하는 것이었다. 개별 심사는 ①만 본다. 고위험 사업만
남거나 단기 성과 사업만 남는 쏠림(②)과, 예산 배분이 전략과 어긋나는 일(③)은 사업
하나를 보아서는 드러나지 않는다. 묶음으로 놓고 봐야 하는 이유가 여기 있다.

## 구성요소 / 절차 — GovS 002의 6단계

GovS 002의 포트폴리오 관리 실무 절(§5.3)은 6단계를 둔다.

| 단계 | 하는 일 | IT 투자에서의 예 |
|---|---|---|
| ① 비전·전략 설정 | 장기 비전과 이후 결정의 기준이 될 전략을 정한다 | 정보화 기본계획의 목표 |
| ② 정의·계획 | 구성요소를 평가·우선순위화하고 승인된 계획을 기준선으로 확정한다 | 연간 정보화 사업 목록과 예산 |
| ③ 목표·전략 검증 | 목표가 여전히 유효한지, 감당할 수 있는지 주기적으로 확인한다 | 분기 투자 심의 |
| ④ 착수 승인 | 목표에 맞고 다른 작업과 겹치지 않을 때만 착수를 승인한다 | 중복 투자 검토 후 사업 착수 |
| ⑤ 인도 감시·분석 | 성과·편익·재무·역량·위험을 추적하고 조치한다 | 사업별 진척·원가·편익 지표 수집 |
| ⑥ 성과 보고 | 계획 대비 실적과 예측을 보고한다 | 경영진 대상 투자 성과 보고 |

ISO 21504:2022는 관리 절(6장)을 **7개 하위 절**로 나눈다. 목표 정의, 잠재 구성요소 식별,
계획 정의, 평가·선별, 전략 정렬 검증, 성과 평가·보고, 균형·최적화다. 이름은 달라도
"고르고 → 승인하고 → 지켜보고 → 다시 짠다"는 흐름은 GovS 002와 같다. ISO 쪽은 마지막
절이 **균형·최적화**로 따로 서 있어, 균형을 한 번 잡고 끝나는 일이 아니라 계속 관리할
대상으로 둔다.

PMI 포트폴리오 관리 표준 4판(2017)은 성과 관리 영역을 **6가지**(전략 관리, 거버넌스,
역량·능력 관리, 이해관계자 참여, 가치 관리, 위험 관리)로 든다(2차 자료 확인).

## 도식

![GovS 002 포트폴리오 관리 실무 6단계와 재우선순위 경로](fig/govs002-portfolio-six-practices.svg)

> **출처**: [GovS 002 Project Delivery v2.1 §5.3 Portfolio management practices (§5.3.2~§5.3.7)](https://projectdelivery.gov.uk/library-products/government-functional-standard-govs-002-project-delivery/)

## 비교 — 프로젝트·프로그램·포트폴리오 관리

| 구분 | 프로젝트 관리 | 프로그램 관리 | 포트폴리오 관리 |
|---|---|---|---|
| 핵심 질문 | 일을 제대로 하는가 | 묶어서 효과를 내는가 | 옳은 일을 고르는가 |
| 성공 기준 | 산출물의 범위·일정·원가 | 편익 실현 | 전략 목표 달성과 투자 가치 |
| 기간 | 한시적 | 한시적이나 길다 | 조직이 존속하는 동안 반복 |
| 구성 변경 | 변경을 통제해 기준선을 지킨다 | 편익을 위해 프로젝트를 더하거나 뺀다 | 환경 변화에 맞춰 투자 구성을 다시 짠다 |
| 국제 표준 | ISO 21502 | ISO 21503 | ISO 21504 |

PPM은 재무 포트폴리오 관리와도 구별한다. ISO 21504는 적용 범위에서 금융 포트폴리오
관리를 뺀다. 주식 포트폴리오는 자산을 사고팔아 구성을 바꾸지만, 사업 포트폴리오는 이미
들인 인력과 비용을 되돌릴 수 없어 착수 승인(④)과 중단 판단의 무게가 다르다.

## 적용 시 고려사항

1. **선별 기준을 먼저 공개한다.** ISO 21504는 구성요소를 고르고 우선순위를 매길 기준을
   전제조건(5장)으로 둔다. IT 사업이라면 전략 기여도, 법·제도 의무 여부, 기대 편익, 총소유비용,
   기술 위험, 기존 시스템과의 중복 여부를 항목으로 두고 가중치를 사전에 정한다. 기준이 뒤에
   정해지면 심의가 목소리 큰 부서 순서로 흐른다.
2. **의무 사업과 선택 사업을 나눠 담는다.** 법령 대응, 노후 장비 교체처럼 하지 않을 수 없는
   사업은 점수 경쟁에서 빼고 예산을 먼저 떼어 둔다. Cooper 등의 전략 버킷이 이 방식이다.
3. **자원 용량을 같이 본다.** 예산이 맞아도 같은 분기에 같은 DBA·아키텍트를 요구하는 사업이
   몰리면 일정이 함께 밀린다. 사업별 인력 계획을 역할 단위로 모아 기간별로 합산해 본다.
4. **데이터가 한 체계로 모여야 한다.** ⑤·⑥ 단계는 사업별 진척·원가·편익 실적이 같은 코드
   체계로 집계될 때만 돈다. PPM 도구는 사업 목록, 점수, 인력 배정, 실적, 편익 지표를 한 저장소에
   두고 사업관리 시스템(PMIS)·재무 시스템과 사업 코드로 연계한다.
5. **공공 정보화는 제도 절차와 맞물린다.** 지자체 정보화 사업은 「전자정부법」의 사전협의
   제도로 중복 투자를 미리 걸러낸다(서울시 안내 기준). 포트폴리오의 ④ 단계를 제도가 일부
   맡는 셈이므로, 내부 심의 기준과 사전협의 제출 자료를 같은 항목으로 맞춰 두면 작업이 한 번에 끝난다.

> 기출 답안: [기출문제 — IT 프로젝트 관리의 개념·프로세스와 프로젝트·프로그램·포트폴리오 관리 비교](../../exam/2026-12-08-it-project-program-portfolio-management/index.md)
>
> 함께 보기: [프로그램 관리와 편익 관리 — 정의·인도·종료 생애주기](../2026-12-10-program-benefits-management-lifecycle/index.md)

## 정리

- 정의는 "투자의 묶음을 전략에 맞춰 **선별·우선순위·균형**하고 주기적으로 다시 짜는 관리"다.
- 목표 **3가지**(Cooper 등): 가치 극대화 · 균형 · 전략 정렬 — "가균전"으로 외운다.
- 절차 **6단계**(GovS 002): 비전 → 정의·계획 → 검증 → 착수 승인 → 감시·분석 → 보고. 앞 셋은
  고르는 일, 뒤 셋은 지켜보는 일이다.
- 표준 번호 **21500 계열**: 21502 프로젝트, 21503 프로그램, 21504 포트폴리오.
- 성공 기준은 층마다 다르다. 산출물(프로젝트) → 편익(프로그램) → 전략 가치(포트폴리오).

## 참고 자료

- [UK Government, GovS 002: Project Delivery — Government Functional Standard v2.1](https://projectdelivery.gov.uk/library-products/government-functional-standard-govs-002-project-delivery/) — §3.3 포트폴리오 정의, §5.1 목적, §5.2 거버넌스, §5.3 포트폴리오 관리 실무 6단계. 본문 직접 열람
- [GOV.UK — Project delivery functional standard (v2.1 게시 2025-09-17)](https://www.gov.uk/government/publications/project-delivery-functional-standard) — 판 이력
- [ISO/TC 258 — ISO 21504:2022 Project, programme and portfolio management — Guidance on portfolio management](https://committee.iso.org/sites/tc258/home/projects/published/iso-21504.html) — 적용 범위(금융 포트폴리오 제외). 2판, 2015판 대체
- [DIN — ISO 21504:2022 목차 PDF](https://www.din.de/de/mitwirken/normenausschuesse/nqsz/veroeffentlichungen/wdc-beuth:din21:351729730/toc-3337553/download) — 5.5 선별·우선순위 기준, 6장 관리 절 7개 하위 절
- [Cooper, R. G., Edgett, S. J., & Kleinschmidt, E. J. (1997). Portfolio Management in New Product Development: Lessons from the Leaders—I. Research-Technology Management, 40(5), 16–28.](https://doi.org/10.1080/08956308.1997.11671152) — 세 가지 목표, 가치·균형 도구
- [Cooper, R. G., Edgett, S. J., & Kleinschmidt, E. J. (1997). Portfolio Management in New Product Development: Lessons from the Leaders—II. Research-Technology Management, 40(6), 43–52.](https://doi.org/10.1080/08956308.1997.11671170) — 전략 정렬, 전략 버킷
- PMI, The Standard for Portfolio Management 4th Edition (ANSI/PMI 08-003-2017, 2017-11) — 원문 미열람. 성과 관리 영역 6가지는 [Augment Consultancy 해설(2026-11-03)](https://augmentconsultancy.com/feed/standard-for-portfolio-management)과 출판사 목차 검색 요약(5~8장 장 제목)으로 교차 확인 (2차 자료). 생애주기 단계 수는 출처마다 4~5단계로 엇갈려 싣지 않았다([SEBoK Portfolio Management](https://sebokwiki.org/wiki/Portfolio_Management)는 4단계)
- [서울특별시 — 정보화사업 사전협의 안내 (2026-04-30 수정)](https://news.seoul.go.kr/gov/archives/1841) — 「전자정부법」 제67조 사전협의, 중복 투자 예방 목적
