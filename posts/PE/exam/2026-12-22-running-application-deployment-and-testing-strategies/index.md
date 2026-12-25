---
title: "기출문제 — 운영 중인 애플리케이션의 배포 전략과 테스트 전략"
date: 2026-12-22
categories: [PE]
subcategory: exam
track: exam
exam_kind: essay
tags: [정보관리기술사, 기출문제, deployment, canary, shadow-testing, ab-testing]
description: "운영 중인 애플리케이션을 바꾸는 배포 전략 3가지(재생성·롤링·블루그린)와 실제 트래픽으로 확인하는 테스트 전략 3가지(섀도·카나리·A/B)를 구분하고, 둘을 이어 한 번의 릴리스로 수행하는 순서까지 정리한 답안."
difficulty: 중급
environment: ["Kubernetes Deployment 문서 (2026-11-28 수정)", "Google SRE Workbook (2018)", "Azure Well-Architected OE:11 (2026-12-18 갱신)", "Microsoft Engineering Fundamentals Playbook, Shadow Testing (2024-09-17)", "Istio 1.32 문서", "Hodgson, Feature Toggles (2017-10-09)"]
verification: manual-only
verified: true
---

기출문제에서 이미 사용자가 쓰고 있는 애플리케이션을 새 버전으로 바꿀 때의 배포 전략과 테스트 전략을
함께 묻는다. 여기서 테스트는 단위·통합 테스트가 아니라 **운영 환경에서 실제 트래픽으로 하는 확인**으로
읽었다. 두 전략은 답하는 질문이 다르다. 배포 전략은 "어떻게 교체하는가"를, 테스트 전략은 "새 버전을 계속
내보내도 되는가"를 정한다. 이 구분을 먼저 세우고, 뒤에서 둘을 한 절차로 잇는다.

> 실행 검증 없음. 공개 문서 근거만으로 정리했다.
>
> 배포 3가지·테스트 3가지로 나눈 것은 이 답안의 기준이고, 표준이 정한 분류는 아니다. 카나리는 문헌마다
> 배포 방식으로도, 평가 방법으로도 부른다. Google SRE Workbook이 카나리를 "일부에만, 정해진 시간 동안
> 배포하고 평가하는 일"로 정의하므로 여기서는 평가 쪽에 무게를 두어 테스트 전략에 넣었다.

---

## Ⅰ. 개요

### 가. 정의

- **배포 전략**: 운영 중인 구버전(v1)을 신버전(v2)으로 바꿀 때 인스턴스 교체 순서와 트래픽 경로를 정하는 방법
- **테스트 전략**: 운영 환경의 실제 트래픽 일부 또는 사본을 v2에 보내 안전성과 효과를 확인하는 방법

### 나. 운영 환경에서도 테스트해야 하는 이유

Microsoft는 일부 테스트를 운영 단계로 옮기는 것을 **시프트 라이트(shift-right)** 라 부르고, 어떤 스테이징
환경도 운영을 완전히 대신하지 못한다는 점을 이유로 든다. 실제 고객의 부하와 시간에 따라 변하는 사용
양상은 운영에만 있다. 다만 운영에서 확인하면 결함이 사용자에게 닿는다. 따라서 전략을 고르는 일은
**노출 범위를 얼마로 제한하고 얼마나 빨리 되돌릴 수 있는가**를 정하는 일이 된다.

## Ⅱ. 전체 구성 — 모식도

![배포 전략 3가지와 테스트 전략 3가지, 공통 기반](fig/deploy-and-test-strategies.svg)

> **출처**: [Kubernetes Documentation — Deployments, Strategy](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#strategy) · [Google SRE Workbook, Ch.16 Canarying Releases (2018)](https://sre.google/workbook/canarying-releases/) · [Microsoft Engineering Fundamentals Playbook — Shadow Testing (2024-09-17)](https://microsoft.github.io/code-with-engineering-playbook/automated-testing/shadow-testing/) · [P. Hodgson, Feature Toggles (2017-10-09)](https://martinfowler.com/articles/feature-toggles.html) — 두 갈래로 묶은 것은 이 답안의 정리다

## Ⅲ. 배포 전략 — 3가지

### 가. 방식별 동작

**① 재생성(Recreate)** — v1을 모두 종료한 뒤 v2를 띄운다. 두 버전이 함께 돌지 않아 호환성 부담이 가장
작지만, 그 사이 요청을 받을 인스턴스가 없다. 점검 시간을 공지할 수 있는 업무에 맞는다.

**② 롤링(Rolling Update)** — v1을 몇 개씩 줄이면서 v2를 늘린다. Kubernetes Deployment의 기본값이며,
`maxSurge`(더 띄울 수 있는 수)와 `maxUnavailable`(빠져도 되는 수)로 속도를 조절한다. 둘 다 기본 25%다.
추가 자원이 적은 대신 교체 중에는 두 버전이 함께 응답한다.

**③ 블루그린(Blue/Green)** — 같은 환경을 두 벌 두고 v2(그린)를 확인한 뒤 라우터를 바꿔 트래픽을 옮긴다.
문제가 있으면 라우터를 v1(블루)로 되돌린다. SRE Workbook은 이 방식이 자원을 두 배로 쓰고, 전환 전과 후를
비교하는 평가가 된다고 지적한다. 시간대가 다른 두 구간을 비교하면 차이가 변경 때문인지 시간 때문인지
가려내기 어렵다.

### 나. 비교표

| 비교 항목 | ① 재생성 | ② 롤링 | ③ 블루그린 |
|---|---|---|---|
| 서비스 중단 | 있음 | 없음 | 없음 |
| 교체 단위 | 전체 | 인스턴스 몇 개 | 환경 전체 |
| 추가 자원 | 없음 | `maxSurge`만큼 | 환경 한 벌 |
| 두 버전 공존 | 없음 | 교체하는 동안 | 전환 시점의 짧은 구간 |
| 되돌리는 방법 | v1 재배포 | 역방향 교체 | 라우터 복귀 |
| 결함이 닿는 범위 | 전체 | 교체된 비율 | 전환 뒤 전체 |

세 방식 모두 **v2가 기동했는지는 알려 주지만 v2가 옳은지는 알려 주지 않는다.** Kubernetes는 롤아웃이
진행되지 않으면(기본 600초) 상태 조건에 실패를 기록할 뿐, 스스로 되돌리지 않는다. 판정과 복귀를 맡을
수단이 따로 있어야 하고, 그것이 다음 절의 테스트 전략이다.

## Ⅳ. 테스트 전략 — 3가지

### 가. 방식별 동작

**④ 섀도 테스트(Shadow, 트래픽 미러링)** — 운영 요청을 복제해 v1과 v2에 함께 보낸다. 사용자는 v1의 응답만
받고, v2의 응답은 모아서 v1과 비교한다. Istio에서는 `mirrorPercentage`로 복제 비율을 정하며, 복제한
요청의 응답은 버리므로, 응답을 비교하려면 v2의 로그를 모으거나 비교 도구를 따로 둔다. 사용자에게 v2의 응답이 가지 않으므로 실제 데이터와 부하로 정합성과 용량을 볼 수 있다.
다만 **쓰기 요청이 복제되면 결제나 알림이 두 번 수행될 수 있다.** v2의 외부 연계를 가짜 응답으로 바꾸거나
저장소를 분리해야 한다. SRE Workbook도 상태를 가진 시스템에서는 이 방식이 위험을 충분히 드러내지 못한다고 적는다.

**⑤ 카나리 테스트(Canary)** — 사용자 일부만 v2로 보내고, **같은 시간대의** 나머지(대조군)와 비교한다.
이상이 없으면 비율을 넓힌다. 지표는 오류율·지연처럼 서비스 수준 지표(SLI)와 이어진 것을 고르고, 많아도
열 개 남짓으로 제한한다. CPU 사용률은 변동이 커서 적합하지 않다. 노출 비율이 곧 피해 상한이다. v2의 오류율이
20%라도 카나리가 전체의 5%면 전체 오류율은 20% × 5% = **1%** 에 그친다(SRE Workbook의 예).

**⑥ A/B 테스트** — 사용자를 집단으로 나눠 서로 다른 버전을 보여 주고 전환율 같은 사업 지표를 비교한다.
한 사용자는 계속 같은 버전을 봐야 하므로, 요청마다 기능 토글(코드 재배포 없이 기능을 켜고 끄는 스위치)이
사용자의 소속 집단을 판정한다. 통계적으로 의미 있는 표본이 모일 때까지 유지해야 해서 카나리보다 길게 간다.

### 나. 비교표

| 비교 항목 | ④ 섀도 | ⑤ 카나리 | ⑥ A/B |
|---|---|---|---|
| 답하는 질문 | 실제 부하에서 같은 답을 내는가 | 넓혀도 안전한가 | 어느 쪽이 효과가 큰가 |
| 사용자가 v2를 보는가 | 보지 않음 | 일부가 봄 | 배정된 집단이 봄 |
| 비교 대상 | 같은 요청의 v1 응답 | 같은 시간대의 대조군 | 다른 집단 |
| 판정 지표 | 응답 차이, 지연, 자원 | 오류율, 지연 | 전환율 등 사업 지표 |
| 대상 선정 | 요청 복제 비율 | 트래픽·사용자 비율 | 사용자 속성·무작위 배정 |
| 끝나는 조건 | 차이가 허용 범위 안 | 대표 트래픽을 담은 관찰 기간 통과 | 필요한 표본 수 확보 |
| 주된 위험 | 쓰기 중복, 복제 자원 | 일부 사용자에게 장애 | 표본 편향, 토글 누적 |

카나리와 A/B는 트래픽을 나눈다는 점이 같아 자주 섞인다. 카나리는 **v2가 나빠지지 않았는지**를 보고,
A/B는 **v2가 더 나은지**를 본다. 안전성을 확인하지 않은 버전으로 A/B를 시작하면 결함이 사업 지표에 섞여
결과를 해석할 수 없으므로, 카나리를 먼저 통과시킨다.

## Ⅴ. 배포와 테스트의 연계 방안

### 가. 릴리스 절차 — 5단계

| 단계 | 하는 일 | 다음으로 넘어가는 조건 |
|---|---|---|
| ① 준비 | 두 버전이 함께 쓸 수 있는 스키마로 먼저 확장 | v1이 확장된 스키마에서 정상 |
| ② 섀도 | v2를 띄우고 요청 사본으로 비교 | 응답 차이와 지연이 허용 범위 안 |
| ③ 카나리 | 소수에게 노출하고 대조군과 비교 | 관찰 기간 내내 지표 정상 |
| ④ 확대 | 롤링 또는 블루그린으로 전체 전환 | 전체 지표 정상, v1 대기 유지 |
| ⑤ 평가·정리 | 필요하면 토글로 A/B 수행, 옛 스키마·토글 제거 | 되돌릴 일이 없음을 확인 |

모든 변경에 다섯 단계를 다 거치지는 않는다. 내부 업무 시스템의 작은 수정이면 ①과 ④로 충분하고, 결제나
검색 엔진 교체처럼 결과가 달라지면 안 되는 변경은 ②를 넣는다.

### 나. 시스템에 갖춰야 할 것 — 4가지

- **트래픽 라우팅**: 비율·사용자 속성으로 나누고 복제할 수 있는 계층. 로드밸런서, 서비스 메시(서비스 간 통신을 대신 처리하는 계층), 기능 토글이 맡는다
- **버전별 관측**: 로그와 지표에 버전 식별자를 붙인다. v1과 v2의 값이 합쳐지면 5%에서 난 오류가 전체 평균에 묻힌다
- **자동 중단과 롤백**: Azure Well-Architected는 상태 모델에 경보가 뜨면 확대를 즉시 멈추고, 관찰 시간은 분이 아니라 시간·일 단위로 두라고 권한다
- **되돌릴 수 있는 데이터 변경**: 같은 문서는 스키마처럼 상태가 있는 변경의 롤백이 복잡하다고 밝힌다. 컬럼 삭제는 v1을 완전히 내린 뒤 별도 배포로 분리한다

### 다. 상황별 선택

| 상황 | 배포 | 테스트 |
|---|---|---|
| 점검 시간이 있는 내부 업무 | 재생성 | 배포 전 검증으로 충분 |
| 상태 없는 웹·API, 잦은 배포 | 롤링 | 카나리 |
| 즉시 복귀가 필요한 핵심 업무 | 블루그린 | 섀도 → 카나리 |
| 화면·추천 방식 개편 | 롤링 | 카나리 → A/B |

## Ⅵ. 결론

배포 전략 3가지는 **중단 시간·추가 자원·복귀 속도**를 맞바꾸고, 테스트 전략 3가지는 **정합성(섀도) →
안전성(카나리) → 효과(A/B)** 를 차례로 확인한다. 한쪽만 고르면 부족하다. 블루그린만 쓰면 빨리 되돌릴 수는
있어도 언제 되돌려야 하는지 모르고, 카나리만 쓰면 이상을 알아도 전체를 되돌릴 경로가 정해져 있지 않다.

따라서 도입 순서는 전략의 이름을 고르는 것보다 **버전별 지표와 자동 중단 기준을 먼저 갖추는 것**이 앞선다.
그 위에서 변경의 위험도에 따라 단계를 더하거나 빼도록 배포 파이프라인에 규칙으로 넣는다.

> 개념 정리: [무중단 배포 전략 — 롤링·블루그린·카나리의 차이와 스키마를 나눠 바꾸는 순서](../../software-engineering/2026-10-09-zero-downtime-deployment-expand-contract/index.md) · [섀도 테스트 — 운영 요청의 사본으로 새 버전을 비교하고 쓰기 중복을 막는 방법](../../software-engineering/2026-12-22-shadow-testing-traffic-mirroring/index.md) · [기능 토글의 4가지 유형 — 수명과 판정 방식으로 나누고 제거 기준을 정하는 방법](../../software-engineering/2026-12-25-feature-toggle-four-types-lifecycle/index.md)
>
> 관련 답안: [기출문제 — 소프트웨어 무중단 배포 방식: 롤링·블루그린·카나리](../2026-10-09-zero-downtime-deployment-strategies/index.md) · [기출문제 — A/B 테스팅의 구성요소와 지표, 표본 크기와 결과를 판정하는 방법](../2026-11-09-ab-testing-online-controlled-experiments/index.md)

끝

---

## 답안 작성 메모

- **먼저 쓸 것**: "배포는 어떻게 교체하는가, 테스트는 계속 내보내도 되는가"라는 구분 한 줄과 모식도.
  모식도는 왼쪽 3칸, 오른쪽 3칸, 아래 띠 하나로 상자 7개다.
- **개수**: 배포 3, 테스트 3, 절차 5단계, 갖출 것 4가지. 테스트는 **정합성·안전성·효과** 순으로 외운다.
- **점수가 갈리는 지점**:
  - 테스트 전략에 단위·통합·시스템 테스트를 늘어놓지 않는가. "실행 중인"이라는 조건이 운영 환경 테스트를 가리킨다
  - 카나리와 A/B를 **판정 지표**로 구분하는가
  - 섀도의 쓰기 중복 문제와 스키마 하위 호환을 적는가
  - 두 전략을 따로 설명하고 끝내지 않고 Ⅴ의 절차로 잇는가
- **시간이 모자라면 버릴 것**: Ⅴ-다의 상황별 선택표와 `maxSurge` 설명. 비교표 두 개와 5단계 절차는 남긴다.
- **분류를 묻는 채점자에 대비**: 카나리를 배포 전략으로 가르치는 자료도 많다. "문헌에 따라 배포 방식으로도
  분류한다"는 한 줄을 넣어 두면 어느 쪽 기준으로 읽어도 틀리지 않는다.

## 참고 자료

- [Kubernetes Documentation — Deployments (2026-11-28 수정)](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) — `Recreate`·`RollingUpdate`, `maxSurge`·`maxUnavailable` 기본값, `progressDeadlineSeconds` 600초와 자동 롤백을 하지 않는다는 설명
- [Google SRE Workbook, Ch.16 Canarying Releases (O'Reilly, 2018)](https://sre.google/workbook/canarying-releases/) — 카나리 정의, 대조군 비교, 지표 선택, 노출 비율과 오류율 계산, 블루그린·트래픽 복제의 한계
- [Microsoft Learn — Shift right to test in production (2026-09-04 갱신)](https://learn.microsoft.com/en-us/devops/deliver/shift-right-test-production) — 운영 환경 테스트의 이유
- [Azure Well-Architected Framework — Safe deployment practices, OE:11 (2026-12-18 갱신)](https://learn.microsoft.com/en-us/azure/well-architected/operational-excellence/safe-deployments) — 점진적 노출, 상태 모델, 관찰 시간, 상태가 있는 변경의 롤백
- [Microsoft Engineering Fundamentals Playbook — Shadow Testing (2024-09-17)](https://microsoft.github.io/code-with-engineering-playbook/automated-testing/shadow-testing/) — 섀도 테스트 정의와 장점
- [Istio 1.32 Documentation — Mirroring](https://istio.io/latest/docs/tasks/traffic-management/mirroring/) — 복제 비율, 복제 요청의 응답을 버리는 동작
- [P. Hodgson, Feature Toggles (aka Feature Flags) (2017-10-09)](https://martinfowler.com/articles/feature-toggles.html) — 실험 토글과 릴리스 토글의 차이, 사용자 집단 고정
