---
title: "기출문제 — 오픈소스 라이선스가 허용형에서 SSPL·BSL로 바뀌는 배경과 소프트웨어 산업에 미치는 영향"
date: 2026-12-27
categories: [PE]
subcategory: exam
track: exam
exam_kind: essay
tags: [정보관리기술사, 기출문제, open-source, license, sspl, bsl]
description: "허용형 라이선스로 공개하던 소프트웨어가 SSPL·BSL 같은 소스 공개형 라이선스로 바뀌는 배경을 클라우드 사업자의 관리형 서비스 판매와 배포 기준 공개 의무의 한계로 설명하고, 포크·재단 이관·AGPL 재추가로 이어진 산업 영향과 이용 기업의 판별 라이선스 관리 방안을 정리했다."
difficulty: 중급
environment: ["OSI Open Source Definition 1.9", "Server Side Public License v1 (2018-10-16)", "Business Source License 1.1", "GNU AGPL v3 (2007-11-19)", "OSI 이사회 성명 (2021-01-19)", "ISO/IEC 5230:2020"]
verification: manual-only
verified: true
---

기출문제에서 MIT·BSD 같은 개방형 라이선스로 공개되던 소프트웨어 일부가 SSPL·BSL 같은
폐쇄형 라이선스로 옮겨 가는 현상을 두고 두 가지를 묻는다. 하나는 그런 정책 변경이 일어난
배경이고, 다른 하나는 그것이 소프트웨어 산업에 미치는 영향이다. 물은 순서대로 Ⅱ와 Ⅲ을 세운다.

> 실행 검증 없음. 라이선스 조항은 SSPL v1·BSL 1.1·AGPL v3 원문을, 오픈소스 여부는 OSI의
> 오픈소스 정의 1.9와 이사회 성명(2021-01-19)을, 변경 사유와 시점은 MongoDB·Elastic·HashiCorp·Redis의
> 공식 발표와 Linux Foundation 보도자료를 근거로 썼다. 변경 사유는 **각 회사가 스스로 밝힌 것**이고,
> Ⅱ의 배경 4가지와 Ⅳ의 대응 방안은 이 자료들을 묶은 **답안용 구성**이다.

---

## Ⅰ. 개요

### 가. 현상의 정의

**오픈소스 라이선스 정책 변경**은 저작권자가 소프트웨어의 새 판부터 이용 조건을 바꿔,
누구나 어떤 용도로든 쓸 수 있던 것을 **특정 이용 형태(관리형 서비스 제공, 경쟁 제품 판매)에
한해 제한하는 것**을 말한다. 소스는 계속 공개하지만 OSI의 오픈소스 정의를 충족하지 않으므로,
바뀐 뒤의 라이선스는 **소스 공개형**(source-available) 라이선스로 부른다.

### 나. 라이선스 유형 비교 — 4가지

| 구분 | 허용형 | 카피레프트 | 네트워크 카피레프트 | 소스 공개형 |
|---|---|---|---|---|
| 예 | MIT, BSD, Apache-2.0 | GPL-3.0 | AGPL-3.0 | SSPL v1, BSL 1.1 |
| 소스 공개 의무가 생기는 때 | 없음 | 배포할 때 | 수정본을 네트워크로 제공할 때 | SSPL: 서비스로 제공할 때 |
| 공개 범위 | — | 해당 프로그램과 파생물 | 해당 프로그램의 수정본 | SSPL: 서비스 운영에 쓰는 프로그램 전부 |
| 용도 제한 | 없음 | 없음 | 없음 | BSL: 운영 환경 사용을 제한 |
| OSI 승인 | 승인 | 승인 | 승인 | 미승인 |

문제가 "폐쇄형"이라고 부른 것은 소스가 닫힌다는 뜻이 아니다. **소스는 열려 있고 이용 조건이
닫힌다.** 답안에서는 이 구분을 먼저 적는다.

### 다. 오픈소스 여부의 판단 기준

OSI의 오픈소스 정의 1.9는 10가지 기준을 둔다. 이 가운데 **이용 분야에 대한 차별 금지 기준(6번)** 은
영리 사업을 포함한 어떤 분야의 이용도 막지 못하게 한다. BSL은 운영 환경 사용을, SSPL은 서비스
제공을 조건으로 묶으므로 이 기준과 맞지 않는다. OSI 이사회는 2021-01-19 성명에서 SSPL이
오픈소스 라이선스가 아니라고 밝혔고, SSPL은 승인 심사에 올랐다가 2019년 3월에 철회됐다.
BSL을 만든 MariaDB도 라이선스 본문에 오픈소스 라이선스가 아니라고 적는다.

## Ⅱ. 오픈소스 라이선스 정책 변경의 배경

### 가. 모식도

![원 개발사가 허용형으로 공개한 소스를 클라우드 사업자가 관리형 서비스로 판매하고 이용 기업의 요금이 클라우드 사업자에게 가는 흐름과, 원 개발사의 라이선스 변경이 포크와 이용 기업의 재검토, AGPL 재추가로 이어지는 흐름](fig/license-shift-cause-effect.svg)

> **출처**: [MongoDB, Server Side Public License FAQ](https://www.mongodb.com/legal/licensing/server-side-public-license/faq)(변경 사유) ·
> [HashiCorp adopts Business Source License (2023-08-10)](https://www.hashicorp.com/blog/hashicorp-adopts-business-source-license)(변경 사유와 적용 범위) ·
> [Linux Foundation Launches Open Source Valkey Community (2024-03-28)](https://www.linuxfoundation.org/press/linux-foundation-launches-open-source-valkey-community)(포크) ·
> [Elasticsearch Is Open Source. Again! (2024-08-29)](https://www.elastic.co/blog/elasticsearch-is-open-source-again)(AGPL 추가). 흐름의 배치는 네 자료를 합친 답안용 구성이다.

### 나. 배경 — 4가지

| 배경 | 내용 |
|---|---|
| ① 배포 방식의 변화 | 소프트웨어를 복제본으로 넘기지 않고 네트워크 너머에서 서비스로 제공한다. GPL 계열의 소스 공개 의무는 **복제본을 넘길 때** 생기므로, 서버에서 돌리기만 하면 의무가 생기지 않는다 |
| ② 클라우드 사업자의 관리형 서비스 | 대형 클라우드 사업자가 공개된 소스를 관리형 서비스로 판다. MongoDB·Elastic·Redis는 이들이 **기여 없이 가치를 가져간다**는 것을 변경 사유로 들었다 |
| ③ 원 개발사의 수익 구조 | 개발 비용은 한 기업이 대고, 수익원은 그 기업의 유료판과 자체 클라우드 서비스다. 같은 소스로 만든 경쟁 서비스가 그 수익원과 겹친다 |
| ④ 기존 라이선스의 한계 | 허용형은 조건이 없어 막을 수단이 없다. AGPL은 **수정본의 소스**만 요구하므로, 서비스 운영에 필요한 관리·자동화 소프트웨어는 공개 대상이 아니다. MongoDB는 AGPL의 경계를 시험하는 사업자가 나타났다고 밝혔다 |

①과 ④가 기술적 배경이고 ②와 ③이 사업적 배경이다. 라이선스가 정한 의무 발생 지점(배포)과
실제 가치가 만들어지는 지점(서비스 운영)이 어긋난 것이 원인이다.

### 다. 변경을 가능하게 한 조건 — 2가지

① **허용형 라이선스는 파생물의 조건을 묶지 않는다.** 그래서 저작권자가 다음 판부터 다른
조건을 붙여 내는 데 제약이 없다.

② **이미 공개된 판의 조건은 그대로 남는다.** 변경은 새 판부터 적용된다. HashiCorp는 이후
릴리스부터, Redis는 7.4부터, Elastic은 7.11부터 바꿨다. 포크가 가능한 이유도 여기에 있다.

### 라. 두 라이선스의 장치

| 구분 | SSPL v1 | BSL 1.1 |
|---|---|---|
| 만든 곳 | MongoDB (2018-10-16) | MariaDB |
| 바탕 | GPL 계열 조문에 서비스 제공 조항(§13)을 둠 | 독자 조문 |
| 핵심 장치 | 프로그램의 기능을 제3자에게 서비스로 제공하면 **서비스 소스 코드** 전체를 SSPL로 공개 | 운영 환경 사용은 **추가 사용 허가**(Additional Use Grant)가 허용한 범위에서만 가능 |
| 공개·제한 범위 | 관리, 사용자 인터페이스, API, 자동화, 모니터링, 백업, 스토리지, 호스팅 소프트웨어까지 | 허가 범위는 라이선스를 붙이는 회사가 정한다. HashiCorp는 자사 유료 제품과 경쟁하는 제공만 막는다 |
| 시간 조건 | 없음 | **전환일**(Change Date) 또는 해당 판 공개 4년 중 이른 날에 **전환 라이선스**(Change License)로 바뀐다 |
| 전환 후 | — | GPL 2.0 이상과 호환되는 라이선스 |
| 내부 사용 | 조항 대상 아님 (자회사 포함) | HashiCorp의 경우 조직 내부 사용은 경쟁 제공이 아님 |

SSPL은 **공개 범위를 넓혀** 서비스 제공자가 받아들이기 어렵게 만들고, BSL은 **기간을 정해**
그동안의 상업적 이용을 저작권자가 통제한다. 막으려는 대상은 같고 수단이 다르다.

### 마. 주요 사례 — 4건

| 시점 | 제품 | 변경 전 | 변경 후 |
|---|---|---|---|
| 2018-10 | MongoDB | AGPL-3.0 | SSPL v1 |
| 2021-01 | Elasticsearch·Kibana 7.11 | Apache-2.0 | SSPL v1 또는 Elastic License |
| 2023-08 | Terraform 등 HashiCorp 제품 | MPL-2.0 | BSL 1.1 (API·SDK·라이브러리는 MPL-2.0 유지) |
| 2024-03 | Redis 7.4 | BSD 3-Clause | RSALv2 또는 SSPL v1 |

네 건 가운데 변경 전이 허용형인 것은 Elasticsearch와 Redis다. MongoDB는 카피레프트(AGPL),
HashiCorp는 파일 단위 카피레프트(MPL)에서 출발했다. **변경의 출발점은 허용형만이 아니다.**

## Ⅲ. 소프트웨어 산업에 미치는 영향

### 가. 주체별 영향 — 4주체

| 주체 | 영향 |
|---|---|
| 원 개발사 | 같은 소스로 만든 경쟁 서비스를 계약 대상으로 바꾼다. 대신 OSI 기준의 "오픈소스" 표기를 쓸 수 없고, 외부 기여자와 배포자가 포크로 옮겨 갈 수 있다 |
| 클라우드 사업자 | 새 판을 무상으로 서비스에 쓸 수 없다. 라이선스 계약을 맺거나, 마지막 오픈소스 판에서 **포크**해 직접 유지보수한다 |
| 이용 기업 | 내부 사용은 대체로 조항 대상이 아니다. 고객에게 서비스로 제공하거나 제품에 넣어 파는 기업은 판마다 조건을 다시 확인해야 하고, 원본과 포크 중 하나를 골라야 한다 |
| 커뮤니티·재단 | 포크를 중립 재단이 맡는다. 단일 기업이 저작권을 가진 프로젝트의 **라이선스 지속성**이 도입 심사 항목이 된다 |

### 나. 생태계 분화 — 포크 3건

| 원본 | 포크 | 분기점 | 라이선스 | 운영 주체 |
|---|---|---|---|---|
| Elasticsearch·Kibana | OpenSearch | 7.10.2 | Apache-2.0 | AWS가 시작, 2024-09에 Linux Foundation 산하 재단으로 이관 |
| Terraform | OpenTofu | Terraform 1.5.x까지의 상태 파일과 호환 | 보도자료에 표기 없음 | Linux Foundation (2023-09-20 발표) |
| Redis | Valkey | 7.2.4 | BSD 3-Clause | Linux Foundation (2024-03-28 발표), AWS·Google Cloud·Oracle·Ericsson·Snap 참여 |

Valkey는 Redis의 변경 발표(2024-03-20) 뒤 8일 만에 발표됐다. 포크가 생기면 같은 API를 가진
제품이 둘이 되고, 시간이 지날수록 기능과 저장 형식이 갈라져 **호환성 관리 비용**이 이용 기업에 넘어온다.

### 다. 재전환 — OSI 승인 라이선스의 재추가

| 제품 | 시점 | 내용 | 회사가 밝힌 이유 |
|---|---|---|---|
| Elasticsearch | 2024-08-29 | 기존 선택지에 AGPL-3.0 추가 | 클라우드 사업자가 자기 포크에 투자하고 있어 시장의 혼동이 줄었다 |
| Redis 8 | 2025-05-01 | 기존 선택지에 AGPL-3.0 추가 | SSPL로 목표는 이뤘으나 커뮤니티와의 관계가 나빠졌다 |

두 회사 모두 기존 라이선스를 없애지 않고 **선택지를 하나 더한** 것이다. 허용형으로 돌아간 것이
아니라 네트워크 카피레프트로 옮겼다는 점을 구분해 쓴다.

### 라. 긍정·부정 영향 비교

| 구분 | 긍정적 영향 | 부정적 영향 |
|---|---|---|
| 개발 지속성 | 원 개발사가 개발 비용을 회수할 수단을 갖는다 | 기여자와 배포자가 나뉘어 개발 역량이 원본과 포크로 갈린다 |
| 이용 기업 | 소스 열람·수정은 계속 가능하고, BSL은 기한 뒤 오픈소스로 전환된다 | 판마다 라이선스가 달라 관리 대상이 늘고, 서비스 소스 코드의 범위처럼 해석이 필요한 조항이 생긴다 |
| 시장 구조 | 재단이 운영하는 포크가 생겨 특정 기업 종속이 줄어든다 | 같은 계열 제품이 둘로 나뉘어 호환성과 인력 확보가 어려워진다 |
| 용어·신뢰 | 오픈소스와 소스 공개형의 경계가 분명해진다 | 미승인 라이선스를 오픈소스로 부르는 표기가 섞여 조달·심사 기준이 흐려진다 |

## Ⅳ. 이용 기업의 대응 방안

### 가. 사용 형태별 확인 사항 — 3형태

| 사용 형태 | SSPL | BSL | 조치 |
|---|---|---|---|
| ① 내부 업무 시스템의 구성요소 | 서비스 제공 조항 대상 아님 | 추가 사용 허가 범위 확인 | 판과 라이선스를 기록하고 유지 |
| ② 고객에게 서비스로 제공 | 그 프로그램의 기능 자체를 파는지 확인 | 경쟁 제공에 해당하는지 확인 | 법무 검토, 상용 계약 또는 포크 전환 |
| ③ 제품에 넣어 판매 | 재배포 조건 확인 | 내장(embedded) 제공 제한 확인 | 상용 계약 또는 대체 |

MongoDB는 MongoDB를 데이터베이스로 쓰는 일반 SaaS 애플리케이션에는 공개 의무가 없다고 밝힌다.
조항이 걸리는 것은 **그 프로그램의 기능 자체를 서비스로 파는 경우**다.

### 나. 정보시스템 관점의 관리 방안 — 5가지

① **라이선스를 판 단위로 기록한다.** 같은 제품도 판에 따라 라이선스가 다르다(Redis 7.2는
BSD, 7.4는 RSALv2·SSPL, 8은 AGPL 추가). SBOM의 구성요소마다 SPDX 식별자(`SSPL-1.0`,
`BUSL-1.1`)를 적어 판과 라이선스를 한 쌍으로 관리한다.

② **의존성 갱신 때 라이선스 변화를 자동으로 잡는다.** 빌드 파이프라인의 구성 분석(SCA)
단계에서 허용·금지 라이선스 목록과 대조하고, 판을 올리는 변경에서 라이선스 식별자가 달라지면
빌드를 멈추고 검토로 넘긴다.

③ **도입 심사에 지속성 항목을 넣는다.** 저작권을 한 기업이 갖는지, 중립 재단이 운영하는지,
그 기업의 수익원이 클라우드 사업자와 겹치는지를 본다. ISO/IEC 5230이 요구하는 라이선스 검토
절차에 이 항목을 더한다.

④ **출구를 미리 확인한다.** 호환 포크가 있는지, 프로토콜과 저장 형식이 어디까지 호환되는지,
데이터를 옮길 경로가 있는지를 도입 시점에 적어 둔다.

⑤ **판을 고정한 채 머물지 않는다.** 변경 전 판에 머물면 라이선스는 유지되지만 보안 패치가
끊긴다. 고정은 전환을 준비하는 기간에만 쓴다.

## Ⅴ. 결론

오픈소스 라이선스가 SSPL·BSL로 바뀌는 현상은, 소스 공개 의무가 **배포**를 기준으로 정해진
라이선스 체계와 **서비스 운영**에서 수익이 나는 클라우드 환경이 어긋나면서 생겼다. 원 개발사는
서비스 제공과 경쟁 판매만 골라 제한하는 라이선스로 대응했고, 산업에는 포크와 재단 이관,
소스 공개형이라는 별도 범주, 그리고 AGPL 재추가라는 조정이 차례로 나타났다. 이용 기업에는
라이선스가 한 번 확인하고 끝나는 속성이 아니라 **판마다 바뀔 수 있는 관리 대상 데이터**가 됐다.
따라서 SBOM에 판과 라이선스 식별자를 함께 적고, 갱신 때 자동으로 대조하며, 도입 심사에서
프로젝트의 운영 주체를 평가하는 체계를 갖춰야 한다.

> 개념 정리: [오픈소스 라이선스 컴플라이언스 — 라이선스 유형별 공개 의무와 ISO/IEC 5230 요구사항](../../it-management/2026-09-29-open-source-license-compliance-iso-5230/index.md) ·
> [오픈웨이트 모델과 오픈소스 AI 정의(OSAID 1.0) — 가중치만 공개한 모델은 왜 오픈소스 AI가 아닌가](../../emerging-tech/2026-09-30-open-weight-vs-osaid/index.md)
>
> 기출 답안: [기출문제 — SBOM과 오픈소스 소프트웨어 취약점, SBOM 기반 오픈소스 관리 방안](../2026-12-24-sbom-open-source-vulnerability-management/index.md) ·
> [기출문제 — AI 생성 코드와 오픈웨이트 모델의 오픈소스 라이선스 컴플라이언스](../2026-09-29-ai-code-open-weight-license-compliance/index.md)

끝

## 답안 작성 메모

- **먼저 쓸 것**: Ⅰ 나의 유형 비교표와 Ⅱ의 모식도. 윗줄에 원 개발사·클라우드 사업자·이용
  기업 세 칸을 그리고 요금이 가운데로 모이는 화살표를 넣으면 배경이 한 번에 선다. 아랫줄에
  라이선스 변경·포크·재검토를 놓으면 영향까지 같은 그림에 들어간다.
- **점수가 갈리는 지점**:
  - "폐쇄형"을 소스 비공개로 쓰지 않는 것. **소스는 공개, 이용 조건이 제한**이라는 한 줄과
    OSI 정의의 이용 분야 차별 금지 기준을 붙인다.
  - 배경을 "클라우드 사업자의 무임승차" 한 줄로 끝내지 않는 것. **공개 의무가 배포 기준이라
    서비스 제공에는 걸리지 않는다**는 기술적 이유를 같이 쓴다.
  - SSPL과 BSL을 묶어 쓰지 않는 것. **공개 범위 확대**와 **기간 한정 제한**으로 장치가 다르다.
  - 영향을 포크에서 멈추지 않는 것. **AGPL 재추가**까지 쓰면 최근 흐름을 안다는 표시가 된다.
  - 이용 기업의 대응을 정보시스템 과업(SBOM, 파이프라인 대조, 도입 심사)으로 쓰는 것.
- **시간이 모자라면**: Ⅱ 다(변경 가능 조건)와 Ⅲ 라(긍정·부정 비교)를 뺀다. 유형 비교표,
  모식도, 배경 4가지, 포크 표, 대응 5가지는 남긴다.
- **빠지기 쉬운 함정**:
  - 변경 전 라이선스를 전부 허용형으로 쓰는 것. MongoDB는 AGPL, HashiCorp는 MPL이었다.
  - SSPL·BSL을 쓰면 내부 사용도 막힌다고 쓰는 것. 조항 대상은 서비스 제공과 경쟁 판매다.
  - 어느 쪽이 옳다는 평가로 결론을 쓰는 것. 문항은 배경과 영향을 묻는다.
- 개수를 붙인다 — 라이선스 유형 4가지, 오픈소스 정의 기준 10가지, 배경 4가지, 변경 조건
  2가지, 사례 4건, 영향 주체 4가지, 포크 3건, 사용 형태 3가지, 관리 방안 5가지.

## 참고 자료

- [Open Source Initiative, The Open Source Definition (Version 1.9)](https://opensource.org/osd) — 기준 10가지, 이용 분야 차별 금지(6번)
- [OSI Board of Directors, The SSPL is Not an Open Source License (2021-01-19)](https://opensource.org/blog/the-sspl-is-not-an-open-source-license) — SSPL의 심사 철회와 OSI의 입장
- [MongoDB, Server Side Public License Version 1 (2018-10-16)](https://www.mongodb.com/legal/licensing/server-side-public-license) — §13 Offering the Program as a Service, 서비스 소스 코드의 범위
- [MongoDB, Server Side Public License FAQ](https://www.mongodb.com/legal/licensing/server-side-public-license/faq) — 변경 사유, 내부 사용과 일반 SaaS 애플리케이션의 취급
- [MariaDB, Business Source License 1.1](https://mariadb.com/bsl11/) — 추가 사용 허가, 전환일, 전환 라이선스, 4년 규칙 · [Adopting and Developing BSL Software FAQ](https://mariadb.com/bsl-faq-adopting/)
- [HashiCorp adopts Business Source License (2023-08-10)](https://www.hashicorp.com/blog/hashicorp-adopts-business-source-license) · [HashiCorp BSL 본문](https://www.hashicorp.com/bsl) — 변경 사유, 추가 사용 허가의 문구, 전환 라이선스 MPL-2.0
- [Elastic, Doubling down on open, Part II (2021-01-14)](https://www.elastic.co/blog/licensing-change) · [Elasticsearch Is Open Source. Again! (2024-08-29)](https://www.elastic.co/blog/elasticsearch-is-open-source-again)
- [Redis Adopts Dual Source-Available Licensing (2024-03-20)](https://redis.io/blog/redis-adopts-dual-source-available-licensing/) · [Redis is now available under the AGPLv3 open source license (2025-05-01)](https://redis.io/blog/agplv3/)
- [Linux Foundation, Announcing OpenTofu (2023-09-20)](https://www.linuxfoundation.org/press/announcing-opentofu) · [Linux Foundation Launches Open Source Valkey Community (2024-03-28)](https://www.linuxfoundation.org/press/linux-foundation-launches-open-source-valkey-community) · [Linux Foundation Announces OpenSearch Software Foundation (2024-09-16)](https://www.linuxfoundation.org/press/linux-foundation-announces-opensearch-software-foundation-to-foster-open-collaboration-in-search-and-analytics)
- [OpenSearch FAQ](https://opensearch.org/faq/) — Elasticsearch·Kibana 7.10.2에서 파생, Apache-2.0 · [OpenTofu FAQ](https://opentofu.org/faq/) — Terraform 포크, 1.5.x 상태 파일 호환
- [GNU Affero General Public License v3 (2007-11-19)](https://www.gnu.org/licenses/agpl-3.0.html) — §13 Remote Network Interaction · [Why the Affero GPL](https://www.gnu.org/licenses/why-affero-gpl.html)
- [SPDX License List](https://spdx.org/licenses/) — `SSPL-1.0`, `BUSL-1.1` 식별자
