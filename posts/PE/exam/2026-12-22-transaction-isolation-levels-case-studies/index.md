---
title: "기출문제 — 트랜잭션 격리 수준 4가지를 업무 사례로 설명하기"
date: 2026-12-22
categories: [PE]
subcategory: exam
track: exam
exam_kind: essay
tags: [정보관리기술사, 기출문제, transaction, isolation, concurrency-control]
description: "결제 집계·계좌 정산·재고 차감·회의실 예약 네 가지 업무 사례를 시간 순서표로 놓고, 각 사례가 어느 격리 수준에서 깨지고 어느 수준에서 막히는지, PostgreSQL 16과 MySQL 8.4가 같은 이름의 수준을 어떻게 다르게 구현하는지까지 정리한 논술형 답안."
difficulty: 중급
feature: transaction-isolation
environment: ["Berenson et al., A Critique of ANSI SQL Isolation Levels, SIGMOD 1995", "PostgreSQL 16 문서 13.2 Transaction Isolation (2026-12-22 확인)", "MySQL 8.4 Reference Manual 17.7.2.1 (2026-12-22 확인)"]
verification: manual-only
verified: true
---

<!-- related:start -->
> **같은 기능을 다른 환경에서 다룬 글** (`transaction-isolation`)
> - [트랜잭션 격리 수준별로 실제 무슨 이상 현상이 보이는가](../../../Database/sql-basics/2026-09-21-isolation-level-anomalies/index.md) — SQLite 3.49.1, Python 3.13.5
> - [Tibero 7 트랜잭션 격리 수준 — 지원 범위와 설정](../../../Database/tibero/2026-09-30-tibero7-transaction-isolation/index.md) — Tibero 7
> - [트랜잭션 ACID와 격리 수준 — 이상현상으로 수준을 정의하는 방식](../../database/2026-09-23-acid-and-isolation-levels/index.md) — PostgreSQL 16 문서, Berenson et al., SIGMOD 1995
<!-- related:end -->

> **실행 검증 없음.** 사례의 시간 순서표는 Berenson 외(1995)의 이상 현상 정의와 PostgreSQL 16·
> MySQL 8.4 공식 문서에 적힌 동작을 근거로 구성했다. 사례의 금액·수량은 설명용으로 만든 값이다.
> 이상 현상을 SQLite로 실제 재현한 결과는
> [트랜잭션 격리 수준별로 실제 무슨 이상 현상이 보이는가](../../../Database/sql-basics/2026-09-21-isolation-level-anomalies/index.md)에 있다.

이번 기출문제는 격리 수준 4가지를 **사례를 들어** 설명하라고 요구한다. 네 이름과 이상 현상
세 가지를 표로 그리는 데서 멈추면 문항이 요구한 절반만 쓴 것이다. 점수는 **사례마다 두
트랜잭션의 연산을 시간 순서표로 놓고**, 그 사례가 어느 수준에서 깨지고 한 칸 올렸을 때 왜
막히는지를 보이는 데서 갈린다. 수준별 정의와 일정 표기는
[격리 수준 4가지와 수준별 이상 현상 답안](../2026-11-14-transaction-isolation-levels-and-anomalies/index.md)에
정리했으므로, 이 답안은 사례 쪽에 분량을 쓴다.

---

## Ⅰ. 개요

### 가. 격리 수준의 정의

**트랜잭션 격리 수준**은 동시에 실행되는 트랜잭션이 다른 트랜잭션의 커밋 전·후 변경을 어디까지
볼 수 있는지를 정한 단계로, SQL 표준은 각 단계를 **그 단계에서 일어나서는 안 되는 이상 현상**으로
정의한다. 최상위 `SERIALIZABLE`은 "트랜잭션을 하나씩 차례로 실행한 어떤 순서와 결과가 같다"는
규칙으로 정의한다(PostgreSQL 16 문서 13.2절).

### 나. 사례로 설명해야 하는 이유 — 3가지

- ① **이상 현상은 업무 규칙이 깨지는 모습으로 드러난다.** 장애 보고서에는 "반복 불가능 읽기"가
  아니라 "정산 합계가 원장과 맞지 않는다"로 적힌다. 사례를 현상 이름에 연결할 수 있어야 수준을 고른다
- ② **같은 이름의 수준이 제품마다 다르게 동작한다.** 표준은 하한만 정하므로 PostgreSQL과 MySQL의
  `REPEATABLE READ`는 같은 사례에서 다른 결과를 낸다(Ⅲ-나)
- ③ **수준을 올리는 데 비용이 든다.** 대기·교착·직렬화 실패 재시도가 늘어나므로, 사례별로 필요한
  최소 수준을 정하는 것이 설계 작업이다

### 다. 사례 표기

아래 시간 순서표에서 T1·T2는 두 트랜잭션, `t1`~`t5`는 시각이다. 표 아래에 Berenson 외의
일정 표기(`w1[x]`는 T1이 x를 씀, `r2[x]`는 T2가 x를 읽음, `c1`·`a1`은 커밋·철회)를 함께 적는다.

## Ⅱ. 격리 수준 4가지 — 사례 중심 설명

### 가. READ UNCOMMITTED — 사례 1: 철회된 결제가 매출 집계에 들어간다

**막는 것**: 더티 라이트(P0, 남이 커밋하지 않은 값을 덮어쓰는 현상)만 막는다. 커밋되지 않은 값을 읽을 수 있다.

| 시각 | T1 (결제 처리) | T2 (실시간 매출 집계) |
|---|---|---|
| t1 | 주문 A 결제 50,000원 기록 | |
| t2 | | 오늘 매출 합계 조회 → 주문 A 포함 |
| t3 | 카드 승인 실패 → **철회** | |
| t4 | | 집계 결과를 대시보드에 게시 |

일정: `w1[x] ... r2[x] ... a1` — 더티 리드(P1).

- T2가 게시한 합계에는 **존재한 적 없는 50,000원**이 들어 있다. T1이 철회해도 T2는 이미 읽은 값을
  되돌리지 않는다
- **이 수준이 맞는 업무**: 오차를 감수하는 근사 모니터링(대략의 처리 건수 확인)뿐이다.
  금액이 오가는 업무에는 쓰지 않는다
- **구현 차이**: PostgreSQL은 이 수준을 지정해도 `READ COMMITTED`로 동작한다(13.2절). MySQL
  InnoDB는 잠금 없는 `SELECT`가 커밋 전 버전을 읽을 수 있다고 명시한다(17.7.2.1절)

### 나. READ COMMITTED — 사례 2: 정산 중 같은 계좌를 다시 읽자 잔액이 바뀐다

**막는 것**: P0·P1. 커밋된 값만 읽는다. 다만 **문장마다** 그 시점의 커밋된 값을 읽는다.

| 시각 | T1 (일 마감 정산) | T2 (입금) |
|---|---|---|
| t1 | 계좌 B 잔액 조회 → 100만 원, 이자 계산 | |
| t2 | | 계좌 B에 20만 원 입금, **커밋** |
| t3 | 계좌 B 잔액 재조회 → 120만 원, 정산표 기록 | |
| t4 | 커밋 | |

일정: `r1[x] ... w2[x] ... c2 ... r1[x]` — 반복 불가능 읽기(P2).

- 정산표의 이자는 100만 원 기준인데 잔액 칸은 120만 원이다. **한 트랜잭션 안에서 같은 행이 두
  값**으로 보였다. PostgreSQL 문서는 이 수준에서 각 문장이 그 문장 시작 시점의 스냅숏을 본다고
  적고, MySQL 문서도 일관 읽기마다 새 스냅숏을 잡는다고 적는다
- **같은 수준에서 생기는 또 하나의 사례 — 재고 차감의 갱신 분실(P4)**

  | 시각 | T1 (주문 1) | T2 (주문 2) |
  |---|---|---|
  | t1 | 재고 조회 → 10 | |
  | t2 | | 재고 조회 → 10 |
  | t3 | 애플리케이션에서 10−1 계산, `UPDATE ... SET qty = 9` 커밋 | |
  | t4 | | 애플리케이션에서 10−2 계산, `UPDATE ... SET qty = 8` 커밋 |

  최종 재고는 7이어야 하는데 8이 남는다. T1의 차감이 사라졌다. PostgreSQL은 `UPDATE`가 동시
  변경된 행을 만나면 커밋을 기다렸다가 **갱신된 행으로 `WHERE` 조건을 다시 평가**하지만(13.2.1절),
  이 사례는 값을 애플리케이션에서 계산해 상수로 덮어쓰므로 그 재평가로도 막히지 않는다.
  `SET qty = qty - 2`처럼 한 문장으로 쓰거나 `SELECT ... FOR UPDATE`로 읽을 때 잠가야 한다
- **이 수준이 맞는 업무**: 한 문장으로 끝나는 단건 조회·단건 갱신 위주의 OLTP(짧은 거래를 많이 처리하는 업무). PostgreSQL의
  기본 수준이다(13.2.1절)

### 다. REPEATABLE READ — 사례 3: 월말 집계 도중 새 주문이 끼어든다

**막는 것**: P0·P1·P2. 한 번 읽은 행은 다시 읽어도 같다. 사례 2의 정산은 이 수준에서 해결된다.
남는 것은 **조건으로 읽은 행 집합**이다.

| 시각 | T1 (월말 매출 보고) | T2 (주문 등록) |
|---|---|---|
| t1 | `WHERE 주문월 = 12월` 건수 조회 → 300건 | |
| t2 | | 12월 주문 1건 `INSERT`, 커밋 |
| t3 | 같은 조건으로 금액 합계 조회 → 301건 기준 합계 | |
| t4 | 건수 300건·합계 301건분으로 보고서 기록 | |

일정: `r1[P] ... w2[y in P] ... c2 ... r1[P]` — 팬텀(P3).

- 표준의 잠금 기반 `REPEATABLE READ`는 읽은 **행**만 커밋까지 잠그고 조건 범위는 잠그지 않으므로
  t2의 삽입을 막지 못한다. 보고서의 건수와 합계가 서로 다른 행 집합에서 나온다
- **제품별로 결과가 갈린다**
  - PostgreSQL: 트랜잭션 첫 문장 시점의 스냅숏을 계속 읽으므로 t3에서도 300건이 보인다. 표준이
    허용하는 팬텀이 이 제품에서는 생기지 않는다(13.2.2절)
  - MySQL InnoDB: 기본 수준이 `REPEATABLE READ`다. 잠금 없는 일관 읽기는 첫 읽기의 스냅숏을 계속
    쓰므로 300건이 보인다. `SELECT ... FOR UPDATE` 같은 잠금 읽기는 범위 조건이면 **갭·다음 키
    잠금**으로 그 범위의 삽입을 막는다(17.7.2.1절). 같은 트랜잭션에서 두 종류를 섞지 말라고
    문서가 권한다
- **이 수준이 맞는 업무**: 같은 행을 여러 번 읽어 맞춰 보는 정산·보고서. 다만 스냅숏 방식에서는
  동시에 같은 행을 갱신하면 나중 쪽이 실패한다. PostgreSQL은 "could not serialize access due to
  concurrent update" 오류를 내고 **트랜잭션 전체를 재시도**하라고 적는다(13.2.2절)

### 라. SERIALIZABLE — 사례 4: 두 요청이 같은 빈 시간대를 동시에 예약한다

**막는 것**: P0~P3 전부와 표준 밖의 쓰기 스큐(A5B, 같은 조건을 읽고 서로 다른 행을 써서 규칙이 깨지는 현상)까지. 결과가 어떤 직렬 순서와 같다.

| 시각 | T1 (회의실 예약 — 김 대리) | T2 (회의실 예약 — 이 과장) |
|---|---|---|
| t1 | `회의실 1, 14시` 예약 건수 조회 → 0건 | |
| t2 | | 같은 조건 조회 → 0건 |
| t3 | 14시 예약 `INSERT` | |
| t4 | | 14시 예약 `INSERT` |
| t5 | 커밋 | 커밋 |

일정: `r1[P] ... r2[P] ... w1[y in P] ... w2[z in P] ... c1 ... c2` — 쓰기 스큐(A5B)의 술어 형태.

- 각 트랜잭션은 혼자서는 "빈 시간대만 예약한다"는 규칙을 지켰는데 합친 결과는 **이중 예약**이다.
  두 트랜잭션이 서로 다른 새 행을 쓰므로 행 단위 충돌 검사에 걸리지 않는다. 스냅숏 방식
  `REPEATABLE READ`에서는 두 커밋이 모두 성공한다
- **이 수준에서 막히는 방식**
  - 잠금 기반: 조건(술어) 잠금을 커밋까지 쥐므로 t3·t4의 삽입이 상대 잠금과 충돌해 대기하거나
    교착으로 한쪽이 철회된다
  - PostgreSQL(SSI, 직렬 가능 스냅숏 격리): 읽기·쓰기 의존 관계를 감시하다 한쪽을 "could not serialize access due to
    read/write dependencies among transactions"로 실패시킨다. 문서의 `mytab` 예(각 트랜잭션이
    상대 분류의 합을 읽고 자기 분류에 행을 넣는 사례)가 같은 구조다(13.2.3절)
  - MySQL InnoDB: 자동 커밋이 꺼져 있으면 일반 `SELECT`를 `SELECT ... FOR SHARE`로 바꿔 실행한다
    (17.7.2.1절). 읽은 범위가 공유 잠금으로 묶여 상대의 삽입이 막힌다
- **이 수준이 맞는 업무**: 여러 행에 걸친 제약(중복 예약 금지, 최소 인원 유지, 한도 합계)을
  애플리케이션이 조회 후 판단하는 경우. 재시도 로직이 함께 있어야 한다

![격리 수준을 한 칸 올리게 만드는 사례](fig/isolation-level-case-ladder.svg)

> **출처**: [H. Berenson et al., *A Critique of ANSI SQL Isolation Levels*, SIGMOD 1995 — Table 3, Table 4](https://www.microsoft.com/en-us/research/publication/a-critique-of-ansi-sql-isolation-levels/) · [PostgreSQL 16 — 13.2 Transaction Isolation, Table 13.1](https://www.postgresql.org/docs/16/transaction-iso.html#MVCC-ISOLEVEL-TABLE)

## Ⅲ. 사례와 격리 수준의 대응 — 비교

### 가. 사례별 최소 격리 수준

| 사례 | 이상 현상 | 깨지는 수준 | 막히는 최소 수준 | 수준을 올리지 않고 막는 방법 |
|---|---|---|---|---|
| 1. 철회된 결제 집계 | 더티 리드(P1) | READ UNCOMMITTED | READ COMMITTED | 없음 — 수준을 올린다 |
| 2-1. 정산 중 잔액 변화 | 반복 불가능 읽기(P2) | READ COMMITTED | REPEATABLE READ | 정산 대상 행을 `FOR UPDATE`로 잠금 |
| 2-2. 재고 갱신 분실 | 갱신 분실(P4) | READ COMMITTED | REPEATABLE READ(MySQL은 예외, Ⅲ-나) | `SET qty = qty - n` 한 문장 갱신 |
| 3. 월말 집계 중 새 주문 | 팬텀(P3) | REPEATABLE READ(잠금 기반) | SERIALIZABLE | 집계를 한 문장으로, 또는 범위 잠금 읽기 |
| 4. 이중 예약 | 쓰기 스큐(A5B) | REPEATABLE READ·스냅숏 격리 | SERIALIZABLE | (회의실, 시각) 유일 제약 |

> 깨지는 수준·막히는 수준 열은 Berenson 외 Table 4(격리 수준별 이상 현상 허용 여부)를 따랐다.

### 나. 같은 이름, 다른 동작 — PostgreSQL 16과 MySQL 8.4

| 구분 | PostgreSQL 16 | MySQL 8.4 InnoDB |
|---|---|---|
| 기본 수준 | READ COMMITTED | REPEATABLE READ |
| READ UNCOMMITTED | READ COMMITTED와 같게 동작 | 잠금 없는 읽기에서 더티 리드 가능 |
| REPEATABLE READ의 읽기 | 첫 문장 시점 스냅숏 — 팬텀 없음 | 일관 읽기는 첫 읽기 스냅숏, 잠금 읽기는 갭·다음 키 잠금 |
| 동시 갱신 충돌 | 나중 쪽 직렬화 실패, 재시도 | 잠금 대기 후 최신 커밋 행을 갱신 |
| SERIALIZABLE 구현 | SSI — 의존 관계 감시 후 실패 처리 | 일반 `SELECT`를 `FOR SHARE`로 바꿔 잠금 |

> PostgreSQL 16 문서 13.2.1~13.2.3절, MySQL 8.4 매뉴얼 17.7.2.1절·17.7.2.3절을 따랐다.

두 제품은 기본 수준부터 다르다. **같은 애플리케이션을 옮길 때 사례 2의 정산이 PostgreSQL로
가면 깨지고, 사례 4의 예약은 어느 쪽 기본 수준에서도 깨진다.** 사례 2-2도 갈린다. MySQL 문서는
일관 읽기 스냅숏이 `SELECT`에만 적용되고 `UPDATE`·`DELETE`는 그 뒤 다른 트랜잭션이 커밋한 행에도
적용된다고 적는다(17.7.2.3절). 그래서 스냅숏으로 읽은 재고로 계산한 상수를 덮어쓰면 MySQL의
`REPEATABLE READ`에서도 갱신 분실이 남고, PostgreSQL의 `REPEATABLE READ`에서는 나중 쪽이 직렬화
실패로 중단된다. 수준 이름이 아니라 그 제품의 문서가 적은 동작으로 판단해야 하는 이유다.

## Ⅳ. 격리 수준 적용 시 고려사항

- ① **업무 규칙을 먼저 분류한다.** 한 행으로 끝나는 규칙(잔액 음수 금지)인지, 여러 행에 걸친
  규칙(중복 예약 금지)인지 나눈다. 앞의 것은 한 문장 갱신·`CHECK` 제약으로, 뒤의 것은
  `SERIALIZABLE`이나 유일 제약으로 막는다
- ② **수준보다 스키마 제약이 먼저다.** 사례 4는 (회의실, 시각) 유일 제약 하나로 어떤 수준에서도
  막힌다. 제약으로 표현되는 규칙은 격리 수준에 맡기지 않는다
- ③ **수준을 올리면 재시도가 필수가 된다.** 스냅숏 방식의 `REPEATABLE READ`와 SSI는 충돌한 쪽을
  실패시키므로, 애플리케이션이 트랜잭션 전체를 다시 실행하도록 짜야 한다. 재시도 없는 수준 상향은
  오류 화면만 늘린다
- ④ **트랜잭션 범위를 짧게 유지한다.** 읽은 행을 커밋까지 잠그는 잠금 기반 수준에서는 트랜잭션이
  길수록 대기와 교착이 늘고, 스냅숏 방식에서는 오래 열린 트랜잭션이 이전 버전 정리를 늦춘다
- ⑤ **트랜잭션 단위로 수준을 다르게 지정한다.** 전체 기본값은 `READ COMMITTED`로 두고, 정산·예약
  트랜잭션만 `SET TRANSACTION ISOLATION LEVEL`로 올리는 방식이 비용을 업무별로 나눈다

## Ⅴ. 결론

트랜잭션 격리 수준 4가지는 사례로 놓으면 **한 칸 올릴 때마다 업무 사례 하나가 해결되는 단계**로
읽힌다. 철회된 결제 집계는 `READ COMMITTED`에서, 정산 중 잔액 변화와 재고 갱신 분실은
`REPEATABLE READ`에서, 월말 집계 중 새 주문과 이중 예약은 `SERIALIZABLE`에서 막힌다. 그러나 같은
수준 이름이라도 PostgreSQL과 MySQL은 기본값과 구현이 달라 같은 사례에서 결과가 갈린다. 따라서
정보시스템 설계자는 업무 규칙을 단일 행·다중 행으로 분류하고, 스키마 제약과 한 문장 갱신으로
막을 수 있는 것을 먼저 막은 뒤, 남는 다중 행 규칙에만 높은 격리 수준과 재시도 로직을 적용해야 한다.

> 개념 정리: [트랜잭션 ACID와 격리 수준 — 이상현상으로 수준을 정의하는 방식](../../database/2026-09-23-acid-and-isolation-levels/index.md)
>
> 개념 정리: [술어 잠금과 다음 키 잠금 — 아직 없는 행이 끼어드는 팬텀을 막으려면 무엇을 잠가야 하는가](../../database/2026-12-05-predicate-lock-next-key-lock-phantom/index.md)

끝

## 답안 작성 메모

- **먼저 쓸 것**: Ⅱ의 네 사례 시간 순서표와 Ⅲ-가 대응표. 문항이 "사례 중심"을 요구했으므로 사례
  표가 빠지면 정의를 아무리 잘 써도 문항 요구를 채우지 못한다
- **점수가 갈리는 지점**:
  - 사례마다 T1·T2 **시간 순서표**와 일정 표기를 함께 쓰는지. 채점자가 이상 현상이 맞는지 바로 확인한다
  - 사례 2에 **갱신 분실**을 덧붙이는지. 대부분 제품의 기본 수준에서 실제로 나는 사례다
  - 사례 4처럼 **표준 세 현상으로 설명되지 않는 쓰기 스큐**를 `SERIALIZABLE`의 사례로 드는지
  - PostgreSQL·MySQL의 **기본 수준 차이**를 짚는지
- **시간이 모자라면**: Ⅲ-나 제품 비교표를 두 행(기본 수준, REPEATABLE READ 읽기)으로 줄이고,
  Ⅳ의 ④·⑤를 버린다. 네 사례 표는 남긴다
- 모식도는 수준 박스 4개를 쌓고 사이 화살표 옆에 사례 이름만 적으면 3분 안에 그린다
- 사례의 금액(50,000원, 100만·20만 원)·재고 수량(10, 1·2 차감)·건수(300건)는 설명용으로 만든 값이다.
  통계나 측정값이 아니다

## 참고 자료

- [H. Berenson, P. Bernstein, J. Gray, J. Melton, E. O'Neil, P. O'Neil, *A Critique of ANSI SQL Isolation Levels*, SIGMOD 1995](https://www.microsoft.com/en-us/research/publication/a-critique-of-ansi-sql-isolation-levels/) — Table 3 표준 수준의 재정의, 4.1절 갱신 분실(P4), 4.2절 스냅숏 격리와 쓰기 스큐(A5B), Table 4
- [PostgreSQL 16 — 13.2 Transaction Isolation](https://www.postgresql.org/docs/16/transaction-iso.html) — Table 13.1, `READ UNCOMMITTED` 동작
  - [13.2.1 Read Committed Isolation Level](https://www.postgresql.org/docs/16/transaction-iso.html#XACT-READ-COMMITTED) — 기본 수준, 문장별 스냅숏, `UPDATE`의 조건 재평가
  - [13.2.2 Repeatable Read Isolation Level](https://www.postgresql.org/docs/16/transaction-iso.html#XACT-REPEATABLE-READ) — 트랜잭션 스냅숏, 동시 갱신 시 직렬화 실패와 재시도
  - [13.2.3 Serializable Isolation Level](https://www.postgresql.org/docs/16/transaction-iso.html#XACT-SERIALIZABLE) — SSI, `mytab` 예, 읽기·쓰기 의존 관계 실패
- [MySQL 8.4 Reference Manual — 17.7.2.1 Transaction Isolation Levels](https://dev.mysql.com/doc/refman/8.4/en/innodb-transaction-isolation-levels.html) — 기본 `REPEATABLE READ`, 일관 읽기 스냅숏, 갭·다음 키 잠금, `READ UNCOMMITTED`의 더티 리드, `SERIALIZABLE`의 `FOR SHARE` 변환
- [MySQL 8.4 Reference Manual — 17.7.2.3 Consistent Nonlocking Reads](https://dev.mysql.com/doc/refman/8.4/en/innodb-consistent-read.html) — 스냅숏이 `SELECT`에만 적용되고 DML은 이후 커밋된 행에도 적용된다는 주의 사항
