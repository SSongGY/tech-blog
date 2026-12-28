---
title: "기출문제 — 멀티 GPU 학습 기술의 개념·장점과 환경 구축 시 고려사항"
date: 2026-12-29
categories: [PE]
subcategory: exam
track: exam
exam_kind: essay
tags: [정보관리기술사, 기출문제, multi-gpu, distributed-training, data-parallel, all-reduce]
description: "멀티 GPU 학습을 데이터 병렬·모델 병렬과 동기·비동기로 나눠 정의하고 장점 4가지를 든 뒤, 환경을 구축할 때 판단할 것을 하드웨어·소프트웨어·학습 설정·운영 4개 영역 10가지로 정리한 답안."
difficulty: 중급
environment: ["PyTorch 2.16 문서", "TensorFlow Distributed training 가이드 (2026-12 확인)", "NVIDIA NCCL 2.32.3 문서", "NVIDIA Mixed Precision Training 가이드 (2026-12 확인)", "Goyal et al., arXiv:1706.02677 v2 (2018-04)", "Sergeev & Del Balso, arXiv:1802.05799 v3 (2018-02)", "Shoeybi et al., arXiv:1909.08053 v4 (2020-03)"]
verification: manual-only
verified: true
---

기출문제에서 딥러닝의 대규모 신경망을 효율적으로 학습시키는 멀티 GPU 기술을 두 갈래로 묻는다.
(가)는 개념과 장점, (나)는 멀티 GPU 환경을 구축할 때 고려할 사항이다. 문항이 나눈 순서대로
Ⅱ·Ⅲ에 쓴다. 이 답안의 축은 **GPU를 늘리면 계산은 나뉘지만 단계마다 기울기를 맞추는 통신이
새로 생긴다**는 것이다. (가)의 장점은 계산이 나뉘는 데서 나오고, (나)의 고려사항은 거의 전부
그 통신과 "배치가 커진다"는 사실에서 나온다.

> 실행 검증 없음. 공개 문서 근거만으로 정리했다.
>
> 동작 방식은 PyTorch 2.16 문서와 TensorFlow 분산 학습 가이드, NVIDIA NCCL 2.32.3 문서를,
> 학습 설정은 Goyal 등(2017)·Sergeev와 Del Balso(2018)·Shoeybi 등(2019) 논문을 근거로 썼다.
> PyTorch의 내부 설계 노트는 스스로 v1.4 시점 기준이라고 밝히고 있다. 벤더가 잰 속도 배수는 싣지 않았다.

---

## Ⅰ. 개요

단일 GPU 학습은 두 군데에서 막힌다. 하나는 **시간**이다. 데이터와 모델이 커지면 한 번의 학습이
며칠에서 몇 주가 걸린다. 다른 하나는 **메모리**다. 가중치와 옵티마이저 상태, 중간 활성값이
GPU 한 장의 메모리를 넘으면 학습을 시작할 수 없다. 멀티 GPU 기술은 앞의 문제를 데이터 병렬로,
뒤의 문제를 모델 병렬로 푼다.

## Ⅱ. (가) 멀티 GPU 기술의 개념과 장점

### 가. 정의

**멀티 GPU 학습**은 하나의 학습 작업에서 순전파·역전파 계산을 여러 GPU에 나눠 수행하고,
GPU 간 집합 통신(collective communication, 여러 장치가 값을 모으거나 나누는 통신)으로
기울기나 중간값을 맞춰 **하나의 모델을 갱신하는 병렬 학습 기술**이다.

### 나. 분류 — 무엇을 나누는가, 언제 맞추는가

| 분류 기준 | 방식 | 내용 |
|---|---|---|
| 무엇을 나누는가 | ① 데이터 병렬 | 모델을 GPU마다 복제하고 배치를 나눈다. 모델 전체가 GPU 한 장에 들어가야 한다 |
| | ② 모델 병렬 | 모델 자체를 GPU들에 나눠 올린다. 한 장에 안 들어가는 모델을 학습한다 |
| 언제 맞추는가 | ③ 동기식 | 단계마다 모든 GPU의 기울기를 모은 뒤 갱신한다. 보통 all-reduce로 구현한다 |
| | ④ 비동기식 | 워커가 각자 계산해 변수를 따로 갱신한다. 보통 파라미터 서버 구조로 구현한다 |

③·④의 대응은 TensorFlow 가이드의 전략 유형 설명이 그대로 적고 있다. 단일 서버의 멀티 GPU는
대부분 **① + ③**, 곧 동기식 데이터 병렬이다.

### 다. 동작 원리 (모식도)

![동기식 데이터 병렬 학습의 한 단계](fig/data-parallel-sync-step.svg)

> **출처**: [PyTorch 2.16 문서, Distributed Data Parallel — Internal Design](https://docs.pytorch.org/docs/2.16/notes/ddp.html) · [TensorFlow 가이드, Distributed training with TensorFlow — MirroredStrategy](https://www.tensorflow.org/guide/distributed_training)

PyTorch의 `DistributedDataParallel`(이하 DDP) 기준으로 한 단계는 다음 4개 절차다.

1. **데이터 분할** — 프로세스마다 데이터의 서로 다른 조각을 읽는다. GPU 하나에 프로세스 하나를 둔다
2. **순전파·역전파** — 각 GPU가 자기 복제본으로 기울기를 계산한다
3. **all-reduce** — 기울기를 버킷(묶음) 단위로 모아 평균을 낸다. 버킷이 채워지면 역전파가 끝나기 전에 통신을 시작한다
4. **갱신** — 각 프로세스의 옵티마이저가 같은 평균 기울기로 갱신한다. 시작 상태와 기울기가 같으므로 복제본이 같은 상태를 유지한다

파라미터 자체는 프로세스 사이에 다시 보내지 않는다. 오가는 것은 기울기다. 그래서 **3번의
통신 비용**이 GPU 수를 늘릴 때의 한계를 정한다.

### 라. 장점 — 4가지

| 장점 | 내용 | 근거 |
|---|---|---|
| ① 학습 시간 단축 | 같은 시간에 처리하는 표본 수가 GPU 수에 따라 는다. ResNet-50을 GPU 256개, 미니배치 8,192로 1시간에 학습하고 GPU 8개에서 256개로 늘릴 때 확장 효율이 약 90%였다 | Goyal 등 (2017) 초록 |
| ② 메모리 한계를 넘는 모델 학습 | 모델 병렬로 층 안의 행렬 연산을 GPU들에 나눈다. 파라미터 83억 개 모델을 8분할 모델 병렬로 학습했다 | Shoeybi 등 (2019) |
| ③ 큰 전역 배치 | 전역 배치 = GPU당 배치 × GPU 수. 한 장으로는 못 올리는 배치 크기를 쓴다 | TensorFlow 가이드 |
| ④ 적은 코드 변경 | 모델을 감싸는 클래스나 옵티마이저 래퍼만 더하면 된다. 단일 GPU 코드의 구조를 유지한다 | PyTorch DDP, Horovod (2018) |

①이 성립하려면 조건이 있다. 배치가 커진 만큼 학습률을 맞추지 않으면 정확도가 떨어지고(Ⅲ-다),
통신이 느리면 GPU가 계산하지 않고 기다린다(Ⅲ-가). 장점은 Ⅲ의 고려사항을 지켰을 때의 값이다.

### 마. 데이터 병렬과 모델 병렬 (비교표)

| 비교 항목 | 데이터 병렬 | 모델 병렬 |
|---|---|---|
| 나누는 것 | 배치(입력 데이터) | 모델(층 또는 층 안의 행렬) |
| GPU마다 가진 것 | 모델 전체의 복제본 | 모델의 일부 |
| 푸는 문제 | 학습 시간 | GPU 한 장의 메모리 한계 |
| 통신 내용 | 기울기 | 층의 중간 활성값과 기울기 |
| 통신 빈도 | 단계당 한 번 | 층마다 (Megatron-LM은 트랜스포머 층당 4회) |
| 제약 | 모델이 한 장에 들어가야 한다 | 통신이 잦아 GPU 사이 링크가 빨라야 한다 |
| 구현 예 | PyTorch DDP, TensorFlow `MirroredStrategy`, Horovod | Megatron-LM의 층 내 모델 병렬 |

둘은 배타적이지 않다. Megatron-LM은 층 내 모델 병렬을 데이터 병렬과 함께 썼다.

## Ⅲ. (나) 멀티 GPU 환경 구축 시 고려사항

네 영역 10가지다. 하드웨어를 먼저 정하고 그 위에 소프트웨어·학습 설정·운영 순으로 정한다.

### 가. 하드웨어 — 2가지

| 고려사항 | 판단할 것 |
|---|---|
| ① GPU 간 연결 | all-reduce가 지나는 경로의 대역폭. NCCL은 PCIe·NVLink·InfiniBand Verbs·IP 소켓을 지원하고 연결 구조를 인지한다(topology-aware). 서버 안은 NVLink, 서버 사이는 InfiniBand나 RoCE 같은 RDMA망을 둘지 정한다 |
| ② 입력 파이프라인 | 데이터 읽기·전처리는 CPU와 스토리지가 한다. GPU를 늘린 만큼 데이터 공급량도 늘려야 한다. 공급이 못 따라가면 그 구간이 병렬화되지 않는 부분으로 남아 속도 향상의 상한을 정한다(암달의 법칙) |

동기식 학습에서는 모든 GPU의 기울기가 모여야 다음 단계로 넘어간다. 그래서 가장 느린 링크와
가장 늦게 데이터를 받은 GPU가 단계 시간을 정한다. 하드웨어는 평균 성능이 아니라 **가장 느린
구간**을 기준으로 맞춘다.

### 나. 소프트웨어 — 3가지

| 고려사항 | 판단할 것 |
|---|---|
| ③ 병렬 방식 | 모델이 한 장에 들어가면 데이터 병렬, 안 들어가면 모델 병렬을 더한다. PyTorch 문서는 단일 서버에서도 `DataParallel` 대신 DDP를 쓰라고 권한다. TensorFlow는 단일 서버 `MirroredStrategy`, 다중 서버 `MultiWorkerMirroredStrategy`, 비동기 `ParameterServerStrategy`로 나뉜다 |
| ④ 통신 백엔드 | PyTorch 문서는 GPU 학습에 NCCL 백엔드를 권장한다. TensorFlow `MirroredStrategy`도 기본 all-reduce 구현이 NCCL이다. 프레임워크·CUDA·NCCL 버전을 모든 노드에 같게 맞춘다 |
| ⑤ 데이터 분할 | DDP는 입력을 나눠 주지 않는다. 사용자가 `DistributedSampler` 등으로 프로세스마다 다른 조각을 읽게 해야 한다. 빠뜨리면 모든 GPU가 같은 데이터를 읽는다 |

`DataParallel`과 DDP의 차이는 구축 방식을 가른다.

| | `DataParallel` | `DistributedDataParallel` |
|---|---|---|
| 실행 단위 | 프로세스 하나가 여러 GPU를 쓴다 | GPU마다 프로세스 하나 |
| 모델 복제 | 순전파 때마다 장치별로 복제한다 | 시작할 때 한 번 맞춘다 |
| 입력 분할 | 배치 차원으로 자동 분할 | 사용자가 분할 |
| 기울기 처리 | 원본 모듈에 합산 | all-reduce로 평균 |
| 범위 | 단일 서버 | 단일·다중 서버 |

### 다. 학습 설정 — 3가지

| 고려사항 | 판단할 것 |
|---|---|
| ⑥ 배치 크기와 학습률 | GPU를 늘리면 전역 배치가 커진다. Goyal 등은 미니배치를 k배 하면 학습률도 k배 하는 **선형 스케일링 규칙**과, 학습 초반 5에폭 동안 학습률을 조금씩 올리는 **점진적 워밍업**을 제시했다. TensorFlow 가이드도 가속기를 더하면 학습률을 다시 조정하라고 적는다 |
| ⑦ 배치 정규화 | 배치 통계를 GPU별로 낼지 전체로 낼지 정한다. Goyal 등은 워커당 표본 수를 고정하고 통계를 워커별로 계산했다. GPU당 배치가 작아 통계가 불안정하면 PyTorch의 `SyncBatchNorm`처럼 통계를 프로세스 사이에 맞추는 계층을 쓰되 통신이 추가된다 |
| ⑧ 혼합 정밀도 | 대부분의 연산을 FP16으로, 정밀도가 필요한 부분만 FP32로 둔다. 메모리와 메모리 대역폭 사용이 줄어 GPU당 배치를 키울 수 있다. 작은 기울기가 FP16에서 0이 되지 않게 손실 스케일링을 함께 쓴다 |

⑥·⑦은 장비를 다 갖춘 뒤에 드러나는 문제다. 단일 GPU에서 잘 수렴하던 설정을 그대로 8장에 올리면
전역 배치가 8배가 되어 같은 에폭 동안 갱신 횟수가 8분의 1로 준다. 학습률을 그대로 두면 처리량은
늘어도 같은 정확도에 이르지 못한다. 멀티 GPU 환경의 검수 기준에 처리량뿐 아니라 **단일 GPU
기준 정확도의 재현**을 넣어야 하는 이유다.

### 라. 운영 — 2가지

| 고려사항 | 판단할 것 |
|---|---|
| ⑨ 체크포인트와 장애 | 동기식 학습은 GPU 하나가 멈추면 전체가 멈춘다. 주기적으로 저장하고 재개 절차를 둔다. 한 프로세스가 저장한 것을 다른 프로세스가 읽을 때는 `map_location`으로 올릴 장치를 지정해야 한다 |
| ⑩ 확장 효율 측정 | GPU를 2배로 늘렸을 때 처리량이 몇 배가 되는지 잰다. Sergeev와 Del Balso는 GPU 128개에서 표준 분산 TensorFlow가 자원의 절반가량을 통신 부담으로 잃었다고 보고했다. 측정 없이 GPU만 늘리면 비용만 는다 |

## Ⅳ. 결론

멀티 GPU 학습은 **데이터 병렬로 시간을, 모델 병렬로 메모리 한계를** 푸는 기술이고, 장점은
학습 시간 단축·큰 모델 학습·큰 배치·적은 코드 변경 4가지다. 환경 구축에서는 **하드웨어 2,
소프트웨어 3, 학습 설정 3, 운영 2**의 10가지를 판단한다.

정보시스템 관점에서 요구되는 것은 두 가지다. 첫째, **GPU 수가 아니라 확장 효율을 지표로**
관리한다. 처리량·GPU 사용률·통신 대기 시간을 수집해야 연결망이 병목인지 입력 파이프라인이
병목인지 가릴 수 있다. 둘째, **작업 스케줄러가 GPU 연결 구조를 알고 배치**해야 한다. 통신이
잦은 모델 병렬은 같은 서버 안에, 단계당 한 번 통신하는 데이터 병렬은 서버 사이에 둔다.

> 개념 정리: [LLM 분산 학습 병렬화 — 데이터·텐서·파이프라인 병렬이 각각 나누는 것](../../system/2026-09-30-llm-parallelism-data-tensor-pipeline/index.md)
>
> 개념 정리: [GPU 클러스터 인터커넥트 — NVLink와 InfiniBand·RoCE가 나눠 맡는 연결 구간](../../network/2026-10-01-gpu-cluster-interconnect-nvlink-infiniband-roce/index.md)
>
> 개념 정리: [암달의 법칙과 구스타프슨의 법칙 — 병렬화 속도 향상의 두 가지 상한](../../computer-architecture/2026-11-07-amdahl-gustafson-speedup-limits/index.md)
>
> 관련 답안: [기출문제 — AI 데이터센터의 저지연·확장 기술과 데이터센터 간 연결(DCI)](../2026-12-21-ai-data-center-low-latency-scaling-dci/index.md) · [기출문제 — GPU와 TPU의 차이, TPU를 선택하는 이유와 효율성](../2026-10-29-gpu-tpu-architecture-and-efficiency/index.md)

끝

---

## 답안 작성 메모

- **먼저 쓸 것**: Ⅱ-나의 분류 표와 Ⅱ-다의 모식도. 모식도는 데이터 1칸, GPU 3칸, all-reduce 1칸,
  갱신 1칸으로 상자 6개라 3분이면 그린다. all-reduce 칸에 "기울기 평균"을 반드시 적는다.
- **개수**: 분류 2×2, 동작 4절차, 장점 4, 고려사항 4개 영역 10가지(2·3·3·2).
- **비교표**: Ⅱ-마의 데이터 병렬·모델 병렬. "푸는 문제"와 "통신 빈도" 행에서 점수가 갈린다.
- **시간이 모자라면 버릴 것**: Ⅲ-나의 `DataParallel`·DDP 표, ⑧ 혼합 정밀도, ⑦ 배치 정규화 순으로
  버린다. ① 연결, ⑥ 학습률, ⑩ 확장 효율은 남긴다. 이 셋이 "GPU를 늘린다고 그만큼 빨라지지 않는다"는
  답안의 논지를 받친다.
- **점수가 갈리는 지점**:
  - 개념을 "GPU 여러 장을 쓴다"로 끝내지 않고 **무엇을 나누고 언제 맞추는지**로 분류하는가
  - 고려사항을 장비 목록으로 쓰지 않고 **배치가 커져서 학습률·배치 정규화를 다시 정해야 한다**는
    학습 설정까지 내려가는가
  - 결론에서 **확장 효율 측정과 연결 구조를 아는 배치**라는 운영 요구로 맺는가
- **용어 함정**: 텐서 병렬은 모델 병렬의 한 갈래(층 안을 나눔)이고 파이프라인 병렬은 다른 갈래(층
  단위로 나눔)다. 문항이 "멀티 GPU"라고만 물었으므로 둘을 길게 풀지 말고 모델 병렬로 묶어 쓴다.
  선형 스케일링 규칙은 항상 성립하는 법칙이 아니다. 원 논문도 학습 초반과 아주 큰 배치에서는
  맞지 않는다고 적는다. 그래서 워밍업이 붙는다.

## 참고 자료

- [PyTorch 2.16 문서, `torch.nn.parallel.DistributedDataParallel`](https://docs.pytorch.org/docs/2.16/generated/torch.nn.parallel.DistributedDataParallel.html) — GPU당 프로세스 하나, 기울기 all-reduce, 입력 분할은 사용자 책임, NCCL 백엔드 권장, `map_location`
- [PyTorch 2.16 문서, Distributed Data Parallel (설계 노트)](https://docs.pytorch.org/docs/2.16/notes/ddp.html) — 시작 시 rank 0의 상태를 전파, 버킷 단위 비동기 all-reduce, 프로세스별 옵티마이저 갱신. v1.4 시점 기준이라고 밝힌 문서다
- [PyTorch 2.16 문서, `torch.nn.DataParallel`](https://docs.pytorch.org/docs/2.16/generated/torch.nn.DataParallel.html) — 배치 차원 분할, 순전파마다 복제, 단일 서버에서도 DDP를 쓰라는 권고
- [PyTorch 2.16 문서, `torch.nn.SyncBatchNorm`](https://docs.pytorch.org/docs/2.16/generated/torch.nn.SyncBatchNorm.html) — 프로세스 사이에 배치 통계를 맞추는 계층
- [TensorFlow 가이드, Distributed training with TensorFlow](https://www.tensorflow.org/guide/distributed_training) — 전략 유형, 동기(all-reduce)·비동기(파라미터 서버) 구분, NCCL 기본 사용, 전역 배치와 학습률 재조정
- [NVIDIA NCCL 2.32.3 문서, Overview of NCCL](https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/overview.html) — 집합 통신 연산 목록, 연결 구조 인지, 지원 연결(PCIe·NVLink·InfiniBand Verbs·IP 소켓)
- [NVIDIA, Train With Mixed Precision](https://docs.nvidia.com/deeplearning/performance/mixed-precision-training/index.html) — FP16·FP32 혼용, 손실 스케일링 (벤더 자료)
- [P. Goyal et al., "Accurate, Large Minibatch SGD: Training ImageNet in 1 Hour", arXiv:1706.02677 (2017-06, v2 2018-04)](https://arxiv.org/abs/1706.02677) — 선형 스케일링 규칙(§2.1), 점진적 워밍업(§2.2), 워커별 배치 정규화 통계(§2.3)
- [A. Sergeev, M. Del Balso, "Horovod: fast and easy distributed deep learning in TensorFlow", arXiv:1802.05799 (2018-02)](https://arxiv.org/abs/1802.05799) — 파라미터 서버 방식의 어려움 2가지, 링 all-reduce, 통신 부담 측정
- [M. Shoeybi et al., "Megatron-LM: Training Multi-Billion Parameter Language Models Using Model Parallelism", arXiv:1909.08053 (2019-09, v4 2020-03)](https://arxiv.org/abs/1909.08053) — 데이터 병렬의 제약(§2.3), 층 내 모델 병렬(§3), 층당 통신 4회
