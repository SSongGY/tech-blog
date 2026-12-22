---
title: "기출문제 — TAM-SAM-SOM으로 시장 규모를 추정하는 방법"
date: 2026-12-16
categories: [PE]
subcategory: exam
track: exam
exam_kind: short
tags: [정보관리기술사, 기출문제, tam-sam-som, market-sizing, business-case]
description: "TAM-SAM-SOM을 전체·서비스 가능·획득 가능 시장의 세 겹 포함 관계로 정의하고, 각 층을 좁히는 조건과 하향식·상향식 추정 2가지를 가상 IT 서비스 계산으로 보인 뒤, 상향식 추정에 필요한 데이터와 흔한 오류 4가지를 정리한 단답형 답안. 1차 자료가 없어 2차 자료 4건을 교차 확인했다."
difficulty: 중급
environment: ["Wall Street Prep, Market Sizing (2024-09-17 갱신)", "Salesforce, TAM, SAM, and SOM (2025-06-25)", "HubSpot, TAM, SAM & SOM (2026-02-20 갱신)", "Grand Valley State University Muskegon Innovation Hub (2024-03-01)"]
verification: manual-only
verified: true
---

기출문제는 시장 규모를 추정하는 TAM-SAM-SOM 프레임워크를 설명하라고 묻는다. 세 약어를 풀어 쓰고
동심원을 그리는 것까지는 누구나 한다. 점수는 **각 층을 무엇이 좁히는지**, **어느 방향으로 추정하는지**
(하향식·상향식), 그리고 정보관리기술사 답안답게 **추정에 쓰는 데이터가 어디서 오는지**를 쓰는 데서 갈린다.

> 1차 자료 없음. 2차 자료 4건을 교차 확인해 정리했다. (§10)
>
> **실행 검증 없음.** 이 프레임워크를 정의한 표준·공식 문서나 제안자를 밝힌 원 문헌을 찾지 못했다.
> 금융 교육 기관(Wall Street Prep, 2024-09-17 갱신), CRM 업체 블로그 두 곳(Salesforce 2025-06-25,
> HubSpot 2026-02-20 갱신), 대학 창업 지원 조직(Grand Valley State University, 2024-03-01)의 설명을
> 대조했다. 네 곳은 서로를 인용하지 않고 예제도 각자 다르다. 답안의 계산 예시는 **가상 수치**다.

---

## Ⅰ. 정의

TAM-SAM-SOM은 **시장을 전체 시장(TAM) ⊃ 서비스 가능 시장(SAM) ⊃ 획득 가능 시장(SOM)의 세 겹으로
나눠, 기업이 실제로 얻을 수 있는 매출 규모를 단계적으로 좁혀 추정하는 프레임워크**다.

| 층 | 원어 | 네 출처가 공통으로 쓰는 뜻 |
|---|---|---|
| TAM | Total Addressable Market | 경쟁이 없다고 보고 그 제품의 수요 전부를 가질 때의 매출 |
| SAM | Serviceable Available(또는 Addressable) Market | TAM 중 자사의 제품 범위·사업 모델·지역·채널로 **닿을 수 있는** 부분 |
| SOM | Serviceable Obtainable Market | SAM 중 경쟁과 자원을 감안해 **정해진 기간 안에 실제로 얻을 수 있는** 부분 |

SAM의 두 번째 글자는 출처마다 다르다. Wall Street Prep은 Available, HubSpot·Salesforce는 Addressable로
풀어 쓴다. 뜻은 같으므로 답안에서는 둘 다 적어 둔다.

## Ⅱ. 구성요소 — 3개 층과 2가지 추정 방법

![TAM ⊃ SAM ⊃ SOM — 좁히는 조건과 두 가지 추정 방향](fig/tam-sam-som.svg)

> **출처**: [Wall Street Prep, Market Sizing (2024-09-17 갱신)](https://www.wallstreetprep.com/knowledge/tam-market-sizing/) · [Salesforce, TAM, SAM, and SOM (2025-06-25)](https://www.salesforce.com/blog/tam-sam-som/) · [HubSpot, TAM, SAM & SOM (2026-02-20 갱신)](https://blog.hubspot.com/marketing/tam-sam-som) (2차 자료 기반)

### 가. 층을 좁히는 조건

| 단계 | 좁히는 조건 | 계산 형태 (Wall Street Prep) |
|---|---|---|
| TAM | 대상 고객 전체 × 고객당 연간 매출 | 고객 수 × 연간 계약 금액(ACV) |
| TAM → SAM | 제품 범위·사업 모델(GVSU), 지역·공급 능력·인구 특성(Salesforce) | TAM × 서비스 가능 비율 |
| SAM → SOM | 경쟁·가격·자원(Salesforce), 정해진 기간 | SAM × 획득 가능 비율 |

### 나. 추정 방법 2가지

| 구분 | ① 하향식 (Top-down) | ② 상향식 (Bottom-up) |
|---|---|---|
| 출발점 | 업계 보고서·분석 기관의 전체 시장 규모 | 자사 판매 실적, 고객 수, 가격, 전환율 |
| 방향 | 큰 숫자에 비율 가정을 곱해 안으로 좁힌다 | 고객 단위 숫자를 곱해 밖으로 넓힌다 |
| 장점 | 빠르다. 판매 실적이 없는 신제품에 쓸 수 있다 | 근거를 설명하기 쉽다 |
| 약점 | 원 보고서 품질에 좌우되고 과대 추정되기 쉽다 | 조사 시간이 많이 든다 |
| 맞는 상황 | 초기·성장 단계 (WSP) | 단위 경제성이 안정된 기존 기업 (WSP) |

HubSpot과 Salesforce는 **두 방법을 모두 써서 값이 맞는지 대조**하라고 권한다. GVSU는 초기 창업자에게
희망 섞인 하향식 수치보다 상향식 추정을 권한다.

### 다. 가상 계산 — 중소기업용 IT 서비스

다음 수치는 계산 구조를 보이기 위한 **가상 값**이다.

| 층 | 가정 | 계산 | 결과 |
|---|---|---|---|
| TAM | 대상 사업체 20,000곳, 연간 계약 1,200만 원 | 20,000 × 0.12억 원 | 2,400억 원 |
| SAM | 클라우드형만 제공해 구축형을 요구하는 곳 제외, 8,000곳 | 8,000 × 0.12억 원 | 960억 원 |
| SOM | 3년간 영업 인력으로 확보 가능한 400곳 | 400 × 0.12억 원 | 48억 원 (SAM의 5%) |

SAM은 **제품이 무엇을 지원하지 않는가**로, SOM은 **기간과 영업 자원**으로 좁혀졌다. SOM을 "SAM의 5%"처럼
비율만 가정하지 않고 확보 가능한 고객 수에서 거꾸로 구한 것이 상향식 검산이다.

## Ⅲ. 활용과 고려사항

**활용 3가지**

① **IT 서비스 사업 계획**: 신규 서비스의 매출 목표와 투자 규모를 정할 때 SOM을 근거로 쓴다.
② **정보화 사업의 사업성 검토**: 대외 서비스를 만드는 사업이라면 예상 이용 기관·이용자 수를 같은 세 겹으로
나눠, 시스템 용량 산정의 출발점으로 쓸 수 있다.
③ **투자 유치**: Salesforce는 제품 출시·시장 진입·투자 유치 때 숫자를 다시 계산하라고 권한다.

**상향식 추정에 필요한 데이터** — 정보시스템이 갖고 있어야 추정이 된다.

| 필요한 값 | 나오는 곳 |
|---|---|
| 고객 수, 고객당 매출 | CRM·과금 시스템 |
| 전환율 | 영업 파이프라인, 웹·앱 이용 로그 |
| 대상 고객 전체 수 | 공공 통계(사업체 조사 등), 업계 보고서 |

**흔한 오류 4가지**

1. **TAM을 얻을 수 있는 매출로 착각한다** (HubSpot). TAM은 경쟁이 없다는 가정의 상한이다
2. **하향식 수치를 상향식으로 검증하지 않는다** (HubSpot, Salesforce). 보고서 하나의 숫자가 틀리면 세 층이 다 틀린다
3. **진입 장벽과 경쟁사를 빼먹는다** (HubSpot). SOM 계산은 현재 점유율이 유지된다는 가정을 깔고 있다(WSP)
4. **낡은 자료나 서로 다른 기간을 섞는다** (HubSpot). 세 층의 기준 연도와 통화를 맞춘다

> 개념 정리: [시장 규모 추정 TAM-SAM-SOM — 하향식·상향식 추정과 검산](../../it-management/2026-12-17-tam-sam-som-top-down-bottom-up/index.md)

끝

## 답안 작성 메모

- **먼저 쓸 것**: 동심원 모식도와 Ⅰ의 세 줄 정의. 원 옆에 **"무엇이 좁히는가"** 두 줄(제품 범위·채널 / 경쟁·기간)을
  붙이면 정의와 구성요소가 한 그림에 들어간다.
- **점수가 갈리는 지점**:
  - 하향식·상향식 **2가지**를 비교하고 둘을 대조해야 한다는 점까지 쓰는지
  - 계산식을 쓰는지. "고객 수 × 고객당 연간 매출" 한 줄과 가상 예시 한 줄이면 충분하다
  - 정보관리기술사 답안이므로 상향식 추정이 **CRM·과금·이용 로그 데이터**에 기대고 있다는 점을 쓰는지
- **시간이 모자라면**: Ⅱ-다 가상 계산 표를 한 줄로 줄이고 활용 3가지를 ①만 남긴다. 오류 4가지 중 1·2는 남긴다.
- **쓰지 않은 것**: 특정 산업의 실제 시장 규모, "SOM은 SAM의 몇 % 이하가 적정" 같은 기준선은 1차 근거를
  찾지 못해 쓰지 않았다. 프레임워크의 제안자도 네 출처 모두 밝히지 않아 쓰지 않았다.
  가치 기반 추정(value theory) 같은 세 번째 방법을 드는 자료도 있으나 네 출처 중 다룬 곳이 없어 넣지 않았다.
- **개수 정리**: 층 3, 추정 방법 2, 활용 3, 필요한 데이터 3, 흔한 오류 4.

## 참고 자료

- [Wall Street Prep, Market Sizing | Formula + Calculator (2024-09-17 갱신)](https://www.wallstreetprep.com/knowledge/tam-market-sizing/) — TAM·SAM·SOM 계산식(고객 수 × ACV, 비율), 하향식·상향식이 맞는 기업 단계, SOM의 점유율 유지 가정 (2차)
- [C. White, TAM, SAM, and SOM: Made Simple for Growing Businesses, Salesforce (2025-06-25)](https://www.salesforce.com/blog/tam-sam-som/) — SAM·SOM을 좁히는 조건, 하향식·상향식 장단점, 다시 계산할 시점 (2차)
- [C. Chi, TAM, SAM & SOM: What Do They Mean & How Do You Calculate Them?, HubSpot (2026-02-20 갱신)](https://blog.hubspot.com/marketing/tam-sam-som) — 정의, 두 방법의 대조 권고, 흔한 오류 (2차)
- [T. Hopper, Maximizing Market Potential: A Guide for First-Time Entrepreneurs, Grand Valley State University Muskegon Innovation Hub (2024-03-01)](https://www.gvsu.edu/mihub/module/a854b776-f24e-42e9-a289-0d8841a53aa5/post/a9609c39-8eaa-4c30-a2ae-392f781de8d2) — 제품 범위·사업 모델로 SAM을 좁힘, 상향식 추정 권고 (2차)
