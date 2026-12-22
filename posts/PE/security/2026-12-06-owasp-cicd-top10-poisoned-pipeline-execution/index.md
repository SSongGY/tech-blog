---
title: "OWASP CI/CD 10대 보안 위험과 오염된 파이프라인 실행(PPE) — 저장소 권한만으로 빌드가 조작되는 경로"
date: 2026-12-06
categories: [PE]
subcategory: security
track: pe
tags: [정보관리기술사, security, cicd, ppe, 개념정리]
description: "OWASP CI/CD 10대 보안 위험(v1.0)을 파이프라인 위치에 따라 4묶음으로 정리하고, 그중 오염된 파이프라인 실행(PPE)의 직접·간접·공개 3변형과 OWASP 권고 6가지가 각각 어느 변형을 막는지 대응시켰다. 설정 파일 보호만 하면 공격이 간접 PPE로 옮겨 갈 뿐이라는 점을 짚었다."
difficulty: 중급
environment: ["OWASP Top 10 CI/CD Security Risks v1.0 (2022-10)"]
verification: manual-only
verified: true
topic_id: pe-332
---

## 들어가며

이번 글에서는 빌드·배포 파이프라인 자체를 노리는 위험 10가지와, 그중 저장소 권한만으로 빌드를 움직이는 공격인
**오염된 파이프라인 실행(PPE)** 을 다룬다.

다음 상황을 가정해 보자. 협력사 계정이 올린 PR 하나가 검토를 기다리는 동안 CI가 자동으로 돌았다. PR에는 Makefile
한 줄이 바뀌어 있었고, 그 줄은 빌드 노드에 있던 배포용 비밀을 밖으로 보내는 명령이었다. 리뷰어가 PR을 열어 봤을
때는 이미 실행이 끝난 뒤다. 팀은 CI 설정 파일을 보호 브랜치로 옮기고 정적 분석을 추가하지만, 설정이 부르는
Makefile은 여전히 누구나 고칠 수 있어 같은 공격이 다시 통한다. 시험에서는 10개 목록과 PPE 변형, 대응을 짝지어 묻는다.

> **실행 검증 없음.** OWASP Top 10 CI/CD Security Risks 프로젝트의 목록 페이지와 위험별 페이지 10개를
> 직접 읽고 정리했다. 특정 CI 제품에서 재현한 결과는 싣지 않는다.

---

## 정의

**OWASP CI/CD 10대 보안 위험은 소스 관리(SCM)·CI·산출물 저장소로 이어지는 소프트웨어 배포
파이프라인에서 공격자가 악용할 수 있는 약점 10가지를 정리한 OWASP 문서다.** 2022년 10월에 v1.0 안정판이
나왔고, 위험마다 설명(Description)과 권고(Recommendations)를 담은 페이지가 따로 있다.

**오염된 파이프라인 실행(PPE, Poisoned Pipeline Execution, CICD-SEC-4)은 소스 저장소에는 접근할 수 있지만
빌드 환경에는 접근할 수 없는 공격자가, 파이프라인 설정이나 그 설정이 쓰는 파일에 명령을 넣어 빌드 과정에서
실행되게 만드는 공격이다.** OWASP는 검토되지 않은 코드를 실행하는 파이프라인, 곧 PR이나 임의 브랜치 커밋에
반응하는 파이프라인이 가장 취약하다고 적는다.

## 등장 배경

빌드 정의가 **코드로 저장소에 들어가면**(파이프라인 설정 파일) 빌드를 바꾸는 권한이 저장소 쓰기 권한과
같아진다. 빌드 서버에 로그인할 수 없는 사람도 브랜치에 커밋할 수 있으면 빌드 노드에서 돌 명령을 정할 수 있다.
빌드 노드에는 배포용 비밀과 운영 네트워크 접근이 함께 실려 있으므로, 저장소 권한이 곧 운영 권한으로 이어진다.
OWASP의 PPE 페이지와 예제 2개(GitHub Actions 워크플로 변조, Jenkins에서 Makefile 변조)가 모두 이 경로를
다룬다. 애플리케이션 취약점 목록으로는 이 경로가 드러나지 않으므로 파이프라인만 따로 떼어 본 목록이 생겼다.

## 구성요소 — 4묶음 10가지

![OWASP CI/CD 10대 위험을 파이프라인 위치에 따라 4묶음으로 배치](fig/cicd-risk-map.svg)

> **출처**: [OWASP Top 10 CI/CD Security Risks — Top 10 Risks](https://owasp.org/www-project-top-10-ci-cd-security-risks/) (항목 번호와 이름), 위험별 페이지 CICD-SEC-01~10. 네 묶음은 답안 구성을 위한 정리 (같은 저장소의 12-05 기출 답안과 같은 묶음)

| 묶음 | 번호 | 위험 (OWASP 원문 이름) | 핵심 대응 |
|---|---|---|---|
| 흐름·권한 | SEC-1 | 흐름 통제 부족 (Insufficient Flow Control Mechanisms) | 운영 브랜치 보호 규칙, 자동 병합 규칙 제한 |
| | SEC-2 | 신원·접근 관리 미흡 (Inadequate Identity and Access Management) | 부여 권한과 실제 사용 권한 대조, IdP 일원화, 공유 계정 금지 |
| | SEC-5 | 파이프라인 기반 접근 통제 부족 (Insufficient PBAC) | 민감도 다른 파이프라인의 노드 분리, 비밀을 단계별로 한정 |
| 재료 | SEC-3 | 의존성 체인 악용 (Dependency Chain Abuse) | 내부 프록시로만 받기, 체크섬·서명 검증, 버전 고정 |
| | SEC-8 | 제3자 서비스의 통제 없는 사용 (Ungoverned Usage of 3rd Party Services) | 연동 전 심사, 권한과 실제 사용 가시성, 미사용 연동 회수 |
| 실행·설정 | SEC-4 | 오염된 파이프라인 실행 (Poisoned Pipeline Execution) | 아래 대응 6가지 |
| | SEC-6 | 자격 증명 관리 미흡 (Insufficient Credential Hygiene) | 임시 자격 증명, 저장소 이력의 비밀 스캔, 로그·이미지에서 비밀 제거 |
| | SEC-7 | 안전하지 않은 시스템 구성 (Insecure System Configuration) | 시스템·버전 목록과 책임자, 패치, 네트워크 최소 접근 |
| 무결성·가시성 | SEC-9 | 산출물 무결성 검증 부적절 (Improper Artifact Integrity Validation) | 커밋·산출물 서명과 단계마다 검증 |
| | SEC-10 | 로깅·가시성 부족 (Insufficient Logging and Visibility) | 감사 로그·애플리케이션 로그 활성화, SIEM 중앙 수집 |

## 도식 — PPE 3변형

![오염된 파이프라인 실행의 직접·간접·공개 3변형과 대응](fig/ppe-three-variants.svg)

> **출처**: [OWASP CICD-SEC-4 Poisoned Pipeline Execution — Description, Recommendations](https://owasp.org/www-project-top-10-ci-cd-security-risks/CICD-SEC-04-Poisoned-Pipeline-Execution)

세 변형은 **무엇을 고쳐서 빌드를 움직이느냐**로 갈린다.

1. **직접 PPE(D-PPE)** — 공격자가 쓸 수 있는 저장소의 CI 설정 파일 자체를 고친다. 보호되지 않은 브랜치에
   push하거나 포크·브랜치에서 PR을 올리면, 그 이벤트가 파이프라인을 띄우고 고친 명령이 빌드 노드에서 돈다.
2. **간접 PPE(I-PPE)** — 설정 파일을 못 고칠 때 쓰인다. 설정이 보호 브랜치나 별도 저장소에 있거나 CI 시스템
   안에 정의된 경우다. 대신 설정이 **부르는 파일**, 곧 Makefile, 설정에서 실행하는 스크립트, 테스트 설정,
   외부 코드를 읽어 들이는 린터·스캐너 설정을 고친다.
3. **공개 PPE(3PE)** — 공개 저장소가 외부 PR의 검토 전 코드를 CI로 돌릴 때 익명 사용자가 쓴다. OWASP는
   같은 CI 인스턴스를 비공개 프로젝트와 함께 쓰면 그쪽 비밀까지 노출될 수 있다고 적는다.

## 비교

**① PPE 대응 6가지가 막는 변형.** OWASP 권고 6개를 변형별로 짝지었다. 짝짓기는 각 변형의 전제 조건을
권고가 없애는지로 판단한 정리다.

| OWASP 권고 | D-PPE | I-PPE | 3PE | 무엇을 줄이나 |
|---|---|---|---|---|
| ① 검토 전 코드를 돌리는 파이프라인은 비밀·민감 환경이 없는 격리 노드에서 | ○ | ○ | ○ | 실행돼도 가져갈 것이 없게 |
| ② 외부 기여자의 포크 파이프라인은 돌리지 않거나 수동 승인 | | | ○ | 실행 자체 |
| ③ 파이프라인을 띄우는 모든 브랜치에 보호 규칙 | ○ | | | 보호 안 된 브랜치 push |
| ④ CI 설정 파일은 실행 전 검토하거나 별도 보호 브랜치에서 관리 | ○ | | | 설정 파일 변조 |
| ⑤ 필요 없는 사용자의 저장소 권한 회수 | ○ | ○ | | 공격자가 될 수 있는 사람 수 |
| ⑥ 파이프라인마다 필요한 자격 증명만 최소 권한으로 | ○ | ○ | ○ | 실행된 뒤의 피해 범위 |

표에서 보이듯 ③·④는 직접 PPE만 막는다. OWASP가 간접 PPE를 "직접 PPE가 불가능할 때 쓰는 변형"으로
설명하는 이유가 여기 있다. **설정 파일을 잠그면 공격이 그 파일이 부르는 Makefile로 옮겨 갈 뿐이다.**
세 변형을 모두 덮는 것은 실행 위치를 떼는 ①과 권한을 줄이는 ⑥뿐이다.

**② 유사 개념과의 대비.**

| 구분 | PPE (CICD-SEC-4) | 의존성 체인 악용 (CICD-SEC-3) | 흐름 통제 부족 (CICD-SEC-1) |
|---|---|---|---|
| 공격자가 고치는 것 | 저장소의 설정·빌드 파일 | 외부 패키지 저장소의 패키지 | 없음 — 이미 얻은 권한으로 그대로 흘려보냄 |
| 실행 시점 | 빌드 중, 검토 **전** | 의존성 설치 중 | 병합·배포 단계 |
| 공격자에게 필요한 것 | 저장소 쓰기 또는 PR 권한 | 패키지 게시 권한, 이름 선점 | SCM·CI·산출물 시스템 중 하나의 권한 |
| 핵심 통제 | 격리 노드, 최소 권한 자격 증명 | 내부 프록시, 버전 고정, 서명 검증 | 브랜치 보호, 승인 강제 |

## 적용 시 고려사항

1. **"검토 전 코드"가 어디서 도는지부터 목록으로 만든다.** PR 트리거, 모든 브랜치 push 트리거, 예약 실행이
   어떤 노드에서 어떤 비밀을 들고 도는지 표로 만들어야 ①·⑥을 적용할 범위가 정해진다.
2. **설정 파일 보호는 출발점이다.** ③·④만 적용하고 끝내면 간접 PPE가 남는다. 설정이 부르는 스크립트도
   같은 검토 대상으로 묶거나, 검토 전 빌드는 비밀 없는 노드로 보낸다.
3. **공개 저장소와 비공개 저장소의 CI 인스턴스를 나눈다.** 3PE가 같은 인스턴스의 다른 프로젝트 비밀로
   번지는 경로를 OWASP가 직접 경고한다.
4. **PPE는 혼자 오지 않는다.** 빌드 노드에서 실행된 뒤의 피해는 SEC-5(파이프라인 권한)와 SEC-6(자격 증명)이
   정하고, 흔적을 찾는 일은 SEC-10(로깅)에 달려 있다. 대응을 한 항목에만 두지 않는다.

## 정리

- **10대 위험 = 4묶음**: 흐름·권한(1·2·5) / 재료(3·8) / 실행·설정(4·6·7) / 무결성·가시성(9·10)
- **PPE 정의**: 저장소 권한만 가진 공격자가 빌드 설정·빌드 파일에 명령을 넣어 빌드 중에 실행시킨다
- **3변형 = "설·부·공"**: **설**정 파일을 고침(D-PPE) / 설정이 **부**르는 파일을 고침(I-PPE) / **공**개 저장소 PR(3PE)
- **대응 6가지** 중 세 변형을 모두 덮는 것은 **격리 노드**와 **최소 권한 자격 증명** 2가지다

> 기출 답안: [CI/CD 파이프라인의 DevSecOps 적용 방안](../../exam/2026-12-05-cicd-pipeline-devsecops-application/index.md)

## 참고 자료

- [OWASP Top 10 CI/CD Security Risks](https://owasp.org/www-project-top-10-ci-cd-security-risks/) — 10대 위험 목록, 로드맵(v1.0 안정판 2022-10), 프로젝트 리더
- [OWASP CICD-SEC-4: Poisoned Pipeline Execution (PPE)](https://owasp.org/www-project-top-10-ci-cd-security-risks/CICD-SEC-04-Poisoned-Pipeline-Execution) — 정의, D-PPE·I-PPE·3PE, 권고 6가지
- [OWASP CICD-SEC-1: Insufficient Flow Control Mechanisms](https://owasp.org/www-project-top-10-ci-cd-security-risks/CICD-SEC-01-Insufficient-Flow-Control-Mechanisms)
- [OWASP CICD-SEC-3: Dependency Chain Abuse](https://owasp.org/www-project-top-10-ci-cd-security-risks/CICD-SEC-03-Dependency-Chain-Abuse)
- [OWASP CICD-SEC-5: Insufficient PBAC](https://owasp.org/www-project-top-10-ci-cd-security-risks/CICD-SEC-05-Insufficient-PBAC)
- [OWASP CICD-SEC-6: Insufficient Credential Hygiene](https://owasp.org/www-project-top-10-ci-cd-security-risks/CICD-SEC-06-Insufficient-Credential-Hygiene)
- [OWASP CICD-SEC-10: Insufficient Logging and Visibility](https://owasp.org/www-project-top-10-ci-cd-security-risks/CICD-SEC-10-Insufficient-Logging-And-Visibility)
- 같은 저장소: [DevSecOps — CI/CD 파이프라인의 단계마다 넣는 공급망 보안 통제](../2026-11-21-devsecops-cicd-supply-chain-security/index.md), [SAST·DAST·SCA·퍼즈 테스트의 탐지 범위](../2026-12-02-sast-dast-sca-fuzzing-coverage-limits/index.md), [공급망 보안과 제로트러스트 아키텍처](../../exam/2026-11-30-supply-chain-security-zero-trust-architecture/index.md)
