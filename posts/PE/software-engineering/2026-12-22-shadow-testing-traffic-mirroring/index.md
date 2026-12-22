---
title: "섀도 테스트 — 운영 요청의 사본으로 새 버전을 비교하고 쓰기 중복을 막는 방법"
date: 2026-12-22
categories: [PE]
subcategory: software-engineering
track: pe
tags: [정보관리기술사, software-engineering, shadow-testing, traffic-mirroring, 개념정리]
description: "운영 요청을 복제해 새 버전의 응답을 비교하는 섀도 테스트를 구성요소 6가지와 절차 5단계로 정리했다. 쓰기 처리 방식 5가지를 돌려 보니, 멱등 키를 공유하면 원장 행 수는 맞아도 결제 203건 중 87건을 검증 전인 새 버전이 기록했다."
difficulty: 중급
feature: shadow-testing
environment: ["Python 3.13.5", "Istio 1.32 문서", "nginx ngx_http_mirror_module (1.13.4 이상)", "Google SRE Workbook (2018)", "Microsoft Engineering Fundamentals Playbook, Shadow Testing (2024-09-17)"]
verification: executed
verified: true
topic_id: pe-372
---

## 들어가며

이번 글에서는 운영 요청의 사본을 새 버전에 보내 응답을 비교하는 섀도 테스트를 다룬다.

다음 상황을 가정해 보자. 결제 서비스의 요금 계산 모듈을 새로 짰다. 단위 테스트는 모두 통과했지만, 운영에서 들어오는
금액과 할인 조합을 다 만들어 볼 수는 없다. 그래서 프록시 설정 한 줄로 운영 요청을 새 버전에도 복제했는데, 잠시 뒤 같은 결제가
두 번씩 기록된다. 요청 1,000건 중 결제가 203건이면 원장에는 406행이 쌓인다. 급히 쓰기 요청을 복제에서 빼면 중복은 사라지지만,
정작 바꾼 결제 경로는 한 건도 확인하지 못한다. 시험에서는 카나리와의 차이, 그리고 **쓰기 중복을 막는 방법**을 묻는다.

> 구조와 도구의 동작은 공식 문서를 근거로 적었고, 쓰기 중복과 잡음 분리는 파이썬 모의 실험으로 확인했다.
> 실제 프록시로 트래픽을 복제한 것은 아니다.

## 정의

**섀도 테스트(Shadow Testing)는 운영 요청을 복제해 현재 버전과 새 버전에 함께 보내되, 사용자에게는 현재 버전의 응답만
돌려주고 새 버전의 응답은 모아서 비교하는 운영 환경 테스트 기법이다.**

ISO/IEC 표준의 정의는 찾지 못해, 아래 두 자료의 설명을 합쳐 쓴 문장이다. 두 자료는 강조점이 다르다.

- **Microsoft 엔지니어링 플레이북**: 새 버전이 같은 트래픽을 받지만 사용자에게 응답하지 않고, 그 응답을 모아 현재 버전과 **비교**한다. 섀도 배포라고도 부른다
- **Google SRE Workbook**: 트래픽 티잉(traffic teeing, 요청을 두 갈래로 복제하는 일)이라 부르며, 사본을 받은 쪽은 응답을 **버린다**고 설명한다

**트래픽 미러링**은 이 가운데 복제하는 기술을, **섀도 테스트**는 복제한 뒤 비교하고 판정하는 일까지를 가리키는 말로 구분해 쓴다.

## 등장 배경

기존 방식의 한계는 3가지다.

1. **시험 데이터가 실제 조합을 담지 못한다.** 플레이북은 코드 커버리지만으로는 실제로 생기는 조합을 놓칠 수 있다고 적는다
2. **만들어 낸 부하는 상태를 고루 훑지 못한다.** SRE Workbook은 인공 부하가 시스템의 여러 상태를 충분히 거치지 못한다고 지적한다
3. **카나리는 결함을 사용자에게 노출한다.** 비율을 줄여도 그 안의 사용자는 잘못된 응답을 받는다

섀도 테스트는 실제 요청을 쓰면서 응답은 돌려주지 않아 세 가지를 함께 줄인다. 대신 **응답을 버려도 처리 과정에서 생긴
쓰기는 남는다**는 새 문제가 생긴다.

## 구성요소 — 6가지

| 구성요소 | 역할 | 예 |
|---|---|---|
| ① 복제 지점 | 요청을 복제하고 v1의 응답만 돌려준다 | nginx, Envoy, Istio, Gateway API |
| ② 운영 버전(v1) | 사용자에게 응답하며 비교의 기준이 된다 | 현재 배포본 |
| ③ 후보 버전(v2) | 사본만 처리한다 | 새 배포본 |
| ④ 격리 장치 | v2의 쓰기가 운영에 닿지 않게 한다 | 별도 저장소, 외부 연계 대역(stub, 가짜 응답을 주는 대체물) |
| ⑤ 수집·비교기 | 같은 요청의 두 응답을 짝지어 비교한다 | Diffy, 자체 로그 비교 |
| ⑥ 판정 기준 | 차이·지연·오류의 허용 범위를 정한다 | 필드별 불일치율 |

**복제 지점은 비교까지 해 주지 않는다.** nginx는 복제 요청의 응답을 무시하고, Istio도 응답을 기다리지 않고 버린다.
Gateway API 역시 게이트웨이가 이 응답을 무시해야 한다고 정한다. 프록시 설정만으로 얻는 것은 v2의 오류율과 지연이고,
답이 같은지 알려면 ⑤를 따로 두어야 한다.

## 도식

![섀도 테스트의 구성요소 6가지와 두 경로](fig/shadow-structure.svg)

> **출처**: [Microsoft Engineering Fundamentals Playbook — Shadow Testing (2024-09-17)](https://microsoft.github.io/code-with-engineering-playbook/automated-testing/shadow-testing/) · [Istio 1.32 — Mirroring](https://istio.io/latest/docs/tasks/traffic-management/mirroring/) · [LinkedIn Engineering — Production testing with dark canaries (2020-09-10)](https://www.linkedin.com/blog/engineering/infrastructure/production-testing-with-dark-canaries) — 6가지로 묶은 것은 이 글의 정리다

답안지에는 상자 8개와 실선·점선만 옮긴다. 점선이 운영 저장소에 닿지 않는 것이 핵심이다.

## 절차 — 5단계

1. **대상 선정** — 읽기와 쓰기 요청을 나누고, 읽기처럼 보여도 조회수를 올리는 식의 부수 효과가 있는지 찾는다
2. **격리** — v2의 저장소와 외부 연계를 운영에서 떼어 놓는다
3. **복제** — 낮은 비율에서 시작해 늘린다. Istio는 `mirrorPercentage`를 생략하면 **100%를 복제**하므로 값을 적는다
4. **비교** — 잡음을 뺀 필드별 불일치율, 지연, 오류를 본다
5. **판정** — 기준을 통과하면 카나리로 넘기고, 복제 설정과 별도 저장소를 걷어 낸다

## 쓰기 중복을 막는 방법 — 모의 실험

요청 1,000건을 v1과 v2가 각각 처리하게 하고 쓰기를 다루는 방식 5가지를 비교했다. **v1과 v2는 같은 코드**이므로
불일치가 나오면 결함이 아니라 시험 구성이 만든 것이다. 사본은 절반의 확률로 원본보다 먼저 처리된다.
전체 소스: [`code/shadow_test.py`](code/shadow_test.py) · 실행 기록: [`code/output.txt`](code/output.txt)

```bash
python shadow_test.py
```

**실행 결과**

```text
[1 쓰기 처리 방식 - v1 과 v2 는 같은 코드]
  구성             | 원장 행 | v2가 쓴 행 | 실제 알림 | 조회 불일치 | 결제 불일치
  -----------------+---------+------------+-----------+-------------+------------
  A 그대로 복제    |     406 |        203 |       406 | 0/797       | 203/203
  B 멱등 키 공유   |     203 |         87 |       203 | 0/797       | 0/203
  C 쓰기 제외      |     203 |          0 |       203 | 0/797       | 0/0
  D 쓰기 제외+분리 |     203 |          0 |       203 | 636/797     | 0/0
  E 분리+대역      |     203 |          0 |       203 | 0/797       | 0/203
  (5행)
```

- **A**: 원장과 알림이 두 배가 됐는데 조회 불일치는 0이다. 두 버전이 똑같이 망가진 잔액을 읽기 때문이다. **조회 비교만 보면 정상으로 보인다**
- **B**: 멱등 키(같은 요청을 한 번만 처리하려고 붙이는 식별자)를 공유하면 행 수와 비교 결과가 모두 깨끗하다. 그러나 203건 중 **87건은 v2가 기록했다.** 사본이 먼저 도착하면 검증하지 않은 버전이 실제 결제를 처리하고, v1은 그 결과를 돌려준다
- **C**: 안전하지만 결제 비교가 0건이다. 바꾼 부분이 쓰기 경로라면 확인한 것이 없다
- **D**: v2에 쓰기는 보내지 않고 저장소만 떼어 놓으면 v2의 데이터가 옛 상태에 머문다. 코드가 같은데도 조회 797건 중 636건이 어긋났다
- **E**: 저장소를 분리하고 **쓰기도 함께 복제**하며 외부 연계는 대역으로 바꾼다. 중복 없이 조회와 결제를 모두 비교한 구성은 이것뿐이다

따라서 읽기 전용이면 C, 쓰기 경로까지 확인하려면 E를 고른다. E도 두 저장소가 같은 상태에서 출발하고 사본이 빠짐없이
같은 순서로 처리될 때의 결과다. 실제 미러링은 최선 노력(best effort, 전달을 보장하지 않음) 방식이라, 주기적으로 상태를 다시 맞춰야 한다.

## 응답에 섞인 잡음을 빼는 방법

응답에는 추적 번호나 무작위 배너처럼 매번 달라지는 필드가 있다. 이번에는 v2의 할인 계산에 반올림 대신 버림을 쓰는
결함을 심었다. Diffy는 이런 잡음을 가리려고 인스턴스 **3개**를 둔다. 새 코드인 candidate, 현재 코드인 primary, 그리고
primary와 **같은 코드**인 secondary다. 같은 방식으로 필드별 불일치율을 셌다.
앞의 `python shadow_test.py`가 이어서 찍는 부분이다.

**실행 결과**

```text
응답 전체를 비교하면 불일치 1000/1000건

[2 잡음 분리 - v2 의 price 에 결함을 심음]
  필드     | v1 대 v2 | v1 대 v1
  ---------+----------+---------
  price    |    47.7% |     0.0%
  currency |     0.0% |     0.0%
  trace_id |   100.0% |   100.0%
  banner   |    75.1% |    74.4%
  (4행)
```

응답을 통째로 비교하면 전부 불일치라 아무것도 가려낼 수 없다. 필드별로 나누면 불일치율이 가장 높은 `trace_id`가 아니라
**v1끼리는 같은데 v2와만 다른 `price`** 가 결함으로 드러난다. 판정 기준은 불일치율의 크기가 아니라 두 열의 차이다.

## 비교

| 구분 | 섀도 테스트 | 카나리 | 다크 론칭 |
|---|---|---|---|
| 답하는 질문 | 새 버전이 같은 답을 내는가 | 넓혀도 안전한가 | 새 기능의 부하를 견디는가 |
| 새 버전의 응답 | 사용자에게 가지 않음 | 일부 사용자가 받음 | 호출되지만 사용자가 알 수 없음 |
| 비교 대상 | **같은 요청**의 v1 응답 | 같은 기간의 대조군 | 공개 전의 성능 지표 |
| 요청을 만드는 곳 | 주로 프록시의 복제 | 라우터의 분배 | 운영 코드의 추가 호출 |
| 요청 처리량 | 복제한 만큼 늘어남 | 늘지 않음 | 추가 호출만큼 늘어남 |
| 주된 위험 | 쓰기 중복, 상태 어긋남 | 일부 사용자의 장애 | 뒷단 부하 |

다크 론칭은 경계가 흐린 용어다. Fowler(2020)는 새 백엔드 동작을 사용자가 모르게 호출해 부하를 살피는 일로 정의하면서,
카나리 릴리스를 느슨하게 이렇게 부르기도 한다고 적는다. 플레이북은 섀도 테스트와 비슷하다고만 한다. LinkedIn의 **다크 카나리**는
이름과 달리 복제 트래픽을 받고 응답을 버리므로 위 표에서는 섀도 테스트에 해당한다.

## 적용 시 고려사항

1. **읽기 요청도 하위 호출까지 확인한다.** LinkedIn은 부수 효과가 없는 읽기만 복제하라고 하면서, 프로필 조회가 조회수를
   올리는 예를 든다. 이런 요청은 사본임을 알아보고 쓰기를 건너뛰거나 별도 카운터를 쓴다. Istio는 복제 요청의 Host 헤더에
   `-shadow`를 붙이므로 이것을 구분자로 쓸 수 있다. 하위 서비스에는 그 표시를 직접 전달해야 한다.
2. **공유 자원을 의심한다.** SRE Workbook은 두 쪽이 캐시를 함께 쓰면 적중률이 부풀어 성능 측정이 무효가 된다고 적는다.
   v2의 하위 호출이 운영 자원을 쓰면 용량도 그만큼 더 필요하다.
3. **복제 비용이 원본 경로에 번지는지 본다.** nginx는 `mirror_request_body`가 기본으로 켜져 있어, 복제 전에 요청 본문을
   모두 읽고 버퍼링 없는 본문 전달을 끈다. 큰 파일을 올리는 경로에서는 영향을 먼저 잰다.
4. **섀도 통과를 배포 승인으로 보지 않는다.** SRE Workbook은 상태를 가진 시스템의 위험을 이 방식이 충분히 드러내지
   못한다고 지적한다. 새 응답을 받은 사용자의 다음 행동도 볼 수 없다. 카나리를 이어서 수행한다.
5. **사본도 운영 데이터다.** 개인정보가 v2의 로그와 비교기 저장소에 남는다. 접근 권한과 보존 기간을 운영과 같게 두고, 비교에 필요 없는 필드는 가린다.

## 정리

- **정의**: 운영 요청을 복제하고, 응답은 v1 것만 돌려주며, v2 응답은 모아 비교한다
- **구성요소 6가지**: 복제 지점 · v1 · v2 · 격리 장치 · 비교기 · 판정 기준
- **절차 5단계 — 대·격·복·비·판**: 대상 선정, 격리, 복제, 비교, 판정
- **쓰기 중복**: 읽기만이면 쓰기 제외, 쓰기까지 보려면 저장소 분리 + 쓰기 복제 + 외부 연계 대역. 멱등 키 공유는 v2가 운영에 쓰는 것을 막지 못한다
- **잡음**: v1을 두 벌 두고, v1끼리의 불일치율과 v2의 불일치율을 필드별로 견준다
- **순서**: 섀도(같은 답인가) → 카나리(넓혀도 안전한가)

> 기출 답안: [기출문제 — 운영 중인 애플리케이션의 배포 전략과 테스트 전략](../../exam/2026-12-22-running-application-deployment-and-testing-strategies/index.md)
>
> 개념 연결: [무중단 배포 전략 — 롤링·블루그린·카나리의 차이와 스키마를 나눠 바꾸는 순서](../2026-10-09-zero-downtime-deployment-expand-contract/index.md)

## 참고 자료

- [Microsoft Engineering Fundamentals Playbook — Shadow Testing (2024-09-17)](https://microsoft.github.io/code-with-engineering-playbook/automated-testing/shadow-testing/) — 동작 방식, 적용 시점, 다크 론칭과의 유사성
- [Google SRE Workbook, Ch.16 Canarying Releases (O'Reilly, 2018)](https://sre.google/workbook/canarying-releases/) — 트래픽 티잉, 상태를 가진 시스템과 공유 캐시의 한계, 인공 부하
- [Istio 1.32 — Mirroring](https://istio.io/latest/docs/tasks/traffic-management/mirroring/) — 응답 폐기, `-shadow` 헤더
- [Istio 1.32 — Virtual Service, HTTPRoute](https://istio.io/latest/docs/reference/config/networking/virtual-service/#HTTPRoute) — `mirrorPercentage` 기본값, 최선 노력 방식
- [nginx — Module ngx_http_mirror_module](https://nginx.org/en/docs/http/ngx_http_mirror_module.html) — 응답 무시, `mirror_request_body` 기본값과 영향
- [Kubernetes Gateway API — HTTP request mirroring](https://gateway-api.sigs.k8s.io/guides/http-request-mirroring/) — 복제 대상의 응답을 무시해야 한다는 규정
- [Diffy README (twitter-archive, 2020-07-02 보관 처리)](https://github.com/twitter-archive/diffy) — candidate·primary·secondary와 잡음 판정
- [M. Fowler, DarkLaunching (2020-04-29)](https://martinfowler.com/bliki/DarkLaunching.html) — 다크 론칭의 정의와 용어의 혼용
- [LinkedIn Engineering — Production testing with dark canaries (2020-09-10)](https://www.linkedin.com/blog/engineering/infrastructure/production-testing-with-dark-canaries) — 읽기 요청의 부수 효과와 대책 (2차 자료)
