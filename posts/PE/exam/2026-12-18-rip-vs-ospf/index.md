---
title: "기출문제 — 라우팅 프로토콜 RIP와 OSPF의 비교"
date: 2026-12-18
categories: [PE]
subcategory: exam
track: exam
exam_kind: short
tags: [정보관리기술사, 기출문제, routing, rip, ospf]
description: "거리벡터 방식 RIP와 링크상태 방식 OSPF를 RFC 2453·RFC 2328로 정의하고, 알리는 대상·메트릭·확장 한계·수렴을 표로 비교한 단답형 답안."
difficulty: 중급
environment: ["RFC 2453 (1998-11, STD 56)", "RFC 2328 (1998-04, STD 54)"]
verification: manual-only
verified: true
---

기출문제는 두 내부 라우팅 프로토콜의 비교를 묻는다. 항목 나열만으로는 부족하고
**"무엇을 누구에게 알리는가"** 하나에서 나머지 차이가 따라 나오게 써야 한다.

> **실행 검증 없음.** RFC 2453과 RFC 2328 원문의 서술만 근거로 정리했다. OSPF의 멀티캐스트 주소와
> 타이머 기본값은 이번에 원문으로 확인하지 못해 쓰지 않았다.

---

## Ⅰ. 정의

- **RIP(Routing Information Protocol)**: 라우터가 목적지별 거리를 **이웃에게 주기적으로 알려** 경로를 고르는 **거리벡터** 프로토콜이다(RFC 2453).
- **OSPF(Open Shortest Path First)**: 각 라우터가 자기 링크 상태를 **영역 전체에 전파**하고, 같은 데이터베이스로 **최단 경로 트리**를 계산하는 **링크상태** 프로토콜이다(RFC 2328).

## Ⅱ. 모식도와 비교

![RIP와 OSPF의 알림 방식 대비](fig/rip-vs-ospf.svg)

> **출처**: [RFC 2453 §3.4 Distance Vector Algorithms](https://www.rfc-editor.org/rfc/rfc2453.html#section-3.4) · [RFC 2328 §1.1 Protocol Overview](https://www.rfc-editor.org/rfc/rfc2328.html#section-1.1) · [RFC 2328 §3 Splitting the AS into Areas](https://www.rfc-editor.org/rfc/rfc2328.html#section-3)

| 항목 | RIP(RFC 2453) | OSPF(RFC 2328) |
|---|---|---|
| ① 방식 | 거리벡터 | 링크상태 |
| ② 전달 계층 | UDP 520번 포트(§3.6) | IP 프로토콜 번호 89(§8.2) |
| ③ 알리는 내용 | 목적지별 거리표 | 자기 링크의 상태 |
| ④ 메트릭 | 홉 수. 1~15, 16이 도달 불가(§3.5) | 단일 무차원 비용(§1.1) |
| ⑤ 확장 한계 | 지름 15홉(§3.2) | 영역으로 분할(§3) |
| ⑥ 갱신 | 30초 주기, 180초 만료, 120초 후 삭제(§3.8) | 링크 변화를 전파(§13) |
| ⑦ 부하분산 | 읽은 범위에서 서술 없음 | 같은 비용 경로로 균등 분산(§1.1) |
| ⑧ 서브넷 | RIP-2는 서브넷 마스크 필드를 가진다(§4.3) | 가변 길이 서브넷 지원(§1.1) |

- ④ RFC 2453은 대부분 구현이 링크마다 메트릭(경로를 고를 때 비교하는 비용 값) 1을 쓴다고 적으므로, 사실상 홉 수가 거리다.
- ⑤ OSPF는 영역 밖에 안쪽 토폴로지(망의 연결 구조)를 숨겨 라우팅 트래픽을 줄인다(RFC 2328 §3).
- 인증: RIP-2는 단순 비밀번호 방식을 정의하고(§4.1), OSPF는 부록 D에서 인증 유형을 정의한다.
- OSPF는 패킷 종류가 **5가지**다 — Hello, 데이터베이스 설명, 링크 상태 요청, 링크 상태 갱신, 링크 상태 확인응답(§8.1).

### 수렴 차이의 이유

RIP는 이웃이 계산한 거리에 비용을 더해 쓰므로 링크가 끊기면 옛 거리가 오가며 16까지 오른다.
무한값을 크게 잡으면 큰 망을 지원하지만 그만큼 오래 센다(§3.4.2). OSPF는 계산 결과가 아니라
**링크 상태 원본**을 받으므로 각 라우터가 직접 다시 계산한다. 직접 계산한 수렴 라운드는
[개념 글](../../network/2026-09-28-routing-distance-vector-vs-link-state/index.md)에 있다.

## Ⅲ. 활용/고려사항

1. **규모로 고른다.** 지름이 15홉을 넘을 망은 RIP를 쓸 수 없다
2. **간단한 소규모 망은 RIP, 큰 망은 OSPF 영역 설계로 간다**
3. **OSPF는 라우터 부담이 크다.** 모든 라우터가 영역의 데이터베이스를 보관하고 계산한다
4. **루프 완화 설정을 확인한다.** RIP는 split horizon(배워 온 쪽으로는 그 경로를 다시 알리지 않음), poisoned reverse(배워 온 쪽에는 도달 불가로 알림), triggered update(바뀌면 주기를 기다리지 않고 알림) 3가지를 쓴다(§3.4)

> 개념 정리: [라우팅 프로토콜 — 거리벡터가 링크상태보다 느리게 수렴하는 이유](../../network/2026-09-28-routing-distance-vector-vs-link-state/index.md)

끝

## 답안 작성 메모

- **먼저 쓸 것**: 정의 두 줄과 "이웃에게 거리표 vs 영역 전체에 링크 상태" 모식도.
- **점수가 갈리는 지점**: 표 ①③⑤를 한 흐름으로 묶어 "왜 OSPF가 크고 빠르게 수렴하는가"를 한 줄 쓰는 것.
- **시간이 모자라면**: 표 ②⑦⑧과 인증을 버리고 ①③④⑤⑥만 쓴다.
- **쓰지 않은 것**: OSPF의 Hello 간격·멀티캐스트 주소는 원문 확인이 안 돼 뺐다. RIPng·OSPFv3는 범위 밖이다.
- **개수 정리**: 비교 항목 8(핵심 5), OSPF 패킷 5, RIP 루프 완화 3, 고려사항 4.

## 참고 자료

- [RFC 2453, RIP Version 2 (1998-11, STD 56)](https://www.rfc-editor.org/rfc/rfc2453.html) — 거리벡터 동작·타이머·메시지 형식
- [RFC 2328, OSPF Version 2 (1998-04, STD 54)](https://www.rfc-editor.org/rfc/rfc2328.html) — 링크상태 데이터베이스·flooding·영역
