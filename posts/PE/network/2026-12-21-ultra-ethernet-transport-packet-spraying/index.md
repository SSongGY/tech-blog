---
title: "Ultra Ethernet Transport(UET) — AI 학습망에서 패킷 손실을 허용하고 여러 경로로 나눠 보내는 이유"
date: 2026-12-21
categories: [PE]
subcategory: network
track: pe
tags: [정보관리기술사, network, ultra-ethernet, rdma, congestion-control, 개념정리]
description: "UEC 1.0의 전송 계층 UET를 하위 계층 4개(SES·PDS·CMS·TSS), 전달 모드 4가지(RUD·ROD·UUD·RUDI), 엔트로피 값으로 하는 패킷 스프레잉, NSCC·RCCC 혼잡 제어, 패킷 트리밍으로 정리하고 PFC 무손실을 전제로 한 RoCEv2와 비교한다."
difficulty: 심화
feature: ultra-ethernet-transport
environment: ["UE Specification 1.0 (2025-06-11)", "Hoefler et al., Ultra Ethernet's Design Principles and Architectural Innovations (arXiv 2508.08906v1, 2025-08-12)"]
verification: manual-only
verified: true
topic_id: pe-368
---

> 실행 검증 없음. 계산할 대상이 없는 개념 글이다.
>
> 근거는 UE 1.0 명세 저자들이 562쪽 명세를 요약한 설계 논문(arXiv 2508.08906v1) 본문이다. 명세 PDF는 10MB를 넘어
> 직접 열지 못했다. UEC 명세 이력 페이지에 따르면 1.0 뒤로 1.0.1~1.0.3과 1.1(2026-10-12)이 나왔고, 1.0.1과 1.0.2는
> RCCC·CMS 혼잡 제어 알고리즘을 고쳤다. 이 글의 구조와 개수는 **1.0 기준**이다.

## 들어가며

이번 글에서는 AI 학습망용 이더넷 전송 규격인 UET가 패킷 손실과 순서 뒤바뀜을 허용하면서 데이터를 나르는 방법을 다룬다.

다음 상황을 가정해 보자. RoCEv2(이더넷 위에서 상대 서버의 메모리를 직접 읽고 쓰는 RDMA 규격)로 묶은 학습 클러스터에서
링크 절반이 비어 있는데도 학습 단계가 자꾸 늦어진다. 큰 흐름 둘이 같은 링크에 배정돼 다른 경로로 피하지 못한 것이다.
담당자는 패킷이 버려지지 않게 하는 PFC(우선순위별로 송신을 멈추게 하는 흐름 제어) 설정과 버퍼를 스위치마다 다시
맞추지만, 멈춤 신호가 퍼지면 관계없는 흐름까지 함께 막힌다. 시험에서는 AI 데이터센터의 저지연·확장 기술과 묶어
**무손실·순서 보장을 왜 버렸고, 버린 대신 무엇으로 손실과 혼잡을 다루는지**를 묻는다.

## 정의

**UET(Ultra Ethernet Transport)는 Ultra Ethernet Consortium이 UE 1.0 명세에서 정의한 전송 계층으로, 연결 설정
없이 만드는 임시 패킷 전달 컨텍스트(PDC) 위에서 패킷 단위 다중 경로 전송과 손실 허용 운영을 지원하는 이더넷·IP 기반
RDMA 프로토콜이다.**

논문은 UE를 "일시적 PDC를 쓰는, 확장성 높은 비연결형 전송 프로토콜"로 소개하고(§2 첫 번째 특징), UET를 IP/UDP 위
또는 IP 바로 위에서 돌린다고 적는다(§3). IANA가 배정한 UDP 포트는 4793이다(§2.1).

## 등장 배경

논문 서론은 RoCEv2의 한계를 세 가지로 짚는다. 첫째, PFC는 **큰 헤드룸 버퍼를 갖춘 별도 트래픽 클래스**가 필요하다.
둘째, PFC는 **혼잡 확산과 HOL(head-of-line) 차단**(맨 앞 패킷이 막혀 뒤 패킷까지 기다리는 현상)을 일으킨다. 셋째, 순서 보장 때문에 **경로 선택이 좁아진다.**
ECMP(비용이 같은 여러 경로에 트래픽을 나누는 방식)는 5-튜플 해시로 흐름 하나를 경로 하나에 고정하므로, 큰 흐름 둘이 같은 링크에 걸리면 다른 링크가 비어도 피할 수 없다.

기술 지형도 바뀌었다. InfiniBand 전송은 계산이 비싸고 대역폭이 남던 시절의 설계다. 논문은 25년 동안 트랜지스터당
비용이 10만 배 넘게 내려간 반면 쓸 수 있는 대역폭은 SDR에서 XDR까지 100배 늘었다고 짚는다. NIC가 패킷마다 더 많은
판단을 할 여유가 생긴 것이다. UEC는 2023년 7월 AMD·Arista·Broadcom·Cisco·Eviden·HPE·Intel·Meta·Microsoft가
Linux Foundation 산하 프로젝트로 발족했고, UE 1.0은 2025-06-11에 공개됐다.

## 구성요소 — 하위 계층 4개, 전달 모드 4가지, 혼잡 제어 2가지, 손실 탐지 3가지

### 가. UET 하위 계층 4개

| 하위 계층 | 단위 | 하는 일 (논문 §3) |
|---|---|---|
| ① SES 의미(Semantics) | 메시지 | libfabric과 직접 연결. Send/Recv·RMA 읽기·쓰기, 태그 매칭, 대상 측 메모리 반영. 와이어 프로토콜은 Portals 4를 많이 따랐다 |
| ② PDS 패킷 전달(Packet Delivery) | 패킷 | PDC로 신뢰 전송. 요청·확인응답·제어 패킷 3종. 망 안 단편화 금지, 마지막을 뺀 모든 패킷이 MTU를 채운다 |
| ③ CMS 혼잡 관리(Congestion Management) | 바이트 | 혼잡 제어 컨텍스트(CCC)가 송신 윈도를 조절. CCC 하나가 PDC 여럿을 맡는다 |
| ④ TSS 전송 보안(Transport Security) | 패킷 | 선택. PDS·SES와 페이로드 암호화, 재전송 공격 방지 |

그 아래 계층은 손대지 않는 것이 원칙이다. 물리 계층은 IEEE 802.3 그대로이고, 링크 계층은 선택 확장 2가지(LLR 링크
단위 재전송, CBFC 크레딧 기반 흐름 제어)를 LLDP로 협상해 켠다. 스위치의 **패킷 트리밍**도 선택 기능이다.

### 나. PDS 전달 모드 4가지

| 모드 | 신뢰성·순서 | 쓰임 (논문 §3.2.1) |
|---|---|---|
| RUD 신뢰·비순서 | 신뢰, 순서 없음 | 기본 대량 전송 모드. 패킷 스프레잉이 되므로 가장 효율적 |
| ROD 신뢰·순서 | 신뢰, 순서 보장 | MPI 와일드카드 매칭, 자원이 적은 장치. go-back-N만 구현하면 된다. 흐름 조각당 경로 하나 |
| UUD 비신뢰·비순서 | 비신뢰 | 데이터그램, 소프트웨어 구현, 시스템 관리 |
| RUDI 멱등 연산용 신뢰·비순서 | 신뢰, 중복 허용 | 여러 번 적용해도 결과가 같은 연산. 수신 측 상태가 없어 가장 확장성이 높다. HPC 프로파일 전용 |

비신뢰·순서 모드는 없다. 명세 작성 시점에 쓰임을 찾지 못했기 때문이다. 프로파일은 3가지(HPC, AI Full, AI Base)이고,
libfabric으로 서로 광고한 뒤 공통 기능이 가장 큰 쪽으로 협상한다(§2.2).

### 다. 혼잡 제어 2가지

| 알고리즘 | 주체 | 신호·동작 (논문 §3.3) |
|---|---|---|
| NSCC 망 신호 기반 | 송신 측, 모든 UE NIC에 필수 | ECN 표시(1비트, 빠름)와 RTT(다비트, 느림)를 조합한 4가지 경우로 윈도를 조절. 트리밍 같은 손실 신호로 병목을 추정하는 Quick Adapt |
| RCCC 수신 크레딧 기반 | 수신 측, 구현 선택 | 수신 측이 들어오는 흐름 수를 알고 크레딧을 나눠 준다. 인캐스트에 강하지만 망 안 혼잡·아웃캐스트에는 반응하지 못한다 |

### 라. 빠른 손실 탐지 3가지

논문은 손실을 혼잡·손상·설정의 3가지로 나누고, 혼잡 손실을 잡는 선택 메커니즘 3가지를 둔다고 적는다(§3.2.4).
이 글이 다루는 것은 그중 첫째인 **패킷 트리밍**이다. 버퍼가 차서 버려질 패킷의 페이로드를 스위치가 잘라 내고
헤더만 (높은 우선순위로) 목적지에 보낸다. 목적지는 잘린 패킷을 보고 곧바로 재전송을 요청한다. 손상 손실은 잡지 못한다.

## 도식

![UE 계층 구조와 패킷 스프레잉·트리밍](fig/uet-stack-spraying-trimming.svg)

> **출처**: [Hoefler et al., Ultra Ethernet's Design Principles and Architectural Innovations — Fig. 3 Overall Layered Architecture, §2.1 Entropy Values, §3.2.4 Fast Packet Loss Detection, §3.3.5 Load Balancing (arXiv 2508.08906v1)](https://arxiv.org/abs/2508.08906)

답안지에는 왼쪽에 계층 7칸(UET 4칸은 점선으로 묶음), 오른쪽에 송신 1·스위치 3·수신 1을 그리고 가운데 스위치에서
NACK 화살표 하나를 되돌리면 된다. 엔트로피 값(EV)은 UDP 출발 포트 자리다. 송신 측은 패킷마다 EV를 바꿔 경로를 흩고,
같은 EV를 쓰면 같은 경로로 순서대로 간다. UE가 스위치에 가정하는 것은 두 가지뿐이다. 같은 EV는 같은 경로를 고르고,
다른 EV는 다른 경로를 고를 가능성이 높다(§3.3.5). 확인응답의 ECN 표시나 트리밍 NACK가 돌아오면 그 EV를 혼잡으로 본다.

PDC는 핸드셰이크를 기다리지 않는다. 연결에 필요한 상태를 첫 데이터 패킷 헤더에 실어 보내고, 목적지는 첫 패킷이
도착하는 순간 PDC를 만든다. 송신 측은 그동안에도 최대 속도로 보낸다(§3.2.3).

## 비교

### RoCEv2와 UET

| 구분 | RoCEv2 | UET (UE 1.0) |
|---|---|---|
| 전송 계층 출처 | InfiniBand 전송을 거의 그대로 | 새로 설계 |
| UDP 포트 | 4791 | 4793 |
| 망 전제 | 무손실 + 순서 보장, 주로 PFC | 손실 허용(best effort) 운영 지원. CBFC·PFC는 선택 |
| 다중 경로 | 흐름 단위 ECMP 해시 | 패킷 단위 EV 변경(RUD·RUDI) |
| 손실 복구 | go-back-N | 모드별. 트리밍 NACK 등 빠른 손실 탐지 |
| 연결 | QP를 미리 설정 | 첫 패킷으로 PDC 생성 |

### 링크 계층 흐름 제어 — PFC와 CBFC

논문의 CBFC 절(§3.5.2)은 CBFC가 PFC 대신 또는 함께 쓰일 수 있다고 하고, PFC 대비 장점 4가지를 든다. 보장 전송에 필요한 버퍼가
적고, 송신 측이 가상 채널별 크레딧을 보고 스케줄링할 수 있고, 설정이 단순하며, 처리량이 작은 가상 채널에 버퍼를 덜 쓴다.
PFC는 포트마다 RTT+MTU 헤드룸 버퍼가 있어야 무손실이 된다.

## 적용 시 고려사항

- **스프레잉(spraying, 한 흐름의 패킷을 여러 경로로 흩어 보내는 일) 방식을 트래픽 구성에 맞춘다.** 논문은 경로 피드백 없는 단순 스프레잉을 트리밍과 함께 쓰라고 하고,
  ROD 같은 다른 트래픽이 같은 망을 쓰면 EV별 처리량을 추적하는 경로 인지 스프레잉을 권한다.
- **RCCC만 켜지 않는다.** RCCC는 망 안 혼잡과 아웃캐스트(한 송신 측이 여러 곳으로 동시에 보내는 상황)를 보지 못하므로, 논문은 과다 가입(oversubscribed) 망에서
  NSCC를 함께 켜라고 권한다.
- **트리밍·ECN을 지원하는 스위치인지 본다.** 트리밍은 스위치 기능이고 선택 사항이다. 없으면 손실을 더 늦게 알아챈다.
  UE는 ECN을 RFC 3168과 달리 스위치 출구에서 표시하도록 요구한다.
- **비순서 도착을 응용이 견디는지 확인한다.** RUD에서는 SES가 재정렬하지 않으므로 데이터가 메모리에 순서 없이 놓인다.
  순서가 필요한 MPI 와일드카드 매칭은 ROD를 쓴다.
- **명세 판을 밝힌다.** 1.0.1·1.0.2에서 혼잡 제어 알고리즘이 고쳐졌다. 구현과 장비가 어느 판을 따르는지 확인한다.

## 정리

- **하위 계층 4개 — S·P·C·T**: SES 의미 · PDS 패킷 전달 · CMS 혼잡 관리 · TSS 보안(선택)
- **전달 모드 4가지**: RUD(기본) · ROD(순서) · UUD(비신뢰) · RUDI(멱등, HPC 전용). 비신뢰·순서는 없다
- **혼잡 제어 2가지**: NSCC(송신, ECN+RTT 4경우, 필수) · RCCC(수신 크레딧, 선택)
- **RoCEv2와 갈리는 3가지**: 무손실 전제 → 손실 허용, 흐름 ECMP → 패킷 스프레잉, QP 설정 → 첫 패킷 PDC
- **선택 확장 3가지**: 패킷 트리밍(스위치) · LLR · CBFC(링크)

> 기출 답안: [기출문제 — AI 데이터센터의 저지연·확장 기술과 데이터센터 간 연결(DCI)](../../exam/2026-12-21-ai-data-center-low-latency-scaling-dci/index.md)
>
> 관련 개념: [GPU 클러스터 인터커넥트 — NVLink와 InfiniBand·RoCE가 나눠 맡는 연결 구간](../2026-10-01-gpu-cluster-interconnect-nvlink-infiniband-roce/index.md)

## 참고 자료

- [Hoefler, T. et al., *Ultra Ethernet's Design Principles and Architectural Innovations*, arXiv 2508.08906v1 (2025-08-12)](https://arxiv.org/abs/2508.08906) — 서론의 RoCEv2·PFC 한계, EV와 UDP 4793(§2.1), 프로파일 3가지(§2.2), 계층 구조(그림 3), 전달 모드 4가지(§3.2.1), 동적 PDC(§3.2.3), 손실 탐지와 트리밍(§3.2.4), NSCC·RCCC(§3.3.1~§3.3.3), 부하 분산(§3.3.5), LLR·CBFC(§3.5)
- [Linux Foundation, UEC Launches Specification 1.0 (2025-06-11)](https://www.linuxfoundation.org/press/uec-launches-spec-1.0) — 1.0 공개일과 범위
- [Ultra Ethernet Consortium, Specification History](https://ultraethernet.org/specification-history/) — 1.0·1.0.1·1.0.2·1.0.3·1.1 판과 수정 내용
