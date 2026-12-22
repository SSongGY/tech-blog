---
title: "기출문제 — ESG 경영의 목표와 주요 지표, 이를 지원하는 정보기술"
date: 2026-12-21
categories: [PE]
subcategory: exam
track: exam
exam_kind: essay
tags: [정보관리기술사, 기출문제, esg, ghg-protocol, ifrs-s2, green-it]
description: "ESG 경영을 정의하고 목표를 세 영역과 경영 목표로 나눈 뒤, K-ESG 61개 진단항목과 IFRS S2 기후 지표로 주요 지표를 정리하고, 수집·산정·활용·그린 IT 네 갈래로 목표 달성을 지원하는 정보기술을 쓴 답안."
difficulty: 중급
environment: ["IFRS S1·S2 (ISSB, 2023-06 발행, 2024-01-01 시행)", "IFRS S2 GHG 배출 공시 개정 (2025-12, 2027-01-01 시행)", "GHG Protocol Corporate Standard (2004 개정판), Scope 3 Standard (2011)", "K-ESG 가이드라인 v1.0 (산업통상자원부, 2021-12-01)", "IFRS Sustainability Disclosure Taxonomy 2024 (2024-04-30)", "GSF SCI Specification 1.1.0 · ISO/IEC 21031:2024", "ISO/IEC 30134-2:2026"]
verification: manual-only
verified: true
---

기출문제에서 ESG 경영을 세 갈래로 묻는다. (가)는 정의와 목표, (나)는 주요 지표, (다)는 목표 달성을 지원하는
정보기술이다. 문항이 나눈 순서대로 Ⅱ·Ⅲ·Ⅳ에 쓴다. 이 문제는 경영 문항처럼 보이지만 배점의 무게는 (다)에 있다.
(가)·(나)를 제도 설명으로 채우면 경영학 답안이 되고, 정보관리기술사 답안은 **지표가 숫자로 나오려면 어떤
데이터를 어디서 모아 어떻게 산정·검증하는가**로 (나)와 (다)를 이어야 한다.

> 실행 검증 없음. 공개 문서 근거만으로 정리했다.
>
> 지표 체계는 ISSB의 IFRS S1·S2와 산업통상자원부 K-ESG 가이드라인, 온실가스 산정은 GHG Protocol, 공시
> 디지털화는 IFRS 지속가능성 공시 택소노미, 그린 IT는 Green Software Foundation의 SCI 명세와 ISO/IEC 30134를
> 근거로 썼다. "ESG 경영"의 정의는 표준으로 정해진 것이 없어 출처별 관점을 함께 적었다. 시장 규모나 효과 수치는
> 1차 출처가 없어 싣지 않았다.

---

## Ⅰ. 개요

### 가. ESG가 경영 과제가 된 경위

ESG라는 묶음 용어는 2004년 UN 글로벌 콤팩트가 금융기관들과 함께 낸 보고서 *Who Cares Wins*에서 투자 판단에
환경·사회·지배구조 요소를 넣자고 제안하면서 쓰이기 시작했다. 출발점이 **투자자의 판단 기준**이었다는 점이
중요하다. 기업 입장에서 ESG는 사회공헌 활동이 아니라, 자금 조달과 평가에 쓰이는 **숫자를 내야 하는 의무**로
바뀌어 왔다.

### 나. 공시 의무화로 바뀐 것

ISSB가 2023년 6월 IFRS S1(일반 요구사항)·S2(기후 관련 공시)를 발행했고, 2024년 1월 1일 이후 시작하는
회계연도부터 시행된다. 국내는 금융위원회 최종안(2026-07-08)에 따라 2028년(2027 회계연도분)부터 연결자산
10조원 이상 상장사에 지속가능성 공시가 의무화된다. **재무제표처럼 검증받는 숫자**가 되면서, 지표를 산출하는
정보시스템의 정확성과 추적 가능성이 경영 과제가 되었다.

## Ⅱ. (가) ESG 경영의 정의 및 목표

### 가. 정의

**ESG 경영**은 기업이 환경(Environment)·사회(Social)·지배구조(Governance) 요소를 위험과 기회로 식별해 전략과
의사결정에 반영하고, 그 성과를 측정·공시해 장기 기업가치와 이해관계자 신뢰를 높이는 경영 방식이다.

정의는 표준으로 하나로 정해져 있지 않고, 관점에 따라 두 가지로 갈린다.

| 관점 | 무엇을 중대하다고 보는가 | 대표 기준 |
|---|---|---|
| 재무 중대성 | ESG 요소가 **기업**의 현금흐름·자금 조달·자본 비용에 주는 영향 | ISSB IFRS S1·S2 |
| 영향 중대성 | 기업이 **환경·사회**에 주는 영향 | GRI Standards (2021 개정) |
| 이중 중대성 | 위 둘을 모두 | EU ESRS |

답안에서는 위 정의 한 줄을 쓰고 "재무 중대성(ISSB)과 영향 중대성(GRI)을 함께 보는 추세"라고 붙이면 된다.

### 나. 목표 — 영역별 3가지 + 경영 목표 3가지

| 구분 | 목표 | 내용 |
|---|---|---|
| ① 환경(E) | 탄소 감축·자원 순환 | 온실가스 배출 감축, 재생에너지 전환, 폐기물·용수 관리 |
| ② 사회(S) | 사람과 공급망에 대한 책임 | 산업안전, 인권, 다양성, 협력사 동반성장, 정보보호 |
| ③ 지배구조(G) | 투명하고 견제되는 의사결정 | 이사회 독립성, 윤리·준법, 감사 기능 |
| ④ 재무 | 장기 기업가치 | 기후 위험으로 인한 손실 회피, 자금 조달 비용 관리 |
| ⑤ 규제 | 공시·실사 의무 이행 | IFRS S2·KSSB 공시, 공급망 실사 요구 대응 |
| ⑥ 신뢰 | 이해관계자 신뢰 | 투자자·고객·평가기관의 평가, 그린워싱 논란 회피 |

①~③은 **무엇을 개선하는가**, ④~⑥은 **왜 개선하는가**다. 두 층을 같이 써야 목표가 선언이 아니라 경영 목표가 된다.

## Ⅲ. (나) ESG 경영의 주요 지표

### 가. K-ESG 가이드라인 — 4개 영역 61개 진단항목

산업통상자원부가 2021년 12월 1일 발표한 K-ESG 가이드라인은 국내외 13개 평가기관(DJSI·MSCI·EcoVadis·GRI 등)의
3,000여 개 지표를 분석해 공통 항목을 추렸다. 국내 기업이 자가진단에 쓰는 기준이다.

| 영역 | 항목 수 | 대표 지표(예) |
|---|---|---|
| 정보공시(P) | 5 | 공시 형식·내용 범주·주기, 검증 |
| 환경(E) | 17 | 온실가스 배출량(Scope 1·2·3), 에너지 사용량, 재생에너지 비율, 용수·폐기물 |
| 사회(S) | 22 | 산업재해율, 정규직 비율, 여성 구성원 비율, 협력사 ESG 지원, 정보보호 시스템·개인정보 침해 |
| 지배구조(G) | 17 | 사외이사 비율, 이사회 성별 다양성, 이사회 안건 처리, 윤리규범 위반 공시 |

가이드라인은 항목별 **가중치를 제시하지 않았다.** 업종마다 중요한 항목이 다르므로, 기업이 중대성 평가로
자기 업종의 핵심 지표를 골라야 한다는 뜻이다.

### 나. IFRS S2 기후 지표 — 산업 공통 7가지

공시 의무가 붙는 쪽은 IFRS S2(국내는 KSSB 기준)이다. S2는 모든 산업에 공통으로 다음 지표를 요구한다.

| 지표 | 내용 |
|---|---|
| ① 온실가스 배출량 | Scope 1·2·3 총배출량(tCO2e), GHG Protocol Corporate Standard(2004)로 측정 |
| ② 전환 위험 | 전환 위험에 취약한 자산·사업 활동의 규모 |
| ③ 물리적 위험 | 물리적 위험에 취약한 자산·사업 활동의 규모 |
| ④ 기후 기회 | 기후 관련 기회에 부합하는 자산·사업 활동의 규모 |
| ⑤ 자본 배치 | 기후 위험·기회에 투입한 자본 지출·금융·투자 |
| ⑥ 내부 탄소 가격 | 의사결정에 적용하는 내부 탄소 가격 |
| ⑦ 보상 | 경영진 보상 중 기후 성과와 연동된 부분 |

### 다. 온실가스 지표의 산정 범위 — Scope 1·2·3

| 범위 | 무엇 | 데이터 원천 |
|---|---|---|
| Scope 1 | 소유·통제하는 시설의 직접 배출 (연료 연소, 공정) | 설비 계량, 연료 구매 기록 |
| Scope 2 | 구매한 전기·스팀·열·냉각의 간접 배출 | 전력 계량, 공급자별 배출계수 |
| Scope 3 | 가치사슬 전반의 기타 간접 배출, **15개 범주** | 구매 내역, 협력사 제공 데이터, 추정 모델 |

Scope 3가 IT의 과제가 되는 이유는 **데이터가 회사 밖에 있기** 때문이다. 협력사의 배출량을 받지 못하면 구매
금액에 산업 평균 계수를 곱하는 추정으로 메우게 되고, 이 추정치는 감축 노력이 숫자에 반영되지 않는다.

## Ⅳ. (다) ESG 경영 목표 달성을 지원하기 위한 정보기술(IT)

### 가. 전체 구성 — 모식도

![ESG 목표 달성을 지원하는 IT — 수집·산정·활용 3단과 그린 IT](fig/esg-data-flow.svg)

> **출처**: [IFRS S2 Climate-related Disclosures (ISSB, 2023-06)](https://www.ifrs.org/issued-standards/ifrs-sustainability-standards-navigator/ifrs-s2-climate-related-disclosures/) · [GHG Protocol Corporate Standard](https://ghgprotocol.org/corporate-standard) · [GHG Protocol Corporate Value Chain (Scope 3) Standard](https://ghgprotocol.org/corporate-value-chain-scope-3-standard) · [IFRS Sustainability Disclosure Taxonomy (2024-04-30)](https://www.ifrs.org/projects/completed-projects/2024/ifrs-sustainability-disclosure-taxonomy/) · [Green Software Foundation, SCI Specification 1.1.0](https://sci.greensoftware.foundation/) — 수집·산정·활용 3단 배치는 위 기준이 요구하는 데이터를 흐름 순서로 묶은 것이다

정보기술은 **지표를 만드는 IT**(①~③)와 **IT 자체의 배출을 줄이는 IT**(④) 두 성격으로 나뉜다. 두 번째를
빼먹는 답안이 많은데, 데이터센터 전력은 그 기업의 Scope 2, 클라우드 사용은 Scope 3에 그대로 들어간다.

### 나. 단계별 정보기술 — 4가지

| 갈래 | 기술 | 지원하는 목표·지표 |
|---|---|---|
| ① 수집 | IoT 센서·스마트 미터, ERP·HR·구매 시스템 연계(API·ETL), 협력사 데이터 교환 포털 | Scope 1·2 실측, 산업재해·인력 지표, Scope 3 1차 데이터 |
| ② 산정·관리 | ESG 데이터 플랫폼: 배출계수 DB, 탄소회계 산정 엔진, 데이터 계보·감사 추적, 마스터 데이터 관리 | 지표 산출의 일관성, 제3자 검증 대비 |
| ③ 활용 | 공시 자동화(XBRL 택소노미 태깅), BI 대시보드, AI 기반 배출 예측과 기후 시나리오 분석 | 공시 의무, 목표 대비 진척 관리, 감축 투자 판단 |
| ④ 그린 IT | 데이터센터 효율(PUE, ISO/IEC 30134-2), 소프트웨어 탄소 집약도(SCI, ISO/IEC 21031:2024), 저탄소 지역·시간대로 작업 이동 | IT 부문 자체의 Scope 2·3 감축 |

#### ① 수집 — 원천을 자동으로 잡는다

수기 엑셀 취합은 오류와 조작을 구분하지 못한다. 계량기와 업무 시스템에서 직접 받아야 **어느 값이 어디서
왔는지**가 남는다. Scope 3는 협력사 포털로 제품·거래 단위 1차 데이터를 받는 것이 추정 계수를 대체하는 길이다.

#### ② 산정·관리 — 숫자를 재현할 수 있게 한다

배출량은 **활동량 × 배출계수**로 계산되므로, 계수 버전이 바뀌면 과거 값도 달라진다. 플랫폼은 원천 데이터,
적용한 계수와 그 버전, 산정식을 함께 보관해 **같은 입력에서 같은 숫자가 다시 나오게** 해야 한다. 국내 공시는
제3자 검증이 2030년부터 붙으므로, 감사 추적이 없는 시스템은 그때 다시 만들어야 한다.

#### ③ 활용 — 공시와 경영 판단에 연결한다

ISSB는 2024년 4월 30일 IFRS S1·S2용 XBRL 택소노미(공시 항목에 붙일 표준 태그의 분류 체계)를 발표했다. 공시 항목에 기계가 읽는 태그를 붙여 투자자와
평가기관이 회사 간 비교를 자동화하게 하는 것이다. 공시가 기계 판독형이 되면 원천 시스템의 데이터 정의를
택소노미 항목에 맞춰 두어야 한다. 또 S2는 기후 회복력을 시나리오 분석으로 평가하도록 요구하므로, 감축
시나리오별 배출·비용을 계산하는 분석 모델이 목표 설정 도구가 된다.

#### ④ 그린 IT — IT가 스스로 줄인다

SCI는 소프트웨어의 배출을 **총량이 아닌 비율**로 잰다. 산식은 다음과 같다.

```text
SCI = ((E × I) + M) per R
  E : 소프트웨어가 쓴 에너지 (kWh)
  I : 지역별 전력 탄소 집약도 (gCO2e/kWh)
  M : 하드웨어 내재 배출 중 이 소프트웨어 몫 (gCO2e)
  R : 기능 단위 (API 호출 1건, 사용자 1명, 학습 1회 등)
```

명세는 탄소 상쇄나 재생에너지 인증서(REC) 같은 시장 기반 수단으로 **SCI를 낮출 수 없다**고 정한다. 실제로
에너지를 덜 쓰거나(E), 탄소 집약도가 낮은 지역·시간에 돌리거나(I), 하드웨어를 오래 쓰는(M) 방법만 점수에
반영된다. 비율이므로 서비스가 커져도 효율이 좋아졌는지를 볼 수 있다.

### 다. 지표 체계 비교 (비교표)

| 비교 항목 | K-ESG 가이드라인 | GRI Standards | IFRS S1·S2 (KSSB) |
|---|---|---|---|
| 발행 | 산업통상자원부 (2021-12) | GRI (2021 개정) | ISSB (2023-06) |
| 성격 | 자가진단·대응 지침 | 자율 보고 기준 | 의무 공시 기준 (국내 2028년~) |
| 중대성 | 공통 항목 제시, 가중치 없음 | 영향 중대성 | 재무 중대성 |
| 주 독자 | 기업 내부, 평가 대응 | 이해관계자 전반 | 투자자 |
| 온실가스 | 진단항목에 포함 | 주제별 기준(GRI 305) | Scope 1·2·3 필수, GHG Protocol 측정 |
| 데이터 요구 | 항목별 증빙 | 서술 + 정량 | 재무제표 수준 검증, XBRL 태깅 |
| IT에 주는 과제 | 61개 항목 데이터 취합 | 다수 주제 데이터 관리 | 정확성·재현성·검증 가능성 |

## Ⅴ. 결론

(가) ESG 경영은 환경·사회·지배구조 요소를 위험·기회로 보고 전략에 반영해 측정·공시하는 경영이며, 목표는
**영역별 3가지(E·S·G)와 경영 목표 3가지(재무·규제·신뢰)**다. (나) 주요 지표는 국내 자가진단 기준인
**K-ESG 4개 영역 61개 항목**과 의무 공시 기준인 **IFRS S2 산업 공통 7가지**이며, 그 중심은 Scope 1·2·3
온실가스 배출량이다. (다) 정보기술은 **수집·산정 관리·활용·그린 IT 4갈래**다.

정보시스템 관점의 결론은 하나다. ESG 지표가 공시 의무가 되면서 **재무 데이터와 같은 수준의 데이터 거버넌스**가
요구된다. 원천에서 자동 수집하고, 계수·산정식을 버전으로 관리하고, 공시 항목까지 계보를 잇지 못하면 제3자
검증을 통과할 수 없고, 근거 없는 숫자는 그린워싱(실제보다 친환경인 것처럼 꾸미는 일) 논란으로 돌아온다. 정보시스템 감리·데이터 품질 관리의
대상을 ESG 데이터까지 넓히는 것이 정보관리 조직의 역할이다.

> 관련 글: [지배구조보고서와 ESG 공시 — 무엇을 어떻게 비교하는가](../../../Finance/disclosure/2026-10-21-governance-report-and-esg-disclosure/index.md)
>
> 개념 정리: [데이터센터 전력·용수 효율 지표 — PUE·WUE와 ISO/IEC 30134](../../system/2026-10-08-data-center-pue-wue-iso-iec-30134/index.md)
>
> 개념 정리: [온실가스 배출 산정 Scope 1·2·3 — GHG Protocol이 배출을 나누고 계산하는 기준](../../it-management/2026-12-22-ghg-scope-1-2-3-accounting/index.md)
>
> 개념 정리: [소프트웨어 탄소 집약도(SCI)를 산정하는 방법 — ISO/IEC 21031](../../system/2026-12-22-software-carbon-intensity-sci/index.md)

끝

---

## 답안 작성 메모

- **먼저 쓸 것**: Ⅱ-가의 정의 한 줄과 Ⅳ-가의 모식도. 모식도는 왼쪽 수집 3상자, 가운데 플랫폼 1상자, 오른쪽
  활용 2상자, 아래 그린 IT 1상자로 7상자라 5분 안에 그린다. 이 그림 하나가 (나)의 지표와 (다)의 IT를 잇는다.
- **개수**: 목표 3+3, K-ESG 4개 영역 61개 항목(5·17·22·17), IFRS S2 산업 공통 7가지, Scope 3 범주 15개,
  IT 4갈래. K-ESG 영역별 항목 수까지 쓰면 가점이고, 61개만 기억해도 된다.
- **비교표**: Ⅳ-다. "중대성" 행과 "IT에 주는 과제" 행에서 점수가 갈린다.
- **시간이 모자라면 버릴 것**: Ⅱ-가의 중대성 표(정의 아래 한 줄로 줄인다), Ⅲ-나의 ②~⑦ 설명(이름만 나열).
  Scope 1·2·3 표와 SCI 산식은 남긴다. 숫자와 식이 있어야 IT 답안으로 읽힌다.
- **점수가 갈리는 지점**:
  - (다)를 "빅데이터·AI·블록체인 활용"처럼 기술 이름 나열로 끝내지 않고, **수집→산정→공시의 데이터 흐름**과
    **검증 가능성**으로 쓰는가
  - IT 자체의 배출(데이터센터·클라우드·소프트웨어)이 기업 Scope 2·3에 들어간다는 것을 짚는가
  - 결론을 "ESG는 중요하다"가 아니라 **ESG 데이터 거버넌스**라는 정보시스템 요구로 닫는가
- **용어 함정**: Scope 2는 "간접 배출 전부"가 아니라 **구매한 에너지**의 간접 배출이다. 나머지 간접 배출은
  Scope 3다. SCI는 총배출량이 아니라 기능 단위당 비율이고, 상쇄로 낮출 수 없다.

## 참고 자료

- [UN Global Compact, *Who Cares Wins: Connecting Financial Markets to a Changing World* (2004)](https://digitallibrary.un.org/record/681687/files/Report_WhoCaresWins.pdf) — ESG 묶음 용어의 출발점
- [IFRS S1 General Requirements for Disclosure of Sustainability-related Financial Information (ISSB, 2023-06)](https://www.ifrs.org/issued-standards/ifrs-sustainability-standards-navigator/ifrs-s1-general-requirements.html) — 2024-01-01 이후 시작 회계연도 시행
- [IFRS S2 Climate-related Disclosures (ISSB, 2023-06)](https://www.ifrs.org/issued-standards/ifrs-sustainability-standards-navigator/ifrs-s2-climate-related-disclosures/) — 지배구조·전략·위험관리·지표와 목표 4개 핵심 영역, 산업 공통 지표
- [ISSB, Amendments to Greenhouse Gas Emissions Disclosures (2025-12)](https://www.ifrs.org/projects/completed-projects/2025/amendments-to-disclosure-of-greenhouse-gas-emissions-s2.html) — 2027-01-01 이후 시작 회계연도 시행
- [IFRS Foundation TIG 자료, Scope 3 GHG emissions applying IFRS S2 (2025-11)](https://www.ifrs.org/content/dam/ifrs/meetings/2025/november/tig/ap3-scope-3-ghg-emissions-applying-ifrs-s2.pdf) — S2 29(a)의 Scope 1·2·3 분류와 GHG Protocol 측정 요구
- [GHG Protocol Corporate Standard (2004 개정판, 2015 Scope 2 Guidance)](https://ghgprotocol.org/corporate-standard) · [Corporate Value Chain (Scope 3) Standard (2011)](https://ghgprotocol.org/corporate-value-chain-scope-3-standard) — Scope 구분, Scope 3 15개 범주
- [산업통상자원부 보도자료, K-ESG 가이드라인 발표 (2021-12-01)](https://www.motir.go.kr/kor/article/ATCL3f49a5a8c/164932/view) — 정보공시 5·환경 17·사회 22·지배구조 17, 13개 평가기관 3,000여 지표 분석
- [금융위원회 「지속가능성(ESG) 공시 제도화 방안(최종안)」(2026-07-08)](https://www.fsc.go.kr/no010101/87280) — 2028년(FY2027) 10조원 이상 시작, 2030년 제3자 검증
- [ISSB, IFRS Sustainability Disclosure Taxonomy (2024-04-30)](https://www.ifrs.org/projects/completed-projects/2024/ifrs-sustainability-disclosure-taxonomy/) — S1·S2 공시의 XBRL 태깅
- [Green Software Foundation, Software Carbon Intensity Specification 1.1.0](https://sci.greensoftware.foundation/) — SCI 산식, 비율 지표, 상쇄 불인정
- [ISO/IEC 21031:2024 Information technology — Software Carbon Intensity (SCI) specification](https://www.iso.org/standard/86612.html) — SCI의 국제표준화
- [GRI Standards](https://www.globalreporting.org/standards/) — 영향 중대성 기반 보고 기준, 2021 Universal Standards
