---
title: "기출문제 — 팬텀 충돌(Phantom Conflict)이 생기는 이유와 해결 기법"
date: 2026-12-04
categories: [PE]
subcategory: exam
track: exam
exam_kind: short
tags: [정보관리기술사, 기출문제, phantom, predicate-lock, next-key-lock, concurrency-control]
description: "팬텀 충돌을 조건 읽기와 그 조건을 만족하는 행의 삽입·삭제 사이의 충돌로 정의하고, 행 잠금이 이를 못 잡는 이유와 해결 기법 4가지(테이블 잠금·술어 잠금·인덱스/다음 키 잠금·직렬화 스냅숏 격리)를 비교한 단답형 답안."
difficulty: 중급
environment: ["Silberschatz·Korth·Sudarshan, Database System Concepts 7th ed. (2019) Ch.18", "Berenson et al., A Critique of ANSI SQL Isolation Levels, SIGMOD 1995", "MySQL 8.4 Reference Manual 17.7", "PostgreSQL 16 문서 13.2"]
verification: manual-only
verified: true
---

기출문제에서 팬텀 충돌을 묻는다. "다시 읽었더니 행이 늘어 있는 현상"이라고만 쓰면 팬텀
읽기(phantom read)라는 **증상**만 쓴 것이다. 점수는 그 증상이 왜 생기는지, 곧 **아직
존재하지 않는 행과의 충돌이라 행 단위 잠금으로는 잡을 수 없다**는 점과, 그래서 잠금의
대상을 **행에서 조건(술어)이나 인덱스 구간으로** 넓혀야 한다는 점을 쓰는 데서 난다.

> **실행 검증 없음.** 개념 문제이므로 데이터베이스 교재(Silberschatz 외 7판 18장),
> Berenson 외(1995) 원 논문, MySQL 8.4·PostgreSQL 16 공식 문서를 근거로 정리했다.

---

## Ⅰ. 정의

**팬텀 충돌**은 한 트랜잭션이 **조건(술어)으로 읽은 행 집합**에 다른 트랜잭션이 그 조건을
만족하는 행을 **삽입하거나 삭제**해 생기는 충돌이다. 읽을 당시 그 행이 존재하지 않았으므로
**행 단위 잠금으로는 감지되지 않는다.**

충돌이 드러나는 모습이 **팬텀 읽기**다. 같은 조건으로 다시 조회했을 때 결과 행 집합이
달라진다. Berenson 외(1995)는 이를 현상 P3로 적는다.

```text
P3:  r1[P] ... w2[y in P] ... (c1 or a1)
     T1이 술어 P로 읽은 뒤, T1이 끝나기 전에 T2가 P를 만족하는 y를 쓴다(삽입·갱신·삭제)
```

Silberschatz 외는 이 상황을 **팬텀 현상(phantom phenomenon)** 이라 부르고, 두 트랜잭션이
**겉보기에는 같은 데이터에 접근하지 않는데도** 실제로는 충돌한다는 점을 핵심으로 든다.

## Ⅱ. 발생 원리와 해결 기법

![조건 읽기와 삽입이 부딪히는 자리, 다음 키 잠금이 덮는 범위](fig/phantom-next-key.svg)

> **출처**: [MySQL 8.4 Reference Manual — 17.7.4 Phantom Rows](https://dev.mysql.com/doc/refman/8.4/en/innodb-next-key-locking.html) · [Silberschatz 7th ed. Ch.18 Concurrency Control 슬라이드 18.33~18.37](https://www.db-book.com/slides-dir/PDF-dir/ch18.pdf)

### 가. 발생 조건 — 3가지

| 조건 | 내용 |
|---|---|
| ① 술어로 읽는다 | `WHERE dept = 'A'`, `id > 100`, `COUNT(*)`처럼 **조건을 만족하는 행 전체**를 읽는다 |
| ② 다른 트랜잭션이 그 조건에 들어가는 행을 바꾼다 | 새 행 삽입, 기존 행 삭제, 조건 컬럼을 바꾸는 갱신 |
| ③ 잠금이 **존재하는 행**에만 걸린다 | 읽을 때 없던 행에는 잠글 대상이 없어 충돌이 감지되지 않는다 |

③이 핵심이다. 2단계 잠금(2PL)은 **잠근 데이터 항목끼리의** 충돌만 직렬화한다. 조건 읽기는
"조건을 만족하는 행이 이것뿐이다"라는 **없음에 대한 사실**까지 읽은 것인데, 행 잠금은
이 사실을 보호하지 못한다. 그래서 행 단위 2PL만으로는 직렬 가능성(동시에 실행해도 하나씩
실행한 것과 결과가 같은 성질)이 보장되지 않는다.

### 나. 해결 기법 — 4가지

| 기법 | 무엇을 잠그나 | 장점 | 한계 |
|---|---|---|---|
| ① **테이블(관계) 잠금** | 테이블 전체, 또는 테이블 메타데이터 | 구현이 단순하다 | 삽입·삭제 동시성이 크게 떨어진다 |
| ② **술어 잠금** | 조건 자체. 두 조건을 함께 만족하는 행이 있을 수 있으면 충돌 | 개념상 정확하다 | 조건 간 교집합 판정 비용이 커 실제 구현은 드물다 |
| ③ **인덱스 잠금 / 다음 키 잠금** | 조건이 훑은 **인덱스 레코드와 그 사이 간격** | 술어 잠금을 인덱스 구간으로 근사해 실용적이다 | 조건에 맞는 인덱스가 없으면 넓게 잠긴다 |
| ④ **직렬화 스냅숏 격리(SSI)의 술어 잠금** | 읽은 범위를 **차단하지 않는 표식**으로 기록 | 읽기가 쓰기를 막지 않는다 | 위험한 의존 패턴이 보이면 한쪽을 직렬화 실패로 되돌린다 |

- ③의 구현 예 — **MySQL 8.4 InnoDB**는 기본 수준(REPEATABLE READ)에서 검색·인덱스 스캔에
  **다음 키 잠금**(인덱스 레코드 잠금 + 그 앞 간격 잠금)을 걸어 팬텀 행을 막는다.
  `SELECT ... WHERE id > 100 FOR UPDATE`는 100보다 큰 구간의 간격까지 잠가 101 삽입을 막는다.
  READ COMMITTED에서는 검색 시 간격 잠금이 꺼지므로 팬텀이 생길 수 있다.
- ④의 구현 예 — **PostgreSQL 16**의 SERIALIZABLE은 읽은 범위를 `pg_locks`에
  `SIReadLock` 모드의 술어 잠금으로 남긴다. 이 잠금은 아무것도 막지 않고 교착도 만들지
  않으며, 읽기·쓰기 의존을 추적하는 데만 쓴다.

**격리 수준과의 관계.** SQL 표준은 SERIALIZABLE에서만 팬텀 읽기를 금지한다. 다만 구현마다
다르다. PostgreSQL 16 문서의 표는 REPEATABLE READ에서도 팬텀 읽기가 생기지 않는다고 적고
(트랜잭션의 첫 문장 시점 스냅숏을 끝까지 쓰므로), MySQL InnoDB는 같은 수준에서 다음 키 잠금으로
잠금 읽기의 팬텀을 막는다. **같은 이름의 수준이 제품마다 다른 수단으로 팬텀을 다룬다.**

## Ⅲ. 고려사항

① **조회 결과가 0건이라는 사실에 의존하는 로직을 점검한다.** "중복이 없으면 삽입" 같은
검사 후 삽입은 팬텀 충돌의 대표 자리다. 두 트랜잭션이 동시에 "없음"을 확인하고 둘 다
삽입한다. 유일 제약이나 잠금 읽기로 **없음 자체를 보호**해야 한다. MySQL 문서는 공유 모드
읽기의 다음 키 잠금으로 행의 부재를 잠그는 방법을 든다.

② **인덱스 설계가 잠금 범위를 정한다.** 다음 키 잠금은 스캔한 인덱스 구간을 잠그므로,
조건 컬럼에 인덱스가 없어 전체를 훑으면 사실상 테이블 전체 간격이 잠긴다. 인덱스가 있어도 간격 단위라 조건 밖의 값(위 그림의
91~100)까지 막힌다. 범위 조건이
있는 트랜잭션은 실행계획과 함께 잠금 범위를 확인한다.

③ **격리 수준을 올리면 비용이 생긴다.** 잠금 방식은 대기와 교착이, SSI는 직렬화 실패
재시도가 늘어난다. 응용은 **재시도 로직**을 갖춰야 하고, 팬텀이 문제 되는 트랜잭션만
골라 높은 수준을 쓰는 편이 낫다.

④ **제품 간 이식 시 동작을 다시 확인한다.** 같은 REPEATABLE READ라도 InnoDB는 잠금으로,
PostgreSQL은 스냅숏으로 팬텀을 다룬다. 잠금 읽기와 일반 읽기의 결과도 다를 수 있다.

> 개념 정리: [술어 잠금과 다음 키 잠금 — 아직 없는 행이 끼어드는 팬텀을 막으려면 무엇을 잠가야 하는가](../../database/2026-12-05-predicate-lock-next-key-lock-phantom/index.md) · [충돌 직렬 가능성과 선행 그래프 — 동시 실행 스케줄이 직렬 실행과 같은지 판정하기](../../database/2026-11-08-conflict-serializability-precedence-graph/index.md) · [트랜잭션 ACID와 격리 수준 — 이상현상으로 수준을 정의하는 방식](../../database/2026-09-23-acid-and-isolation-levels/index.md) · [기출문제 — 데이터베이스 트랜잭션 격리 수준 4가지와 수준별 이상 현상](../2026-11-14-transaction-isolation-levels-and-anomalies/index.md)

끝

## 답안 작성 메모

- **먼저 쓸 것**: 정의에 "조건 읽기"와 "삽입·삭제"와 "행 잠금으로 감지되지 않음" 세 토막을
  모두 넣는다. 이어서 P3 표기 한 줄.
- **점수가 갈리는 지점**: ① 팬텀 읽기(증상)와 팬텀 충돌(원인)을 구분하는지, ② **2PL을
  지켜도 행 단위면 직렬 가능성이 깨진다**는 점을 쓰는지, ③ 해결 기법을 잠금 대상의
  넓이(테이블 → 술어 → 인덱스 구간)로 비교하는지.
- **시간이 모자라면**: 고려사항을 ①②만 남기고 SSI 행을 뺀다. 모식도는 인덱스 키 두 개
  사이 간격에 삽입 화살표가 막히는 그림만 그려도 된다.
- **쓰지 않은 것**: 잠금 방식별 처리량 차이 같은 성능 수치는 1차 자료로 확인하지 못해
  쓰지 않았다.

## 참고 자료

- [Silberschatz·Korth·Sudarshan, Database System Concepts 7th ed. Ch.18 Concurrency Control 슬라이드](https://www.db-book.com/slides-dir/PDF-dir/ch18.pdf) — 18.33~18.37 팬텀 현상, 술어 읽기와 삽입의 충돌, 인덱스 잠금 규약, 다음 키 잠금
- [H. Berenson et al., A Critique of ANSI SQL Isolation Levels, SIGMOD 1995](https://www.microsoft.com/en-us/research/publication/a-critique-of-ansi-sql-isolation-levels/) — 3절 현상 P3(팬텀)의 넓은 해석과 A3
- [MySQL 8.4 Reference Manual — 17.7.4 Phantom Rows](https://dev.mysql.com/doc/refman/8.4/en/innodb-next-key-locking.html) — 팬텀 정의, `id > 100 FOR UPDATE` 예, 다음 키 잠금으로 막는 방식, 부재를 잠그는 방법
- [MySQL 8.4 Reference Manual — 17.7.1 InnoDB Locking](https://dev.mysql.com/doc/refman/8.4/en/innodb-locking.html) — 레코드 잠금·간격 잠금·다음 키 잠금·삽입 의도 잠금, READ COMMITTED에서 간격 잠금 해제
- [PostgreSQL 16 — 13.2 Transaction Isolation](https://www.postgresql.org/docs/16/transaction-iso.html) — 팬텀 읽기 정의, Table 13.1, 13.2.3 SERIALIZABLE의 술어 잠금과 `SIReadLock`
