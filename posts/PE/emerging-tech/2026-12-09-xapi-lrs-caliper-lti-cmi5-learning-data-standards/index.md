---
title: "학습 경험 데이터 표준 — xAPI·LRS·cmi5·Caliper·LTI가 각각 맡는 일"
date: 2026-12-09
categories: [PE]
subcategory: emerging-tech
track: pe
tags: [정보관리기술사, emerging-tech, xapi, lrs, lti, 개념정리]
description: "에듀테크 서비스 사이에서 학습 기록을 모으는 표준을 실행 층(LTI 1.3, cmi5)과 기록 층(xAPI·LRS, Caliper 1.2)으로 나눠 정리했다. xAPI 문장의 필수 3속성과 LRS 리소스 8가지, cmi5 동사 9개의 발신 주체, Caliper 프로파일 15개, LTI Advantage 서비스 3가지를 ADL·AICC·1EdTech 명세 원문으로 확인했다."
difficulty: 중급
environment: ["ADL xAPI 1.0.3 (2016-09-21)", "IEEE 9274.1.1-2023", "cmi5 Quartz 1st Edition (2016-06-01)", "1EdTech Caliper Analytics 1.2 (2020-03-27)", "1EdTech LTI 1.3 (2019-04-16)"]
verification: manual-only
verified: true
topic_id: pe-340
---

> 실행 검증 없음. 정의와 항목은 ADL xAPI 1.0.3 명세(GitHub 원문), IEEE SA의 9274.1.1-2023 안내 페이지,
> AICC cmi5 Quartz 명세, 1EdTech Caliper 1.2·LTI 1.3·Deep Linking 2.0·AGS 2.0·NRPS 2.0 명세를 직접 읽고
> 따랐다. LRS를 띄워 문장을 보내 보지는 않았다. 아래 JSON은 명세 구조를 보이는 예시다.

## 들어가며

이번 글에서는 여러 회사의 학습 서비스를 함께 쓸 때 서비스를 띄우고 학습 기록을 모으는 표준 5가지의 역할을 다룬다.

다음 상황을 가정해 보자. 한 학교가 LMS(학습 관리 시스템) 위에 회사가 다른 퀴즈·실습·교과서 서비스를 붙였다.
학생은 서비스를 옮길 때마다 다시 로그인하고, 교사는 한 반의 진도를 보려고 서비스마다 로그를 내려받아 엑셀로
합친다. 기록의 모양이 제각각이라 서비스가 하나 늘 때마다 변환 작업을 새로 만들어야 한다. 이때 필요한 표준은 하나가
아니며, 서비스를 띄우는 일과 기록을 남기는 일을 서로 다른 표준이 맡는다. 시험에서는 AI 디지털교과서나 학습분석
문항에서 **"표준화된 학습 데이터"를 구체적인 표준 이름과 역할로 쓸 수 있는지**를 묻는다.

## 정의

**xAPI(Experience API)** 는 **학습 경험을 "행위자–동사–대상" 형태의 문장(Statement)으로 표현해 학습기록저장소로
보내고 조회하는 데이터 형식과 전송 규약**이다. ADL 명세 용어 절(About §4.0)은 문장을 xAPI에서 추적되는 경험이나
사건의 증거를 보이는 데이터 구조로 정의한다. IEEE는 이를 9274.1.1-2023으로 표준화했고, IEEE SA는 이 표준을
xAPI 1.0.3을 개선·표준화한 작업으로 소개한다.

**LRS(Learning Record Store, 학습기록저장소)** 는 **학습 기록을 받아 저장하고, 권한 있는 클라이언트에 조회를
제공하는 서버**다(About §4.0, §5.0). 기록을 보내는 쪽을 LRP(Learning Record Provider, 예전 이름 Activity Provider),
읽는 쪽을 LRC(Learning Record Consumer)라 부른다.

## 등장 배경

LMS와 콘텐츠가 한 묶음이던 시절에는 LMS가 콘텐츠를 띄우고 결과도 직접 받았다. 서비스가 여러 회사로 쪼개지자
두 가지가 따로 필요해졌다. 하나는 **다른 회사의 도구를 안전하게 띄우는 규약**이고, 다른 하나는 **누가 무엇을
했는지를 같은 문법으로 남기는 규약**이다. 앞의 것을 LTI가, 뒤의 것을 xAPI·Caliper가 맡는다.

xAPI는 문장 문법이 자유로워 어디서나 쓸 수 있는 대신, LMS가 콘텐츠를 띄우고 이수를 판정하는 규칙은 정하지 않는다.
그 빈자리를 채운 것이 cmi5다. cmi5는 LMS와 학습 단위(AU) 사이의 실행 시점 통신을 xAPI 위에서 정한다(cmi5 §1.0).

## 구성요소 / 절차

### 표준 5가지의 분담

| 층 | 표준 | 표준화 기구 · 현행판 | 맡는 일 |
|---|---|---|---|
| 기록 | ① xAPI | ADL 1.0.3 (2016-09-21), IEEE 9274.1.1-2023 | 학습 경험을 문장으로 기록·전송 |
| 기록 | ② LRS | xAPI 명세 안의 구성요소 | 문장 저장·조회 |
| 실행 + 기록 | ③ cmi5 | AICC, Quartz 1판 (2016-06-01) | LMS가 AU를 띄우고 xAPI로 이수 판정 |
| 기록 | ④ Caliper | 1EdTech, 1.2 (2020-03-27) | 학습·이용 이벤트를 정해진 어휘로 수집 |
| 실행 | ⑤ LTI | 1EdTech, 1.3 (2019-04-16) | 플랫폼이 외부 도구를 띄우고 신원·맥락 전달 |

### xAPI 문장 — 필수 3속성

문장은 `actor`, `verb`, `object`를 반드시 쓴다(Data §2.2). 나머지는 선택이거나 LRS가 채운다(Data §2.4).

```json
{
  "actor":  {"objectType": "Agent", "mbox": "mailto:learner@example.com"},
  "verb":   {"id": "http://adlnet.gov/expapi/verbs/completed", "display": {"ko-KR": "완료했다"}},
  "object": {"id": "http://example.com/activities/unit-3-quiz"},
  "result": {"score": {"scaled": 0.85}, "success": true}
}
```

| 구분 | 속성 |
|---|---|
| 필수 3개 | `actor`, `verb`, `object` |
| 선택 5개 | `result`, `context`, `timestamp`(없으면 LRS가 채움), `authority`, `attachments` |
| LRS가 정함 | `stored`, `id`(권장, 없으면 LRS가 생성) |

문장은 **불변**이다. 되돌리는 유일한 방법은 예약 동사 `voided`로 원래 문장을 가리키는 새 문장을 보내는 것이다
(Data §2.3).

### LRS 리소스 8가지 (Communication §2.1~§2.8)

Statement, Documents, State, Agents, Activities, Agent Profile, Activity Profile, About. LRS는 이 전부를
지원해야 한다. 문장은 Statement 리소스로, 문장이 아닌 상태 값(예: 이어 보기 위치)은 State 리소스로 오간다.

### cmi5 동사 9가지 (§9.3)

| 보내는 쪽 | 동사 |
|---|---|
| LMS | launched, abandoned(비정상 종료), waived(면제), satisfied(블록·과정 이수) |
| AU | initialized, completed, passed, failed, terminated |

한 세션은 `initialized`로 시작해 `terminated`로 끝나야 한다(§9.3). `completed`·`passed`는 AU가 보내지만,
이수 기준(moveOn)에 따라 LMS가 대신 내기도 한다. LMS는 AU를 띄울 때 `endpoint`, `fetch`, `actor`, `registration`,
`activityId` 5개 값을 넘기고(§8.1), AU는 `fetch` 주소에 POST로 한 번만 인증 토큰을 받는다(§8.2).

### Caliper와 LTI

**Caliper 1.2**는 이벤트를 `actor`·`action`·`object`·`eventTime` 중심으로 정의하고(§2.1), 이벤트 종류를
**프로파일 15개**(주석·평가·과제·피드백·토론·채점·미디어·읽기·자원 관리·검색·세션·설문·도구 실행·도구 사용·일반)로
묶는다(§3). 센서가 Sensor API로 Endpoint에 보내고(§5·§6), 형식은 JSON-LD(JSON에 용어의 뜻을 가리키는 주소를 붙인 형식)다(§4).

**LTI 1.3**은 OAuth 1.0a 서명을 버리고 OpenID Connect(OAuth 2.0 위에서 사용자 신원을 전달하는 규약)·서명된 JWT(서명을 붙인 JSON 토큰)·OAuth 2.0으로 옮겼다(§2). 플랫폼이 OpenID
제공자 역할을 하며 실행 메시지를 JWT로 보낸다(§3.4). **LTI Advantage**로 묶이는 서비스는 3가지다.
Deep Linking 2.0(도구의 콘텐츠를 골라 플랫폼에 넣기), AGS 2.0(성적 항목·점수·결과), NRPS 2.0(수강 명단과 역할)이며,
셋 다 2019-04-16에 발행됐다.

## 도식

![LTI·cmi5가 맡는 실행 층과 xAPI·LRS·Caliper가 맡는 기록 층](fig/learning-data-standards-flow.svg)

> **출처**: [ADL xAPI 1.0.3 — About §4.0 Definitions·§5.0 xAPI Components, Communication §2.0 Resources](https://github.com/adlnet/xAPI-Spec), [AICC cmi5 Quartz — §8 Content Launch Mechanisms, §9.3 Verbs](https://github.com/AICC/CMI-5_Spec_Current/blob/quartz/cmi5_spec.md), [1EdTech Caliper Analytics 1.2 — §2.1 Event, §3 Profiles, §5 Sensor API](https://www.imsglobal.org/spec/caliper/v1p2), [1EdTech LTI Core 1.3 — §3.4 OpenID Connect, §4 LTI Messages](https://www.imsglobal.org/spec/lti/v1p3)

답안지에는 점선 한 줄로 위(실행)와 아래(기록)를 나누고, 위에 LMS → LTI → 도구 / LMS → cmi5 → AU,
아래에 xAPI → LRS와 Caliper → Endpoint를 그린다.

## 비교

| 구분 | xAPI | Caliper 1.2 | cmi5 | LTI 1.3 |
|---|---|---|---|---|
| 목적 | 경험 기록 | 학습·이용 이벤트 수집 | LMS–콘텐츠 실행·이수 | 외부 도구 실행·연동 |
| 기록 단위 | 문장 (actor·verb·object) | 이벤트 (actor·action·object) | xAPI 문장 + 정해진 동사 9개 | 기록 형식 아님 (JWT 메시지) |
| 어휘 | 동사를 IRI로 자유 정의 | 프로파일 15개로 정해 둠 | 동사 9개를 고정 | 메시지·서비스 유형 |
| 전송 | REST, LRS | Sensor API, Endpoint | xAPI + fetch 토큰 | 브라우저 폼 POST + 서비스 API |
| 저장소 | LRS | Endpoint | LMS가 연동한 LRS | 해당 없음 |

xAPI와 Caliper는 같은 "주어–동사–목적어" 모양이지만 설계 선택이 다르다. xAPI는 **어휘를 열어 두어** 교실 밖
경험(시뮬레이터, 현장 실습)까지 담기 쉽고, Caliper는 **어휘를 프로파일로 미리 정해** 받은 쪽이 해석을 맞추기 쉽다.
두 명세 어디에도 서로를 어떻게 대응시키는지 정한 공식 매핑은 확인되지 않았다.

## 적용 시 고려사항

**① 동사 어휘를 먼저 정한다.** xAPI 동사는 IRI(URL처럼 생긴 고유 식별자)라 서비스마다 "끝냈다"를 다른 IRI로 보낼 수 있다. 여러 발행사의
기록을 모으려면 cmi5처럼 정해 둔 동사 집합이나 공동 프로파일을 계약 조건으로 둔다. 그렇지 않으면 LRS에 같은
뜻의 문장이 여러 모양으로 쌓여 집계가 갈린다.

**② 신원 정보를 최소로 싣는다.** cmi5는 LMS가 넘기는 `actor`에 민감한 개인 식별 정보를 넣지 않도록 권고한다
(§8.1.3). 문장의 `actor`는 이메일 대신 계정 식별자(가명 ID)를 쓰고, 실명 연결은 LMS 쪽에만 둔다.

**③ 불변 기록과 삭제 요구를 함께 설계한다.** xAPI 문장은 고칠 수 없고 무효화만 된다(Data §2.3). 무효화된
문장도 저장소에는 남으므로, 개인정보 삭제 요청이나 보존 기한이 오면 어떻게 지울지를 LRS 운영 정책으로 따로 정한다.

**④ 버전 헤더를 맞춘다.** xAPI 클라이언트는 모든 요청에 `X-Experience-API-Version`을 보내야 하고, 1.0.3 기준 LRS는
`1.0.`으로 시작하지 않는 버전의 문장을 거부한다(Communication §3.3, Data §2.4.10). IEEE 9274.1.1 판을 쓰는
제품과 섞을 때는 지원 버전을 About 리소스로 먼저 확인한다.

**⑤ 실행 보안은 LTI 1.3 이상으로.** LTI 1.1의 OAuth 1.0a 서명 방식은 1.3에서 OIDC·JWT로 바뀌었다(§2).
신규 연동은 1.3으로 하고, 성적·명단이 필요하면 AGS·NRPS의 범위(scope)만큼만 권한을 준다.

> 기출 답안: [기출문제 — AI 디지털교과서의 특징과 플랫폼 구조, 핵심 서비스](../../exam/2026-12-07-ai-digital-textbook-platform-services/index.md)

## 정리

- 다섯 표준은 층이 다르다: **실행 = LTI·cmi5, 기록 = xAPI·LRS·Caliper** (cmi5는 둘에 걸친다)
- xAPI 문장 필수 3속성 **actor·verb·object**, 문장은 불변·정정은 `voided`
- LRS 리소스 8가지, cmi5 동사 9개(LMS 4·AU 5), Caliper 프로파일 15개, LTI Advantage 서비스 3가지(DL·AGS·NRPS)
- xAPI는 어휘를 열어 두고, Caliper는 어휘를 정해 둔다 — 공식 상호 매핑은 없다
- 고려사항 5가지: **어휘 통일, 신원 최소화, 불변·삭제 정책, 버전 헤더, LTI 1.3 보안**

## 참고 자료

- [ADL Initiative, xAPI Specification 1.0.3 (GitHub)](https://github.com/adlnet/xAPI-Spec) — About §4.0 용어, §5.0 구성요소, Data §2.2~§2.4 문장 속성·불변성·무효화, Communication §2.0 리소스·§3.3 버전
- [IEEE 9274.1.1-2023 (IEEE SA 표준 안내 페이지)](https://standards.ieee.org/ieee/9274.1.1/7321/) — 2023-10-06 발행, xAPI 1.0.3을 개선·표준화한 작업으로 소개
- [AICC, cmi5 Specification, Quartz 1st Edition (2016-06-01)](https://github.com/AICC/CMI-5_Spec_Current/blob/quartz/cmi5_spec.md) — §1.0 범위, §8 실행 방식, §9.3 동사
- [1EdTech, Caliper Analytics 1.2 (2020-03-27)](https://www.imsglobal.org/spec/caliper/v1p2) — §2.1 Event, §3 Profiles, §4 JSON-LD, §5 Sensor API, §6 Endpoint
- [1EdTech, Learning Tools Interoperability Core 1.3 (2019-04-16)](https://www.imsglobal.org/spec/lti/v1p3) — §2 보안 모델 변경, §3.1 Platform·Tool, §3.4 OpenID Connect
- [1EdTech, LTI Deep Linking 2.0](https://www.imsglobal.org/spec/lti-dl/v2p0), [LTI Assignment and Grade Services 2.0](https://www.imsglobal.org/spec/lti-ags/v2p0), [LTI Names and Role Provisioning Services 2.0](https://www.imsglobal.org/spec/lti-nrps/v2p0) — 셋 다 2019-04-16
- 같은 저장소: [멀티테넌트 SaaS — 고객 간 격리 모델과 요청이 어느 고객의 것인지 가려내는 방법](../../cloud/2026-11-20-multitenant-saas-isolation-tenant-mapping/index.md)
