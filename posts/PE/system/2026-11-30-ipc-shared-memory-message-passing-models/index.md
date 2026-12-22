---
title: "프로세스 간 통신(IPC) — 파이프·메시지 큐·공유 메모리 비교"
date: 2026-11-30
categories: [PE]
subcategory: system
track: pe
tags: [정보관리기술사, system, ipc, shared-memory, message-queue, 개념정리]
description: "IPC 두 모델을 데이터 경로와 동기화 책임의 위치로 가르고, 파이프의 PIPE_BUF 원자성 4가지 경우와 메시지 큐·공유 메모리·이름 있는 세마포어의 커널 지속성을 POSIX.1-2024와 Linux man-pages 6.19 근거로 정리한다."
difficulty: 중급
environment: ["IEEE Std 1003.1-2024 (POSIX.1-2024, Issue 8)", "Linux man-pages 6.19"]
verification: manual-only
verified: true
topic_id: pe-313
---

## 들어가며

이번 글에서는 프로세스끼리 데이터를 주고받는 파이프·메시지 큐·공유 메모리를 데이터가 가는 길과
순서를 맞추는 주체로 나눠 비교한다.

다음 상황을 가정해 보자. 워커 프로세스 여러 개가 파이프 하나로 로그를 보내고, 수집 프로세스가 이를
읽어 파일에 쓴다. 평소에는 멀쩡하다가 긴 로그가 몰린 날에만 두 워커의 레코드가 한 줄에 섞여 남는다.
담당자는 수집 프로그램의 해석 코드를 의심해 깨진 줄을 버리는 예외 처리를 늘리지만, 섞임은 읽는 쪽이
아니라 **한 번에 쓰는 크기가 파이프의 보장 범위를 넘을 때** 생긴다. 시험에서는 IPC 기법 3가지를 쓰게
한 뒤 동기화를 누가 맡는지까지 묻는다.

> 실행 검증 없음 — 표준 문서와 공식 매뉴얼을 근거로 정리한 개념 글이다. 시스템 호출의 규격은
> IEEE Std 1003.1-2024(POSIX.1-2024)에서, Linux 구현의 기본값과 한도는 Linux man-pages 6.19에서
> 확인했다. 기법 간 성능 수치는 근거를 찾지 못해 쓰지 않았다.

## 정의

**프로세스 간 통신(IPC)은 독립된 주소 공간을 가진 프로세스들이 커널이 제공하는 객체를 통해
데이터를 주고받고 그 순서를 맞추는 메커니즘이다.**

교재(Silberschatz 10판 3장)는 IPC를 협력 프로세스들이 데이터를 교환하게 하는 메커니즘으로
정의하고, 그 방식을 **공유 메모리**와 **메시지 전달** 두 모델로 나눈다. 이 글의 정의는 여기에
"순서를 맞춘다"를 더했다. 아래에서 보듯 두 모델의 차이가 바로 그 부분에 있기 때문이다.

## 등장 배경

운영체제는 프로세스마다 주소 공간을 따로 준다. 한 프로세스의 잘못된 쓰기가 다른 프로세스를
망가뜨리지 못하게 하는 보호 장치다. 그런데 셸 파이프라인이나 마스터–워커 서버처럼 일을 여러
프로세스로 나누면, 이 격리를 유지한 채 데이터를 건널 길이 필요하다. 파일을 매개로 쓰면 되지만,
상대가 언제 썼는지 알 길이 없어 읽는 쪽이 반복해서 확인해야 한다.

그래서 커널이 두 가지 길을 연다. 하나는 커널이 버퍼를 쥐고 **매 송수신에 끼어드는 길**이고,
다른 하나는 같은 물리 메모리를 양쪽 주소 공간에 **매핑만 해 주고 빠지는 길**이다. 앞쪽은 커널이
순서를 맞춰 주는 대신 매번 시스템 호출을 거치고, 뒤쪽은 시스템 호출 없이 읽고 쓰는 대신 순서를
응용이 맞춰야 한다. 이 맞교환이 두 모델이 함께 남아 있는 이유다.

## 구성요소 / 절차

### 가. 두 모델 — 2가지

| 비교 항목 | 메시지 전달 | 공유 메모리 |
|---|---|---|
| 데이터 경로 | 송신 → 커널 버퍼 → 수신 | 양쪽에 매핑된 같은 영역 |
| 커널의 개입 | 매 송수신마다 | 생성·매핑할 때만 |
| 순서를 맞추는 주체 | 커널 (빈·찬 상태에서 블록) | 응용 (세마포어·뮤텍스를 직접 둔다) |
| 대표 기법 | 파이프·FIFO, 메시지 큐 | POSIX `shm_open` + `mmap`, System V `shmget` |

shm_overview(7)는 공유 메모리 객체에 대한 접근을 **프로세스가 스스로 동기화해야 하며**, 그 수단으로
POSIX 세마포어를 든다. 커널은 영역을 만들어 줄 뿐 누가 언제 쓰는지 보지 않는다.

### 나. 파이프의 원자성 — `PIPE_BUF` 4가지 경우

메시지 전달 모델도 동기화가 완전하지는 않다. 파이프는 **메시지 경계가 없는 바이트 스트림**이라
(pipe(7)), 여러 생산자가 한 파이프에 쓰면 레코드가 섞일 수 있다. 어디까지 안 섞이는지를 정하는
값이 `PIPE_BUF`다. POSIX는 `PIPE_BUF` 바이트 이하의 쓰기가 다른 쓰기와 섞이지 않는다고 보장하고,
그보다 큰 쓰기는 임의 경계에서 섞일 수 있다고 정한다. 최소값은 512이고 Linux는 4096이다.

| 경우 | 쓰는 양 n | 동작 (pipe(7)) |
|---|---|---|
| ① 블로킹 | n ≤ `PIPE_BUF` | n바이트 전부 원자적으로 쓴다. 자리가 없으면 날 때까지 블록 |
| ② 논블로킹 | n ≤ `PIPE_BUF` | 자리가 있으면 전부 쓰고, 없으면 하나도 안 쓰고 `EAGAIN` |
| ③ 블로킹 | n > `PIPE_BUF` | 원자적이지 않다. 다른 쓰기와 섞일 수 있고 전부 쓸 때까지 블록 |
| ④ 논블로킹 | n > `PIPE_BUF` | 파이프가 차 있으면 `EAGAIN`, 아니면 1~n바이트 부분 쓰기, 섞일 수 있다 |

원자성(쓴 내용이 다른 쓰기와 섞이지 않고 한 덩어리로 들어가는 성질)은 **요청한 양**으로 판단한다. POSIX `write`의 근거 절은 n이 `PIPE_BUF`보다 크면 부분 쓰기로
반환값이 작게 나와도 원자성이 보장되지 않는다고 적는다. 메시지 큐는 보낸 단위 그대로 받으므로 이
문제가 없다.

### 다. 객체의 수명 — 커널 지속성 3가지

| 객체 | 수명 (Linux man-pages) | Linux에서 놓이는 곳 |
|---|---|---|
| POSIX 메시지 큐 | 커널 지속성 — `mq_unlink` 또는 시스템 종료까지 | `/dev/mqueue` (mqueue 파일 시스템) |
| POSIX 공유 메모리 | 커널 지속성 — 모든 매핑이 풀리고 `shm_unlink`될 때까지, 또는 시스템 종료까지 | `/dev/shm` (tmpfs) |
| POSIX 이름 있는 세마포어 | 커널 지속성 — `sem_unlink` 또는 시스템 종료까지 | `/dev/shm`에 `sem.이름` |

세 매뉴얼 모두 "커널 지속성(kernel persistence)"이라는 같은 말을 쓴다. **만든 프로세스가 끝나도
객체는 남는다**는 뜻이다. 반면 익명 파이프는 이름이 없어 나중에 다른 프로세스가 열 수 없고,
`pipe()`가 돌려준 기술자를 물려받은 프로세스끼리만 쓴다. 이름을 가진 FIFO는 생성·열기 방식만
다르고 입출력 동작은 파이프와 같다(pipe(7)).

## 도식

![IPC 두 모델의 데이터 경로, 동기화 책임, 객체 수명](fig/ipc-data-path-sync.svg)

> **출처**: 두 모델의 구분은 [Silberschatz·Galvin·Gagne, Operating System Concepts 10th ed. Ch.3 슬라이드 3.30–3.32 (S. Weiss 2020 개정판)](https://www.cs.hunter.cuny.edu/~sweiss/course_materials/csci340/slides/chapter03.pdf), 빈·찬 상태의 블록과 `PIPE_BUF`는 [Linux man-pages 6.19, pipe(7)](https://man7.org/linux/man-pages/man7/pipe.7.html), 공유 메모리의 동기화 책임과 커널 지속성은 [Linux man-pages 6.19, shm_overview(7)](https://man7.org/linux/man-pages/man7/shm_overview.7.html)·[mq_overview(7)](https://man7.org/linux/man-pages/man7/mq_overview.7.html)·[sem_overview(7)](https://man7.org/linux/man-pages/man7/sem_overview.7.html) 근거다.

답안지에는 왼쪽에 프로세스 2개와 커널 버퍼 1개, 오른쪽에 프로세스 2개와 공유 영역 1개를 그리고,
공유 영역 안에 "세마포어"를 적어 넣으면 동기화 책임의 차이가 한눈에 보인다.

## 비교

| 비교 항목 | 파이프·FIFO | 메시지 큐 | 공유 메모리 |
|---|---|---|---|
| 모델 | 메시지 전달 | 메시지 전달 | 공유 메모리 |
| 데이터 단위 | 바이트 스트림 (경계 없음) | 메시지 (경계 보존) | 응용이 정한 구조체 |
| 순서 | 먼저 쓴 것이 먼저 | 우선순위 순, 같은 우선순위 안에서는 먼저 온 것 | 없음 — 응용이 정한다 |
| 내장 동기화 | 빈·찬 상태에서 블록 | 빈·찬 상태에서 블록 | 없음 |
| 다중 생산자 | `PIPE_BUF` 이하만 안 섞인다 | 메시지 단위로 안 섞인다 | 잠금 없이는 깨진다 |
| 상대 종료 통지 | 읽는 쪽이 없으면 `SIGPIPE`/`EPIPE`, 쓰는 쪽이 없으면 EOF | 없음 | 없음 |
| 수명 | 이름 없음, 기술자 상속 | 커널 지속성 | 커널 지속성 |
| Linux 기본 한도 | 용량 16페이지(2.6.11부터) | 큐당 메시지 10개, 메시지당 8,192바이트 | 객체 크기는 `ftruncate`로 정한다 |

System V IPC도 같은 세 갈래(메시지 큐·세마포어 집합·공유 메모리 세그먼트)를 갖는다(sysvipc(7)).
POSIX 쪽은 이름(`/somename`)으로 열고 파일 기술자 계열로 다루며, System V 쪽은 키와 `*get`·`*ctl`
호출로 다룬다는 점이 다르다.

## 적용 시 고려사항

**① 다중 생산자면 레코드 크기와 기법을 함께 정한다.** 여러 워커가 한 파이프로 로그를 보내면서
레코드가 4,096바이트를 넘을 수 있다면 섞임이 생긴다. 레코드를 `PIPE_BUF` 이하로 끊거나, 경계를
지키는 메시지 큐로 바꾼다. `PIPE_BUF`의 규격 최소값은 512이므로 이식성이 필요하면 그 값을 기준으로 삼는다.

**② 커널 지속 객체는 시작 시 정리 절차를 둔다.** 메시지 큐·공유 메모리·이름 있는 세마포어는
프로세스가 비정상 종료해도 남는다. 재시작한 프로세스가 지난번 객체를 그대로 열면 남은 메시지나
감소한 세마포어 값 때문에 멈출 수 있다. 시작할 때 `*_unlink`로 이전 객체를 지우고 새로 만들거나,
남아 있는 상태를 검사하는 단계를 둔다.

**③ 기본 한도를 규격값으로 착각하지 않는다.** 파이프 용량, 큐당 메시지 수(`msg_max` 10),
메시지 크기(`msgsize_max` 8,192바이트)는 Linux의 기본값이고 `/proc/sys/fs/mqueue/` 등에서 바뀐다.
pipe(7)는 응용이 특정 파이프 용량에 기대지 말라고 적는다. 찬 큐에서 블록되는 것을 전제로 설계한다.

**④ 공유 메모리의 동기화 객체는 영역 안에 둔다.** 이름 없는 세마포어를 프로세스 사이에서 쓰려면
공유 메모리 영역 안에 두어야 한다(sem_overview(7)). 동기화 객체를 각 프로세스의 지역 메모리에 두면
서로 다른 객체를 잠그게 되어 아무것도 보호하지 못한다.

> 기출 답안: [기출문제 — 프로세스 간 통신(IPC)의 개념·주요 기법·동기화](../../exam/2026-11-29-ipc-concepts-techniques-synchronization/index.md)
>
> 관련 글: [모니터와 조건변수 — 대기를 if가 아니라 while로 쓰는 이유](../2026-10-26-monitor-condition-variable-signal-semantics/index.md) · [교착상태 4조건과 해결 기법](../2026-10-12-deadlock-conditions-bankers-algorithm/index.md)

## 정리

- IPC 모델은 **2가지** — 커널이 매번 끼는 메시지 전달, 매핑만 해 주는 공유 메모리
- 두 모델의 차이는 속도가 아니라 **순서를 맞추는 주체**: 메시지 전달은 커널, 공유 메모리는 응용
- `PIPE_BUF` **4가지 경우**: 블로킹·논블로킹 × n ≤ / > `PIPE_BUF`. 넘으면 섞일 수 있다 (최소 512, Linux 4096)
- **커널 지속성 3가지**: 메시지 큐·공유 메모리·이름 있는 세마포어는 unlink까지 남는다
- 암기 단서: **경·순·수** — 경로(데이터가 가는 길), 순서(누가 맞추나), 수명(언제 사라지나)

## 참고 자료

- [Silberschatz, Galvin, Gagne, *Operating System Concepts* 10th ed. Ch.3 Processes 슬라이드 (Hunter College S. Weiss 2020 개정판)](https://www.cs.hunter.cuny.edu/~sweiss/course_materials/csci340/slides/chapter03.pdf) — 3.30–3.32 IPC 두 모델
- [IEEE Std 1003.1-2024 (POSIX.1-2024), `write` — `PIPE_BUF` 이하 쓰기의 비혼합 보장과 논블로킹 동작](https://pubs.opengroup.org/onlinepubs/9799919799/functions/write.html)
- [IEEE Std 1003.1-2024, `pipe`](https://pubs.opengroup.org/onlinepubs/9799919799/functions/pipe.html)
- [IEEE Std 1003.1-2024, `<limits.h>` — `_POSIX_PIPE_BUF`](https://pubs.opengroup.org/onlinepubs/9799919799/basedefs/limits.h.html)
- [Linux man-pages 6.19, pipe(7)](https://man7.org/linux/man-pages/man7/pipe.7.html) — 바이트 스트림, 블록, 용량, `PIPE_BUF` 4가지 경우, `SIGPIPE`
- [Linux man-pages 6.19, mq_overview(7)](https://man7.org/linux/man-pages/man7/mq_overview.7.html) — 커널 지속성, `/dev/mqueue`, `msg_max`·`msgsize_max`
- [Linux man-pages 6.19, shm_overview(7)](https://man7.org/linux/man-pages/man7/shm_overview.7.html) — 커널 지속성, `/dev/shm`, 동기화 책임
- [Linux man-pages 6.19, sem_overview(7)](https://man7.org/linux/man-pages/man7/sem_overview.7.html) — 이름 있는·이름 없는 세마포어, 커널 지속성
- [Linux man-pages 6.19, sysvipc(7)](https://man7.org/linux/man-pages/man7/sysvipc.7.html) — System V 메시지 큐·세마포어·공유 메모리
