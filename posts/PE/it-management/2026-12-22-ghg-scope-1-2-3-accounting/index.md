---
title: "온실가스 배출 산정 Scope 1·2·3 — GHG Protocol이 배출을 나누고 계산하는 기준"
date: 2026-12-22
categories: [PE]
subcategory: it-management
track: pe
tags: [정보관리기술사, it-management, ghg-protocol, scope-3, ifrs-s2, 개념정리]
description: "GHG Protocol 기업 표준·Scope 2 지침·Scope 3 표준 원문을 근거로 Scope 1·2·3의 구분 기준, 산정 5단계와 활동량×배출계수, 위치 기반·시장 기반 Scope 2의 이중 보고, Scope 3 15개 범주와 범주 1의 산정 방법 4가지를 정리하고, IFRS S2가 이 체계를 어떻게 공시 의무로 끌어오는지 잇는다."
difficulty: 중급
feature: ghg-scope-accounting
environment: ["GHG Protocol Corporate Standard (2004 개정판)", "GHG Protocol Scope 2 Guidance (2015)", "GHG Protocol Scope 3 Standard (2011)", "Technical Guidance for Calculating Scope 3 Emissions v1.0", "IFRS S2 (ISSB, 2023-06)"]
verification: manual-only
verified: true
topic_id: pe-370
---

> 실행 검증 없음. 계산할 대상이 없는 개념 글이라 공식 문서 원문을 근거로 정리했다.
>
> 근거는 GHG Protocol의 기업 표준(Corporate Standard)·Scope 2 지침·Scope 3 표준·Scope 3 산정 기술 지침 PDF 원문과,
> IFRS 재단이 IFRS S2 29(a)와 B32를 그대로 옮겨 실은 TIG 회의 자료다. 쪽 번호는 각 PDF의 인쇄 쪽이다.

## 들어가며

이번 글에서는 기업의 온실가스 배출을 세 범위로 나누고 배출량을 계산하는 기준인 Scope 1·2·3을 다룬다.

다음 상황을 가정해 보자. ESG 공시를 맡은 담당자가 온실가스 배출량을 내라는 요청을 받고 공장의 연료 사용량과 본사
전기 요금 고지서를 모아 엑셀로 합산했다. 검증인은 외주 생산과 물류, 클라우드 사용에서 나온 배출은 어디 있느냐고 묻는다.
그 자료는 구매 시스템과 협력사에 흩어져 있어 담당자는 부서마다 메일을 돌리며 처음부터 다시 모은다. 배출을 어디까지,
어떤 식으로 셀지 정한 것이 GHG Protocol의 Scope 체계이고, 국제 기후 공시 기준인 IFRS S2도 이를 그대로 가져다 쓴다.
시험에서는 ESG 지표나 탄소중립 IT 문항의 배경 지식으로 묻고, Scope마다 **데이터 원천이 어디에 있는지**가 답안의 축이 된다.

## 정의

**Scope 1·2·3은 GHG Protocol이 기업의 온실가스 배출을 배출원이 누구의 소유·통제 아래 있는지와 무엇 때문에 생겼는지에
따라 직접 배출(Scope 1), 구매 에너지의 간접 배출(Scope 2), 그 밖의 가치사슬 간접 배출(Scope 3)로 나눈 산정 범위다.**

기업 표준 4장(운영 경계 설정, 25쪽)의 정의는 다음과 같다.

| 범위 | 기업 표준의 정의 | 보고 의무 (기업 표준) |
|---|---|---|
| Scope 1 | 회사가 소유하거나 통제하는 배출원에서 나오는 직접 배출 | 필수 |
| Scope 2 | 회사가 사서 쓰는 전기의 생산에서 나오는 배출. 실제 배출은 발전소에서 일어난다 | 필수 |
| Scope 3 | 회사 활동의 결과지만 회사가 소유·통제하지 않는 배출원에서 나오는 그 밖의 간접 배출 | 선택 |

기업 표준은 Scope 1·2를 **두 회사가 같은 Scope로 같은 배출을 세지 않도록** 정의했다고 밝힌다. 반대로 Scope 3는
협력사의 Scope 1·2가 우리 회사의 Scope 3가 되는 구조라, 회사를 넘어서는 중복 계상을 처음부터 전제한다.

## 등장 배경

배출량을 공장 굴뚝 기준으로만 세면 두 가지가 빠진다. 전기를 많이 쓰는 사무·IT 중심 기업은 직접 배출이 거의 없어
감축 대상이 보이지 않고, 생산을 외주로 돌리면 배출이 장부에서 사라진다. 기업 표준(2004 개정판)은 교토의정서
6개 가스(CO2·CH4·N2O·HFCs·PFCs·SF6)를 대상으로 Scope 1·2를 의무로 두고 Scope 3를 선택으로 열어 두었다.

그 뒤 두 지침이 빈칸을 채웠다. **Scope 3 표준(2011)** 은 선택이던 Scope 3를 15개 범주로 나누고, 이 표준에 맞춰
보고하려면 모든 Scope 3를 산정하고 제외한 것은 밝히고 이유를 대도록 했다(6장). **Scope 2 지침(2015)** 은
재생에너지 구매 계약이 늘자 Scope 2를 두 가지 방법으로 각각 산정해 보고하게 했다.

## 구성요소 / 절차

### 가. 경계 2가지

| 경계 | 무엇을 정하는가 | 방법 |
|---|---|---|
| 조직 경계 (기업 표준 3장) | 어느 사업체까지 내 배출로 넣는가 | 지분율 방식, 통제 방식(재무 통제·운영 통제) 중 하나를 골라 그룹 전체에 똑같이 적용 |
| 운영 경계 (기업 표준 4장) | 그 안의 배출을 어느 Scope로 나누는가 | Scope 1·2·3 |

조직 경계가 먼저다. 같은 임차 건물의 전기도 통제 방식에 따라 Scope 2가 되기도, Scope 3 범주 8(상류 임차 자산)이
되기도 한다.

### 나. 산정 절차 5단계

기업 표준 6장(40쪽)은 배출량 계산을 5단계로 둔다.

| 단계 | 내용 |
|---|---|
| ① 배출원 식별 | 고정 연소·이동 연소·공정·탈루 4가지 배출원 범주로 나눈다 |
| ② 산정 방법 선택 | 직접 측정 또는 계산 |
| ③ 활동량 수집과 배출계수 선택 | 연료 사용량·전력 사용량 등 활동량과, 이를 배출량으로 바꾸는 계수 |
| ④ 계산 도구 적용 | 활동량 × 배출계수 |
| ⑤ 전사 집계 | 사업장 값을 조직 경계에 맞춰 합산 |

Scope 3 산정 기술 지침은 **활동량**을 "배출을 일으키는 활동의 정량 척도"(연료 리터, 구매 자재 kg), **배출계수**를
"활동량을 배출량으로 바꾸는 계수"(연료 1리터당 kg CO2)로 정의한다.

### 다. Scope 2의 산정 방법 2가지

| 방법 | 무엇을 반영하는가 | 배출계수 |
|---|---|---|
| 위치 기반 | 전기를 쓴 지역 전력망의 평균 배출 집약도 | 주로 전력망 평균 계수 |
| 시장 기반 | 회사가 계약으로 고른 전기 | 에너지 속성 인증서(REC·GO 등), 전력구매계약(PPA), 공급사별 배출률, 잔여 믹스 |

Scope 2 지침 7장은 두 값을 **각각 산정하고 방법 이름을 붙여 보고**하게 한다(이중 보고). 시장 기반에 쓰는 계약은
**품질 기준 8가지**를 충족해야 한다. 계약 정보가 없는 사업장은 잔여 믹스(residual mix, 계약으로 이미 팔린 전기를 뺀 나머지 전기의 평균 배출률)나 위치 기반 계수로 채워도 위반이 아니다.

### 라. Scope 3 범주 15가지

Scope 3 표준은 상류·하류를 **회사의 거래 방향**으로 가른다. 사거나 얻은 재화·서비스에 관련된 것이 상류(1~8),
판 재화·서비스에 관련된 것이 하류(9~15)다(표 5.3, 32쪽). 범주 목록은 아래 도식에 있다.

범주 1(구매 재화·서비스)의 산정 방법은 산정 기술 지침(21쪽)에 4가지로 나온다.

| 방법 | 데이터 | 정밀도 |
|---|---|---|
| ① 공급사 특정 방법 | 공급사가 낸 제품 단위 요람-출하(cradle-to-gate) 배출 | 높음 |
| ② 혼합 방법 | 공급사의 Scope 1·2 배분값 + 공급사 활동량 + 빈 곳은 2차 데이터 | ↑ |
| ③ 평균 데이터 방법 | 구매 물량(kg 등) × 산업 평균 계수 | ↓ |
| ④ 지출 기반 방법 | 구매 금액 × 금액당 산업 평균 계수 | 낮음 |

## 도식

![Scope 1·2·3의 가치사슬 위치와 산정식](fig/ghg-scope-value-chain.svg)

> **출처**: [GHG Protocol Corporate Standard — Chapter 4 Setting Operational Boundaries, Chapter 6 Identifying and Calculating GHG Emissions](https://ghgprotocol.org/corporate-standard) · [GHG Protocol Scope 3 Standard — Table 5.3 List of scope 3 categories](https://ghgprotocol.org/corporate-value-chain-scope-3-standard) · [GHG Protocol Scope 2 Guidance — Chapter 4 Scope 2 Accounting Methods](https://ghgprotocol.org/scope_2_guidance)

답안지에는 가운데 상자 하나에 Scope 1·2를 위아래로 넣고, 왼쪽에 상류 1~8, 오른쪽에 하류 9~15를 두면 된다.
아래에 산정식 한 줄을 붙여 원천이 회사 밖으로 갈수록 추정이 늘어난다는 것을 적는다.

## 비교

### Scope 1·2·3 비교

| 구분 | Scope 1 | Scope 2 | Scope 3 |
|---|---|---|---|
| 배출원의 소유·통제 | 회사 | 발전사 등 타사 | 타사 |
| 기업 표준의 보고 | 필수 | 필수 | 선택 (Scope 3 표준 적합 보고는 필수) |
| 데이터 원천 | 연료 구매, 설비 계량 | 전력·스팀 계량, 전력 계약 | 구매·물류·판매 시스템, 협력사 제출 |
| 대표 IT 수단 | 설비 계측, 연료 관리 시스템 | 스마트 미터, 계약 관리 | 공급망 데이터 교환, 지출 분석 |
| 불확실성 | 낮음 | 중간 (계수 선택에 따라 갈림) | 높음 (추정 비중이 큼) |

### GHG Protocol과 IFRS S2의 관계

| 구분 | GHG Protocol | IFRS S2 |
|---|---|---|
| 성격 | 산정 기준 (어떻게 세는가) | 공시 기준 (무엇을 내는가) |
| Scope 3 | 15개 범주 정의 | 29(a)(i)이 Scope 1·2·3 총배출량(tCO2e) 공시를 요구하고, B32가 15개 범주를 모두 검토하게 한다 |
| 범주 공시 | 범주별 보고 | 29(a)(vi)(1)이 포함한 범주를 밝히게 한다 |
| 개정 | Scope 2 지침 개정안 공개 의견 수렴 (2025-10-20~2026-01-31) | 온실가스 공시 개정 (2025-12 발행, 2027-01-01 이후 시작 회계연도 시행) |

IFRS S2 부록 A는 Scope 3를 정의하면서 Scope 3 표준(2011)의 범주를 그대로 가리킨다. 공시 기준이 산정 기준을
새로 만들지 않고 GHG Protocol에 맡긴 것이다.

## 적용 시 고려사항

- **조직 경계를 먼저 고정한다.** 지분율·재무 통제·운영 통제 중 무엇을 쓰느냐에 따라 같은 시설이 Scope 1·2에서
  Scope 3로 옮겨 간다. 기업 표준은 고른 방식을 그룹의 모든 층에 똑같이 적용하라고 한다. 계열사마다 다르면
  합산한 숫자가 맞지 않는다.
- **배출계수를 버전으로 관리한다.** 같은 활동량이라도 계수 판이 바뀌면 배출량이 바뀐다. 활동량·계수·계수 출처와
  판·산정식을 함께 보관해야 감축이 실제 감축인지 계수 변경 탓인지 구분되고, 제3자 검증에서 같은 숫자를 다시 낼 수 있다.
- **Scope 3는 큰 항목부터 1차 데이터로 바꾼다.** 산정 기술 지침은 배출 비중이 큰 활동에 더 정밀한 방법을 쓰고
  작은 활동은 2차 계수로 처리하라고 한다. 지출 기반 방법만 쓰면 협력사가 감축해도 구매 금액이 그대로인 한
  숫자가 움직이지 않는다.
- **Scope 2는 두 값을 모두 만든다.** 시장 기반 값만 관리하면 인증서 구매로 숫자가 줄어든 것인지, 사용 전력이
  줄어든 것인지 구분되지 않는다. 전력 계량 데이터와 계약 데이터를 따로 두고 두 방법을 모두 돌리는 구조가 필요하다.
- **IT 자체의 배출도 들어간다.** 자체 데이터센터 전력은 Scope 2, 클라우드 이용은 Scope 3(구매 서비스)에 들어간다.
  소프트웨어 단위의 감축 지표는 [소프트웨어 탄소 집약도(SCI)](../../system/2026-12-22-software-carbon-intensity-sci/index.md)가 따로 다룬다.

## 정리

- **Scope 3가지**: 직접(1) · 구매 에너지 간접(2) · 그 밖의 가치사슬 간접(3). 1·2 필수, 3은 기업 표준에서 선택
- **경계 2가지**: 조직 경계(지분율·재무 통제·운영 통제) → 운영 경계(Scope)
- **산정 5단계**: 식별 → 방법 선택 → 활동량·계수 → 계산 → 집계. 핵심식은 **활동량 × 배출계수**
- **Scope 2 방법 2가지**: 위치 기반 · 시장 기반, 이중 보고, 계약 품질 기준 8가지
- **Scope 3 범주 15개**: 상류 8(1~8) · 하류 7(9~15). 범주 1 산정 방법 4가지는 공급사 특정 → 혼합 → 평균 데이터 → 지출 기반

> 기출 답안: [기출문제 — ESG 경영의 정의·목표, 주요 지표, 목표 달성을 지원하는 정보기술](../../exam/2026-12-21-esg-management-indicators-it/index.md)

## 참고 자료

- [GHG Protocol, A Corporate Accounting and Reporting Standard (Revised Edition, 2004)](https://ghgprotocol.org/corporate-standard) — 6개 가스, 조직 경계(3장), Scope 정의(4장, 25쪽), 산정 5단계(6장, 40쪽)
- [GHG Protocol Scope 2 Guidance (2015)](https://ghgprotocol.org/scope_2_guidance) — 위치 기반·시장 기반 방법(4장), 이중 보고(7장), 품질 기준 8가지, 개정안 의견 수렴(2025-10-20~2026-01-31)
- [GHG Protocol Corporate Value Chain (Scope 3) Accounting and Reporting Standard (2011)](https://ghgprotocol.org/corporate-value-chain-scope-3-standard) — 상류·하류 구분, 15개 범주(표 5.3), 제외 사유 공개 요구(6장)
- [GHG Protocol, Technical Guidance for Calculating Scope 3 Emissions (version 1.0)](https://ghgprotocol.org/sites/default/files/standards/Scope3_Calculation_Guidance_0.pdf) — 활동량·배출계수 정의, 범주 1 산정 방법 4가지(21쪽)
- [IFRS Foundation TIG 자료, Scope 3 GHG emissions applying IFRS S2 (2025-11)](https://www.ifrs.org/content/dam/ifrs/meetings/2025/november/tig/ap3-scope-3-ghg-emissions-applying-ifrs-s2.pdf) — IFRS S2 29(a)(i)·29(a)(vi)(1)·B32·부록 A 원문 인용
- [ISSB, Amendments to Greenhouse Gas Emissions Disclosures (2025-12)](https://www.ifrs.org/projects/completed-projects/2025/amendments-to-disclosure-of-greenhouse-gas-emissions-s2.html) — 2027-01-01 이후 시작 회계연도 시행, 조기 적용 허용
