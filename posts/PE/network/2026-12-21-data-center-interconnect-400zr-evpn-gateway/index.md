---
title: "DCI(Data Center Interconnect) — 떨어진 데이터센터를 400ZR 광 전송과 EVPN 게이트웨이로 잇는 방법"
date: 2026-12-21
categories: [PE]
subcategory: network
track: pe
tags: [정보관리기술사, network, dci, evpn, 400zr, 개념정리]
description: "데이터센터 사이 연결을 광 전송(OIF 400ZR: DP-16QAM 단일 반송파, C-FEC, 응용 코드 3가지)과 오버레이 제어(RFC 9014: 분리형·통합형 게이트웨이, I-ES, UMR) 두 계층으로 나눠 정리하고, 재해 복구 중심의 기존 DCI와 분산 AI 학습용 DCI의 요구를 비교한다."
difficulty: 중급
feature: data-center-interconnect
environment: ["OIF-400ZR-01.0 (2020-03-10)", "OIF-400ZR-03.0", "RFC 9014 (2021-05)", "RFC 8365 (2018-03)", "RFC 7432 (2015-02)"]
verification: manual-only
verified: true
topic_id: pe-369
---

> 실행 검증 없음. 표준 문서를 근거로 정리한 개념 글이다. 400ZR 속도 계산은 구현 협약의 확장률 표(01.0 Table 14) 값으로 검산했다.
>
> DCI 자체에는 표준 정의가 없다. RFC 9014는 용어 절(§2)에서 약어만 풀어 쓴다. 아래 정의는 OIF 400ZR 구현 협약과
> RFC 9014·8365가 각각 맡는 범위를 묶어 이 글이 세운 것이다.

## 들어가며

이번 글에서는 떨어져 있는 데이터센터들을 하나의 서비스 영역처럼 잇는 DCI를 광 전송과 오버레이(기존 망 위에 겹쳐 만든 가상 망) 제어로 나눠 다룬다.

다음 상황을 가정해 보자. 재해 복구용으로 이어 둔 두 데이터센터에 AI 학습 작업 하나를 나눠 돌리기로 한다. 인프라 담당자는 회선 용량만 늘리면 된다고 보고 광 모듈을 400Gb/s급으로 바꾼다. 그런데 한쪽에서 만든 가상 네트워크가 다른 쪽에서는 보이지 않고, 두 곳의 L2 구간을 그대로 이어 붙이자 양쪽 장비가 상대편 MAC 주소까지 전부 배우게 된다. 빛으로 잇는 일과 가상 네트워크 정보를 주고받는 일은 서로 다른 표준이 맡는다. 시험에서는 AI 데이터센터의 확장 기술과 함께 DCI를 묻고, **광 전송과 오버레이 제어를 어느 표준이 맡는지**를 나눠 쓰는 것이 답의 뼈대다.

## 정의

**DCI(Data Center Interconnect)는 지리적으로 떨어진 데이터센터의 네트워크를, 물리 계층에서는 파장 단위 광 전송으로, 제어 계층에서는 오버레이 테넌트 정보의 교환으로 이어 둘 이상의 사이트를 하나의 서비스 영역으로 쓰게 하는 연결 기술이다.**

광 전송 쪽의 대표 규격은 OIF의 400ZR 구현 협약이다. OIF는 400ZR을 "여러 제조사 장비가 섞인 DCI를 위한 상호 운용 가능한 저비용 400Gb/s 코히어런트 인터페이스"로 발표했다(2020-04-29). 코히어런트(coherent)는 빛의 세기뿐 아니라 위상과 편광에도 정보를 싣는 전송 방식이다. 제어 쪽은 IETF RFC 9014가 데이터센터 안의 EVPN 오버레이를 WAN과 잇는 게이트웨이 방식을 정한다.

## 등장 배경

**광 전송 쪽.** 400ZR 구현 협약 서론은 장비 안 짧은 거리용 회색(grey) 클라이언트 광과 **같은 포트 밀도의 플러그형 DCO**(digital coherent optics)를 목표로 밝힌다. 사용 예로는 전송 장비 라인 카드(그림 2·4)와 라우터·스위치 라인 카드(그림 3·5)를 함께 든다. 라우터 포트에 코히어런트 모듈을 바로 꽂으면, 라우터와 장거리 파장 사이에 따로 두던 전송 장비 단을 거치지 않아도 된다.

**제어 쪽.** EVPN(RFC 7432)은 BGP로 MAC·IP 도달 정보를 광고하는 L2VPN 제어 평면이고, RFC 8365가 이를 VXLAN 같은 데이터센터 오버레이에 쓰는 방법을 정했다. RFC 9014 서론은 EVPN이 데이터센터 안에서는 좋은 다중 테넌트 제어 평면이지만 WAN으로 쉽게 넓혀지지 않는다고 짚는다. 사업자 WAN은 이미 VPLS, PBB-VPLS, EVPN, PBB-EVPN을 돌리고 있으므로, 두 세계 사이에 **게이트웨이**가 있어야 한다.

## 구성요소 — 광 전송 6가지, 오버레이 제어 5가지

### 가. 광 전송 계층 — OIF 400ZR 6가지

| 항목 | 내용 (OIF-400ZR-01.0) |
|---|---|
| ① 변조 | 단일 반송파 **DP-16QAM** (편광 2개 × 16QAM). 심볼 속도 59.84375 GBd |
| ② FEC | **C-FEC**(Concatenated FEC), FEC 뒤 오류율 바닥 1.0E-15 미만 |
| ③ 응용 코드 | 0x01 증폭 DWDM 점대점 **120km 이하**(잡음 제한), 0x02 비증폭 단일 파장(손실 제한), 0x03 75GHz 간격 증폭 DWDM(02.0판, 2022-11-03 추가) |
| ④ 호스트 쪽 | **400GBASE-R** PHY로 동작. 선택적으로 400GAUI-8 전기 인터페이스 |
| ⑤ 광 규격 방식 | **블랙 링크** — 단일 채널 지점(Ss, Rs)의 광 파라미터만 정하고, 중간 증폭기·인접 채널은 링크 안에 둔다 |
| ⑥ 채널 격자 | 100GHz 간격 48채널(필수), 75GHz 간격 64채널(선택) |

증폭 링크의 목표 도달 거리는 "80km 이상"이고 실제 거리는 수신단 OSNR(광 신호 대 잡음비)에 달려 있다(§7.1). 비증폭 링크는 송신 출력·수신 감도·링크 손실이 거리를 정한다(§7.2). 폼팩터(모듈의 크기와 모양 규격)는 정하지 않는다고 밝히고 QSFP-DD, OSFP, COBO, CFP2, CFP8을 예로 든다.

**속도 검산.** 심볼 속도 59.84375 GBd × 편광 2 × 16QAM 4비트 = 478.75 Gb/s다. 확장률 표(Table 14)의 400ZR 비트 속도 칸 478,750,000,000 bps와 같다. 클라이언트 400GBASE-R 425 Gb/s에서 클라이언트 FEC를 끝내면 401.5625 Gb/s가 남고, 여기에 400ZR 프레임 오버헤드·C-FEC·파일럿이 붙어 478.75 Gb/s가 된다.

### 나. 오버레이 제어 계층 — RFC 9014 5가지

| 항목 | 내용 (RFC 9014) |
|---|---|
| ① 게이트웨이 모델 2가지 | **분리형**(decoupled, §3): GW와 WAN 에지가 별개 장비 · **통합형**(integrated, §4): 한 장비 |
| ② 분리형 핸드오프 2가지 | VLAN 핸드오프(§3.2), PW 핸드오프(§3.3) |
| ③ 통합형 WAN 기술 5가지 | VPLS(§4.2), PBB-VPLS(§4.3), EVPN-MPLS(§4.4), PBB-EVPN(§4.5), EVPN-VXLAN(§4.6) |
| ④ I-ES | GW들에 정의하는 **상호 연결 이더넷 세그먼트**. WAN 쪽 다중 연결용이며 분리형에서는 단일 활성(서비스 단위 부하 분산)으로 쓴다(§3.4) |
| ⑤ GW 최적화 3가지 | MAC 광고 제어(UMR, §3.5.1), ARP/ND 플러딩 제어(§3.5.2), GW–WAN 에지 간 장애 처리(§3.5.3) |

**UMR**(Unknown MAC Route)은 MAC 주소 0, 길이 48, ESI 자리에 GW의 I-ESI를 넣은 MAC/IP 경로다. GW가 이것을 **데이터센터 안쪽으로** 광고하면, NVE(오버레이 끝단 장비)는 모르는 MAC으로 가는 프레임을 GW로 보낸다. WAN 너머의 MAC을 데이터센터 안 장비가 전부 배우지 않아도 된다. UMR 자체는 RFC 7543이 정의했다.

통합형 EVPN-MPLS에서 GW는 받은 경로를 그대로 반사하지 않는다. 경로를 받아 소비한 뒤 **자기 RD와 I-ESI를 붙여 다시 광고**하고, WAN 쪽과 데이터센터 쪽에 서로 다른 RD를 쓴다(§4.4.1).

## 도식

![DCI 두 계층 — RFC 9014 분리형 게이트웨이와 OIF 400ZR 광 링크](fig/dci-two-layers.svg)

> **출처**: [RFC 9014 §3 Decoupled Interconnect Solution, §3.4 Multihoming, §3.5.1 MAC Address Advertisement Control](https://www.rfc-editor.org/rfc/rfc9014.html#section-3) · [OIF-400ZR-01.0 §5 Introduction, §7 400ZR use cases](https://www.oiforum.com/wp-content/uploads/OIF-400ZR-01.0_reduced2.pdf)

답안지에는 데이터센터 상자 두 개, 안에 NVE 1·GW 2, 가운데 WAN 에지 2, 아래에 400ZR 선 하나를 그리면 된다. 400ZR 모듈을 WAN 에지 라우터에 꽂은 것은 구현 협약의 "라우터·스위치 라인 카드에 400ZR DWDM 인터페이스" 사용 예(그림 3)를 따른 배치다. 별도 전송 장비 라인 카드에 꽂는 사용 예(그림 2·4)도 있다.

## 비교

### 가. 분리형과 통합형 게이트웨이

| 구분 | 분리형 (§3) | 통합형 (§4) |
|---|---|---|
| 장비 | GW와 WAN 에지가 따로 | 한 장비 |
| 맞는 경우 | 데이터센터와 WAN을 **다른 사업자·조직**이 운영해 경계가 분명해야 할 때 | **한 조직**이 둘 다 운영할 때 |
| 장점 | QoS·보안 적용 지점이 단순, VLAN 핸드오프는 사업자 간 제어 평면 교환이 없다 | CAPEX·OPEX 절감 |
| 단점 | 장비와 연결이 늘어난다 | 데이터센터–WAN 사이에 명시적 경계 링크가 없다 |

### 나. RFC 8365의 DCI 두 갈래

RFC 8365는 DCI를 GW를 쓰는 방식(§10.1)과 ASBR(자율 시스템 경계 라우터)을 쓰는 방식(§10.2)으로 나눈다. RFC 9014는 그중 GW 방식을 구체화한 문서다(§1).

### 다. 재해 복구 중심 DCI와 분산 AI 학습용 DCI

이 비교의 AI 쪽 근거는 벤더 기술 블로그(NVIDIA, 2025-09-09)이므로 2차 자료다.

| 구분 | 기존 DCI (재해 복구·사이트 간 이동 중심) | 분산 AI 학습용 DCI |
|---|---|---|
| 주된 쓰임 | L2 확장으로 사이트 간 서비스 이동 — RFC 9014가 MAC 이동성 절(§4.4.4)을 둔다 | 동기식 학습의 집합 통신(NCCL all-reduce 등) |
| 망에 요구하는 것 | 도달성과 다중 연결 이중화(I-ES) | 지연이 **예측 가능할 것** — 동기식 학습은 지터에 약하다 |
| 버퍼 전략 | 기성 장거리 이더넷 장비는 **깊은 버퍼**에 기댄다 | 깊은 버퍼가 만드는 지연·지터를 피하고, **거리를 아는 혼잡 제어**로 송신 속도를 맞춘다 |
| 물리 한계 | 광섬유 전파 지연 약 5ns/m → 100km 편도 약 0.5ms | 같다. 이 지연은 장비로 줄일 수 없다 |

## 적용 시 고려사항

- **광 계층의 응용 코드를 링크 조건에 맞춘다.** 120km 이하라도 증폭기·DWDM(광섬유 하나에 여러 파장을 함께 싣는 방식)이 있으면 0x01(또는 75GHz 격자면 0x03), 단일 파장을 그대로 쓰면 0x02다. 증폭 링크는 거리가 아니라 수신단 OSNR이 도달 거리를 정하므로 광 예산을 먼저 계산한다.
- **400ZR 규격 판을 맞춘다.** 02.0판이 75GHz 응용 코드를 더했고, 03.0판은 시험 벡터·송수신 파라미터 정의·장애 감지 임계값을 고쳤다. 상호 운용을 기대한다면 양쪽 모듈이 같은 응용 코드와 판을 지원하는지 확인한다.
- **게이트웨이 모델은 운영 조직의 경계로 고른다.** 데이터센터 팀과 WAN 팀(또는 사업자)이 다르면 분리형으로 경계를 남기고, 한 조직이면 통합형으로 장비를 줄인다. RFC 9014가 두 모델을 나눈 기준이 바로 이것이다.
- **WAN 너머 MAC을 NVE가 다 배우게 두지 않는다.** UMR로 모르는 MAC을 GW로 보내게 하고 ARP/ND 플러딩을 제어해야 데이터센터 안 장비의 MAC 표가 사이트 수만큼 커지지 않는다.
- **AI 학습에 쓸 거리라면 전파 지연을 먼저 계산한다.** 100km면 편도 0.5ms가 장비와 무관하게 깔린다. 이 지연을 전제로 작업을 사이트에 나누고, 버퍼를 늘리는 대신 혼잡 제어로 지터를 줄인다.

## 정리

- **DCI = 두 계층**: 광 전송(OIF 400ZR) + 오버레이 제어(RFC 9014 EVPN 게이트웨이)
- **400ZR 6가지 — 변·F·응·호·블·격**: DP-16QAM · C-FEC · 응용 코드 3가지(120km 증폭 / 비증폭 / 75GHz) · 400GBASE-R · 블랙 링크 · 100GHz 48채널
- **RFC 9014 — 모델 2, 핸드오프 2, WAN 기술 5, I-ES, 최적화 3(UMR·ARP/ND·장애 처리)**
- **분리형 vs 통합형**: 경계가 필요하면 분리, 한 조직이면 통합
- **AI용 DCI**: 5ns/m 전파 지연은 못 줄인다 → 깊은 버퍼 대신 거리 인지 혼잡 제어

> 기출 답안: [기출문제 — AI 데이터센터의 저지연·확장 기술과 데이터센터 간 연결(DCI)](../../exam/2026-12-21-ai-data-center-low-latency-scaling-dci/index.md)
>
> 관련 개념: [Ultra Ethernet Transport(UET) — AI 학습망에서 패킷 손실을 허용하고 여러 경로로 나눠 보내는 이유](../2026-12-21-ultra-ethernet-transport-packet-spraying/index.md) · [네트워크 가상화 — VLAN의 한계 3가지와 VXLAN 오버레이가 이를 푸는 방식](../2026-10-28-network-virtualization-vlan-vxlan/index.md)

## 참고 자료

- [OIF, Implementation Agreement 400ZR, OIF-400ZR-01.0 (2020-03-10)](https://www.oiforum.com/wp-content/uploads/OIF-400ZR-01.0_reduced2.pdf) — §5 Introduction(용도 2가지, DP-16QAM, C-FEC, 폼팩터), §6 호스트 인터페이스와 블랙 링크, §7 사용 예, §12.5 확장률(Table 14), §15 채널 격자
- [OIF, Implementation Agreement 400ZR, OIF-400ZR-03.0](https://oiforum.com/wp-content/uploads/OIF-400ZR-03.0.pdf) — 문서 개정 이력(Table 1): 02.0판 응용 코드 3 추가(2022-11-03), 03.0판 유지 보수 개정
- [OIF, OIF Publishes Implementation Agreement for 400ZR Coherent Optical Interface (2020-04-29)](https://www.oiforum.com/oif-publishes-implementation-agreement-for-400zr-coherent-optical-interface/) — 400ZR의 목적
- [IETF RFC 9014, Interconnect Solution for Ethernet VPN (EVPN) Overlay Networks (2021-05)](https://www.rfc-editor.org/rfc/rfc9014.html) — §1 배경, §2 용어, §3 분리형, §3.4 다중 연결, §3.5 GW 최적화, §4 통합형, §4.4.1 경로 재광고
- [IETF RFC 8365, A Network Virtualization Overlay Solution Using Ethernet VPN (EVPN) (2018-03)](https://www.rfc-editor.org/rfc/rfc8365.html#section-10) — §10 DCI 두 갈래(GW·ASBR)
- [IETF RFC 7432, BGP MPLS-Based Ethernet VPN (2015-02)](https://www.rfc-editor.org/rfc/rfc7432.html#section-7) — EVPN 경로 유형 4가지
- [NVIDIA Developer Blog, How to Connect Distributed Data Centers into Large AI Factories with Scale-Across Networking (2025-09-09)](https://developer.nvidia.com/blog/how-to-connect-distributed-data-centers-into-large-ai-factories-with-scale-across-networking/) — 미터당 5ns 전파 지연, 깊은 버퍼와 지터, 거리 인지 혼잡 제어 (벤더 자료, 2차)
