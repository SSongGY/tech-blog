---
title: "기출문제 — 정적 SQL과 동적 SQL의 비교"
date: 2026-12-18
categories: [PE]
subcategory: exam
track: exam
exam_kind: short
tags: [정보관리기술사, 기출문제, sql, dynamic-sql, sql-injection]
description: "SQL 문장이 확정되는 시점을 기준으로 정적 SQL과 동적 SQL을 정의하고, 검증 시점·바인드·계획 재사용·보안 항목을 Oracle 19c와 PostgreSQL 16 문서로 비교한 단답형 답안."
difficulty: 중급
environment: ["Oracle Database 19c PL/SQL Language Reference", "PostgreSQL 16 문서 (PL/pgSQL 43.5.4·43.11.2, PREPARE, ECPG 36.5)"]
verification: manual-only
verified: true
---

기출문제는 정적 SQL과 동적 SQL의 차이를 묻는다. 정의만 쓰면 감점이다. **언제 문장이 확정되고,
그 차이가 검증·성능·보안에 어떻게 이어지는지**를 표로 대비해 쓴다.

> **실행 검증 없음.** Oracle 19c와 PostgreSQL 16 공식 문서의 서술만 근거로 정리했다. 두 제품에서 직접
> 실행한 출력은 싣지 않았다. 권한 검사 방식(definer·invoker 권한)은 읽은 문서에 서술이 없어 쓰지 않았다.

---

## Ⅰ. 정의

- **정적 SQL(Static SQL)**: 프로그램 소스에 **SQL 문장을 직접 써 넣는 방식**이다. Oracle 문서는 PL/SQL 문장 안에 SQL 문법을 곧바로 쓰게 하는 기능이라고 적는다.
- **동적 SQL(Dynamic SQL)**: **실행 시점에 SQL 문장을 만들어 수행하는 프로그래밍 방식**이다(Oracle 문서의 정의).

## Ⅱ. 모식도와 비교

![정적 SQL과 동적 SQL의 처리 시점](fig/static-vs-dynamic.svg)

> **출처**: [Oracle Database 19c PL/SQL Language Reference — Static SQL](https://docs.oracle.com/en/database/oracle/oracle-database/19/lnpls/static-sql.html) · [Dynamic SQL](https://docs.oracle.com/en/database/oracle/oracle-database/19/lnpls/dynamic-sql.html) · [PostgreSQL 16 — PL/pgSQL 43.11.2 Plan Caching](https://www.postgresql.org/docs/16/plpgsql-implementation.html)

| 항목 | 정적 SQL | 동적 SQL |
|---|---|---|
| ① 문장 확정 | 작성 시점(소스에 고정) | 실행 시점(문자열 조립) |
| ② 오류 발견 | 컴파일 때 객체·권한 검증(Oracle) | 실행해야 발견 |
| ③ 식별자 | 테이블·컬럼명을 바꿀 수 없다 | 실행 중에 바꿀 수 있다 |
| ④ 값 전달 | PL/SQL 변수가 바인드 자리에 들어간다 | `USING` 바인드 변수 |
| ⑤ 계획 재사용 | PostgreSQL PL/pgSQL은 계획을 캐시할 수 있다 | `EXECUTE`는 캐시 없이 매번 계획(PostgreSQL) |
| ⑥ 보안 | 문장이 고정돼 주입 여지가 작다 | 문자열 연결 시 SQL 주입 위험 |

- ① Oracle 문서는 SQL 텍스트가 컴파일 때 알려지지 않거나 정적 SQL로 지원되지 않을 때 동적 SQL을 쓰고, 그 외에는 정적 SQL을 쓰라고 안내한다.
- ② 정적 SQL은 컴파일이 성공하면 참조 객체가 유효하고 필요한 권한이 있음을 확인하며, 스키마 객체 의존성이 생긴다(Oracle).
- ③ 정적 SQL이 PL/SQL 변수를 받는 자리는 바인드 자리뿐이다. 테이블·컬럼명은 `EXECUTE IMMEDIATE`로 처리한다.
- ⑤ PostgreSQL 문서는 `EXECUTE`로 실행한 명령에는 계획 캐시가 없다고 적는다. 대신 `PREPARE`로 준비한 문장은 세션 동안 유지돼 재사용된다.
- ⑥ Oracle 문서는 SQL 주입을 막는 가장 효과적인 방법으로 바인드 변수(값의 자리를 비워 두고 실행할 때 넘기는 변수)를 든다.

### 동적 SQL의 구현 방식

Oracle은 **2가지**를 제공한다. 네이티브 동적 SQL(`EXECUTE IMMEDIATE`)은 작성이 쉽고 문서상 더 빠르다.
`DBMS_SQL` 패키지는 SELECT 목록이나 바인드 자리가 실행 때까지 정해지지 않을 때 쓴다.
PostgreSQL은 PL/pgSQL의 `EXECUTE`, 내장 SQL(ECPG)의 `PREPARE`와 `EXECUTE ... USING`을 쓴다.

## Ⅲ. 고려사항

1. **값만 바뀌면 정적 SQL을 쓴다.** 검증과 의존성 관리를 컴파일러가 해 준다
2. **식별자가 변할 때만 동적 SQL을 쓴다.** 값은 문자열로 잇지 않고 바인드 변수로 넘긴다
3. **식별자는 검증한다.** Oracle은 `DBMS_ASSERT` 같은 함수와 사전 조회로 이름을 확인하고, PostgreSQL은 `format()`의 `%I`로 인용한다
4. **오류 처리를 따로 둔다.** 동적 SQL은 실행해야 오류가 드러나므로 예외 처리와 테스트가 더 필요하다

끝

## 답안 작성 메모

- **먼저 쓸 것**: 정의 두 줄과 "문장 확정 시점" 한 줄 도식. 이 문제는 비교표가 점수의 중심이다.
- **점수가 갈리는 지점**: 차이를 "유연성"으로만 끝내지 말고 **검증 시점·보안(바인드)** 까지 쓰는 것.
- **시간이 모자라면**: 표 ①②④⑥만 남긴다. 구현 방식 절은 버린다.
- **쓰지 않은 것**: 속도 차이 수치, 권한(definer·invoker) 처리는 근거 문서를 못 읽어 뺐다.
- **개수 정리**: 비교 항목 6, 구현 방식 2(Oracle), 고려사항 4.

## 참고 자료

- [Oracle Database 19c PL/SQL Language Reference — PL/SQL Static SQL, PL/SQL Dynamic SQL, SQL Injection](https://docs.oracle.com/en/database/oracle/oracle-database/19/lnpls/static-sql.html) — 정의와 바인드·주입 방어 (공식 문서)
- [PostgreSQL 16 — PL/pgSQL 43.5.4 Executing Dynamic Commands](https://www.postgresql.org/docs/16/plpgsql-statements.html#PLPGSQL-STATEMENTS-EXECUTING-DYN) — `EXECUTE`, `format()` (공식 문서)
- [PostgreSQL 16 — PL/pgSQL 43.11.2 Plan Caching](https://www.postgresql.org/docs/16/plpgsql-implementation.html) — 계획 캐시 (공식 문서)
- [PostgreSQL 16 — PREPARE](https://www.postgresql.org/docs/16/sql-prepare.html) — 준비된 문장의 범위 (공식 문서)
