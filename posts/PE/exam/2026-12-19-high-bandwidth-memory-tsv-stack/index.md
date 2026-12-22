---
title: "기출문제 — 고대역폭 메모리(HBM)의 적층 구조와 세대별 변화"
date: 2026-12-19
categories: [PE]
subcategory: exam
track: exam
exam_kind: short
tags: [정보관리기술사, 기출문제, hbm, tsv, memory, interposer]
description: "DRAM 다이를 TSV로 쌓고 실리콘 인터포저 위에서 프로세서와 1024비트 이상의 넓은 버스로 잇는 고대역폭 메모리(HBM)를 정의·구성요소·세대별 변화·고려사항으로 정리한 단답형 답안."
difficulty: 중급
environment: ["SK hynix, HBM: Memory Solution for Bandwidth-Hungry Processors, Hot Chips 26 (2014-08)", "JEDEC JESD238 HBM3 발표 (2022-01-27)", "JEDEC JESD270-4 HBM4 발표 (2025-04-16)"]
verification: manual-only
verified: true
---

기출문제는 고대역폭 메모리(HBM)가 무엇인지를 묻는 단답형이다. "빠른 메모리"라고만 쓰면 점수가 안 난다.
HBM이 빠른 이유는 핀 하나를 빠르게 돌려서가 아니라 **핀 수를 1024개로 늘리고 핀당 속도는 오히려 낮춘 것**에
있고, 그 넓은 버스를 가능하게 하는 것이 **TSV 적층과 실리콘 인터포저**(칩들을 나란히 얹고 미세 배선으로 잇는 중간 기판)다. 이 인과를 한 줄로 보이는 것이 핵심이다.

> **실행 검증 없음.** 개념 문제이므로 SK hynix의 Hot Chips 26 발표(2014-08)와 JEDEC의 HBM3(2022-01-27)·HBM4(2025-04-16)
> 표준 발표문 근거만으로 정리했다. JEDEC 웹사이트와 Business Wire는 이번에 자동 수집이 막혀, 발표문을 그대로 옮겨 실은
> 매체 사본을 읽었다. 표준 문서 본문(JESD238·JESD270-4)은 JEDEC 회원 다운로드라 읽지 못했다.

---

## Ⅰ. 정의

- **HBM(High Bandwidth Memory)**: 여러 장의 DRAM 다이(회로가 새겨진 칩 한 조각)를 **TSV(실리콘 관통 전극)로 수직 적층**하고, 프로세서와 같은
  **실리콘 인터포저 위에 나란히 실장(2.5D)** 해 **1024비트 이상의 넓은 인터페이스**로 연결하는 JEDEC 표준 메모리다.
- 핀당 속도를 높이는 대신 **입출력 폭을 넓혀** 대역폭을 얻는다. SK hynix 발표는 DDR3의 64개 데이터 핀 대비 HBM을
  1024개 데이터 핀, 핀당 1~2Gbps로 비교한다(Hot Chips 26 발표 5쪽).
- 표준은 JEDEC JESD235(HBM)에서 시작해 JESD238(HBM3), JESD270-4(HBM4)로 이어진다.

## Ⅱ. 구성요소와 세대별 특징

![HBM 2.5D 실장 구조](fig/hbm-2-5d-sip.svg)

> **출처**: [SK hynix, HBM: Memory Solution for Bandwidth-Hungry Processors, Hot Chips 26 (2014-08) 9쪽 HBM Overall Architecture, 10쪽 HBM in 2.5D SiP, 12쪽 HBM Overall specification](https://old.hotchips.org/wp-content/uploads/hc_archives/hc26/HC26-11-day1-epub/HC26.11-3-Technology-epub/HC26.11.310-HBM-Bandwidth-Kim-Hynix-Hot%20Chips%20HBM%202014%20v7.pdf), [JEDEC HBM4 발표 (2025-04-16)](https://www.storagenewsletter.com/2025/04/17/jedec-and-industry-leaders-collaborate-to-release-jesd270-4-hbm4-standard/)

### 가. 구성요소 — 5가지

| 구성요소 | 역할 |
|---|---|
| ① DRAM 코어 다이 | 실제 저장 셀. 1세대는 다이 하나에 채널 2개, 채널당 128개 TSV 입출력(18쪽) |
| ② 베이스(로직) 다이 | 적층 맨 아래. **PHY·TSV·테스트 포트** 세 영역으로 구성(19쪽). 테스트용 직접 접근(DA) 볼과 DFT 로직을 둔다(10쪽) |
| ③ TSV·마이크로범프 | 다이를 관통하는 수직 전극. 와이어 본딩 대신 다이끼리 직접 잇는다(4쪽). 1세대 범프 피치 55µm(13쪽) |
| ④ 실리콘 인터포저 | 프로세서 PHY와 HBM 베이스 다이 사이의 1024개 배선을 깐다. 메모리 스택은 3D, 전체 패키지는 2.5D(10쪽) |
| ⑤ 메모리 컨트롤러·PHY(프로세서 쪽) | 채널·의사 채널(pseudo channel) 단위로 명령을 낸다. 행·열 명령을 다른 핀으로 받는 **이중 명령(Dual CMD)** 인터페이스(15쪽) |

### 나. 세대별 변화 — 핀당 속도 × 폭 = 대역폭

| 구분 | 1세대 HBM | HBM3 | HBM4 |
|---|---|---|---|
| 근거 | SK hynix 발표(2014) | JEDEC 발표(2022-01-27) | JEDEC 발표(2025-04-16) |
| 핀당 속도 | 1Gbps | 최대 6.4Gb/s | 최대 8Gb/s |
| 인터페이스 폭 | 1024비트(128 × 8채널) | 1024비트(아래 역산) | 2048비트 |
| 스택당 대역폭 | 128GB/s | 819GB/s | 최대 2TB/s |
| 독립 채널 | 8 | 16(채널당 의사 채널 2) | 32(채널당 의사 채널 2) |
| 적층 높이 | 4단 | 4·8·12단(16단 확장 예정) | 4·8·12·16단 |
| 최대 용량 | 1GB(2Gb 다이 4단) | 64GB(32Gb 16단) | 64GB(32Gb 16단) |
| 신뢰성 기능 | — | 온다이 심볼 ECC, 실시간 오류 보고 | DRFM(로우해머 완화) |

대역폭은 **핀당 속도 × 폭 ÷ 8**로 맞아떨어진다. 1Gbps × 1024 ÷ 8 = 128GB/s, 8Gb/s × 2048 ÷ 8 = 2,048GB/s다.
HBM3 발표문은 폭을 따로 적지 않았지만 819GB/s ÷ 6.4Gb/s × 8 = 1,023.75로, 1024비트(6.4 × 1024 ÷ 8 = 819.2)에서 나온 값이다.
HBM3까지 폭을 1024비트로 묶어 둔 채 핀 속도로 올라왔고, **HBM4에서 처음으로 폭을 두 배로 넓혔다.**

## Ⅲ. 활용/고려사항

1. **활용처는 대역폭이 병목인 곳이다.** AI 학습·추론 가속기, HPC, 고성능 그래픽, 서버(HBM4 발표문). 연산 강도가 낮은
   작업일수록 메모리 대역폭이 성능 상한을 정한다
2. **핀당 전력이 낮다.** 핀 속도를 낮추고 종단 저항을 없애 I/O 전력 효율(mW/Gbps/pin)이 GDDR5보다 42% 낮다고 제조사는
   발표했다(8쪽). 같은 대역폭을 더 적은 전력으로 내는 대신, **적층된 다이가 열을 위로 빼기 어렵다** — 열 설계가 따라와야 한다(21쪽)
3. **확장 방식이 다르다.** DIMM처럼 슬롯에 꽂아 늘리는 메모리가 아니다. 프로세서와 한 패키지에 실장하므로 **용량이 출고 시점에
   고정**되고, 스택 수와 적층 높이가 곧 최대 용량이다
4. **접근 단위가 크다.** 1세대 기준 접근 단위가 256바이트로 GDDR5(32바이트)보다 커서(14쪽), 연속 접근에 유리하고
   흩어진 작은 접근에는 대역폭을 다 쓰지 못한다
5. **호환성과 맞춤화.** HBM4는 HBM3 컨트롤러와의 하위 호환을 두어 한 컨트롤러가 둘을 지원할 수 있다(HBM4 발표문).
   베이스 다이에 호스트 인터페이스·오류 처리 같은 로직을 넣는 **맞춤화**는 2014년 발표부터 향후 방향으로 제시됐다(20쪽)

> 개념 정리: [고대역폭 메모리(HBM) — TSV 적층, 베이스 다이, 채널·의사 채널 구조와 세대별 대역폭](../../computer-architecture/2026-12-19-hbm-tsv-base-die-channel-bandwidth/index.md)

끝

## 답안 작성 메모

- **먼저 쓸 것**: 정의 한 줄과 2.5D 구조도. 구조도에 **TSV·베이스 다이·인터포저** 세 단어가 보이면 구성요소 절반은 끝난다.
- **점수가 갈리는 지점**: "넓은 폭 × 낮은 핀 속도"라는 설계 선택. 대역폭 = 핀 속도 × 폭 ÷ 8 계산을 한 줄 넣으면 숫자를 외운 것이 아니라 이해한 것으로 보인다.
- **시간이 모자라면**: 세대표를 1세대·HBM3·HBM4의 핀 속도·폭·대역폭 세 줄로 줄이고, 고려사항은 ①②③만 쓴다.
- **쓰지 않은 것**: HBM2·HBM2E·HBM3E의 세부 수치는 JEDEC 발표문 원문을 이번에 읽지 못해 뺐다. 2세대 계획치(핀당 2Gbps, 스택당 256GB/s, 4·8단)는 SK hynix 발표 12쪽에 있으나 JEDEC 원문과 대조하지 못해 표에 넣지 않았다. 제조사별 제품 출시 일정, 시장 점유율 수치도 근거가 1차가 아니라 넣지 않았다.
- **개수 정리**: 구성요소 5, 세대 비교 항목 8, 고려사항 5.

## 참고 자료

- [SK hynix, Joonyoung Kim·Younsu Kim, "HBM: Memory Solution for Bandwidth-Hungry Processors", Hot Chips 26 (2014-08)](https://old.hotchips.org/wp-content/uploads/hc_archives/hc26/HC26-11-day1-epub/HC26.11-3-Technology-epub/HC26.11.310-HBM-Bandwidth-Kim-Hynix-Hot%20Chips%20HBM%202014%20v7.pdf) — 1세대 구조, 베이스 다이 구성, DDR3·GDDR5 비교
- [JEDEC, "JEDEC Publishes HBM3 Update to High Bandwidth Memory (HBM) Standard" (2022-01-27), Design & Reuse 전재](https://design-reuse.com/news/news51330.html) — HBM3(JESD238) 핀 속도·채널·적층·ECC
- [JEDEC, "JEDEC and Industry Leaders Collaborate to Release JESD270-4 HBM4 Standard" (2025-04-16), StorageNewsletter 전재](https://www.storagenewsletter.com/2025/04/17/jedec-and-industry-leaders-collaborate-to-release-jesd270-4-hbm4-standard/) — HBM4 폭·대역폭·채널·적층·전압·DRFM
- [JEDEC JESD270-4 표준 문서 페이지](https://www.jedec.org/standards-documents/docs/jesd270-4) — 표준 원문(회원 다운로드)
