---
title: "기출문제 — 소프트웨어 기술 부채의 유형과 관리 방법"
date: 2026-12-03
categories: [PE]
subcategory: exam
track: exam
exam_kind: short
tags: [정보관리기술사, 기출문제, technical-debt, software-engineering, maintenance]
description: "기술 부채를 발생 경위(사분면 4가지)와 발생 위치(산출물별 유형)의 두 축으로 나누고, 체계적 문헌 연구가 정리한 관리 활동 8가지를 식별부터 모니터링까지 흐름으로 묶은 단답형 답안. 자동화 도구가 식별에 몰려 있고 예방은 비어 있다는 점까지 다룬다."
difficulty: 중급
environment: ["Dagstuhl Seminar 16162 Report (2016)", "Li·Avgeriou·Liang, JSS 101 (2015)", "Murillo et al., JSERD 11(1) (2023)", "Biazotto et al., IST 167 (2024)"]
verification: manual-only
verified: true
---

기출문제에서 소프트웨어 기술 부채의 유형과 관리 방법을 묻는다. "급하게 짠 나쁜 코드"로만
쓰면 유형이 코드 하나로 줄어들고, 관리 방법도 "리팩터링한다" 한 줄로 끝난다. 점수가 붙는
곳은 부채가 **코드 밖의 산출물에도 쌓인다**는 것과, 관리가 상환 하나가 아니라 **찾고·기록하고·
재고·고르고·갚고·지켜보는 여러 활동의 묶음**이라는 것이다.

> 실행 검증 없음 — 정의는 Dagstuhl 세미나 보고서, 유형과 관리 활동은 체계적 문헌 연구
> 세 편(Li 등 2015, Murillo 등 2023, Biazotto 등 2024)을 근거로 정리했다. Li 등 2015의
> 원문은 이 환경에서 열리지 않아, 그 목록을 옮겨 적은 후속 연구 두 편과 초록으로 확인했다.

---

## Ⅰ. 정의

**기술 부채(Technical Debt)** 는 단기적으로는 편리하지만 **향후 변경을 더 비싸게 하거나
불가능하게 만드는 설계·구현 구성물의 모음**이다. 영향은 **내부 품질, 주로 유지보수성과
진화성**에 한정된다(Dagstuhl Seminar 16162, 2016).

부채에는 고치는 데 드는 비용인 **원금**과, 고치지 않아서 변경할 때마다 더 드는 비용인
**이자**가 붙는다. 사용자에게 보이는 결함이나 아직 만들지 않은 기능은 이 정의의 부채가 아니다.

## Ⅱ. 유형 — 두 가지 축

### 가. 발생 경위 — 4가지 (Fowler 사분면)

| | 신중하게(Prudent) | 무모하게(Reckless) |
|---|---|---|
| **알고 졌다(Deliberate)** | 출시를 위해 지금 지고 나중에 갚는다 | 설계할 시간이 없다며 건너뛴다 |
| **모르고 졌다(Inadvertent)** | 만들고 나서야 더 나은 설계를 안다 | 계층화가 무엇인지 모른다 |

관리할 대상은 주로 왼쪽 위 칸이다. 왼쪽 아래 칸은 **좋은 팀에도 반드시 생기므로** 없애는
대상이 아니라 발견하는 대로 기록하는 대상이다.

### 나. 발생 위치 — 산출물별 유형

Li 등(2015)은 94편을 분석해 부채를 **10가지 유형**으로 나눴다. 후속 연구가 옮겨 적은
9가지를 개발 수명주기 순서로 놓으면 다음과 같다.

| 단계 | 유형 | 무엇이 부채인가 |
|---|---|---|
| 분석 | ① 요구사항 부채 | 요구사항의 누락·오해 |
| 설계 | ② 아키텍처 부채 | 진화성·유지보수성을 해치는 아키텍처 결정 |
| | ③ 설계 부채 | 클래스 간 책임 분배 같은 설계 결정 |
| 구현 | ④ 코드 부채 | 중복 코드, 스파게티 코드 등 코드 품질 위반 |
| 검증 | ⑤ 테스트 부채 | 테스트 부족 등 테스트 설계·수행의 결정 |
| 배포 | ⑥ 빌드 부채 | 의존성 관리 등 빌드 과정을 해치는 결정 |
| 운영·전 단계 | ⑦ 문서 부채 | 정확성·완전성·최신성이 떨어지는 문서 |
| | ⑧ 인프라 부채 | 낡은 기술 선택 등 개발 기반 기술의 결정 |
| | ⑨ 버전 관리 부채 | 다중 버전 지원 부재 등 형상 관리 문제 |

분류는 연구마다 다르다. Alves 등(2016)은 결함·사람·프로세스·테스트 자동화·서비스·
사용성을 더해 **15가지**를 제안했고, Li 등은 **결함과 프로세스를 기술 부채로 보지 않는다.**
Murillo 등(2023)은 여러 분류에 공통으로 나오는 **코드·설계·아키텍처·테스트 4가지**를
합의된 유형으로 볼 수 있다고 정리한다. 답안에는 이 4가지를 반드시 넣고, 나머지는 시간에
맞춰 더한다. 개발자가 주석·커밋에 스스로 남긴 **자기 인정 부채(SATD)** 도 유형처럼 다뤄진다.

## Ⅲ. 관리 방법 — 관리 활동 8가지

![기술 부채 관리 활동 8가지의 흐름](fig/tdm-activities.svg)

> **출처**: [Biazotto et al., Technical debt management automation: State of the art and future perspectives, IST 167, 107375 §2 Background (2024)](https://doi.org/10.1016/j.infsof.2023.107375) — Li et al. (2015)이 정리한 관리 활동과 활동 사이의 순서를 옮긴 서술. 칸 배치는 이 글이 정했다.

| 활동 | 하는 일 | 정보시스템에서 무엇으로 하나 |
|---|---|---|
| ① 식별 | 부채 항목을 찾는다 | 정적 분석, 코드 리뷰, 주석의 TODO·FIXME 수집 |
| ② 표현·문서화 | 항목으로 기록한다 | 이슈 트래커에 부채 유형으로 등록 |
| ③ 소통 | 이해관계자에게 알린다 | 백로그에 기능·결함과 같은 줄로 올림 |
| ④ 측정 | 양을 수치로 잡는다 | 수정 비용 합, 부채 비율, 변경 소요 시간 |
| ⑤ 우선순위 | 먼저 갚을 것을 고른다 | 이자율 — 자주 바뀌는 모듈부터 |
| ⑥ 상환 | 고친다 | 리팩터링, 반복마다 일정 비율 배정 |
| ⑦ 모니터링 | 남은 항목이 통제 안인지 본다 | 빌드 파이프라인의 품질 게이트, 추세 대시보드 |
| ⑧ 예방 | 원치 않는 부채를 막는다 | 코딩 표준, IDE 실시간 검사, 설계 검토 |

**고려사항 3가지**

- **도구는 코드 부채의 식별에 몰려 있다.** Biazotto 등이 모은 자동화 도구 121개 중
  82개가 코드 부채를 다루고, 그중 75개가 식별 기능이다. 예방을 자동화한 도구는 설계
  부채에서 2개뿐이었다. 정적 분석 점수가 좋아도 아키텍처·요구사항 부채는 남는다.
- **식별 신호를 코드 밖에서도 모은다.** Murillo 등의 표에서 2015~2022년에 가장 많이 쓰인
  식별 지표는 소스 코드 주석(26편)이다. 커밋 메시지·이슈의 자기 인정 부채를 수집하면
  도구가 못 보는 설계 절충이 드러난다.
- **모든 부채를 갚지 않는다.** 앞으로 바뀌지 않을 모듈의 부채는 이자가 붙지 않으므로
  갚을 근거가 약하다. 상환 근거는 "설계가 낡았다"가 아니라 출시 주기·장애 수정 시간 같은
  업무 수치로 쓴다.

> 개념 정리: [기술부채 — 측정 방법과 상환 전략](../../software-engineering/2026-10-03-technical-debt-measurement-repayment/index.md)

> 개념 정리: [자기 인정 기술 부채(SATD) — 주석과 커밋에서 부채를 찾는 방법](../../software-engineering/2026-12-04-satd-self-admitted-technical-debt/index.md)

> 관련 답안: [기출문제 — 불명확한 요구사항이 만드는 품질저하를 기술부채·코드스멜·리팩토링으로 설명하기](../2026-10-16-unclear-requirements-debt-smell-refactoring/index.md)

끝

## 답안 작성 메모

- **먼저 쓸 것**: 정의 한 줄과 원금·이자. 그다음 유형을 **두 축**(경위 4가지, 위치별
  유형)으로 나눠 쓴다고 선언한다. 축을 나누는 것만으로 나열식 답안과 갈린다.
- **점수가 갈리는 지점**: 유형에서 코드 외 산출물(요구사항·아키텍처·테스트·문서)을
  드는지, 관리에서 **활동 8가지와 그 순서**를 쓰는지. 상환만 쓰면 반쪽이다.
- **모식도**: 식별→문서화→소통, 측정→우선순위→상환 두 줄과 아래 모니터링 막대,
  왼쪽 예방. 박스 8개라 3분이면 옮긴다.
- **시간이 모자라면**: 사분면 표를 버리고 위치별 유형 4가지(코드·설계·아키텍처·테스트)와
  관리 활동 8가지를 남긴다.
- **빠지기 쉬운 함정**: 결함과 미구현 기능을 부채로 쓰는 것. 정의상 부채는 내부 품질의 문제다.

## 참고 자료

- [P. Avgeriou, P. Kruchten, I. Ozkaya, C. Seaman, Managing Technical Debt in Software Engineering (Dagstuhl Seminar 16162), Dagstuhl Reports 6(4) (2016)](https://drops.dagstuhl.de/storage/04dagstuhl-reports/volume06/issue04/16162/DagRep.6.4.110/DagRep.6.4.110.pdf) — 기술 부채의 정의
- [Z. Li, P. Avgeriou, P. Liang, A systematic mapping study on technical debt and its management, Journal of Systems and Software 101, pp. 193–220 (2015)](https://doi.org/10.1016/j.jss.2014.12.027) — 초록: 94편, 유형 10가지, 관리 활동 8가지, 도구 29개 ([VU 연구 포털 서지](https://research.vu.nl/en/publications/a-systematic-mapping-study-on-technical-debt-and-its-management/))
- [J. P. Biazotto, D. Feitosa, P. Avgeriou, E. Y. Nakagawa, Technical debt management automation: State of the art and future perspectives, Information and Software Technology 167, 107375 (2024)](https://doi.org/10.1016/j.infsof.2023.107375) — §2 유형 9가지와 관리 활동의 정의, §5.3 활동·유형별 자동화 도구 수
- [M. I. Murillo et al., Identification and Management of Technical Debt: A Systematic Mapping Study Update, JSERD 11(1), 8:1–8:20 (2023)](https://doi.org/10.5753/jserd.2023.2671) — §4.1·§5.1 Alves 등 15가지 분류와 합의된 4가지, 표 3 식별 지표
- [N. S. R. Alves et al., Identification and management of technical debt: A systematic mapping study, Information and Software Technology 70, pp. 100–121 (2016)](https://doi.org/10.1016/j.infsof.2015.10.008)
- [M. Fowler, Technical Debt Quadrant (2009-10-14)](https://martinfowler.com/bliki/TechnicalDebtQuadrant.html)
