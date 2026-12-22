---
title: "Snowflake ID — 서버끼리 묻지 않고 시간순 64비트 번호를 만드는 방법"
date: 2026-12-08
categories: [Architecture]
subcategory: datastructure
track: general
tags: [id-generation, snowflake, distributed, primary-key]
description: "Twitter snowflake-2010의 IdWorker.nextId를 파이썬으로 옮겨 가짜 시계로 돌렸다. 1ms에 4,096개를 넘기면 다음 ms를 기다리고, 시계가 5ms 거꾸로 가면 발급을 거부하며, 작업자 번호가 겹치면 100개 중 100개가 같은 ID였다. 한산할 때는 순번이 늘 0이라 ID % 8 샤딩이 한 샤드에 1,000건을 모두 몰았다."
difficulty: 중급
feature: distributed-id-generation
environment: ["Python 3.13.5", "twitter-archive/snowflake 태그 snowflake-2010 (IdWorker.scala)"]
verification: executed
verified: true
topic_id: gen-060
---

## 들어가며

이번 글에서는 여러 서버가 서로 묻지 않고도 겹치지 않는 시간순 번호를 만드는 Snowflake ID를 다룬다.

다음 상황을 가정해 보자. 주문 테이블의 쓰기를 DB 여러 대로 나누기로 했는데, 그동안 `AUTO_INCREMENT`가 주던 주문
번호가 DB마다 1부터 따로 올라가 서로 겹친다. 흔히 처음 고르는 방법은 번호만 내주는 DB나 서버를 하나 두고 모든 서버가 거기서 받아 오는 것이다.
그러면 INSERT 한 건마다 네트워크 왕복이 한 번 붙고, 그 서버가 멈추면 쓰기 전체가 멈춘다. UUID로 바꾸면 조정은
필요 없지만 키가 16바이트가 되고, v4는 순서도 없다. Twitter가 2010년에 공개한 Snowflake는 이 사이를 겨냥했다.
각 서버가 **조정 없이**, **대략 시간 순서인** **64비트** 정수를 스스로 만든다.

## 개념

Snowflake 저장소 README가 내건 요구는 조정 없음, 대략적인 시간 순서, 정수로 바로 정렬 가능, 64비트 크기,
그리고 프로세스당 초당 1만 개 이상이다. 동기도 적혀 있다. MySQL에서 Cassandra로 옮기면서 번호를 만드는
새 방법이 필요했다는 것이다.

해법은 64비트 정수를 칸으로 나누는 것이다. 맨 위에 **밀리초 시각**, 그 아래 **기계 번호**, 맨 아래 **같은 밀리초
안의 순번**을 둔다. 시각이 맨 위에 있으니 정수 크기 순서가 대략 발급 시각 순서가 된다. README는 이 순서를
"k-정렬"이라 부르고, 1초 안의 범위를 약속한다고 적는다.

| | Snowflake | UUID v7 (RFC 9562) | 중앙 번호 서버 |
|---|---|---|---|
| 크기 | 8바이트 정수 | 16바이트 | 정수 |
| 조정 | 기계 번호만 미리 배정 | 없음 | 매 발급 |
| 시간 순서 | ms 단위, 서버 간 시계 차만큼 흔들림 | ms 단위 + 난수 | 완전한 순서 |

## 구조

![Twitter IdWorker와 Discord 문서의 64비트 칸 배치](fig/snowflake-bit-layout.svg)

> **출처**: [twitter-archive/snowflake (snowflake-2010) — IdWorker.scala](https://github.com/twitter-archive/snowflake/blob/snowflake-2010/src/main/scala/com/twitter/service/snowflake/IdWorker.scala) (비트 폭·시프트·twepoch), [README.mkd Solution 절](https://github.com/twitter-archive/snowflake/blob/snowflake-2010/README.mkd), [Discord Developer Docs — Reference: Snowflakes](https://docs.discord.com/developers/reference)

README는 기계 번호를 10비트 하나로 설명하지만, 코드는 이를 데이터센터 5비트와 작업자 5비트로 나눈다.
Discord는 Twitter 형식을 쓴다고 밝히면서 시각 칸을 **42비트(63~22번 비트)** 로 적는다. 칸 경계는 같고,
Twitter 코드가 부호 비트를 0으로 남겨 둔 자리까지 시각 칸에 넣어 센 차이다.

## 동작 원리

`nextId`의 분기는 세 갈래다(IdWorker.scala).

1. **시계가 마지막 발급 시각보다 뒤로 갔으면** `InvalidSystemClock` 예외를 던진다. 기다리지 않는다.
2. **마지막 발급과 같은 ms면** 순번을 1 올리고 12비트로 자른다. 0으로 돌아오면(4,096개 소진)
   `tilNextMillis`가 시계를 계속 읽으며 다음 ms가 될 때까지 돈다.
3. **새 ms면** 순번을 0으로 되돌린다.

그 다음 `(시각 − twepoch) << 22 | DC << 17 | 작업자 << 12 | 순번`으로 합친다. 셋째 갈래가 실무에서 의외의
결과를 낸다. 한 ms에 하나씩만 발급하면 순번이 **늘 0**이다.

## 실습 예제

전체 소스: [`code/`](code/) · 실행 기록: [`code/output.txt`](code/output.txt)

`nextId`·`tilNextMillis`를 줄 단위로 옮기고, 시계만 가짜로 바꿨다. 가짜 시계는 정해 둔 횟수만큼 읽어야 1ms가 흐른다.

```text
[1] 비트 배치 — 데이터센터 3, 작업자 7, 같은 ms 의 두 번째 ID
    ID (10진) 2130240970552668161
    부호|시각 41비트|DC 5|작업자 5|순번 12
    0|00111011001000000100010111000000100111111|00011|00111|000000000001
    쪼개기 {'timestamp': 1796724000000, 'datacenter': 3, 'worker': 7, 'sequence': 1}

[2] 시각 칸이 다 차는 때 (부호 있는 64비트 정수 안에 머무는 한계)
    2^41 ms = 2,199,023,255,552 ms ≈ 69.7년
    Twitter 기준 시각 2010-11-04 01:42:54.657 UTC → 끝 2080-07-10 17:30:30.209 UTC
```

README의 "69년"이 이 계산이다. Discord처럼 부호 비트 자리까지 시각으로 쓰면 2^42 ms를 담을 수 있지만,
부호 있는 64비트 정수(`BIGINT`, 자바 `long`)에 넣는 한 2084년에 음수가 된다.

```text
[3] 1ms 안에 5,000개 요청
    2026-12-08 10:00:00.000 UTC  4096개
    2026-12-08 10:00:00.001 UTC  904개
    4,097번째 요청 하나가 시계를 읽은 횟수(다음 ms 를 기다림): 1,001 — 가짜 시계는 1,000번 읽으면 1ms 흐른다
    모두 서로 다름 True, 오름차순 True

[4] 시계가 5ms 거꾸로 가면
    InvalidSystemClock: Clock moved backwards.  Refusing to generate id for 5 milliseconds

[5] 두 서버가 같은 (DC, 작업자) 번호를 쓰면
    각 100개 발급, 겹친 ID 100개
```

4,097번째 요청은 다음 ms가 올 때까지 시계를 1,001번 읽으며 기다렸다. 실제 시계라면 그동안 CPU 하나가 바쁘게
돈다. [5]는 같은 시각·같은 번호에서 순번이 0부터 똑같이 올라가므로 **한 개도 빠짐없이** 겹쳤다.

```text
[6] 서버 B 시계가 3ms 늦을 때 — 실제 1ms 마다 A·B 가 하나씩, 20ms 동안 40개
    ID 로 정렬했을 때 순서가 뒤집힌 쌍 57개 / 전체 780쌍
    ID 순서상 가장 많이 앞당겨진 거리 3칸, 뒤집힌 쌍의 ID 속 시각 차 최대 3ms
```

ID 순서는 서버 간 시계 차(3ms)만큼만 흔들렸다. README가 "대략 시간 순서"라고만 약속하는 이유다.

## 실무에서 주의할 점

**① 한산할 때 ID의 아랫자리는 늘 0이다.**

```text
[7] ID % 8 로 샤드를 고르면
    한산할 때(같은 ms 에 1개) 샤드별 건수 [1000, 0, 0, 0, 0, 0, 0, 0]
    붐빌 때(같은 ms 에 4개)  샤드별 건수 [250, 250, 250, 250, 0, 0, 0, 0]
```

샤드(shard, 데이터를 나눠 담는 DB 하나하나)를 ID로 고르는 경우다. 새 ms마다 순번이 0으로 돌아가므로, 2의 거듭제곱으로 나눈 나머지는 아래 12비트 안에서 순번만 본다.
한산하면 1,000건이 모두 0번 샤드로 갔고, 붐벼도 순번이 0~3까지만 올라가 절반이 비었다. 샤드 키로 쓰려면
해시를 한 번 거치거나 시각 칸을 쓴다.

**② 시계가 뒤로 가면 그 서버는 발급을 멈춘다.** NTP가 시계를 되돌리면 원본 코드는 예외를 던지고, 시계가 마지막
발급 시각을 지날 때까지 거부한다. README도 NTP로 시계를 맞추라고만 적는다. 시간 동기 설정이 시계를 한 번에 크게 되돌리는지 점검하고,
거부 건수를 지표로 남겨 어느 서버가 멈췄는지 바로 보이게 한다.

**③ 작업자 번호 배정이 유일한 조정이다.** 번호가 겹치면 [5]처럼 그대로 같은 ID가 나온다. 컨테이너가 자동으로
늘어나는 환경이면 번호를 설정 파일에 고정하지 말고, 띄울 때 배정받고 반납하는 절차를 둔다.

**④ 2^53을 넘는 정수는 실수로 읽히면 끝자리가 바뀐다.**

```text
[8] 2^53 을 넘는 ID 를 배정밀도 실수로 읽으면
    순번 0: 원래 2130240970556436480 → float 왕복 2130240970556436480 (차이 0)
    순번 5: 원래 2130240970556436485 → float 왕복 2130240970556436480 (차이 -5)
```

배정밀도 실수의 가수(유효 숫자를 담는 칸)는 53비트라 이 크기의 정수는 끝자리가 반올림된다. 순번 0인 ID는 아랫자리가 0이라
**우연히 맞고**, 붐빌 때 만든 ID만 깨진다. 개발 환경처럼 한산한 곳에서는 드러나지 않는다는 뜻이다. Discord가 HTTP
API에서 스노플레이크를 늘 문자열로 돌려준다고 적는 이유가 이것이다.

## 정리

- Snowflake는 64비트 정수를 시각 41·기계 10·순번 12비트로 나눠, 조정 없이 대략 시간 순서인 ID를 만든다.
- 같은 ms에 4,096개를 넘기면 다음 ms를 기다리고, 시계가 뒤로 가면 예외로 거부한다.
- 작업자 번호가 겹치면 ID가 그대로 겹친다. 서버 간 시계 차만큼 순서가 흔들린다.
- 한산할 때 순번이 늘 0이라 `ID % 2^k` 샤딩이 쏠리고, 실수 변환 오류도 붐빌 때만 드러난다.

## 참고 자료

- [twitter-archive/snowflake — README.mkd (snowflake-2010)](https://github.com/twitter-archive/snowflake/blob/snowflake-2010/README.mkd) — 요구사항, k-정렬, 비트 배치, NTP와 시계 역행
- [twitter-archive/snowflake — IdWorker.scala (snowflake-2010)](https://github.com/twitter-archive/snowflake/blob/snowflake-2010/src/main/scala/com/twitter/service/snowflake/IdWorker.scala) — `twepoch`, 비트 폭·시프트, `nextId`, `tilNextMillis`
- [Discord Developer Docs — Reference: Snowflakes](https://docs.discord.com/developers/reference) — 42비트 시각 표기, 2015 기준 시각, HTTP API에서 문자열로 주는 이유
- [RFC 9562 — UUID Version 7](https://www.rfc-editor.org/rfc/rfc9562.html#section-5.7) — 비교 대상인 시간순 UUID
- [Python Tutorial — Floating-Point Arithmetic: Representation Error](https://docs.python.org/3/tutorial/floatingpoint.html#representation-error) — 배정밀도 실수의 53비트 정밀도
- 같은 저장소: [UUID v4와 v7을 기본키로 넣으면](../../../Database/sql-basics/2026-11-06-uuid-v4-v7-primary-key-btree/index.md)
