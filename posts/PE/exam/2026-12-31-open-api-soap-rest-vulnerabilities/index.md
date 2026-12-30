---
title: "기출문제 — 개방형 API의 특징, SOAP와 REST의 구성요소, 취약점과 대응 방안"
date: 2026-12-31
categories: [PE]
subcategory: exam
track: exam
exam_kind: essay
tags: [정보관리기술사, 기출문제, open-api, soap, rest, api-security]
description: "개방형 API를 NIST SP 800-228의 노출 범위 분류로 정의하고, SOAP 메시지 구조와 REST의 데이터 요소·제약 6가지를 비교한 뒤, OWASP API 보안 위험 10가지를 4묶음으로 나눠 배포 전·실행 중 대응 방안을 정리했다."
difficulty: 중급
environment: ["NIST SP 800-228 (2025-06)", "OWASP API Security Top 10 2023", "W3C SOAP 1.2 제2판 (2007-04-27)", "Fielding 박사학위 논문 5장 (2000)", "RFC 9110 (2022-06)", "RFC 9700 (2025-01)"]
verification: manual-only
verified: true
---

기출문제에서 개방형 API를 세 갈래로 나눠 묻는다. 무엇이고 어떤 특징이 있는지, 구현 방식인
SOAP와 REST가 각각 무엇으로 이루어지는지, 그리고 외부에 열었을 때 생기는 취약점을 어떻게
막는지다. 문항 순서대로 Ⅱ·Ⅲ·Ⅳ를 세운다.

> 실행 검증 없음. 개방형 API의 분류와 보호 통제는 NIST SP 800-228(2025-06 발행본 PDF)을, SOAP는
> W3C SOAP 1.2 권고안을, REST는 필딩의 논문 5장을, 취약점은 OWASP API Security Top 10 2023을
> 근거로 썼다. NIST 문서는 2026-03-13에 갱신판이 나왔고 부록 D·E가 추가됐다. 이 글이 인용한
> 권고 번호는 2025-06 발행본의 것이다. 취약점 4묶음은 10가지를 외우기 쉽게 나눈
> **답안용 구성**이다.

---

## Ⅰ. 개요

### 가. 등장 배경 — 3가지

| 배경 | 내용 |
|---|---|
| ① 연계 대상이 조직 밖으로 넓어졌다 | 제휴사·앱 개발자마다 전용 연계를 따로 만들면 상대가 늘 때마다 개발과 시험이 반복된다 |
| ② 데이터 개방 요구 | 공공데이터처럼 계속 바뀌는 정보는 파일로 한 번 내려주는 것보다 호출할 때마다 최신 값을 주는 방식이 맞는다 |
| ③ 서비스 단위 구조의 확산 | 마이크로서비스와 SaaS가 기능을 API로 제공하면서 API가 시스템 사이의 기본 통로가 됐다 |

### 나. 답안의 축

개방형 API는 **누가 쓰는지 미리 다 알 수 없는 인터페이스**다. 그래서 계약(명세)을 분명히 적어야
하고, 호출자를 믿는 전제를 둘 수 없다. 앞의 요구가 Ⅲ의 SOAP·REST로, 뒤의 요구가 Ⅳ의 보안으로
이어진다.

## Ⅱ. 개방형 API의 정의 및 특징

### 가. 정의

**개방형 API**(Open API, 공개 API)는 조직이 가진 데이터나 기능을 조직 밖의 이용자가 프로그램에서
호출해 쓸 수 있도록, 호출 규격을 공개하고 접근을 허용한 애플리케이션 프로그래밍 인터페이스다.

| 출처 | 정의의 초점 |
|---|---|
| NIST SP 800-228 (부록 A.1) | 노출 범위로 나눈 API 3종 가운데 가장 넓은 대상에게 노출되고, 외부 제휴나 서비스에 쓰이는 API |
| 공공데이터포털 | 누구나 사용할 수 있도록 공개된 API |

"누구나"가 **무조건 익명**이라는 뜻은 아니다. 공공데이터포털도 활용 신청과 승인을 거쳐 인증키를
발급하고, 이용자는 호출할 때 그 키를 함께 보낸다.

### 나. 노출 범위에 따른 API 분류 — 3종 (NIST SP 800-228)

| 구분 | 개방형(Open/Public) API | 제휴(Partner) API | 비공개(Private) API |
|---|---|---|---|
| 이용자 | 불특정 고객·외부 개발자 | 협약을 맺은 기업 | 조직 내부 시스템 |
| 접근 조건 | 공개 등록, 키 발급 | 협약에 따른 제한 | 내부 통제 |
| 변경 영향 | 이용자를 다 파악하기 어렵다 | 상대와 협의해 바꾼다 | 내부 일정으로 바꾼다 |
| 예 | 공공데이터 조회, 지도 | 제휴사 주문 연계 | 마이크로서비스 간 호출 |

### 다. 특징 — 5가지

| 특징 | 내용 |
|---|---|
| ① 공개된 계약 | 주소·입력·출력·오류를 문서로 공개한다. 이용자는 내부 구현을 몰라도 쓴다 |
| ② 구현과의 분리 | 계약만 지키면 내부의 언어·DB·서버를 바꿔도 이용자 코드는 그대로다 |
| ③ 플랫폼 독립 | HTTP·XML·JSON 같은 공통 규격을 써서 언어와 운영체제를 가리지 않는다 |
| ④ 재사용과 조합 | 여러 API를 묶어 새 서비스를 만든다 |
| ⑤ 통제된 개방 | 인증키, 호출량 제한, 이용 약관으로 사용 범위를 관리한다 |

이름이 비슷한 **OpenAPI 명세**(OpenAPI Specification)와는 다르다. 개방형 API는 공개 범위를
가리키고, OpenAPI 명세는 HTTP API의 계약을 기계가 읽는 형식으로 적는 표준이다. 비공개 API도
OpenAPI 명세로 적을 수 있다.

## Ⅲ. SOAP 및 REST의 구성요소

### 가. 구조 모식도

![왼쪽은 SOAP 메시지로 필수 Envelope 안에 선택 Header와 필수 Body가 있고 오류일 때 Body에 Fault가 들어간다. 오른쪽은 REST로 클라이언트가 메서드와 자원 식별자를 보내고 자원을 가진 서버가 표현과 상태 코드를 돌려준다](fig/soap-rest-components.svg)

> **출처**: [W3C SOAP Version 1.2 Part 1 §5 SOAP Message Construct](https://www.w3.org/TR/soap12-part1/#soapenv)(왼쪽 메시지 구조와 필수 여부) ·
> [Fielding, Architectural Styles §5.1~5.2](https://ics.uci.edu/~fielding/pubs/dissertation/rest_arch_style.htm)(오른쪽 데이터 요소와 무상태 제약) ·
> [RFC 9110 HTTP Semantics §9](https://www.rfc-editor.org/rfc/rfc9110.html#section-9)(메서드)

### 나. SOAP의 구성요소

**SOAP**는 구조화된 정보를 XML 메시지로 교환하는 W3C 표준 프로토콜이다.

**메시지 구성요소 4가지**

| 요소 | 필수 여부 | 역할 |
|---|---|---|
| ① Envelope | 필수 | 메시지의 최상위 요소. 이 XML이 SOAP 메시지임을 나타낸다 |
| ② Header | 선택 | 본문과 분리된 부가 정보. 보안 토큰·서명을 싣고, 중간 노드가 처리할 수 있다 |
| ③ Body | 필수 | 최종 수신자에게 가는 요청·응답 내용 |
| ④ Fault | 오류일 때 | Body 안에 넣는 오류 정보. Code와 Reason이 필수, Node·Role·Detail은 선택이다 |

**함께 쓰는 규격 3가지**

| 규격 | 역할 |
|---|---|
| WSDL | 웹 서비스가 제공하는 기능과 메시지, 접속 지점을 적는 XML 언어. 2.0이 W3C 권고안이다 |
| UDDI | 서비스를 등록하고 찾는 저장소 규격 |
| WS-Security | 메시지 자체에 보안 토큰·서명·암호화를 적용하는 OASIS 표준 |

### 다. REST의 구성요소

**REST**(Representational State Transfer)는 프로토콜이 아니라 분산 하이퍼미디어 시스템을 위한
**아키텍처 스타일**, 곧 설계 제약의 묶음이다. HTTP로 구현할 때 실제로 만나는 요소는 3가지다.

| 요소 | 내용 | 예 |
|---|---|---|
| ① 자원(Resource)과 식별자 | 이름을 붙일 수 있는 정보. URI로 가리킨다 | `/orders/7` |
| ② 메서드(Method) | 자원에 할 동작. 뜻을 HTTP가 정해 둔다 | `GET`, `POST`, `PUT`, `DELETE` |
| ③ 표현(Representation) | 자원의 상태를 옮겨 적은 데이터와 그 메타데이터 | JSON 본문, `Content-Type` |

논문은 이 밖에 자원 메타데이터와 제어 데이터를 더해 데이터 요소를 6가지로 든다. 메서드는 이
목록에 따로 있지 않고 HTTP가 제공하는 균일 인터페이스의 일부다.

**제약조건 6가지** — 이것을 지켜야 REST라고 부른다.

| 제약 | 얻는 것 |
|---|---|
| ① 클라이언트-서버 | 화면과 데이터 저장을 분리해 따로 발전시킨다 |
| ② 무상태(Stateless) | 요청 하나에 필요한 정보가 다 있어 어느 서버가 받아도 처리된다 |
| ③ 캐시(Cache) | 재사용 가능한 응답을 표시해 호출을 줄인다 |
| ④ 균일 인터페이스 | 자원마다 다른 규칙 없이 같은 방식으로 다룬다 |
| ⑤ 계층화 시스템 | 게이트웨이·프록시를 끼워 넣어도 클라이언트는 그대로다 |
| ⑥ 주문형 코드(Code-On-Demand) | 서버가 실행 코드를 내려 기능을 확장한다. **유일한 선택 제약**이다 |

균일 인터페이스는 다시 4가지로 나뉜다. 자원 식별, 표현을 통한 자원 조작, 자기 서술적 메시지,
애플리케이션 상태의 엔진으로서의 하이퍼미디어(HATEOAS, 다음에 할 수 있는 동작을 응답 안의
링크로 알려 주는 것)다.

### 라. SOAP와 REST 비교

| 구분 | SOAP | REST |
|---|---|---|
| 성격 | 메시지 프로토콜(표준 규격) | 아키텍처 스타일(제약의 묶음) |
| 중심 | 수행할 동작과 메시지 | 자원과 그 표현 |
| 데이터 형식 | XML | 정해져 있지 않다. JSON을 많이 쓴다 |
| HTTP의 쓰임 | 메시지를 나르는 통로. 다른 프로토콜에도 바인딩할 수 있다 | 메서드·상태 코드·캐시의 뜻을 그대로 쓴다 |
| 계약 | WSDL | OpenAPI 명세 등. REST가 요구하는 것은 아니다 |
| 메시지 보안 | WS-Security로 메시지 단위 서명·암호화 | 주로 TLS로 전송 구간을 보호하고 토큰으로 인가한다 |
| 캐시 | 요청을 주로 `POST`로 보내 HTTP 캐시를 쓰기 어렵다 | `GET` 응답을 HTTP 캐시가 재사용한다 |
| 재시도 판단 | HTTP만 봐서는 알 수 없다 | `GET`·`PUT`·`DELETE`는 멱등(여러 번 보내도 의도한 효과가 한 번과 같음)으로 정의돼 있다 |
| 맞는 곳 | 중간 노드를 거쳐도 메시지 보안이 유지돼야 하는 기관 간 연계, 기존 시스템 | 불특정 다수에게 여는 API, 모바일·웹 |

선택 기준은 우열이 아니라 **보호해야 할 구간**과 **이용자 층**이다. 개방형 API는 이용자의 진입
부담이 낮아야 하므로 REST를 기본으로 두고, 메시지 단위 증빙이 필요한 연계에 SOAP를 남긴다.

## Ⅳ. 취약점 및 대응 방안

### 가. 개방형 API가 취약해지는 이유 — 3가지

① 명세가 공개돼 있어 공격자도 주소와 입력 형식을 안다.
② 화면을 거치지 않고 데이터에 바로 닿는다. 화면에서 숨긴 항목도 응답에는 실려 나갈 수 있다.
③ 호출자가 프로그램이라 자동 반복이 정상 사용과 구분되지 않는다.

### 나. 취약점 — 4묶음 10가지 (OWASP API Security Top 10 2023)

| 묶음 | 번호와 이름 | 내용 |
|---|---|---|
| 인증·인가 | API1 객체 수준 인가 미흡 | 요청의 객체 ID가 호출자의 것인지 확인하지 않는다 |
| | API2 인증 미흡 | 토큰 검증 누락, 무차별 대입 방지 부재로 다른 사용자로 위장된다 |
| | API3 객체 속성 수준 인가 미흡 | 보여서는 안 되는 속성을 응답에 싣거나, 바꾸면 안 되는 속성을 바꾸게 둔다 |
| | API5 기능 수준 인가 미흡 | 일반 사용자가 관리 기능을 호출할 수 있다 |
| 과다 사용 | API4 자원 소비 무제한 | 호출 수·크기 제한이 없어 서비스가 멈추거나 비용이 늘어난다 |
| | API6 민감한 업무 흐름 무제한 접근 | 예매·가입 같은 흐름을 자동화로 대량 수행한다 |
| 입력·연계 | API7 서버 측 요청 위조(SSRF) | 이용자가 준 주소로 서버가 검증 없이 요청을 보낸다 |
| | API10 외부 API의 안전하지 않은 사용 | 제3자 API의 응답을 검증 없이 믿는다 |
| 운영 관리 | API8 보안 설정 오류 | 불필요한 기능, 상세한 오류 메시지, 잘못된 설정이 남아 있다 |
| | API9 부적절한 자산 관리 | 옛 버전과 시험용 API가 목록 없이 방치된다 |

10가지 가운데 3가지(API1·API3·API5)가 인가 문제다. **인증을 통과한 정상 이용자가 남의
데이터를 요청하는 경우**이므로 인증키만으로는 막지 못한다.

### 다. SOAP와 REST에서 갈리는 취약점

| 방식 | 두드러지는 취약점 | 대응 |
|---|---|---|
| SOAP | XML 외부 개체 참조(XXE), 개체 확장으로 자원을 고갈시키는 XML 폭탄, 과대 메시지 | 스키마 검증, DTD 거부(SOAP 1.2는 메시지에 DTD를 넣지 못하게 한다), 메시지 크기 제한, WS-Security 서명 |
| REST | URL에 실린 키·토큰의 로그 노출, 허용하지 않은 메서드, JWT 검증 누락 | 키는 헤더로 전달, 메서드 허용 목록(그 외 405), 서명·발급자·대상·만료 검증 |

### 라. 보호 지점 모식도

![외부 이용자의 요청이 TLS로 API 게이트웨이에 들어와 인증, 호출량 제한, 형식 검증, 기록을 거치고, API 서비스에서 객체·속성·기능 단위 인가를 받는다. 두 지점의 정책은 배포 전에 만든 API 명세와 목록에서 나온다](fig/open-api-protection-points.svg)

> **출처**: [NIST SP 800-228 (2025-06) §1, §3.1, §3.2](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-228.pdf)(게이트웨이의 역할, 배포 전·실행 중 통제) ·
> [OWASP API Security Top 10 2023](https://api-security.owasp.org/editions/2023/en/0x11-t10/)(인가 3종, 외부 연계). 두 문서를 합쳐 통제의 위치를 놓은 답안용 구성이다.

### 마. 대응 방안 — 2단계 9가지

NIST SP 800-228은 통제를 **배포 전(pre-runtime)** 과 **실행 중(runtime)** 으로 나눈다.
표의 REC-API는 그 문서의 권고 번호다.

| 단계 | 대응 방안 | 막는 취약점 | 근거 |
|---|---|---|---|
| 배포 전 | ① 명세를 기계가 읽는 형식으로 쓰고 요청·응답 스키마와 값의 범위를 정한다 | API3, API10 | REC-API-1~3 |
| | ② API 목록에 소유자·버전·폐기 일정을 적고 옛 버전을 없앤다 | API9 | REC-API-4 |
| | ③ 설정 기준을 정해 배포 때마다 점검하고, 오류 응답에서 내부 정보를 뺀다 | API8 | OWASP API8 |
| 실행 중 | ④ 공개 데이터라도 모든 통신을 암호화한다 | 도청·변조 | REC-API-9 |
| | ⑤ 이용자는 OpenID Connect·OAuth 2.0 등 표준으로 인증하고, API 키는 **호출 프로그램 식별**에만 쓴다 | API2 | REC-API-11 |
| | ⑥ 객체·속성·기능 단위로 매 요청 인가한다 | API1, 3, 5 | REC-API-12, 20 |
| | ⑦ 요청과 응답을 스키마로 검증하고, 서버가 나가는 주소는 허용 목록으로 제한한다 | API7, API10 | REC-API-13, OWASP API7 |
| | ⑧ 키·이용자별 호출량, 본문 크기, 반환 건수를 제한한다(초과 시 429) | API4, API6 | REC-API-15, 16 |
| | ⑨ 호출 기록을 남겨 감시하고 문제 이용자를 차단한다 | 전체 | REC-API-17, 18 |

**처리 순서는 인증 → 인가 → 검증이다**(REC-API-14). 입력 검증을 먼저 하면 "이미 쓰는 아이디"
같은 검증 오류가 권한 없는 호출자에게 정보를 알려 준다.

**OAuth 2.0을 쓸 때의 요구 4가지**(RFC 9700)

| 항목 | 요구 |
|---|---|
| 공개 클라이언트(비밀을 안전하게 둘 수 없는 앱) | PKCE(인가 코드를 가로채도 토큰으로 바꾸지 못하게 하는 확인 값)를 반드시 쓴다 |
| 비밀번호 전달 방식(resource owner password credentials) | 쓰지 않는다 |
| 리디렉션 주소 | 등록한 값과 정확히 일치하는지 비교한다 |
| 접근 토큰 | 최소 권한과 대상 서버로 범위를 좁힐 것을 권고한다 |

### 바. 적용 시 고려사항 — 4가지

① **인가를 게이트웨이에만 맡기지 않는다.** 게이트웨이는 토큰이 유효한지는 알아도 주문 7번이
누구 것인지는 모른다. 객체 단위 인가는 데이터를 가진 서비스가 한다.

② **웹 방화벽을 대응의 끝으로 두지 않는다.** 웹 방화벽은 공격 모양의 입력은 찾지만, 모양이
정상인 남의 주문 조회는 구분하지 못한다.

③ **버전 정책을 공개 전에 정한다.** 이용자를 다 알 수 없으므로 폐기 공지 기간과 방법을 약관에
적어 두지 않으면 옛 버전이 계속 남아 API9로 이어진다.

④ **응답 항목을 최소로 정한다.** 내부 객체를 통째로 내보내지 않고 공개할 속성만 골라 싣는다.
개인정보 항목은 명세에 표시해 두고 점검한다.

## Ⅴ. 결론

개방형 API는 조직의 데이터와 기능을 공개된 계약으로 외부에 여는 인터페이스다. SOAP는
Envelope·Header·Body·Fault로 메시지 규격을 정하고, REST는 자원·메서드·표현과 6가지 제약으로 설계를
정한다. 불특정 다수에게 여는 용도에는 REST가, 중간 노드를 거치는 메시지 단위 보안에는 SOAP가 맞다.
보안에서는 인증키 발급에서 멈추지 않고 **매 요청의 객체·속성·기능 단위 인가**까지 내려가야
하며, 배포 전의 명세·목록 관리와 실행 중의 인증·인가·검증·제한·감시가 함께 있어야 한다. 명세를
기준으로 게이트웨이 정책과 시험을 자동 생성하면, 공개한 계약과 실제 통제가 어긋나는 일을 줄일 수 있다.

> 개념 정리: [MSA — 서비스를 나누는 기준과 나눈 뒤 늘어나는 비용](../../software-engineering/2026-09-22-msa-decomposition-and-cost/index.md) ·
> [제로 트러스트 아키텍처 — NIST SP 800-207의 7원칙과 3구성요소](../../security/2026-10-08-zero-trust-architecture-nist-sp-800-207/index.md) ·
> [MCP 인가 구조 — OAuth 2.1 토큰을 서버 하나에만 쓰이도록 묶는 방법](../../security/2026-11-11-mcp-authorization-oauth-resource-audience/index.md)

끝

## 답안 작성 메모

- **먼저 쓸 것**: Ⅲ의 구조 모식도. 왼쪽에 상자를 겹쳐 Envelope·Header·Body·Fault를 그리고,
  오른쪽에 클라이언트와 자원을 화살표 두 개로 잇는다. 이 그림이 (나) 문항의 뼈대가 된다.
- **점수가 갈리는 지점**:
  - REST를 "가벼운 프로토콜"이 아니라 **아키텍처 스타일**로 쓰는 것. 제약 6가지를 개수와 함께
    적고, 주문형 코드만 선택이라는 한 줄을 붙인다.
  - SOAP 구성요소에 **필수·선택 여부**를 적는 것. Header는 선택이고 Body는 필수다.
  - 취약점을 인증에서 끝내지 않고 **인가 3종**(객체·속성·기능)으로 나누는 것.
  - 취약점과 대응을 **짝지어** 쓰는 것. 대응만 나열하면 무엇을 막는지 채점자가 알 수 없다.
- **시간이 모자라면**: Ⅳ 다(방식별 취약점)와 OAuth 요구 표를 뺀다. 두 모식도, Ⅲ 라의 비교표,
  취약점 10가지 표는 남긴다.
- **빠지기 쉬운 함정**:
  - 개방형 API(Open API)와 OpenAPI 명세를 같은 것으로 쓰는 것.
  - 개방형을 인증 없는 API로 쓰는 것. 공개하되 신청과 키로 통제하는 것이 보통이다.
  - "SOAP는 안전하고 REST는 취약하다"로 비교하는 것. 보호하는 단위가 메시지냐 전송 구간이냐의
    차이다.
- 개수를 붙인다 — 분류 3종, 특징 5가지, SOAP 요소 4가지와 규격 3가지, REST 요소 3가지와 제약
  6가지, 취약점 4묶음 10가지, 대응 2단계 9가지, 고려사항 4가지.

## 참고 자료

- [NIST SP 800-228, Guidelines for API Protection for Cloud-Native Systems (2025-06)](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-228.pdf) — §1 API와 게이트웨이, §2 위험, §3 권고 통제, §4.4.1 웹 방화벽의 한계, 부록 A.1 노출 범위 분류. [2026-03-13 갱신판 안내](https://csrc.nist.gov/pubs/sp/800/228/upd1/final)
- [OWASP API Security Top 10 2023](https://api-security.owasp.org/editions/2023/en/0x11-t10/) — 위험 10가지. [API1 객체 수준 인가](https://api-security.owasp.org/editions/2023/en/0xa1-broken-object-level-authorization/) · [API2 인증](https://api-security.owasp.org/editions/2023/en/0xa2-broken-authentication/)의 예방 항목
- [W3C, SOAP Version 1.2 Part 1: Messaging Framework (Second Edition) (2007-04-27)](https://www.w3.org/TR/soap12-part1/) — §5 메시지 구조와 DTD 금지, §5.4 Fault
- [W3C, SOAP Version 1.2 Part 0: Primer (Second Edition) (2007-04-27)](https://www.w3.org/TR/soap12-part0/) — §2.1 메시지, §2.3 Fault, §4 바인딩
- [W3C, WSDL Version 2.0 Part 1: Core Language (2007-06-26)](https://www.w3.org/TR/wsdl20/)
- [OASIS, UDDI Version 3.0.2 (2004-10-19)](https://www.oasis-open.org/committees/uddi-spec/doc/spec/v3/uddi-v3.0.2-20041019.htm) — Introduction
- [OASIS, Web Services Security: SOAP Message Security 1.1.1 (2012-05-18)](https://docs.oasis-open.org/wss-m/wss/v1.1.1/os/wss-SOAPMessageSecurity-v1.1.1-os.html) — §1 세 가지 메커니즘
- [Roy T. Fielding, Architectural Styles and the Design of Network-based Software Architectures, Chapter 5 (2000)](https://ics.uci.edu/~fielding/pubs/dissertation/rest_arch_style.htm) — §5.1 제약, §5.2 아키텍처 요소
- [RFC 9110, HTTP Semantics (2022-06)](https://www.rfc-editor.org/rfc/rfc9110.html) — §9.2.1 안전한 메서드, §9.2.2 멱등 메서드
- [RFC 9700, Best Current Practice for OAuth 2.0 Security (2025-01)](https://www.rfc-editor.org/rfc/rfc9700.html) — §2 모범 사례
- [OpenAPI Specification v3.2.1 (2026-09-10)](https://spec.openapis.org/oas/latest.html) — Introduction
- [OWASP, Web Service Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Web_Service_Security_Cheat_Sheet.html) · [REST Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/REST_Security_Cheat_Sheet.html) — 방식별 대응 (2026-12 열람)
- [공공데이터포털, 공공데이터 활용방법 — 오픈API](https://www.data.go.kr/ugs/selectPublicDataUseGuideMetView.do) — 정의, 활용 신청과 인증키 발급 (2026-12 열람)
