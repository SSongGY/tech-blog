---
title: "TCP 재전송 타임아웃(RTO) — 응답이 없을 때 얼마나 기다렸다 다시 보낼지 정하는 방법"
date: 2026-12-14
categories: [Backend]
subcategory: network
track: general
tags: [tcp, rto, timeout, rfc6298]
description: "RFC 6298의 SRTT·RTTVAR 갱신식을 Python 3.13.5로 옮겨 RTT 표본 5,000개에 돌렸다. 1초 하한을 끄면 헛 재전송이 168건으로 고정 0.2초(74건)보다 많았고, 하한을 켜면 1건이었다. RTT가 1.5초로 뛸 때 백오프한 RTO를 유지하지 않으면 200개 세그먼트가 전부 재전송됐다."
difficulty: 중급
environment: ["Python 3.13.5", "RFC 6298 (2011-06)", "RFC 793 (1981-09)"]
verification: executed
verified: true
topic_id: gen-065
---

## 들어가며

이번 글에서는 TCP가 보낸 데이터의 확인 응답(ACK)을 받지 못했을 때 얼마나 기다렸다가 다시 보낼지를 어떻게 계산하는지 다룬다.

다음 상황을 가정해 보자. 사내 서비스끼리 주고받는 요청의 지연 그래프를 보니, 가끔 정확히 1초, 3초, 7초 늦게 끝나는 요청이 있다.
애플리케이션 타임아웃을 그런 값으로 둔 적이 없으니 보통은 상대 서버나 GC를 의심하고 로그를 뒤진다.
그런데 이 숫자들은 TCP가 ACK를 못 받았을 때 기다리는 시간 1초, 그 두 배인 2초, 다시 두 배인 4초를 차례로 더한 값이다.
이 기다리는 시간을 **재전송 타임아웃(RTO)** 이라 하고, 그 값은 왕복 시간 측정치 두 개로 계산된다.

## 개념

보낸 세그먼트(TCP가 데이터를 나눠 보내는 단위)의 ACK가 RTO 안에 오지 않으면 TCP는 손실로 보고 다시 보낸다. RTO가 짧으면 늦게 온 ACK를 손실로 착각해 **헛 재전송**을 하고,
길면 진짜 손실을 늦게 알아챈다. 왕복 시간(RTT)은 경로와 혼잡에 따라 바뀌므로 고정값으로는 둘을 같이 맞출 수 없다.

RFC 793의 예시 절차(3.7절)는 평활한 RTT에 상수를 곱했다. `RTO = min(UBOUND, max(LBOUND, BETA × SRTT))`이고 BETA의 예시는 1.3~2.0이다.
RFC 6298은 Jacobson의 방식을 표준으로 정한 문서로, 평균뿐 아니라 **평균에서 벗어나는 정도**를 따로 추적한다.

- **SRTT** — RTT의 지수 이동 평균
- **RTTVAR** — `|SRTT − 표본|`의 지수 이동 평균. 표준편차 대신 쓰는 편차 추정치다

## 구조

![RTT 표본이 RTTVAR, SRTT, RTO 순으로 반영되고 타이머가 만료되면 RTO를 두 배로 늘리는 흐름](fig/rto-update-flow.svg)

> **출처**: [RFC 6298 §2 The Basic Algorithm](https://www.rfc-editor.org/rfc/rfc6298.html#section-2), [§3 Taking RTT Samples](https://www.rfc-editor.org/rfc/rfc6298.html#section-3), [§5 Managing the RTO Timer](https://www.rfc-editor.org/rfc/rfc6298.html#section-5)

## 동작 원리

표본 R′이 들어오면 **RTTVAR를 먼저, 갱신 전 SRTT로** 계산한다. 순서를 바꾸면 방금 표본이 섞인 평균과 비교하게 되어 편차가 작게 잡힌다.

```python
# (2.3) alpha = 1/8, beta = 1/4, K = 4
self.rttvar = (1 - self.BETA) * self.rttvar + self.BETA * abs(self.srtt - sample)
self.srtt = (1 - self.ALPHA) * self.srtt + self.ALPHA * sample
rto = self.srtt + max(self.granularity, self.K * self.rttvar)
```

여기에 규칙 세 개가 더 붙는다.

- **1초 하한** — 계산값이 1초보다 작으면 1초로 올린다. RFC의 기본 알고리즘 절(2.4)은 이를 SHOULD로 적고, 헛 재전송을 피하려는 보수적 선택이라고 설명한다.
- **Karn 알고리즘** — 재전송한 세그먼트에서는 RTT 표본을 뽑지 않는다(3절). ACK가 원래 전송에 대한 것인지 재전송에 대한 것인지 알 수 없기 때문이다. 타임스탬프 옵션을 쓰면 구분되므로 예외다.
- **지수 백오프** — 타이머가 만료되면 `RTO ← RTO × 2`(5.5). 이 값은 다음 유효 표본이 RTO를 다시 계산할 때까지 남는다.

## 실습 예제

전체 소스: [`code/`](code/) · 실행 기록: [`code/output.txt`](code/output.txt)

소켓은 열지 않았다. RTT 표본열을 시드 고정 난수로 만들고, 표본이 그 시점의 RTO보다 길면 헛 재전송으로 셌다.

**RTT가 일정하면 RTTVAR는 0으로 간다.** RTT를 0.100초로 고정하고 하한을 껐다.

```text
[1] RTT 가 0.100초로 일정할 때 — SRTT, RTTVAR, 하한을 끈 RTO
      표본    SRTT   RTTVAR  4*RTTVAR  RTO(G=1ms)  RTO(G=100ms)    RTO(1초 하한)
       1   0.100  0.05000   0.20000      0.3000        0.3000        1.0000
       5   0.100  0.01582   0.06328      0.1633        0.2000        1.0000
      10   0.100  0.00375   0.01502      0.1150        0.2000        1.0000
      20   0.100  0.00021   0.00085      0.1010        0.2000        1.0000
```

RTTVAR는 표본마다 3/4배가 되어 20번째에는 RTO가 0.101초, 즉 RTT에 시계 눈금 1ms만 얹은 값이 됐다. 지연이 고를수록 여유가 사라진다.
`max(G, K·RTTVAR)`의 G는 편차 항이 0이 되는 것만 막는다.

**지터(왕복 시간의 흔들림)가 있는 표본 5,000개에 방식 일곱 가지를 돌렸다.** 중앙값 0.100초, p99 0.257초, 최대 1.090초이고 손실은 없다.

```text
    방식                             헛 재전송 세그먼트   재전송 횟수    평균 RTO    중앙 RTO
    고정 0.2초                                    74          90     0.204     0.200
    고정 1초                                       1           1     1.000     1.000
    RFC 793 (BETA=2, 하한 없음)                    66          81     0.210     0.206
    RFC 6298 (하한 없음)                          168         190     0.189     0.181
    RFC 6298 (하한 0.2초)                         68          83     0.211     0.200
    RFC 6298 (하한 1초)                            1           1     1.000     1.000
```

예상과 달랐던 것은 넷째 줄이다. 편차까지 추적하는 RFC 6298이 하한을 끄자 헛 재전송 168건으로, SRTT의 두 배만 쓰는 RFC 793 방식(66건)이나
고정 0.2초(74건)보다 많았다. 평소 지터가 작으면 `4·RTTVAR`가 SRTT보다 작아져 RTO 중앙값이 0.181초까지 내려가고,
드물게 오는 3~8배 지연 급증은 어느 방식도 미리 반영하지 못한다. 하한 1초를 켜면 최대 표본 1.090초 하나만 걸렸다. 그 대신 진짜 손실도 1초 뒤에야 알아챈다.

**RTT가 0.1초에서 1.5초로 뛰는 경우**가 Karn 알고리즘과 백오프 유지가 필요한 이유를 보여 준다.

```text
[3] RTT 가 0.1초(20개)에서 1.5초(200개)로 뛸 때 — RFC 6298, 하한 1초
    타이머 관리                             헛 재전송 세그먼트   재전송 횟수   마지막 SRTT
    Karn + 백오프 유지 (RFC 6298)                        1           1      1.500
    Karn, 백오프는 버림                                 200         200      0.100
    Karn 없음 (마지막 재전송부터 측정)                        200         200      0.500
```

RFC대로 하면 첫 세그먼트만 헛 재전송되고, 2초로 늘어난 RTO 덕분에 다음 세그먼트가 유효 표본 1.5초를 준다.
백오프한 값을 버리면 RTO가 1초로 돌아가 매번 만료되고, 표본은 전부 버려지므로 SRTT가 0.100에서 움직이지 않는다.
재전송 시각부터 재면 표본이 0.5초 안팎으로 잡혀 SRTT가 0.5초에 머문다. 두 경우 모두 200개가 전부 재전송됐다.

## 실무에서 주의할 점

**① 지연 그래프의 1·3·7·15초 봉우리는 재전송 백오프다.** ACK가 계속 오지 않을 때 첫 전송부터의 누적 대기는 1, 3, 7, 15, 31, 63초였다([4]).
상한 60초를 두면 일곱 번째부터 60초씩 더해진다. 애플리케이션 타임아웃을 이 값 바로 아래에 두면 재전송 한 번을 기다리지 못하고 끊는다.

**② 연결 직후에는 표본이 없다.** 첫 측정 전 RTO는 1초다(2.1). SYN이나 그 ACK가 재전송됐다면 데이터 전송을 시작할 때 3초로 다시 잡는다(5.7).
연결을 매번 새로 맺는 클라이언트는 측정된 RTT가 아무리 짧아도 이 초기값을 쓴다.

**③ RTT가 급증한 뒤에는 RTO가 한동안 크다.** 위 실험에서 RTT가 1.5초로 뛴 뒤 여섯 번째 세그먼트의 RTO는 3.701초였다([3-1]).
SRTT와 R′의 차이가 RTTVAR에 들어가 4배로 반영되기 때문이다. 이 구간에서 진짜 손실이 나면 복구가 그만큼 늦다.

**④ 하한은 구현마다 다를 수 있다.** 1초 올림은 SHOULD이고, RFC도 더 작은 하한이 괜찮다는 연구가 나올 수 있다고 적는다.
운영 중인 커널의 실제 하한은 그 커널 문서에서 확인한다. 이 글의 수치는 RFC 규칙을 옮긴 모의 계산이지 특정 커널의 동작이 아니다.

**⑤ 이 실험은 빠른 재전송을 넣지 않았다.** 실제 TCP는 중복 ACK 세 개로 손실을 먼저 알아채는 경로(RFC 5681의 빠른 재전송)가 따로 있고 RTO는 그것이 안 될 때 쓰인다.
요청 하나가 세그먼트 한두 개로 끝나는 짧은 RPC는 중복 ACK가 생기지 않아 RTO에 기대는 비중이 크다.

## 정리

- RTO는 `SRTT + max(G, 4·RTTVAR)`이고, 표본마다 RTTVAR를 먼저 갱신한 뒤 SRTT를 갱신한다.
- 지연이 고르면 RTTVAR가 줄어 RTO가 SRTT에 붙는다. 하한을 끈 계산에서는 헛 재전송이 고정 0.2초보다 많았다.
- 재전송한 세그먼트의 표본은 버리고, 두 배로 늘린 RTO는 다음 유효 표본까지 유지한다. 둘 중 하나만 빠져도 RTT 급증 뒤 전 세그먼트가 재전송됐다.
- 1·3·7·15초 지연은 1초 하한과 지수 백오프의 누적이다.

## 참고 자료

- [RFC 6298 — Computing TCP's Retransmission Timer (2011-06)](https://www.rfc-editor.org/rfc/rfc6298.html) — 2절 계산 규칙, 3절 Karn 알고리즘, 5절 타이머 관리, 부록 A 초기 RTO 1초의 근거
- [RFC 793 — Transmission Control Protocol §3.7 Data Communication (1981-09)](https://www.rfc-editor.org/rfc/rfc793.html) — 재전송 타임아웃 예시 절차(ALPHA·BETA·UBOUND·LBOUND)
- [RFC 1122 — Requirements for Internet Hosts §4.2.3.1](https://www.rfc-editor.org/rfc/rfc1122.html) — RFC 6298이 SHOULD에서 MUST로 올린 요구 사항의 원문
- [RFC 5681 — TCP Congestion Control §3.2 Fast Retransmit/Fast Recovery](https://www.rfc-editor.org/rfc/rfc5681.html#section-3.2) — 중복 ACK 세 개로 시작하는 빠른 재전송
- 같은 저장소: [φ 누적 장애 감지기](../../monitoring/2026-12-14-phi-accrual-failure-detector/index.md), [EWMA의 α](../../monitoring/2026-11-19-ewma-alpha-response-noise/index.md), [재시도 백오프와 지터](../../2026-10-06-retry-backoff-jitter/index.md)
