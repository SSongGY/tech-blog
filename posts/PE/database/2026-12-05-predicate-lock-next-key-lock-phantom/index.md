---
title: "술어 잠금과 다음 키 잠금 — 아직 없는 행이 끼어드는 팬텀을 막으려면 무엇을 잠가야 하는가"
date: 2026-12-05
categories: [PE]
subcategory: database
track: pe
tags: [정보관리기술사, database, predicate-lock, next-key-lock, phantom, 개념정리]
description: "행 잠금이 아직 없는 행을 지키지 못하는 이유에서 출발해, 조건 자체를 잠그는 술어 잠금의 정의와 충돌 판정, 이를 인덱스 키 구간으로 근사한 인덱스 잠금·다음 키 잠금의 규칙, 막지 않고 기록만 하는 PostgreSQL SSI의 술어 잠금을 잠금 범위와 오탐의 관점에서 비교한다."
difficulty: 중급
feature:
environment: ["Berenson et al., A Critique of ANSI SQL Isolation Levels, SIGMOD 1995", "Silberschatz·Korth·Sudarshan, Database System Concepts 7th ed. (2019) Ch.18", "Ports·Grittner, PVLDB 5(12) 2012", "MySQL 8.4 Reference Manual 17.7", "PostgreSQL 16 문서 13.2·20.12"]
verification: manual-only
verified: true
topic_id: pe-328
---

> 실행 검증 없음. 정의는 Berenson 외(1995) 2.3절, 잠금 규칙은 Silberschatz 외 7판 18장 강의 슬라이드,
> 구현은 MySQL 8.4·PostgreSQL 16 공식 문서와 PostgreSQL SSI 구현 논문(Ports·Grittner 2012)으로 확인했다.
> 잠금 방식별 처리량 같은 성능 수치는 싣지 않았다.

## 들어가며

이번 글에서는 조회할 때는 없던 행이 나중에 끼어드는 팬텀(phantom)을 막기 위해 데이터베이스가 무엇을 어디까지 잠그는지를 다룬다.

다음 상황을 가정해 보자. 회의실 예약 프로그램이 "그 시간에 예약이 없으면 넣는다"는 순서로 동작한다. 두 사람이 같은 시간을
동시에 누르자 둘 다 예약이 없다는 답을 받고, 예약이 두 건 들어간다. 개발자는 조회한 행에 잠금을 걸어 보지만, 조회 결과가
비어 있으니 잠글 행이 없다. 테이블 전체를 잠그면 막히는 대신 다른 회의실 예약까지 한 건씩 줄을 선다.
잠금 대상을 행에서 조건으로 넓혀야 하고, 실제 제품은 이것을 **인덱스 구간으로 근사한다.**
시험은 "SERIALIZABLE로 올리면 막힌다"를 넘어 **무엇을 잠가야 팬텀이 막히는가**를 묻는다.

## 정의

**술어 잠금(predicate lock)**: 검색 조건(search condition)에 거는 잠금으로, 그 조건을 만족하는 **모든
데이터 항목**을 잠근다. 지금 테이블에 있는 행뿐 아니라, 삽입되거나 갱신돼 조건을 만족하게 될 **아직 없는
(팬텀) 항목**까지 포함한다. 서로 다른 트랜잭션의 두 술어 잠금은 **한쪽이 쓰기 잠금이고, 두 잠금이 함께 덮는
항목이 (팬텀이라도) 하나라도 있을 수 있으면** 충돌한다(Berenson 외 1995, 2.3절).

같은 절은 **행 잠금을 "특정 레코드를 지목하는 술어"의 특수한 경우**로 둔다. 술어 잠금이 일반형이고 행 잠금이 그
한 갈래라는 관계다.

**다음 키 잠금(next-key locking)**: 조건을 만족하는 인덱스 키 값과 함께 **그 범위 바로 다음 키 값**까지 잠그고,
삽입·삭제도 **다음 키 값**에 배타 잠금을 걸게 해, 술어 잠금을 인덱스 키 구간으로 근사하는 규약이다
(Silberschatz 외 7판 슬라이드 18.37).

## 등장 배경

2단계 잠금(2PL)은 **잠근 항목끼리의** 충돌만 직렬화한다. 조건으로 읽은 트랜잭션은 "조건을 만족하는 행이 이것뿐"
이라는 **행의 부재에 관한 정보**까지 읽은 것인데, 행 잠금에는 그 정보를 걸 자리가 없다. Silberschatz 외는 이를
두 트랜잭션이 **공통 튜플에 접근하지 않는데도 충돌하는** 팬텀 현상으로 설명하고, 행 잠금만 쓰면 직렬 불가능한
스케줄이 생길 수 있다고 적는다(슬라이드 18.33~18.34).

첫 해법은 **관계 전체를 뜻하는 데이터 항목 하나**를 두고 조회는 공유, 삽입·삭제는 배타로 잠그는 것이다. 정확하지만
삽입·삭제 동시성이 매우 낮다(슬라이드 18.35). 술어 잠금은 그 반대편 끝이다. 범위는 정확하지만 충돌을 판정하려면
**두 조건을 함께 만족하는 값이 있을 수 있는지**를 조건끼리 따져야 해서, 키 값으로 해시 테이블을 찾는 보통의 잠금
관리자로는 처리할 수 없다. 그래서 실제 시스템은 조건 대신 **인덱스의 물리적 구간**을 잠가 이 사이를 메웠다.
PostgreSQL SSI(Serializable Snapshot Isolation, 막지 않고 충돌을 기록해 두었다가 위험하면 되돌리는 방식) 논문도 S2PL(엄격한 2단계 잠금) 기반 잠금 관리자 대부분이 술어 읽기를 실제 술어 잠금이 아닌 **인덱스 범위 잠금**으로
처리한다고 적는다(Ports·Grittner 2012, 5.2.1절).

## 구성요소 / 절차

**술어 잠금의 3요소** — Berenson 외 2.3절

| 요소 | 내용 |
|---|---|
| ① 대상 | 검색 조건. 조건을 만족하는 현재 항목 + 팬텀 항목 |
| ② 모드 | 읽기(공유) · 쓰기(배타) |
| ③ 충돌 판정 | 한쪽이 쓰기이고, 두 조건이 함께 덮는 항목이 있을 수 있으면 충돌 |

같은 논문의 Table 2는 격리 수준을 잠금으로 다시 정의한다. **REPEATABLE READ는 항목 읽기 잠금을 길게, 술어 읽기
잠금은 짧게** 잡고, **SERIALIZABLE은 둘 다 길게** 잡는다. 팬텀(P3)을 금지하는 것이 곧 **술어 읽기 잠금을 트랜잭션
끝까지 쥐는 것**과 같다는 것이 이 논문의 정리다.

**인덱스 잠금 규약 4가지** — Silberschatz 외 슬라이드 18.36

| 규칙 | 내용 |
|---|---|
| ① | 모든 관계에 인덱스가 최소 하나 있다 |
| ② | 튜플은 반드시 인덱스를 거쳐 찾는다 |
| ③ | 조회는 접근한 리프 노드를 **공유 모드**로 잠근다. 조건에 맞는 튜플이 없는 리프도 잠근다 |
| ④ | 삽입·갱신·삭제는 영향받는 리프 노드를 **배타 모드**로 잠그고, 2PL을 지킨다 |

**다음 키 잠금 규칙 3가지** — Silberschatz 외 슬라이드 18.37

| 규칙 | 내용 |
|---|---|
| ① | 조회는 조건을 만족하는 키 값 전부를 잠근다 |
| ② | 조회 범위 **바로 다음 키 값**도 잠근다. 삽입·삭제 때도 다음 키 값을 잠근다 |
| ③ | 모드는 조회가 공유(S), 삽입·삭제·갱신이 배타(X) |

리프 노드 전체 대신 **값 단위**로 잠그므로 인덱스 잠금보다 동시성이 높다. 다음 키를 잠그는 이유는 간격을 지키기
위해서다. 조건 범위 안에 새 키가 들어오려면 그 키의 다음 키에 배타 잠금을 걸어야 하는데, 그 다음 키가 범위 안의
키이거나 범위 바로 다음 키이므로 조회가 이미 공유로 쥐고 있다.

MySQL 8.4 InnoDB는 이 규약을 **잠금 4종**으로 구현한다(17.7.1절). 인덱스 레코드에 거는 **레코드 잠금**, 레코드 사이에
거는 **간격 잠금**, 둘을 합친 **다음 키 잠금**(레코드 + 그 앞 간격), INSERT가 간격에 먼저 거는 **삽입 의도 잠금**이다.
간격 잠금은 삽입을 막는 용도뿐이라 간격 잠금끼리는 충돌하지 않는다.

## 도식

![조건 7 ≤ X ≤ 16 을 읽은 트랜잭션이 잠금 방식별로 막는 범위](fig/lock-coverage.svg)

> **출처**: [Silberschatz 7th ed. Ch.18 Concurrency Control 슬라이드 18.35~18.37 (키 3·5·8·11·14·18·24·38 예와 조건 7 ≤ X ≤ 16)](https://www.db-book.com/slides-dir/PDF-dir/ch18.pdf) · [Berenson et al. 1995 §2.3 Locking](https://arxiv.org/abs/cs/0701157)

답안지에는 키를 한 줄로 늘어놓고 그 아래 막대 세 줄만 그리면 된다. 핵심은 **② 막대가 ① 막대보다 양쪽으로 조금씩
넓다**는 것이다. 조건 밖의 6과 17을 삽입하려 해도 각각 다음 키 8과 18에 배타 잠금이 필요하고, 조회가 그 두 키를
공유로 쥐고 있어 막힌다. 이것이 술어를 키 구간으로 근사한 대가인 **거짓 충돌**이다.

## 비교

| 구분 | 테이블 잠금 | 술어 잠금 | 인덱스(리프) 잠금 | 다음 키 잠금 | SSI 술어 잠금 (PostgreSQL) |
|---|---|---|---|---|---|
| 잠그는 것 | 관계 전체 | 조건 | 훑은 리프 노드 | 범위의 키 값 + 다음 키 | 읽은 튜플·페이지·관계 |
| 팬텀 방지 | 된다 | 된다 | 된다 | 된다 | 된다 (사후 탐지) |
| 거짓 충돌 | 가장 많다 | 없다 | 리프 단위로 생긴다 | 범위 양끝에 생긴다 | 단위가 굵어지면 생긴다 |
| 충돌 판정 | 이름 비교 | 조건 간 교집합 판단 | 노드 비교 | 키 값 비교 | 쓰기 때 각 단위 확인 |
| 막는가 | 막는다 | 막는다 | 막는다 | 막는다 | **막지 않는다** |
| 대표 구현 | 대부분 DBMS | 일반 구현 드묾 | 교재의 규약 | MySQL InnoDB (RR) | PostgreSQL 9.1~ SERIALIZABLE |

마지막 열이 성격이 다르다. PostgreSQL의 SSI 잠금 관리자는 **SIREAD 잠금만** 저장하고 다른 모드가 없어 **대기를
만들지 않는다**. 쓰기 시점에 관계·페이지·튜플 순으로 겹치는 SIREAD 잠금이 있는지 보고 읽기-쓰기 의존(rw)을 기록할
뿐이다. B+-트리 인덱스의 간격은 지금은 **페이지 단위**로 잠그며, 논문은 다음 키 잠금으로 세분할 계획을 적었다
(Ports·Grittner 5.2절·5.2.1절). 의존이 두 번 이어진 위험 구조가 생기면 한 트랜잭션을 직렬화 실패로 되돌린다.

## 적용 시 고려사항

**① 인덱스가 잠금 범위를 정한다.** 다음 키 잠금은 훑은 인덱스 구간을 잠근다. 조건 컬럼에 쓸 인덱스가 없으면 전체를
훑으므로 사실상 테이블 전체의 간격이 잠기고, PostgreSQL도 순차 스캔이면 **관계 단위** 술어 잠금을 건다(PostgreSQL 16
문서 13.2.3절). 범위 조건이 있는 트랜잭션은 실행계획과 잠금 범위를 함께 본다.

**② 유일 인덱스의 동등 조회는 간격을 잠그지 않는다.** MySQL 문서는 유일 인덱스로 한 행을 찾는 동등 검색이면 레코드
잠금만 건다고 적는다. 같은 테이블이라도 조건 모양에 따라 잠금 범위가 크게 달라진다.

**③ 격리 수준이 간격 잠금을 켜고 끈다.** InnoDB는 READ COMMITTED에서 검색·인덱스 스캔의 간격 잠금을 끄고
외래 키·중복 키 검사에만 쓴다(17.7.1절). 동시성은 오르지만 잠금 읽기에서도 팬텀이 다시 생긴다.

**④ 막지 않는 방식은 메모리와 재시도로 값을 치른다.** PostgreSQL은 술어 잠금 표가 모자라면 세밀한 잠금을 굵은
단위로 올리고, 그만큼 직렬화 실패가 늘 수 있다. 승격 기준은 `max_pred_locks_per_transaction`(기본 64),
`max_pred_locks_per_relation`(기본 -2, 앞 값을 2로 나눈 수), `max_pred_locks_per_page`(기본 2)다(20.12절).
응용은 SQLSTATE 40001 재시도를 갖춰야 한다.

**⑤ 다차원 인덱스에는 다음 키가 없다.** MySQL 문서는 공간 인덱스에서는 "다음" 키를 정할 순서가 없어 다음 키 잠금 대신
MBR(minimum bounding rectangle, 도형을 감싸는 가장 작은 사각형) 값에 술어 잠금을 건다고 적는다. 같은 "술어 잠금"이라는 이름이 PostgreSQL의 SIREAD와 다른 뜻으로 쓰인다.

## 정리

- **술어 잠금** = 조건을 잠근다. 팬텀까지 덮고 거짓 충돌이 없지만, 조건 간 교집합 판정이 필요해 그대로는 드물다
- 근사 **4단계**: 테이블 → 인덱스 리프 → **다음 키**(키 + 다음 키) → 막지 않는 **SIREAD**(PostgreSQL SSI)
- 다음 키 규칙 **3가지**: 범위 키 잠금 · 다음 키 잠금 · 조회 S / 변경 X
- 암기 단서 — **"조건은 비싸니 키로, 키 사이는 다음 키로"**. 대가는 범위 양끝의 거짓 충돌

> 기출 답안: [기출문제 — 팬텀 충돌(Phantom Conflict)이 생기는 이유와 해결 기법](../../exam/2026-12-04-phantom-conflict-predicate-locking/index.md)
>
> 관련 개념: [충돌 직렬 가능성과 선행 그래프](../2026-11-08-conflict-serializability-precedence-graph/index.md) · [트랜잭션 ACID와 격리 수준](../2026-09-23-acid-and-isolation-levels/index.md)

## 참고 자료

- [H. Berenson et al., A Critique of ANSI SQL Isolation Levels, SIGMOD 1995 (arXiv:cs/0701157)](https://arxiv.org/abs/cs/0701157) — 2.3절 술어 잠금 정의·충돌 조건·항목 잠금과의 관계, Table 2 잠금 기반 격리 수준, Remark 6
- [Silberschatz·Korth·Sudarshan, Database System Concepts 7th ed. Ch.18 Concurrency Control 슬라이드](https://www.db-book.com/slides-dir/PDF-dir/ch18.pdf) — 18.33~18.34 팬텀 현상, 18.35 관계 데이터 항목 잠금, 18.36 인덱스 잠금 규약, 18.37 다음 키 잠금
- [D. R. K. Ports, K. Grittner, Serializable Snapshot Isolation in PostgreSQL, PVLDB 5(12), 2012 (arXiv:1208.4179)](https://arxiv.org/abs/1208.4179) — 5.2·5.2.1절 SIREAD 잠금 관리자, 인덱스 범위 잠금과 페이지 단위 B+-트리 잠금, 승격, 의도 잠금 불필요
- [MySQL 8.4 Reference Manual — 17.7.1 InnoDB Locking](https://dev.mysql.com/doc/refman/8.4/en/innodb-locking.html) — 레코드·간격·다음 키·삽입 의도 잠금, READ COMMITTED에서 간격 잠금 해제, 공간 인덱스의 술어 잠금
- [MySQL 8.4 Reference Manual — 17.7.4 Phantom Rows](https://dev.mysql.com/doc/refman/8.4/en/innodb-next-key-locking.html) — 다음 키 잠금으로 팬텀 행을 막는 방식
- [PostgreSQL 16 — 13.2 Transaction Isolation](https://www.postgresql.org/docs/16/transaction-iso.html) — 13.2.3 SERIALIZABLE의 술어 잠금, `SIReadLock`, 순차 스캔의 관계 단위 잠금, 승격
- [PostgreSQL 16 — 20.12 Lock Management](https://www.postgresql.org/docs/16/runtime-config-locks.html) — `max_pred_locks_per_transaction`·`max_pred_locks_per_relation`·`max_pred_locks_per_page` 기본값
