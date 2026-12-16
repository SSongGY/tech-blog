---
title: "시장 규모 추정 TAM-SAM-SOM — 하향식·상향식 추정과 검산"
date: 2026-12-17
categories: [PE]
subcategory: it-management
track: pe
tags: [정보관리기술사, it-management, tam-sam-som, market-sizing, 개념정리]
description: "TAM-SAM-SOM을 세 층과 층을 좁히는 조건, 하향식·상향식 추정 2가지로 정리하고, 가상 IT 서비스로 두 방향을 따로 계산해 층마다 배율(TAM 3.33, SAM 1.67, SOM 2.31)을 구해 어느 가정이 어긋났는지 찾는 검산을 보였다. 상향식에 필요한 값이 CRM·과금·이용 로그에서 나온다는 점을 함께 다룬다. 1차 자료가 없어 2차 자료 4건을 교차 확인했다."
difficulty: 중급
feature: market-sizing
environment: ["Python 3.13.5", "Wall Street Prep, Market Sizing (2024-09-17 갱신)", "Salesforce, TAM, SAM, and SOM (2025-06-25)", "HubSpot, TAM, SAM & SOM (2026-02-20 갱신)", "GVSU Muskegon Innovation Hub (2024-03-01)"]
verification: executed
verified: true
topic_id: pe-358
---

> 1차 자료 없음. 2차 자료 4건을 교차 확인해 정리했다.
>
> 이 프레임워크를 정의한 표준이나 공식 문서, 제안자를 밝힌 원 문헌을 찾지 못했다. 금융 교육 기관 1곳(Wall Street Prep,
> 2024-09-17 갱신), CRM 업체 블로그 2곳(Salesforce 2025-06-25, HubSpot 2026-02-20 갱신), 대학 창업 지원 조직 1곳
> (Grand Valley State University, 2024-03-01)의 설명을 2026-12-17에 다시 읽어 대조했다. 네 곳은 서로를 인용하지 않고
> 예제도 각자 다르다. 본문의 계산은 [`code/market_sizing.py`](code/market_sizing.py)로 돌려
> [`code/output.txt`](code/output.txt)에 남긴 값이며, **입력값은 전부 가상**이다. 실제 시장 통계가 아니다.

## 들어가며

새 IT 서비스를 기획하면 경영진은 "이 시장이 얼마나 큰가"를 먼저 묻고, 사업계획서에는 동심원 세 개가 그려진다.
문제는 그 숫자가 업계 보고서 하나에 비율 몇 개를 곱한 값인 경우가 많다는 점이다. 기출문제는 TAM-SAM-SOM을
설명하라고 묻는데, 세 약어를 풀어 쓰는 것으로는 점수 차이가 나지 않는다. **층을 무엇이 좁히는지**, **두 방향의 추정을
어떻게 맞춰 보는지**, 그리고 정보관리기술사답게 **추정에 쓰는 값이 어느 시스템에서 나오는지**를 써야 한다.

## 정의

**TAM-SAM-SOM은 시장을 전체 시장(TAM) ⊃ 서비스 가능 시장(SAM) ⊃ 획득 가능 시장(SOM)의 세 겹으로 나눠,
기업이 정해진 기간 안에 실제로 얻을 수 있는 매출 규모를 단계적으로 좁혀 추정하는 프레임워크다.**

| 층 | 원어 | 네 출처가 공통으로 쓰는 뜻 |
|---|---|---|
| TAM | Total Addressable Market | 경쟁이 없다고 보고 그 제품의 수요 전부를 가질 때의 매출 |
| SAM | Serviceable Available / Addressable Market | TAM 중 자사의 제품 범위·사업 모델·지역으로 닿을 수 있는 부분 |
| SOM | Serviceable Obtainable Market | SAM 중 경쟁과 자원을 감안해 정해진 기간에 실제로 얻을 수 있는 부분 |

SAM의 가운데 단어는 출처마다 다르다. Salesforce는 Available, HubSpot과 GVSU는 Addressable로 쓰고, Wall Street Prep은
한 글 안에서 Available과 Attainable을 섞어 쓴다. 정의가 정립되는 중인 용어이므로 답안에는 두 표기를 함께 적는다.

## 등장 배경

사업 계획의 매출 목표는 오랫동안 **업계 보고서의 전체 시장 × 목표 점유율**로 정해졌다. 이 방식은 "1%만 가져가도
얼마"라는 식으로, 그 1%를 누가 어떻게 가져오는지에 대한 설명이 빠진다. HubSpot이 흔한 오류 첫 번째로 TAM을 얻을 수
있는 매출로 착각하는 것을 드는 이유다. TAM-SAM-SOM은 그 사이에 **제품이 닿을 수 있는 범위(SAM)** 와 **실제로 얻을
수 있는 범위(SOM)** 를 끼워 넣어, 숫자 하나에 몰려 있던 가정을 층마다 드러나게 했다. 층이 나뉘면 어느 가정이 틀렸는지
따로 따질 수 있다.

## 구성요소 — 3개 층, 2가지 추정 방향

**층을 좁히는 조건 2단계**

| 단계 | 좁히는 조건 | 출처 |
|---|---|---|
| TAM → SAM | 경쟁·지역·공급 능력·인구 특성 | Salesforce |
| | 전문 분야·지역의 제약 | HubSpot |
| | 가치 제안과 사업 모델 | GVSU |
| SAM → SOM | 가격·추세·경쟁·마케팅 예산·영업 인력, 정해진 기간 | Salesforce |
| | 독점이 아니면 SAM 전부를 얻을 수 없다 | HubSpot |

**추정 방향 2가지**

| 구분 | ① 하향식 (Top-down) | ② 상향식 (Bottom-up) |
|---|---|---|
| 출발점 | 외부 보고서의 전체 시장 규모 | 고객 수 × 고객당 매출 |
| 계산 | TAM × 서비스 가능 비율 × 획득 가능 비율 (WSP) | 고객 단위 숫자를 곱해 올라간다 |
| 장점 | 빠르고, 판매 실적이 없는 신제품에도 쓴다 (Salesforce) | 근거를 설명하기 쉽다 (HubSpot) |
| 약점 | 원 자료 품질에 좌우되고 과대 추정되기 쉽다 (Salesforce) | 시간이 들고 고객 데이터가 필요하다 (HubSpot) |
| 맞는 단계 | 초기·성장 단계 (WSP) | 단위 경제성이 안정된 기업 (WSP), 초기 창업자에게도 권고 (GVSU) |

## 도식

![TAM ⊃ SAM ⊃ SOM — 좁히는 조건과 두 추정 방향](fig/tam-sam-som-two-directions.svg)

> **출처**: [Wall Street Prep, Market Sizing (2024-09-17 갱신)](https://www.wallstreetprep.com/knowledge/tam-market-sizing/) · [Salesforce, TAM, SAM, and SOM (2025-06-25)](https://www.salesforce.com/blog/tam-sam-som/) · [HubSpot, TAM, SAM & SOM (2026-02-20 갱신)](https://blog.hubspot.com/marketing/tam-sam-som) (2차 자료 기반)

답안지에는 동심원 셋을 그리고 원 사이에 좁히는 조건을 한 줄씩 적은 뒤, 바깥에서 안으로 향하는 화살표(하향식)와
안에서 밖으로 향하는 화살표(상향식)를 하나씩 그린다.

## 직접 계산 — 두 방향을 따로 구해 맞춰 보기

HubSpot은 하향식으로 시작해 상향식으로 검증하고, 두 값이 비슷하면 확신을 높이고 크게 다르면 원인을 조사하라고 권한다.
가상의 중소 제조업용 클라우드 업무 시스템(고객당 연간 계약 1,200만 원)으로 이 검산을 해 봤다. 단위는 억 원이다.

```text
[하향식] 업계 보고서 × 비율 가정
  TAM = 보고서 시장 6,000
  SAM = TAM × 30% = 1,800.0
  SOM = SAM × 5% = 90.0

[상향식] 고객 수 × 고객당 매출
  TAM = 15,000곳 × 0.12억 = 1,800.0
  SAM = 9,000곳 × 0.12억 = 1,080.0
    1년차 말 고객 = 120.0곳
    2년차 말 고객 = 228.0곳
    3년차 말 고객 = 325.2곳
  SOM = 325.2곳 × 0.12억 = 39.0  (SAM 의 3.6%)
```

상향식의 SOM은 연간 리드 3,000건 × 전환율 4%로 매년 120곳을 얻고, 해마다 10%가 해지한다고 두고 3년을 쌓았다.

```text
[검산] 하향식 ÷ 상향식
  TAM  하향식  6,000.0  상향식  1,800.0  배율 3.33
  SAM  하향식  1,800.0  상향식  1,080.0  배율 1.67
  SOM  하향식     90.0  상향식     39.0  배율 2.31
  SOM 의 SAM 대비 비율  하향식 5.0%  상향식 3.6%
  SOM 세 값  하향식 90.0  상향식 39.0  작년 점유율 32.4
```

SOM이 2.31배 차이 나므로 원인을 층별로 나눠 본다. TAM 배율 3.33은 두 추정이 **시장의 경계를 다르게 잡았다**는 뜻이다.
보고서는 중소기업 업무용 SaaS 전체를, 상향식은 대상 업종 사업체만 셌다. SAM 배율이 1.67로 줄어든 것은 하향식의 30%가
그 차이를 일부 흡수했기 때문이다. 나머지는 SOM 비율(5.0% 대 3.6%)에서 나온다. 하향식은 해지를 고려하지 않은 비율 가정이었다.
HubSpot이 제시하는 세 번째 방식(작년 매출 ÷ 작년 SAM로 구한 점유율 3.0% × 올해 SAM)은 32.4억으로 상향식에 가깝다.

## 비교

| 구분 | 하향식 | 상향식 | 작년 점유율 방식 (HubSpot) |
|---|---|---|---|
| 핵심 입력 | 보고서 시장 규모, 비율 2개 | 사업체 수, 수용 비율, 리드·전환율·해지율, 계약 금액 | 작년 매출, 작년 SAM, 올해 SAM |
| 입력이 나오는 곳 | 외부 보고서 | 공공 통계, CRM, 과금 시스템, 이용 로그 | 과금 시스템, 이전 추정 |
| 판매 실적 필요 | 없다 | 있으면 정확하다 | 반드시 있어야 한다 |
| 틀리는 방식 | 비율 가정이 근거 없이 커진다 | 리드·전환율이 실제와 다르다 | 점유율이 유지된다는 가정 (WSP도 같은 가정을 지적) |
| 계산 결과 (가상) | 90.0억 | 39.0억 | 32.4억 |

세 방식은 서로 대체하는 것이 아니라 **같은 숫자를 다른 쪽에서 재는 것**이다. 한 방식의 값만 낸 사업계획서는 검산되지 않은 것이다.

## 적용 시 고려사항

**① 시장의 경계를 먼저 문장으로 정한다.** 계산의 TAM 배율 3.33은 산수가 틀려서가 아니라 무엇을 시장으로 볼지가 달라서
생겼다. 대상 고객·지역·제품 범주를 한 문장으로 적고 두 방향이 같은 문장을 쓰는지 확인한다.

**② 상향식에 쓸 데이터를 시스템에서 뽑을 수 있게 한다.** 리드 수와 전환율은 CRM 영업 파이프라인, 해지율과 계약 금액은
과금 시스템, 수용 비율은 웹·앱 이용 로그와 설문에서 나온다. 이 값들이 정의가 맞춰진 채 쌓여 있지 않으면 상향식 추정은
매번 수작업이 된다. 정보관리 관점에서 TAM-SAM-SOM은 데이터 요구사항 목록이기도 하다.

**③ 기준 시점과 기간을 맞춘다.** HubSpot은 낡은 자료나 서로 다른 시점의 자료를 섞는 것을 오류로 든다. SOM은 "3년 안"처럼
기간이 붙어야 뜻이 있고, 해지를 빼지 않으면 기간이 길수록 부풀어 오른다.

**④ 다시 계산할 시점을 정한다.** Salesforce는 숫자를 주기적으로 다시 보라고 권한다. 작년 점유율 방식은 직전 추정이
있어야 하므로, 추정값과 그때의 가정을 함께 기록해 두어야 다음 해의 검산이 된다.

> 기출 답안: [기출문제 — 시장 규모 추정 프레임워크 TAM-SAM-SOM](../../exam/2026-12-16-tam-sam-som-market-sizing/index.md)

## 정리

- **정의**: 시장을 TAM ⊃ SAM ⊃ SOM 세 겹으로 좁혀 정해진 기간에 얻을 수 있는 매출을 추정하는 프레임워크.
- **3층·2조건·2방향** — 층은 TAM·SAM·SOM, 좁히는 조건은 "닿을 수 있는가(제품 범위·지역)"와 "얻을 수 있는가(경쟁·자원·기간)",
  방향은 하향식(밖 → 안)과 상향식(안 → 밖).
- **검산은 층별 배율로** — 두 방향의 값을 층마다 나누면 경계 차이인지 비율 가정인지 갈린다.
- **상향식 데이터 3곳** — CRM(리드·전환율), 과금(계약 금액·해지율), 이용 로그·공공 통계(수용 비율·대상 수).

## 참고 자료

- [Wall Street Prep, Market Sizing | Formula + Calculator (2024-09-17 갱신)](https://www.wallstreetprep.com/knowledge/tam-market-sizing/) — TAM = 고객 수 × 연간 계약 금액, SAM·SOM의 비율 계산, 하향식·상향식이 맞는 기업 단계, SOM의 점유율 유지 가정 (2차)
- [C. White, TAM, SAM, and SOM: Made Simple for Growing Businesses, Salesforce (2025-06-25)](https://www.salesforce.com/blog/tam-sam-som/) — SAM·SOM을 좁히는 조건, 하향식·상향식 장단점, 주기적 재계산 (2차)
- [C. Chi, TAM, SAM & SOM: What Do They Mean & How Do You Calculate Them?, HubSpot (2026-02-20 갱신)](https://blog.hubspot.com/marketing/tam-sam-som) — 두 방법의 대조 권고, 작년 점유율 방식의 SOM, 흔한 오류 4가지 (2차)
- [T. Hopper, Maximizing Market Potential: A Guide for First-Time Entrepreneurs, GVSU Muskegon Innovation Hub (2024-03-01)](https://www.gvsu.edu/mihub/module/a854b776-f24e-42e9-a289-0d8841a53aa5/post/a9609c39-8eaa-4c30-a2ae-392f781de8d2) — 가치 제안·사업 모델로 SAM을 좁힘, 상향식 우선 권고 (2차)
- 전체 소스: [`code/market_sizing.py`](code/market_sizing.py) · 실행 기록: [`code/output.txt`](code/output.txt)
