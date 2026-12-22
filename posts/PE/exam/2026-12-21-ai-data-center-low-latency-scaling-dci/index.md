---
title: "기출문제 — AI 데이터센터의 저지연·확장 기술과 데이터센터 간 연결(DCI)"
date: 2026-12-21
categories: [PE]
subcategory: exam
track: exam
exam_kind: essay
tags: [정보관리기술사, 기출문제, ai-data-center, rdma, scale-out, dci]
description: "AI 데이터센터 네트워크를 스케일업·스케일아웃·스케일어크로스 세 단으로 나누고, RDMA·혼잡 제어·다중 경로·스위치 내 집계로 지연을 줄이는 방법과 400ZR 광 전송·EVPN 게이트웨이·거리 인지 혼잡 제어로 데이터센터를 잇는 방법을 정리한 답안."
difficulty: 심화
environment: ["NVIDIA DGX SuperPOD Reference Architecture H100 · GB200 (2025-11 갱신)", "UEC Specification 1.0 (2025-06-11)", "UALink 200G 1.0 Specification (2025-04-08)", "OIF-400ZR-03.0 (2024-10-08)", "RFC 9014 (2021-05)", "Gangidi et al., RDMA over Ethernet for Distributed AI Training at Meta Scale, SIGCOMM 2024", "Gemini Team, Gemini: A Family of Highly Capable Multimodal Models (arXiv 2312.11805, 2023-12)"]
verification: manual-only
verified: true
---

기출문제에서 대규모 AI 서비스를 위한 데이터센터 구축 기술을 두 갈래로 묻는다. (가)는 지연을 줄이고
규모를 키우는 기술, (나)는 데이터센터 사이를 잇는 DCI(Data Center Interconnect) 기술이다.
문항이 나눈 순서대로 Ⅲ·Ⅳ에 쓴다. 이 답안의 축은 **네트워크를 범위에 따라 세 단으로 나누고,
병렬화 방식마다 어느 단에 실을지 정하는 것**이다. 기술을 나열만 하면 왜 그 기술이 필요한지가
빠지고, 채점자는 (가)와 (나)가 한 설계의 연속이라는 것을 읽지 못한다.

> 실행 검증 없음. 공개 문서 근거만으로 정리했다.
>
> 구성은 NVIDIA DGX SuperPOD 참조 아키텍처(벤더 공식 문서)와 Meta의 SIGCOMM 2024 논문·공식 엔지니어링
> 블로그, 전송 규격은 UEC 1.0·UALink 1.0 발표문과 UEC 설계 논문(arXiv 2508.08906), DCI는 OIF 400ZR 이행
> 협약과 IETF RFC 9014를 근거로 썼다. "스케일어크로스"는 표준 용어가 아니라 NVIDIA가 2025년에 쓰기 시작한
> 말이므로 벤더 용어임을 밝히고 쓴다. 성능 배수는 벤더 자체 측정이라 싣지 않았다.

---

## Ⅰ. 개요

### 가. 왜 AI 데이터센터에서 네트워크가 문제인가

대규모 모델 학습은 수천~수만 개 가속기가 한 작업을 나눠 하고, 단계마다 기울기와 중간값을 **동기식으로**
주고받는다. 가장 늦게 도착한 메시지가 그 단계 전체의 완료 시각을 정하므로, 평균 지연보다 **꼬리 지연(가장 늦은 일부 메시지의 지연)과
지터(도착 시각의 흔들림)** 가 처리량을 좌우한다. Meta는 생성형 AI 학습 작업 하나가 수만 개 GPU를 몇 주에
걸쳐 함께 쓰며, 트래픽이 흐름 수가 적고(엔트로피가 낮고) 밀리초 단위로 몰리며 흐름 하나가 NIC 회선 속도에
이른다고 보고했다(Meta, 2024). 일반 데이터센터의 TCP/IP·ECMP(비용이 같은 여러 경로로 흐름을 나누는 방식) 설계는 이 패턴을 가정하지 않았다.

### 나. 세 단 구성

| 단 | 범위 | 실리는 통신 |
|---|---|---|
| ① 스케일업 | 노드·랙 안 | 층마다 all-reduce를 하는 텐서 병렬 |
| ② 스케일아웃 | 데이터센터 안 노드 사이 | 파이프라인 병렬, 데이터 병렬 |
| ③ 스케일어크로스 | 데이터센터 사이 | 데이터 병렬 (빈도가 가장 낮은 동기화) |

(가)는 ①·②의 기술, (나)는 ③의 기술이다. 한 데이터센터의 전력·부지로 수용할 수 있는 가속기 수에
한계가 있어 ③이 생겼다. Gemini Ultra 학습은 여러 데이터센터의 TPUv4 SuperPod를 묶어 SuperPod 안에서는
모델 병렬, SuperPod 사이에서는 데이터 병렬을 썼다(Gemini Team, 2023).

## Ⅱ. 전체 구성 — 모식도

![AI 데이터센터 네트워크의 세 단](fig/scale-up-out-across.svg)

> **출처**: [NVIDIA DGX SuperPOD GB200 Reference Architecture — Network Fabrics](https://docs.nvidia.com/dgx-superpod/reference-architecture-scalable-infrastructure-gb200/latest/network-fabrics.html) · [NVIDIA Developer Blog, How to Connect Distributed Data Centers into Large AI Factories with Scale-Across Networking (2025-09-09)](https://developer.nvidia.com/blog/how-to-connect-distributed-data-centers-into-large-ai-factories-with-scale-across-networking/) · [OIF-400ZR-03.0 Implementation Agreement (2024-10-08)](https://oiforum.com/wp-content/uploads/OIF-400ZR-03.0.pdf) · [RFC 9014 Interconnect Solution for EVPN Overlay Networks](https://www.rfc-editor.org/rfc/rfc9014.html) · [Gemini Team, arXiv 2312.11805 §3 Training Infrastructure](https://arxiv.org/abs/2312.11805) — 병렬화 배치는 Gemini 보고서와 Megatron-LM 분석을 단에 대응시킨 것이다

아래 단일수록 범위가 좁고 대역폭이 크다. **통신이 잦은 병렬일수록 아래 단에 가둔다**는 것이 설계 원칙이다.
텐서 병렬이 ②로 새어 나가면 층마다 느린 링크를 기다리고, 데이터 병렬 동기화가 ③을 자주 건너면 거리
지연이 단계마다 붙는다.

## Ⅲ. (가) 저지연 기술과 스케일링 확보 기술

### 가. 저지연 기술 — 6가지

| 기술 | 무엇을 줄이는가 | 근거 |
|---|---|---|
| ① RDMA 전송 | 커널 개입·메모리 복사. NIC가 데이터를 응용 버퍼에 바로 놓는다 | InfiniBand, RoCEv2(UDP 4791), UEC의 UET |
| ② 무손실·흐름 제어 | 패킷 손실 뒤 재전송 지연 | InfiniBand 크레딧 기반, 이더넷 PFC, UEC의 CBFC·LLR(링크 단위 재전송) |
| ③ 혼잡 제어 | 큐 적체로 늘어나는 꼬리 지연 | 수신 측 허가(CTS) 방식(Meta), UEC의 송신 측 NSCC·수신 측 RCCC |
| ④ 다중 경로 분산 | 흐름 충돌로 한 링크에 몰리는 현상 | QP 분산 + 강화 ECMP(Meta), 패킷 단위 분산(UEC packet spraying) |
| ⑤ 스위치 내 집계 | all-reduce가 네트워크를 오가는 횟수 | NVIDIA SHARP — 스위치 ASIC이 지나가는 기울기를 합산 |
| ⑥ 홉 수 축소 배치 | 경로 길이 | 레일 최적화 — 같은 번호 NIC를 같은 리프에 연결해 레일 안 1홉 |

③·④는 같은 문제의 두 면이다. Meta는 기본 ECMP가 흐름 수가 적은 학습 트래픽에서 성능이 나빴고, 경로를
고정하는 방식은 랙을 일부만 할당하거나 장애가 나면 학습이 30% 넘게 느려졌다고 보고했다. 최종 해법은
**집합 통신 라이브러리가 흐름을 여러 QP(큐 쌍)로 쪼개고 스위치가 그 QP 값으로 해시하는 것**이었다.
혼잡 제어도 400G에서 DCQCN을 쓰지 않고, 수신 측이 CTS 패킷을 보내야 송신이 시작되는 방식을 NCCL(NVIDIA의 집합 통신 라이브러리)과 함께
설계했다. 네트워크 단독이 아니라 **라이브러리와 네트워크를 함께 설계**해야 지연이 잡힌다는 결론이다.

UEC 1.0(2025-06-11)은 이 문제를 규격으로 옮긴 것이다. 송신마다 ECMP 엔트로피 값(UDP 출발 포트)을 바꿔
패킷 단위로 여러 경로에 뿌리고, 순서가 뒤바뀐 도착은 상위 계층이 처리한다. 무손실망을 전제하지 않고
손실 허용(best effort) 운영도 지원하며, 스위치는 혼잡 시 페이로드를 잘라 헤더만 보내는 패킷 트리밍을
선택적으로 구현한다.

### 나. 스케일링 확보 기술 — 4가지

| 기술 | 내용 | 근거 |
|---|---|---|
| ① 스케일업 영역 확대 | GB200 NVL72는 랙 안 GPU 72개를 NVLink로 직결. UALink 200G 1.0(2025-04-08)은 레인당 200G로 가속기 최대 1,024개를 한 포드로 묶는 개방 규격 | NVIDIA 참조 아키텍처, UALink 컨소시엄 |
| ② Clos(fat-tree) 스케일아웃 | 리프·스파인을 쌓고 위로 갈수록 링크를 늘려 계층 간 대역폭을 유지. 확장 단위(SU)를 복제해 키운다. H100 SU는 노드 32개 | NVIDIA 참조 아키텍처 |
| ③ 학습 전용 백엔드망 분리 | 데이터 수집·체크포인트·로깅은 프런트엔드망, 학습은 비차단 백엔드망. 백엔드를 독립적으로 진화·운영·확장 | Meta (2024) |
| ④ 계층형 영역과 위상 인지 배치 | AI Zone(2단 Clos, 내부 비차단) 위에 집선 계층(ATSW)을 두어 건물 단위로 확장. 영역 사이는 의도적으로 과다 가입이라, 스케줄러가 영역 사이 통신이 최소가 되게(minimum cut) 노드를 배치 | Meta (2024) |

①은 **좁은 영역을 크게** 만드는 방향이고 ②~④는 **넓은 영역을 싸게** 만드는 방향이다. 스케일업 영역이
클수록 텐서 병렬 크기를 키울 수 있어 ②로 나가는 통신이 줄어든다. ④는 확장 비용을 줄이려고 과다 가입을
허용한 대신, 그 손실을 작업 배치(소프트웨어)로 메우는 설계다.

## Ⅳ. (나) DCI(Data Center Interconnect) 기술

### 가. 정의

**DCI**는 지리적으로 떨어진 데이터센터의 네트워크를 광 전송과 오버레이(물리망 위에 얹은 가상망) 제어로 이어, 두 곳 이상의
자원을 하나의 서비스·학습 작업이 쓰게 하는 연결 기술이다. 전통적 DCI의 목적은 재해 복구용 복제와
작업 이전이었고, AI에서는 **여러 데이터센터를 한 학습 클러스터로 묶는 것**이 목적에 더해졌다.

### 나. 계층별 기술 — 3가지

| 계층 | 기술 | 내용 |
|---|---|---|
| ① 광 전송 | 코히어런트 플러그형 광(OIF 400ZR) | 단일 반송파 DP-16QAM. 증폭 DWDM 점대점 **120km 이하**, 비증폭 단일 파장 손실 예산 11dB 두 가지 용도. 라우터에 직접 꽂아 별도 전송 장비 없이 400G DCI (2020-04 초판, 03.0판 2024-10) |
| ② 오버레이 제어 | EVPN-VXLAN DCI 게이트웨이(RFC 8365·9014) | 데이터센터 안 VXLAN 오버레이를 WAN과 잇는 게이트웨이 방식. 게이트웨이와 WAN 에지를 **분리형**(책임 경계 명확)·**통합형**(장비 절감)으로 둔다. I-ES로 게이트웨이 다중 연결, Unknown MAC Route로 WAN의 MAC을 데이터센터 안 장비가 다 배우지 않게 한다 |
| ③ AI 학습용 장거리 제어 | 스케일어크로스(NVIDIA 용어, 2025) | 거리를 반영한 혼잡 제어와 적응형 라우팅, 종단 간 텔레메트리. 깊은 버퍼 대신 송신 속도를 조절 |

### 다. 왜 일반 DCI만으로는 AI 학습이 안 되는가

광섬유 안에서 빛은 미터당 약 5ns가 걸린다(NVIDIA, 2025). 그러면 100km는 편도 약 0.5ms다. 이 값은
장비를 바꿔도 줄지 않는 고정 비용이고, 동기화 한 번마다 왕복으로 붙는다. 장거리 링크는 손실을
막으려고 **깊은 버퍼**를 쓰는데, NVIDIA 블로그는 깊은 버퍼가 비울 때까지의 대기 시간을 예측할 수 없게 만들어
지터를 키운다고 적는다. 동기식 학습은 가장 늦은 도착이 단계를 정하므로 이 지터가 그대로 손실이 된다.

그래서 AI용 DCI는 두 가지를 함께 한다. 네트워크는 거리를 알고 송신 속도를 미리 조절해 버퍼 적체를 막고,
학습 프레임워크는 **데이터센터 사이에 데이터 병렬만** 실어 건너는 횟수를 줄인다(Gemini의 SuperPod 간
데이터 병렬이 이 배치다).

### 라. 세 단 비교 (비교표)

| 비교 항목 | 스케일업 | 스케일아웃 | 스케일어크로스(DCI) |
|---|---|---|---|
| 범위 | 노드·랙 (NVL72 72개, UALink 최대 1,024개) | 데이터센터 안 | 데이터센터 사이 (캠퍼스~수백 km) |
| 대표 기술 | NVLink·NVSwitch, UALink | InfiniBand, RoCEv2, UEC | 400ZR 코히어런트 광, EVPN 게이트웨이 |
| 지연을 정하는 것 | 직결 링크 | 홉 수·큐 적체 | **거리**(1km ≈ 5µs) + 버퍼 |
| 손실 대응 | 전용 링크 | 크레딧·PFC 또는 손실 허용 + 선택적 재전송 | 장거리 혼잡 제어, 텔레메트리 |
| 실리는 병렬 | 텐서 병렬 | 파이프라인·데이터 병렬 | 데이터 병렬 |
| 운영상 쟁점 | 영역 크기가 랙 전력·냉각에 묶임 | 경로 분산·혼잡 제어 튜닝 | 회선 비용, 거리 지연, 사업자 경계 |

## Ⅴ. 결론

(가)의 저지연 기술은 **RDMA·흐름 제어·혼잡 제어·다중 경로·스위치 내 집계·레일 배치 6가지**이고,
스케일링 기술은 **스케일업 영역 확대·Clos 스케일아웃·백엔드망 분리·위상 인지 배치 4가지**다. (나)의 DCI는
**광 전송·오버레이 제어·장거리 혼잡 제어 3계층**으로 데이터센터를 잇는다. 세 단은 따로 있는 기술이
아니라, 병렬화의 통신 빈도를 범위에 맞춰 나눠 싣는 하나의 설계다.

정보시스템 관점에서 이 설계가 작동하려면 두 가지가 필요하다. 첫째, **작업 스케줄러가 네트워크 위상을
알아야** 한다. 텐서 병렬을 스케일업 영역에, 데이터센터 사이에는 데이터 병렬만 두는 배치는 스케줄러가
한다. 둘째, **패브릭 전 구간의 텔레메트리(장비가 계속 보내는 상태 측정값)를 한곳에 모아야** 한다. 꼬리 지연의 원인이 랙 안인지 스파인인지
DCI 구간인지 가려내지 못하면 수만 개 가속기가 가장 느린 링크 하나를 기다린다. 개방 규격(UEC·UALink)이
정착하면 벤더 종속을 줄일 수 있으나, 2025년 규격이라 장비 상호운용성은 도입 시점에 확인해야 한다.

> 개념 정리: [GPU 클러스터 인터커넥트 — NVLink와 InfiniBand·RoCE가 나눠 맡는 연결 구간](../../network/2026-10-01-gpu-cluster-interconnect-nvlink-infiniband-roce/index.md)
>
> 개념 정리: [네트워크 가상화 — VLAN의 한계 3가지와 VXLAN 오버레이가 이를 푸는 방식](../../network/2026-10-28-network-virtualization-vlan-vxlan/index.md)
>
> 개념 정리: [Ultra Ethernet Transport(UET) — AI 학습망에서 패킷 손실을 허용하고 여러 경로로 나눠 보내는 이유](../../network/2026-12-21-ultra-ethernet-transport-packet-spraying/index.md)
>
> 개념 정리: [DCI(Data Center Interconnect) — 떨어진 데이터센터를 400ZR 광 전송과 EVPN 게이트웨이로 잇는 방법](../../network/2026-12-21-data-center-interconnect-400zr-evpn-gateway/index.md)
>
> 관련 답안: [기출문제 — AI 데이터센터, 기존 데이터센터와 무엇이 다른가](../2026-10-08-ai-data-center-vs-traditional/index.md) · [기출문제 — AI 슈퍼컴퓨팅 플랫폼의 구성요소와 전통적 슈퍼컴퓨터·클라우드와의 차이](../2026-09-30-ai-supercomputing-platform/index.md)

끝

---

## 답안 작성 메모

- **먼저 쓸 것**: Ⅰ-나의 세 단 표와 Ⅱ의 모식도. 이 둘이 (가)와 (나)를 한 설계로 묶는다. 모식도는
  데이터센터 두 개 안에 상자 3개씩(스케일업·스케일아웃·DCI 게이트웨이), 가운데 굵은 선 하나다. 8상자라
  5분 안에 그린다.
- **개수**: 저지연 6, 스케일링 4, DCI 3계층. 저지연을 다 못 외웠으면 ①RDMA ③혼잡 제어 ④다중 경로 ⑤스위치
  내 집계 네 개를 남긴다.
- **비교표**: Ⅳ-라. "지연을 정하는 것" 행과 "실리는 병렬" 행에서 점수가 갈린다.
- **시간이 모자라면 버릴 것**: Ⅲ-가 표 아래의 Meta 사례 문단, Ⅳ-나의 I-ES·UMR 설명. 400ZR의 120km와
  미터당 5ns는 남긴다. 숫자가 있어야 "왜 일반 DCI로는 안 되는가"가 선다.
- **점수가 갈리는 지점**:
  - 저지연을 "InfiniBand 쓴다"로 끝내지 않고 **혼잡 제어·경로 분산을 라이브러리와 함께 설계**한다고 쓰는가
  - DCI를 재해 복구용 연결로만 쓰지 않고 **여러 데이터센터를 한 학습 작업으로 묶는 용도**까지 내려가는가
  - 결론에서 **스케줄러의 위상 인지와 텔레메트리**라는 정보시스템 요구로 닫는가
- **용어 함정**: 스케일어크로스는 표준 용어가 아니다. 답안에는 "데이터센터 간 확장(벤더는 scale-across로
  부른다)"처럼 쓴다. UEC는 PFC 무손실망을 필수로 요구하지 않는다는 점에서 RoCEv2와 갈린다.

## 참고 자료

- [NVIDIA DGX SuperPOD GB200 Reference Architecture — Network Fabrics (2025-11 갱신)](https://docs.nvidia.com/dgx-superpod/reference-architecture-scalable-infrastructure-gb200/latest/network-fabrics.html) — NVL72, 논리망 구분, 3계층 fat-tree
- [NVIDIA DGX SuperPOD H100 Reference Architecture — Network Fabrics (2025-11 갱신)](https://docs.nvidia.com/dgx-superpod/reference-architecture-scalable-infrastructure-h100/latest/network-fabrics.html) — 레일 최적화 풀 fat-tree, SU 32노드
- [NVIDIA Developer Blog, How to Connect Distributed Data Centers into Large AI Factories with Scale-Across Networking (2025-09-09)](https://developer.nvidia.com/blog/how-to-connect-distributed-data-centers-into-large-ai-factories-with-scale-across-networking/) — 스케일어크로스 정의, 깊은 버퍼와 지터, 미터당 5ns, 거리 인지 혼잡 제어 (벤더 자료)
- [NVIDIA Developer Blog, Advancing Performance with NVIDIA SHARP In-Network Computing](https://developer.nvidia.com/blog/advancing-performance-with-nvidia-sharp-in-network-computing) · [NVIDIA SHARP Rev 3.9.0 문서](https://docs.nvidia.com/networking/display/sharpv390) — 집합 통신을 스위치 ASIC으로 오프로드
- [A. Gangidi et al., "RDMA over Ethernet for Distributed AI Training at Meta Scale", ACM SIGCOMM 2024](https://engineering.fb.com/wp-content/uploads/2024/08/sigcomm24-final246.pdf) · [Meta Engineering 블로그 요약 (2024-08-05)](https://engineering.fb.com/2024/08/05/data-center-engineering/roce-network-distributed-ai-training-at-scale/) — 프런트엔드·백엔드 분리, AI Zone·ATSW, ECMP 문제와 QP 분산, DCQCN 미사용과 수신 측 허가 방식
- [Linux Foundation, UEC Launches Specification 1.0 (2025-06-11)](https://www.linuxfoundation.org/press/uec-launches-spec-1.0) — 발표일, 계층 범위
- ["Ultra Ethernet's Design Principles and Architectural Innovations", arXiv 2508.08906 (2025-08)](https://arxiv.org/html/2508.08906v1) — UET 4개 하위 계층, CBFC·LLR, 패킷 트리밍, 패킷 단위 분산, NSCC·RCCC, 손실 허용 운영
- [UALink Consortium, Ultra Accelerator Link 200G 1.0 Specification 발표 (2025-04-08)](https://www.hpcwire.com/off-the-wire/ualink-consortium-releases-the-ultra-accelerator-link-200g-1-0-specification/) (HPCwire 전재) — 레인당 200G, 포드당 가속기 최대 1,024개
- [OIF, Implementation Agreement 400ZR, OIF-400ZR-03.0 (2024-10-08)](https://oiforum.com/wp-content/uploads/OIF-400ZR-03.0.pdf) · [OIF 초판 발표 (2020-04-29)](https://www.oiforum.com/oif-publishes-implementation-agreement-for-400zr-coherent-optical-interface/) — DP-16QAM, 120km 이하 증폭 DWDM, 비증폭 11dB
- [IETF RFC 9014, Interconnect Solution for Ethernet VPN (EVPN) Overlay Networks (2021-05)](https://www.rfc-editor.org/rfc/rfc9014.html) — 게이트웨이 방식 DCI, 분리형·통합형, I-ES, Unknown MAC Route
- [IETF RFC 8365, A Network Virtualization Overlay Solution Using EVPN (2018-03)](https://www.rfc-editor.org/rfc/rfc8365.html) — DCI 두 갈래(게이트웨이·ASBR)
- [Gemini Team, "Gemini: A Family of Highly Capable Multimodal Models", arXiv 2312.11805 (2023-12)](https://arxiv.org/abs/2312.11805) — 여러 데이터센터의 TPUv4 SuperPod 결합, SuperPod 안 모델 병렬·사이 데이터 병렬
- [D. Narayanan et al., "Efficient Large-Scale Language Model Training on GPU Clusters Using Megatron-LM", SC21](https://arxiv.org/abs/2104.04473) — 텐서 병렬을 서버 안에 두는 이유
