---
title: "기출문제 — 릴레이션 무결성 제약의 유형·사례·구현 방법"
date: 2026-12-11
categories: [PE]
subcategory: exam
track: exam
exam_kind: essay
tags: [정보관리기술사, 기출문제, database, integrity, constraints]
description: "도메인·개체·참조·사용자 정의 4유형을 주문 스키마 하나로 사례를 들어 보이고, 선언적 제약·절차적 구현·응용 계층 3가지 구현 방법을 검사 경로와 검사 시점으로 비교한 논술형 답안."
difficulty: 중급
environment: ["PostgreSQL 18 문서", "MySQL 8.4 Reference Manual", "SQL Server 2008 문서 (Data Integrity)", "ISO/IEC 9075-2:2023"]
verification: manual-only
verified: true
---

기출문제에서 릴레이션 무결성 제약을 묻는다. 유형을 나누고, 유형마다 사례를 들고, 그것을
어떻게 구현하는지까지 세 가지를 한꺼번에 요구한다. 유형 이름 네 개는 누구나 쓰므로 점수가
갈리는 자리는 뒤쪽이다. **사례가 위반 장면으로 제시되는가**, 그리고 **구현 방법을 "어디서
검사하느냐"로 나눠 각각이 무엇을 놓치는지 쓰는가**다.

> **실행 검증 없음.** 제품 공식 매뉴얼 근거로만 정리했다. 본문의 DDL은 문법 예시이며 실행 출력을 싣지 않았다.

---

## Ⅰ. 개요

### 가. 정의

**릴레이션 무결성 제약(Integrity Constraint)** 은 **릴레이션의 데이터가 항상 만족해야 하는
조건을 스키마에 정의해, 그 조건을 깨는 삽입·갱신·삭제를 DBMS가 거부하도록 만드는 규칙**이다.

### 나. 왜 DBMS에 맡기는가

같은 검사를 애플리케이션이 하면 **그 코드를 거치지 않는 경로**에서 검사가 빠진다. 배치 적재,
보정 스크립트, 두 번째 애플리케이션, 장애 대응 중 손으로 실행한 UPDATE가 그렇다. 한 번 빠지면
그 뒤로는 데이터가 조건을 만족한다고 가정할 수 없다. 엔진에 선언한 제약은 **어느 경로로
들어오든 같은 지점에서 검사**되므로 이 문제가 생기지 않는다.

## Ⅱ. 릴레이션 무결성 제약의 유형 — 4가지

### 가. 분류의 근거

네 갈래 분류는 SQL Server 문서의 데이터 무결성 항목이 가장 또렷하게 쓴다. 그 문서는 데이터
무결성을 개체·도메인·참조·사용자 정의 범주로 나누고 각각을 정의한다. 다만 **SQL 표준이 "네
가지"로 개수를 규정한 것은 아니다.** 교재에 따라 키 무결성이나 NULL 무결성을 따로 떼어 다섯
이상으로 세기도 한다. 답안에서는 네 유형을 뼈대로 쓰고, 키(유일성)는 개체 무결성 안에서 다룬다.

### 나. 유형별 정의 — 검사 범위가 좁은 순

| # | 유형 | 검사 범위 | 지키는 조건 | 대표 장치 |
|---|---|---|---|---|
| ① | **도메인 무결성** | 값 한 칸 | 속성 값이 정의된 도메인(자료형·범위·형식) 안에 있다 | 자료형 · `NOT NULL` · `CHECK` · `DEFAULT` · `CREATE DOMAIN` |
| ② | **개체 무결성** | 행 하나 | 기본키는 유일하고 널일 수 없다 | `PRIMARY KEY` · `UNIQUE` |
| ③ | **참조 무결성** | 표와 표 사이 | 외래키 값은 널이거나 부모 표에 존재한다 | `FOREIGN KEY ... REFERENCES` · 참조 동작 |
| ④ | **사용자 정의 무결성** | 그 바깥 | 앞의 셋으로 표현되지 않는 업무 규칙 | 행 안 규칙은 `CHECK`, 행 바깥 규칙은 트리거·프로시저 |

### 다. 유형마다 꼭 붙일 단서 3가지

- **널은 대부분의 제약을 통과한다.** PostgreSQL 18 문서는 CHECK가 참 또는 널(UNKNOWN)이면
  통과한다고 적는다. UNIQUE도 기본적으로 두 널을 서로 다르다고 보아 널 중복을 허용한다.
  **네 유형 중 널을 거부하는 것은 기본키뿐**이다
- **개체와 참조의 널 취급은 반대다.** 기본키는 널을 거부하고, 외래키는 널이면 부모에 짝이
  없어도 제약을 만족한다
- **사용자 정의 무결성은 선언으로 다 걸리지 않는다.** PostgreSQL은 검사 대상 행 바깥을 읽는
  CHECK를 지원하지 않는다고 밝히고, MySQL 8.4의 CHECK는 부질의·저장 함수·다른 표 참조를
  금지한다

## Ⅲ. 유형별 사례 — 주문 스키마 하나로

사례는 한 스키마 위에서 **위반 장면**으로 보이는 편이 채점자에게 빠르게 읽힌다.
고객(`customer`) — 주문(`orders`) — 주문항목(`order_line`) 세 표를 둔다.

![무결성 제약 4유형과 구현 계층 3가지](fig/constraint-types-to-implementation.svg)

> **출처**: [Data Integrity (SQL Server 2008 문서, 아카이브)](https://learn.microsoft.com/en-us/previous-versions/sql/sql-server-2008/ms184276%28v%3Dsql.100%29) — 4범주 분류, [PostgreSQL 18 §5.5 Constraints](https://www.postgresql.org/docs/18/ddl-constraints.html) — CHECK의 행 바깥 참조 제한과 트리거 권고

| 유형 | 사례 (지키는 규칙) | 이 제약이 거부하는 갱신 |
|---|---|---|
| 도메인 | 수량은 1 이상의 정수, 등급은 `일반`·`우수` 중 하나 | 수량 0인 주문항목, 등급 `VIP`인 고객 |
| 개체 | 고객번호는 유일하고 비어 있지 않다. 이메일은 유일하다 | 이미 있는 고객번호로 삽입, 고객번호 없는 고객 |
| 참조 | 주문의 고객번호는 고객 표에 있어야 한다 | 없는 고객번호로 주문 삽입, 주문이 남은 고객 삭제 |
| 사용자 정의 (행 안) | 배송일은 주문일보다 빠를 수 없다 | 배송일이 주문일 이전인 주문 |
| 사용자 정의 (행 바깥) | 미결제 주문 합계는 고객의 신용 한도를 넘지 않는다 | 한도를 넘기게 되는 주문 삽입 |

마지막 두 줄을 나눠 적는 것이 이 답안의 요점이다. **같은 사용자 정의 규칙이라도 한 행의
값만 보면 되는 것은 CHECK로 선언할 수 있고, 다른 행·다른 표를 읽어야 하는 것은 선언으로
걸 수 없다.** 구현 방법이 여기서 갈린다.

## Ⅳ. 구현 방법 — 3가지

### 가. 선언적 제약 (DDL)

테이블을 만들 때 열 수준·표 수준 제약으로 선언한다. 엔진이 검사 지점을 쥐므로 **모든 갱신
경로에서 같은 규칙이 적용**된다. 위 사례 중 행 바깥 규칙을 뺀 나머지는 전부 여기로 온다.

```sql
CREATE TABLE customer (
  customer_id  integer      PRIMARY KEY,                          -- 개체
  email        varchar(100) NOT NULL UNIQUE,                       -- 개체(후보키)
  grade        varchar(10)  NOT NULL CHECK (grade IN ('일반','우수')) -- 도메인
);
CREATE TABLE orders (
  order_id     integer PRIMARY KEY,
  customer_id  integer NOT NULL
               REFERENCES customer (customer_id) ON DELETE RESTRICT, -- 참조
  order_date   date NOT NULL,
  ship_date    date,
  CHECK (ship_date IS NULL OR ship_date >= order_date)               -- 사용자 정의(행 안)
);
```

선언적 제약에서 알고 써야 할 장치가 셋 있다.

- **참조 동작 5가지** — 부모가 지워지거나 키가 바뀔 때 `NO ACTION`(기본값)·`RESTRICT`·
  `CASCADE`·`SET NULL`·`SET DEFAULT` 중 하나로 처리한다. `NO ACTION`은 검사를 지연시킬 수
  있고 `RESTRICT`는 지연시킬 수 없다는 차이가 PostgreSQL 문서에 있다
- **검사 시점** — 기본은 문장마다 검사(`NOT DEFERRABLE`)다. `DEFERRABLE`로 선언한 제약만
  `SET CONSTRAINTS`로 커밋 때까지 미룰 수 있다. PostgreSQL 18 문서상 이것이 되는 것은
  `UNIQUE`·`PRIMARY KEY`·`REFERENCES`·`EXCLUDE`이고 **`NOT NULL`과 `CHECK`는 미룰 수 없다**
- **기존 데이터에 나중에 거는 방법** — PostgreSQL은 `ALTER TABLE ... ADD CONSTRAINT ...
  NOT VALID`로 새 행부터 검사하고, 기존 행은 `VALIDATE CONSTRAINT`로 따로 검증한다.
  검증 단계는 일반 읽기·쓰기를 막지 않는 잠금으로 수행된다. 외래키·CHECK·NOT NULL에만 쓸 수 있다

### 나. 절차적 구현 (트리거·저장 프로시저)

행 바깥을 읽어야 하는 규칙은 선언으로 못 거므로 DB 안의 절차 코드로 내려간다. 신용 한도
사례라면 주문 삽입 트리거가 그 고객의 미결제 합계를 계산해 한도를 넘으면 오류를 낸다.

이 방식은 **설계자가 검사의 빈틈을 직접 막아야 한다.**

- **동시성** — 두 트랜잭션이 각자 합계를 읽고 각자 한도 안이라고 판단하면 둘 다 들어간다.
  고객 행을 잠그고 검사하거나 직렬화 격리 수준(차례로 하나씩 실행한 것과 같은 결과를 보장하는 수준)을 써야 한다
- **검사 시점** — PostgreSQL의 `CREATE CONSTRAINT TRIGGER`는 `AFTER ... FOR EACH ROW`로만
  만들 수 있고, 일반 제약처럼 `DEFERRABLE`로 선언해 커밋 때 실행하도록 미룰 수 있다
- **CHECK로 흉내 내지 않는다** — 다른 표를 읽는 함수를 CHECK에 넣으면 간단한 시험은
  통과하지만 그 뒤의 정합성을 보장하지 못하고 덤프·복원이 실패할 수 있다고 PostgreSQL
  문서가 적는다. 같은 문서는 CHECK 조건이 같은 행에 대해 늘 같은 결과를 내야 한다(불변)고 가정한다

저장 프로시저로 구현할 때는 **해당 표의 직접 갱신 권한을 회수하고 프로시저로만 갱신**하게
해야 규칙이 모든 경로에 걸린다. 권한을 남겨 두면 프로시저를 우회한 갱신이 가능하다.

### 다. 응용 계층 구현

DB 밖에서 검사한다. 화면 입력 검증처럼 **사용자에게 빨리 알리려는** 검사와, 서비스마다
데이터베이스를 나눠 **외래키를 걸 수 없는** 경우의 보상 처리가 여기 속한다. 앞의 이유로
**그 코드를 거치는 경로에서만 지켜지므로** DB 제약을 대신하는 수단이 아니라 덧붙이는 수단으로
쓴다. DB를 나눈 경우에는 "항상 지켜진다"가 아니라 **어긋난 상태가 얼마 동안 허용되는지**를
설계값으로 정하고, 주기적인 대사(두 쪽 데이터를 맞춰 보는 점검)로 어긋남을 찾는다.

### 라. 구현 방법 비교

| 구분 | 선언적 제약 | 절차적 구현 | 응용 계층 |
|---|---|---|---|
| 검사 위치 | DBMS 엔진 | DBMS 안의 코드 | DBMS 밖 |
| 적용 경로 | 모든 갱신 경로 | 트리거는 모든 경로, 프로시저는 권한을 막았을 때만 | 그 코드를 거치는 경로만 |
| 표현 범위 | 값·행·표 사이 (행 바깥 조건 불가) | 표 여러 개에 걸친 조건 | 제한 없음 |
| 검사 시점 | 문장마다, 일부는 커밋 때로 지연 | 트리거 정의에 따라 (제약 트리거는 지연 가능) | 코드가 정한 때 |
| 동시성 처리 | 엔진이 처리 | 설계자가 잠금·격리 수준으로 처리 | 설계자가 처리 |
| 주로 맡는 유형 | 도메인·개체·참조·행 안 업무 규칙 | 행 바깥 업무 규칙 | 입력 검증, DB 분리 시 참조·업무 규칙 |

## Ⅴ. 결론

무결성 제약은 유형보다 **구현 위치**가 품질을 정한다. 원칙은 하나다. **선언으로 걸 수
있는 규칙은 반드시 선언으로 걸고, 행 바깥을 읽어야 하는 규칙만 트리거로 내리며, 응용
계층 검증은 그 위에 덧붙인다.** 아래로 내려갈수록 엔진이 해 주던 동시성 처리와 경로
통제를 설계자가 떠안는다.

정보시스템 설계 단계에서는 이를 위해 세 가지를 산출물로 남긴다. 논리 모델의 관계마다
참조 동작을 정한 **참조 동작 표**, 선언으로 걸지 못한 업무 규칙의 **구현 위치 목록**,
그리고 DB를 나눈 경우 **허용하는 불일치 기간과 대사 주기**다. 이 셋이 있어야 운영 중
"제약이 걸려 있는데 이상한 데이터가 있다"는 문제가 생겼을 때 어느 계층의 누락인지를
바로 좁힐 수 있다.

> 개념 정리: [무결성 제약의 네 종류 — 개체·참조·도메인·사용자 정의가 각각 막는 값](../../database/2026-11-02-integrity-constraints-four-kinds/index.md)
>
> 기출 답안: [기출문제 — 정보모델링의 참조 무결성: 구성요소 5가지와 위반 시 참조 동작](../2026-10-26-referential-integrity-information-modeling/index.md)

끝

## 답안 작성 메모

- **먼저 쓸 것**: 정의 한 줄과 **4유형 표**(검사 범위·조건·장치). 표 하나로 유형 문항의
  점수를 확보하고 바로 사례로 넘어간다.
- **점수가 갈리는 지점**: ① 사례를 **"이 제약이 거부하는 갱신"** 으로 쓰는 것. 규칙만 적으면
  정의를 반복한 것과 구분되지 않는다. ② 사용자 정의 규칙을 **행 안 / 행 바깥으로 나누고**
  그 경계에서 구현 방법이 바뀐다고 연결하는 것. ③ 구현 방법을 **검사 위치·적용 경로**로
  비교하는 표.
- **개수를 붙인다**: 유형 **4가지**, 구현 방법 **3가지**, 참조 동작 **5가지**, 단서 **3가지**.
- **시간이 모자라면**: `NOT VALID`·`VALIDATE CONSTRAINT`와 제약 트리거 설명을 버린다.
  DDL 예시는 `PRIMARY KEY`·`REFERENCES`·`CHECK` 세 줄로 줄인다. 유형 표·사례 표·비교 표와
  모식도는 지킨다. 모식도는 왼쪽 상자 넷, 오른쪽 상자 셋, 화살표면 3분 안에 그린다.
- **쓰지 말 것**: 제품 고유 문법을 뼈대로 세우지 않는다. 제품 차이(MySQL의 CHECK 금지 항목,
  PostgreSQL의 지연 가능 범위)는 **"구현마다 다르다"는 근거**로만 든다. 분류 개수를 표준의
  규정처럼 쓰지 않는다.

## 참고 자료

- [Data Integrity — SQL Server 2008 문서 (아카이브)](https://learn.microsoft.com/en-us/previous-versions/sql/sql-server-2008/ms184276%28v%3Dsql.100%29) — 개체·도메인·참조·사용자 정의 4범주와 각 정의 (1차)
- [PostgreSQL 18 Documentation §5.5 Constraints](https://www.postgresql.org/docs/18/ddl-constraints.html) — CHECK의 널 취급과 불변 가정, 행 바깥 참조 미지원과 트리거 권고, UNIQUE의 널 비교, 참조 동작, 자식 열 인덱스 (1차)
- [PostgreSQL 18 Documentation — ALTER TABLE](https://www.postgresql.org/docs/18/sql-altertable.html) — NOT VALID와 VALIDATE CONSTRAINT, 적용 가능한 제약 종류와 잠금 수준 (1차)
- [PostgreSQL 18 Documentation — CREATE TRIGGER](https://www.postgresql.org/docs/18/sql-createtrigger.html) — 제약 트리거의 AFTER ROW 조건과 지연 (1차)
- [PostgreSQL 18 Documentation — SET CONSTRAINTS](https://www.postgresql.org/docs/18/sql-set-constraints.html) — 지연 가능한 제약 종류, NOT NULL·CHECK 제외 (1차)
- [PostgreSQL 18 Documentation — CREATE TABLE](https://www.postgresql.org/docs/18/sql-createtable.html) — DEFERRABLE·INITIALLY 기본값, 참조 동작의 지연 차이 (1차)
- [MySQL 8.4 Reference Manual §15.1.20.6 CHECK Constraints](https://dev.mysql.com/doc/refman/8.4/en/create-table-check-constraints.html) — CHECK의 평가 규칙과 금지 항목 (1차)
- [ISO/IEC 9075-2:2023, Information technology — Database languages SQL — Part 2: Foundation](https://www.iso.org/standard/76584.html) — 무결성 제약의 규격. 원문은 유료라 확인하지 못했고 위 제품 매뉴얼로 동작을 확인했다 (1차)
