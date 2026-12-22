---
title: "무선랜 다중 AP 협력(MAPC) — Wi-Fi 8에서 이웃 AP끼리 전송 시간·출력·빔을 맞추는 방법"
date: 2026-12-05
categories: [PE]
subcategory: network
track: pe
tags: [정보관리기술사, network, wi-fi-8, ieee-802-11bn, mapc, 개념정리]
description: "IEEE 802.11bn 초안의 다중 AP 협력을 발견·협상·인증·운용 4단계 절차와 Co-BF·Co-SR·Co-TDMA·Co-RTWT·Co-CR 5가지 방식으로 정리하고, Co-TDMA의 TXOP 나눔 순서와 제약, Wi-Fi 7 MLO·컨트롤러 기반 무선 관리·이동 도메인과의 차이를 비교한다."
difficulty: 중급
feature:
environment: ["IEEE P802.11bn D1.4 (Wilhelmi et al., arXiv:2606.13759v1, 2026-06 기준)", "IEEE 802.11 TGbn 상태 페이지 (2026-12-05 확인, D2.0 회람 투표 완료·D2.1)", "IEEE 802.11be-2024"]
verification: manual-only
verified: true
topic_id: pe-327
---

> 실행 검증 없음. 802.11bn 표준 초안은 유료라 직접 인용하지 않았다. 절차와 방식은 초안 D1.4를 기준으로 쓴
> 튜토리얼 논문(Wilhelmi 외 2026)의 해당 절로 확인했고, 일정은 IEEE 802.11 작업반(TGbn) 상태 페이지를 따랐다.
> 이동 도메인 기능(SMD)은 1차 자료를 찾지 못해 표준화 참여 기업 자료 2건(2차)으로만 짧게 다뤘다.
> 초안 단계라 이름과 범위가 바뀔 수 있다. 성능 수치는 싣지 않았다.

## 들어가며

이번 글에서는 Wi-Fi 8(802.11bn)에서 이웃한 AP들이 미리 합의하고 전송을 맞추는 다중 AP 협력(MAPC)을 다룬다.

다음 상황을 가정해 보자. AP를 촘촘히 설치한 사무실에서 신호 막대는 가득한데 회의 시간마다 영상 통화가 가끔씩
끊긴다. 무선 담당자는 신호가 약한 줄 알고 AP를 더 달지만, 이웃 AP가 같은 채널을 쓰면 서로 경쟁해 백오프(전송 전
무작위로 기다리는 시간)가 길어지고 충돌이 늘어 오히려 나빠진다. 컨트롤러로 채널과 출력을 다시 나눠 줘도 한 번의
전송 단위로는 조정하지 못한다. 시험에서는 AP끼리 협력한다는 특징에 더해 **무엇을 맞추는지**(시간·출력·빔)와
**어느 단위로 맞추는지**(전송 기회 TXOP 하나하나)를 묻는다.

## 정의

**다중 AP 협력(MAPC, Multi-AP Coordination)**: 이웃한 BSS(AP 하나와 거기에 붙은 단말의 묶음)의 AP들이 **사전 합의**를 맺어 두고, 한 AP가 얻은
**전송 기회(TXOP) 단위로** 전송 시간·송신 출력·빔을 맞춰 스펙트럼 이용률과 전송 신뢰성을 높이는 802.11bn의
기능이다(Wilhelmi 외 2026, 초록·Table I을 바탕으로 정리).

역할은 둘이다. TXOP를 얻어 협력을 시작하는 **협력 개시 AP(coordinating AP)** 와 그에 응하는 **협력 대상
AP(coordinated AP)** 다. 합의 단계에서는 요청 AP와 응답 AP로 부른다(같은 논문 III-B절).

## 등장 배경

Wi-Fi 7(802.11be)까지 AP는 **자기 BSS만** 스케줄했다. 이웃 BSS(OBSS)는 CSMA/CA로 매체를 다투는 경쟁 상대였다.
AP 사이를 엮는 장치는 있었지만 층위가 달랐다. 기업용 무선 컨트롤러(CAPWAP 기반)와 가정용 컨트롤러(TR-369),
Wi-Fi EasyMesh는 무선 자원 관리·부하 분산·이동성을 다루되 **TXOP 수준에서는 동작하지 않는다**(Wilhelmi 외
II-B·II-C절). MLO도 한 AP MLD 안의 여러 링크를 묶을 뿐 이웃 AP와는 무관하다.

802.11bn의 목표가 최대 속도가 아니라 **처리량·95번째 백분위수 지연·MPDU 손실의 상대 개선**으로 잡히면서
(TGbn 상태 페이지), 경쟁 자체를 줄이는 수단으로 AP 간 협력이 표준 안에 들어왔다.

## 구성요소 / 절차

**합의 절차 4단계** — Wilhelmi 외 III절

| 단계 | 하는 일 |
|---|---|
| ① 발견 | 공개 액션 프레임인 MAPC Discovery 요청·응답을 방송 또는 개별로 주고받아 상대의 지원 방식을 안다 |
| ② 협상 | Negotiation 요청에 방식별 요청을 담고, 응답이 방식마다 수락·거절(이유 코드)한다. 성공하면 서로 AP ID를 준다 |
| ③ 인증 (선택) | 둘 다 보안을 요구하면 PASN 교환으로 키를 맺고, 협상을 보호된 프레임으로 다시 한다 |
| ④ 운용 | 방식별로 TXOP마다 협력한다. 갱신·해제는 협상과 같은 메시지에 코드만 바꿔 보낸다 |

AP 한 쌍은 Co-BF·Co-SR·Co-TDMA 합의를 **각각 최대 하나** 가진다. 서로 다른 방식은 같은 쌍에서 함께 맺을 수 있다.

**협력 방식 5가지** — Wilhelmi 외 Table I·IV절

| 방식 | 무엇을 맞추나 | 계층 | 전제 |
|---|---|---|---|
| ① **Co-BF** 협력 빔포밍 | 각 AP가 자기 단말에 빔을, 이웃 AP 단말에 널을 둔다 | PHY | BSS를 넘는 채널 상태 정보(CSI) 측정, AP 간 동기 |
| ② **Co-SR** 협력 공간 재사용 | 두 AP가 출력을 합의해 동시에 하향 전송한다 | PHY/MAC | CSI 불필요. 출력 결정 알고리즘은 표준 밖 |
| ③ **Co-TDMA** 협력 시분할 | 얻은 TXOP를 쪼개 이웃 AP에 시간을 준다 | MAC | 같은 주 20 MHz 채널 |
| ④ **Co-RTWT** 협력 제한 TWT | 저지연 서비스 구간(R-TWT) 일정을 이웃 BSS와 맞춘다 | MAC | 비콘으로 일정 공유 |
| ⑤ **Co-CR** 협력 채널 추천 | 단말 간 직접 통신(P2P)에 쓸 채널 목록을 권고한다 | MAC | TXOP 나눔 기능과 함께 |

Co-TDMA는 **폴링 → TXOP 할당 → TXOP 반환**의 3단계다(IV-C절). 협력 개시 AP가 ICF로 묻고 대상 AP가 ICR로
답하면, MU-RTS TXS 트리거로 다음 AP·시간·채널을 지정한다. 대상 AP는 CTS 뒤 자기 BSS로 전송하고 TXOP를
돌려준다. 나눠 주는 시간은 **우선순위가 같거나 높은 접근 범주(AC)** 에만 쓸 수 있고, 총량은 주 AC와 AC_VI의
TXOP 한도 중 작은 값을 넘지 않는다(IV-F절). 이웃 BSS가 원래 쓰던 EDCA 우선순위를 깨지 않으려는 제약이다.

Co-SR은 협력 개시 AP의 트리거가 자기 출력과 **대상 AP의 출력 상한**을 정한다. 간섭 경로 정보는 MAPC가 주지 않으므로
802.11k 이웃 보고 같은 다른 수단으로 얻는다(IV-B절). Co-BF는 데이터 전송과 별도로 공동 사운딩(시험 신호를 보내 채널 상태를 재는 일)을 먼저 하며,
**AP 2개·단말당 2스트림·총 4스트림·수신 단말 4대**까지로 크기를 묶는다(IV-A절).

공동 전송(JT)과 Co-OFDMA는 송신기 사이의 엄격한 시간 동기가 필요해 802.11bn에서 빠졌고, Co-NPCA와 함께
다음 개정 후보로 남았다(VI절).

## 도식

![MAPC 합의 4단계와 Co-TDMA 한 번의 프레임 교환](fig/mapc-procedure-co-tdma.svg)

> **출처**: [Wilhelmi et al., A Tutorial on IEEE 802.11bn Multi-AP Coordination for Wi-Fi 8 — III절 MAPC framework, IV-C절 Co-TDMA, IV-F절 TXOP 나눔 제약 (arXiv:2606.13759v1, 2026-06)](https://arxiv.org/abs/2606.13759)

답안지에는 위 줄의 네 칸과, AP 두 줄 사이를 오가는 화살표 세 개(ICF/ICR, 트리거/CTS, 반환)만 옮기면 된다.
**합의는 미리 한 번, 협력은 TXOP마다**라는 두 시간 단위가 갈리는 것이 그림의 핵심이다.

## 비교

| 구분 | 컨트롤러 기반 무선 관리 | Wi-Fi 7 MLO | 802.11bn MAPC | 이동 도메인 (SMD) |
|---|---|---|---|---|
| 묶는 대상 | 여러 AP (관리 평면) | 한 AP MLD의 여러 링크 | 이웃 BSS의 AP 쌍 | 여러 AP를 단말 하나의 연결 범위로 |
| 조정 단위 | 채널·출력 배정, 부하 분산 | 링크별 채널 접근 | **TXOP 하나** | BSS 전환 |
| 표준 위치 | 802.11 밖 (CAPWAP, TR-369, EasyMesh) | 802.11be | 802.11bn 초안 | 802.11bn 초안 |
| 노리는 지표 | 망 전체 균형 | 처리량·지연 | 지연 꼬리·매체 이용률 | 이동 중 손실 |

MAPC와 MLO의 결합은 작다. MLD에 딸린 각 AP가 **자기 MAPC 합의를 따로** 유지하고, Co-BF·Co-SR에서 EMLSR 단말이
전송 도중 링크를 바꾸지 않게 ICF·ICR을 쓰는 정도다(IV-F절). 이동 도메인은 이름이 비슷해 섞기 쉽다. 802.11r의
이동 도메인은 여러 AP가 보안 키를 공유하는 범위다(Wilhelmi 외 II-A절). 802.11bn의 **SMD**는 여러 AP를 한 이동
도메인으로 묶어 단말이 연결을 유지한 채 BSS를 옮기게 하는 별도 기능으로 소개된다(Samsung Research·Rohde & Schwarz,
2차). MAPC는 전송을 맞추는 기능이고 SMD는 연결을 옮기는 기능이다.

## 적용 시 고려사항

**① 같은 관리 주체 안에서 효과가 난다.** 합의를 맺고 TXOP를 나눠야 하므로 관리 주체가 다른 AP와는 협력이 성립하기
어렵다. 보안 협상(③ 인증)이 선택이라는 점도 신뢰할 수 없는 이웃과의 협력에서는 정책으로 정해야 한다.

**② 부하가 낮으면 손해일 수 있다.** 논문은 Co-TDMA의 ICF·ICR 교환이 저·중부하에서 매체 점유 시간(airtime)을 잡아먹고, Co-BF의
사운딩 부담 때문에 Co-BF가 늘 이득은 아니라고 적는다(IV-A·IV-C절). 협력 개시 AP는 대상 AP의 큐 상태를 모른 채
시간을 나누므로 할당이 최적이 아닐 수 있다.

**③ 협력에 끼지 않은 BSS가 불리해질 수 있다.** Co-TDMA가 협력 밖 BSS의 백오프를 키울 수 있다는 지적이 있다(IV-C절).
공용 공간에서는 협력 그룹 밖 AP의 지표도 함께 본다.

**④ 측정 정보의 신선도가 성능을 정한다.** Co-SR의 RSSI(수신 신호 세기)는 평균값이라 페이딩(신호 세기가 시간과 위치에 따라 흔들리는 현상)과 이동을 반영하지 못하고, 자주 재면
신호 부담이 는다(IV-B절). Co-BF는 CSI가 낡으면 널(null, 신호 세기를 0에 가깝게 만드는 방향)이 빗나간다.

**⑤ 초안 기능은 확정이 아니다.** 논문은 D1.4 기준이고, TGbn은 2026-07 D2.0 회람 투표를 마쳐 D2.1을 만들었으며
최종 승인을 2028-05로 잡고 있다. 제품 도입 때는 "Wi-Fi 8 지원" 표기보다 **어느 MAPC 방식을 구현했는지**를 확인한다.

## 정리

- MAPC = 이웃 AP가 **미리 합의하고 TXOP마다** 시간·출력·빔을 맞추는 802.11bn 기능
- 절차 **4단계**: 발견 → 협상 → (인증) → 운용
- 방식 **5가지** — 물리 2개(**BF·SR**), MAC 3개(**TDMA·RTWT·CR**). 암기 단서 "빔·출력·시간·일정·채널"
- Co-TDMA **3단계**: 폴링(ICF/ICR) → 할당(트리거/CTS) → 반환
- 빠진 것: **JT·Co-OFDMA**(동기 부담) — 다음 개정 후보

> 기출 답안: [기출문제 — IEEE 802.11bn(Wi-Fi 8)의 목표와 다중 AP 협력 기술](../../exam/2026-12-04-ieee-802-11bn-ultra-high-reliability/index.md)
>
> 관련 개념: [Wi-Fi 7 다중 링크 동작(MLO)](../2026-10-10-wi-fi-7-multi-link-operation-str-nstr/index.md) · [IEEE 802.11 DCF와 CSMA/CA](../2026-10-04-ieee-802-11-dcf-csma-ca/index.md)

## 참고 자료

- [F. Wilhelmi et al., A Tutorial on IEEE 802.11bn Multi-AP Coordination for Wi-Fi 8, arXiv:2606.13759v1 (2026-06-11)](https://arxiv.org/abs/2606.13759) — 초안 D1.4 기준. Table I 5가지 방식, II절 기존 AP 조정(11r 이동 도메인, 컨트롤러, EasyMesh), III절 발견·협상·인증, IV-A~E절 방식별 교환 순서, IV-F절 TXOP 나눔 제약과 MLO 결합, VI절 JT·Co-OFDMA·Co-NPCA
- [IEEE 802.11 TGbn (Ultra High Reliability) Task Group 상태 페이지 (2026-12-05 확인)](https://www.ieee802.org/11/Reports/tgbn_update.htm) — EHT 대비 세 지표 목표, D2.0 회람 투표(2026-07), 2026-09 회의에서 D2.1 생성, 최종 승인 예정 2028-05
- [L. Galati Giordano et al., What Will Wi-Fi 8 Be? A Primer on IEEE 802.11bn Ultra High Reliability, arXiv:2303.10442v3 (2023-11)](https://arxiv.org/abs/2303.10442) — 연구반 단계의 다중 AP 협력 후보 기술
- [Samsung Research, IEEE 802.11bn Ultra High Reliability (UHR) Wi-Fi 8](https://research.samsung.com/blog/IEEE-802-11bn-Ultra-High-Reliability-UHR-Wi-Fi-8) — 4절 SMD 기반 BSS 전환 (2차 자료)
- [Rohde & Schwarz, In-depth overview of Wi-Fi 8 (2026)](https://www.rohde-schwarz.com/cz/_258502.html) — 백서 소개 페이지. MAPC·SMD 기능 목록 (2차 자료)
