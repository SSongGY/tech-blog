---
title: "기출문제 — IEEE 802.11bn(Wi-Fi 8)의 목표와 다중 AP 협력 기술"
date: 2026-12-04
categories: [PE]
subcategory: exam
track: exam
exam_kind: short
tags: [정보관리기술사, 기출문제, ieee-802-11bn, wi-fi-8, uhr, multi-ap-coordination]
description: "IEEE 802.11bn을 최대 속도가 아니라 신뢰성(처리량·지연·MPDU 손실 각 25% 개선)을 목표로 한 개정으로 정의하고, 다중 AP 협력 5가지와 링크 품질·채널 접근·이동성·전력 기능을 묶어 정리한 단답형 답안."
difficulty: 중급
environment: ["IEEE 802.11 TGbn 상태 페이지 (2026-12-04 확인, D2.0 LB 완료·D2.1)", "Wilhelmi et al., arXiv:2606.13759v1 (2026-06, 802.11bn D1.4 기준)", "Samsung Research, IEEE 802.11bn UHR Wi-Fi 8 (2026 확인)"]
verification: manual-only
verified: true
---

기출문제에서 IEEE 802.11bn을 묻는다. "Wi-Fi 7 다음 세대라 더 빠르다"라고 쓰면 방향부터
틀린다. 802.11bn은 이름 그대로 **초고신뢰(Ultra High Reliability, UHR)** 가 목표이고,
점수는 그 목표가 **최대 전송률이 아니라 처리량·지연·손실 세 지표의 상대 개선**으로
정해져 있다는 점과, 이를 이루는 수단이 **여러 AP의 협력**이라는 점을 짚는 데서 난다.

> **실행 검증 없음.** 개념 문제이므로 IEEE 802.11 작업반(TGbn)의 공식 상태 페이지,
> 802.11bn 초안을 다룬 논문(Wilhelmi 외, 2026)을 근거로 쓰고, 개별 기능 목록은 표준화
> 참여 기업 자료 2건(Samsung Research, Rohde & Schwarz)으로 교차 확인했다.
> 표준은 아직 초안(D2.x) 단계라 기능 이름과 범위가 바뀔 수 있다.

---

## Ⅰ. 정의

**IEEE 802.11bn**은 IEEE 802.11 작업반 TGbn이 개발 중인 무선랜 개정 표준으로, Wi-Fi 7
(802.11be, EHT) 대비 **처리량·지연·MPDU(MAC 계층의 전송 단위) 손실을 각각 25% 이상 개선**해 무선 전송의
신뢰성을 높이는 것을 목표로 한다. 업계에서는 **Wi-Fi 8**로 부른다.

TGbn 상태 페이지가 옮겨 둔 표준화 범위(PAR)는 EHT 대비 세 지표를 든다.

| 지표 | 목표 (EHT 대비) | 뜻 |
|---|---|---|
| ① 처리량 | 최소 한 SINR 지점에서 **25% 이상** 향상 | 최대 속도가 아니라 **신호가 나쁜 거리에서의 속도** |
| ② 지연 | 지연 분포 **95번째 백분위수 25% 이상** 감소 | 평균이 아니라 **꼬리 지연**을 줄인다 |
| ③ MPDU 손실 | **25% 이상** 감소, 특히 BSS 간 이동 시 | 로밍 중 끊김을 줄인다 |

그 밖에 AP 전력 절감, 단말 간 직접 통신(P2P) 개선이 범위에 있고, 2.4·5·6 GHz 대역의
기존 장치와 하위 호환을 유지한다. 반송파 범위는 1~7.250 GHz다. 연구반(UHR SG)이
2022년 7월 꾸려졌고, 범위 승인(PAR)은 2023년 7월이다. 상태 페이지의 예정표는
최종 승인을 **2028년 5월**로 잡고 있다.

## Ⅱ. 핵심 기술 — 5가지 갈래

![802.11bn의 다중 AP 협력과 끊김 없는 이동](fig/uhr-mapc-roaming.svg)

> **출처**: [Wilhelmi et al., A Tutorial on IEEE 802.11bn Multi-AP Coordination for Wi-Fi 8 — Table I 주요 MAPC 방식 (arXiv:2606.13759v1, 2026-06)](https://arxiv.org/abs/2606.13759) · [Samsung Research, IEEE 802.11bn Ultra High Reliability (UHR) Wi-Fi 8 — 4절 Seamless Mobility](https://research.samsung.com/blog/IEEE-802-11bn-Ultra-High-Reliability-UHR-Wi-Fi-8) (기능 구분은 2차 자료 기반)

### 가. 다중 AP 협력(MAPC) — 5가지

Wi-Fi 7까지는 AP 하나가 자기 BSS(AP 하나와 거기 붙은 단말들의 묶음)만 스케줄했다. 이웃 AP(OBSS)는 경쟁 상대였다.
802.11bn은 **이웃 AP끼리 전송 시점·출력·빔을 맞추는 협력**을 표준 안으로 들인다.
Wilhelmi 외가 802.11bn 초안 D1.4를 기준으로 정리한 방식은 다음과 같다.

| 방식 | 무엇을 맞추나 | 계층 |
|---|---|---|
| ① **Co-BF** (협력 빔포밍) | 여러 AP가 빔을 만들며 이웃 AP 단말 방향에 널(null)을 둔다 | PHY |
| ② **Co-SR** (협력 공간 재사용) | 출력 제어로 두 AP가 동시에 하향 전송한다 | PHY/MAC |
| ③ **Co-TDMA** (협력 시분할) | 한 AP가 얻은 전송 기회(TXOP)를 나눠 이웃 AP에 시간을 준다 | MAC |
| ④ **Co-RTWT** (협력 제한 TWT) | 이웃 BSS끼리 저지연 서비스 구간 일정을 맞춘다 | MAC |
| ⑤ **Co-CR** (협력 채널 추천) | P2P 전송에 쓸 채널 목록을 권고한다 | MAC |

같은 논문은 공동 전송(JT)과 Co-OFDMA를 **이후 개정의 후보**로 남겨 둔다.
답안에 "802.11bn이 공동 전송을 표준화한다"라고 단정해 쓰지 않는다.

### 나. 그 밖의 기능 — 목표 지표별로 묶는다

| 목표 | 기능 | 동작 |
|---|---|---|
| 처리량(거리) | **ELR** (확장 장거리 PPDU) | 20 MHz·단일 스트림·BPSK/QPSK와 RU 반복으로 먼 단말까지 닿게 한다 |
| 처리량(거리) | **DRU** (분산 자원 단위) | 작은 RU의 톤을 넓은 대역에 흩어, 전력 스펙트럼 밀도 제한 아래에서 상향 송신 출력을 높인다 |
| 지연 | **NPCA** (비주 채널 접근) | 주 채널이 이웃 BSS로 바쁠 때 다른 20 MHz 칸을 임시 주 채널로 쓴다 |
| 지연 | **DSO** (동적 부대역 운용) | AP가 운용 대역 안의 부대역으로 단말을 옮겨 동시에 쓴다 |
| 지연 | **P-EDCA**, **저지연 표시(LLI)** | 우선 트래픽의 채널 접근 지연 꼬리를 줄이고, 급한 버퍼 상태를 알린다 |
| 손실(이동) | **SMD 기반 BSS 전환** | 여러 AP를 한 이동 도메인으로 묶어 MLO로 새 연결을 먼저 맺고 옛 연결을 끊는다 |
| 전력 | **DPS**, 다중 링크 전력 관리 | 단말·AP가 쉬는 시간을 늘린다 |

ELR·DRU·NPCA·DSO·SMD·DPS는 Samsung Research 글과 Rohde & Schwarz 백서 소개 페이지에 함께
나온다. Rohde & Schwarz는 802.11bn이 **Wi-Fi 7의 핵심 PHY 변수를 그대로 둔다**고 적는다.
채널 폭이나 최고 변조를 늘리는 개정이 아니라는 뜻이다.

### 다. Wi-Fi 7과 비교

| 항목 | Wi-Fi 7 (802.11be) | Wi-Fi 8 (802.11bn) |
|---|---|---|
| 표준 목표 | 최대 처리량 30 Gbit/s 이상 + 최악 지연 개선 | EHT 대비 처리량·지연·손실 각 25% 이상 개선 |
| 성과 지표 | 절대값(최대 속도) | 상대값(거리별 속도, 95% 지연, 손실) |
| 설계 단위 | AP 하나와 단말 (MLO는 한 AP 안의 여러 링크) | **여러 AP의 협력** (MAPC, 이동 도메인) |
| 이웃 BSS | 경쟁 상대 | 협력 상대 |
| 상태 | 2024-09 승인 | 초안 D2.x, 2028년 승인 예정 |

## Ⅲ. 활용과 고려사항

### 가. 활용 — 3가지

- **이동하며 쓰는 실시간 서비스** — AR·VR, 영상 통화, 클라우드 게임. 로밍 중 손실과 꼬리 지연이 품질을 정한다
- **산업 현장의 무선 제어·물류 로봇** — AP 사이를 이동하는 장비가 끊김 없이 통신해야 한다
- **AP가 촘촘한 사무실·공동주택** — 이웃 AP 간섭이 성능을 깎는 곳에서 MAPC가 직접 효과를 낸다

### 나. 고려사항 — 4가지

① **같은 관리 도메인이어야 협력 이득이 난다.** Co-TDMA·Co-SR은 이웃 AP가 일정을 맞춰야
하므로, 관리 주체가 다른 AP(옆집, 옆 사무실)와는 협력이 성립하기 어렵다. 단일 기업망·
캠퍼스처럼 AP를 한 컨트롤러가 관리하는 환경에서 먼저 효과를 본다.

② **초안 기능은 확정이 아니다.** 지금 기능 목록은 초안 D1.x~D2.x 기준이다. 제품 선정 시
"Wi-Fi 8 대응"이라는 표기보다 **어느 기능을 구현했는지**를 확인하고, 최종 표준과 인증
프로그램이 나온 뒤 상호운용성을 다시 본다.

③ **성능 목표를 지표에 맞춰 잡는다.** 802.11bn의 이득은 최대 속도 측정에서 드러나지 않는다.
도입 효과는 **가장자리 단말의 처리량, 95번째 백분위수 지연, 로밍 중 손실률**로 측정해야
한다. 최대 전송률로 비교하면 Wi-Fi 7과 차이가 없어 보일 수 있다.

④ **유선 백홀(backhaul, AP와 내부망을 잇는 구간)과 컨트롤러 부하를 함께 본다.** AP 간 협력과 이동 도메인은 AP끼리
상태를 주고받아야 하므로 유선 구간의 지연과 컨트롤러 처리 능력이 무선 성능의 전제가 된다.

> 개념 정리: [무선랜 다중 AP 협력(MAPC) — Wi-Fi 8에서 이웃 AP끼리 전송 시간·출력·빔을 맞추는 방법](../../network/2026-12-05-wi-fi-8-multi-ap-coordination-mapc/index.md) · [Wi-Fi 7 다중 링크 동작(MLO) — 동기·비동기 다중 링크와 링크 간 간섭](../../network/2026-10-10-wi-fi-7-multi-link-operation-str-nstr/index.md) · [IEEE 802.11 DCF와 CSMA/CA — 무선랜이 IFS·백오프·RTS/CTS로 충돌을 피하는 절차](../../network/2026-10-04-ieee-802-11-dcf-csma-ca/index.md) · [기출문제 — Wi-Fi 7(IEEE 802.11be)의 핵심 기술 6가지와 Wi-Fi 6과의 차이](../2026-10-10-wi-fi-7-ieee-802-11be/index.md)

끝

## 답안 작성 메모

- **먼저 쓸 것**: 정의 한 줄에 "UHR"과 "EHT 대비 25%"를 함께 넣는다. 이어서 세 지표 표.
  이 표가 있으면 "더 빠른 Wi-Fi"로 쓴 답안과 바로 구분된다.
- **점수가 갈리는 지점**: ① 목표가 **신뢰성(상대 개선)** 이지 최대 속도가 아니라는 점,
  ② 수단의 중심이 **AP 하나에서 여러 AP의 협력으로** 옮겨간다는 점, ③ 아직 초안이라는 점을
  밝히는지.
- **시간이 모자라면**: 나 표(그 밖의 기능)를 버리고 MAPC 5가지와 SMD 로밍만 남긴다.
  모식도는 AP 두 개와 그 사이 협력 화살표, 단말 하나가 두 AP 사이를 옮겨가는 화살표면 된다.
- **쓰지 않은 것**: "최대 100 Gbps" 같은 전송률 수치는 PAR에 없고 1차 자료로 확인하지 못해
  쓰지 않았다. 공동 전송(JT)·Co-OFDMA는 초안 범위 밖으로 정리된 자료가 있어 핵심 기술에서 뺐다.

## 참고 자료

- [IEEE 802.11 TGbn (Ultra High Reliability) Task Group 상태 페이지 (2026-12-04 확인)](https://www.ieee802.org/11/Reports/tgbn_update.htm) — 배경(EHT 대비 세 지표 25%, 1~7.250 GHz, 2.4·5·6 GHz 하위 호환, AP 전력 절감·P2P), 일정표(PAR 2023-07, D2.0 회람 투표 2026-07, 최종 승인 예정 2028-05)
- [IEEE 802.11 UHR Study Group 상태 페이지](https://www.ieee802.org/11/Reports/uhr_update.htm) — 연구반 2022-07 구성, 2023-03 PAR·CSD 확정
- [F. Wilhelmi et al., A Tutorial on IEEE 802.11bn Multi-AP Coordination for Wi-Fi 8, arXiv:2606.13759v1 (2026-06)](https://arxiv.org/abs/2606.13759) — 초안 D1.4 기준, Table I MAPC 5가지(Co-BF·Co-SR·Co-TDMA·Co-RTWT·Co-CR), JT·Co-OFDMA는 이후 개정 후보
- [L. Galati Giordano et al., What Will Wi-Fi 8 Be? A Primer on IEEE 802.11bn Ultra High Reliability, arXiv:2303.10442v3 (2023-11)](https://arxiv.org/abs/2303.10442) — 연구반 단계의 후보 기술, 다중 AP 협력을 MLO 위에 쌓는 방향
- [Samsung Research, IEEE 802.11bn Ultra High Reliability (UHR) Wi-Fi 8](https://research.samsung.com/blog/IEEE-802-11bn-Ultra-High-Reliability-UHR-Wi-Fi-8) — 2절 ELR·DRU, 3절 P-EDCA·LLI·NPCA·DSO, 4절 SMD BSS 전환, 5절 DPS (2차 자료)
- [Rohde & Schwarz, In-depth overview of Wi-Fi 8 (2026)](https://www.rohde-schwarz.com/cz/_258502.html) — 백서 소개 페이지. DRU·ELR·UEQM·NPCA·DSO·MAPC·SMD 기능 목록, Wi-Fi 7 핵심 PHY 변수 유지 (2차 자료)
