---
title: "Oracle 19c 인덱스를 못 타는 조건들 — SQLite와 같은 11가지를 나란히"
date: 2026-12-22
categories: [Database]
subcategory: oracle
track: product
tags: [oracle, index, explain-plan, optimizer]
description: "SQLite에서 인덱스가 무력화된 11가지 조건을 Oracle 19c에서 그대로 돌렸다. 조건식과 데이터 분포를 맞췄더니 네 자리에서 결론이 갈렸고, 그중 두 자리는 정반대였다."
difficulty: 중급
product: Oracle
product_version: "19c"
feature: index-usage
environment: ["Oracle Database 19c Enterprise Edition 19.3.0.0.0"]
verification: executed
verified: true
topic_id: or-021
---

<!-- related:start -->
> **같은 기능을 다른 환경에서 다룬 글** (`index-usage`)
> - [B-Tree 인덱스를 못 타는 조건들](../../sql-basics/2026-09-18-btree-index-not-used/index.md) — SQLite 3.49.1, Python 3.13.5, sqlite3 명령줄 도구 3.55.0
<!-- related:end -->

## 들어가며

이번 글에서는 SQLite로 재현했던 "인덱스를 못 타는 조건" 11가지를 Oracle 19c에서 그대로 돌려, 어느 자리에서 결론이 갈리는지 확인한다.

다음 상황을 가정해 보자. 사내 서비스 하나를 SQLite로 만든 시제품에서 Oracle로 옮기는 중이다. 옮기기 전 성능 점검에서 `WHERE lower(email) = ?` 같은 조건들이 인덱스를 못 탄다는 걸 알고 전부 고쳐 뒀다. 이제 Oracle로 옮겼으니 같은 점검을 다시 해야 하는데, 쿼리가 백 개가 넘는다. 이때 보통은 "인덱스 원리는 어디나 같으니 그대로 가져가면 된다"고 판단한다. 그런데 이번 측정에서 11개 중 **네 자리**가 갈렸고, 그중 두 자리는 **한쪽이 타고 다른 쪽이 못 타는 정반대**였다. 원리가 같아도 결론이 같지는 않다.

갈린 자리를 모르면 멀쩡한 쿼리를 고치거나, 고쳐야 할 쿼리를 그냥 둔다. 어느 쪽이든 점검을 한 번 더 돌리는 비용보다 비싸다.

## 개념

B-Tree 인덱스가 쓸모를 잃는 조건 자체는 엔진과 무관하다. **인덱스에 저장된 순서와 조건이 요구하는 순서가 어긋나면** 트리를 내려갈 수 없다. `email`로 정렬된 인덱스에서 `lower(email)`의 순서는 보장되지 않는다.

여기까지는 같다. 갈리는 것은 그다음 두 가지다.

- **무엇을 "순서가 맞는다"로 볼 것인가** — 비교 규칙(콜레이션)이 엔진마다 다르다. 같은 `LIKE 'abc%'`가 한쪽에서는 범위 조건이 되고 다른 쪽에서는 안 된다.
- **순서가 맞아도 쓸 것인가** — 비용 기반 옵티마이저는 "인덱스를 탈 수 있다"와 "타는 편이 싸다"를 따로 본다. 탈 수 있는데도 안 타는 선택이 정답일 때가 있다.

이 글의 네 자리는 전부 이 둘 중 하나에서 갈렸다.

## 구조

![SQLite와 Oracle 19c가 같은 조건에서 갈리는 네 지점](fig/plan-divergence.svg)

> **출처**: [Oracle Database SQL Tuning Guide 19c — Optimizer Access Paths](https://docs.oracle.com/en/database/oracle/oracle-database/19/tgsql/optimizer-access-paths.html)
> — 인덱스 범위 스캔·인덱스 고속 전체 스캔·인덱스 조인·인덱스 건너뛰기 스캔이 각각 어떤 조건에서
> 선택되는지와, 인덱스 조인이 `index$_join$` 뷰로 나타난다는 점을 이 문서에 근거해 그렸다.
> SQLite 쪽 동작은 [SQLite Query Planner — The LIKE Optimization](https://www.sqlite.org/optoverview.html#the_like_optimization)과
> 같은 문서의 [Skip-Scan](https://www.sqlite.org/optoverview.html#skipscan) 절을 근거로 했다.

## 동작 원리

### 접두 LIKE — 기본값이 반대다

`LIKE 'user12345%'`는 앞이 고정이라 범위 조건 `email >= 'user12345' AND email < 'user12346'`으로 바꿀 수 있다. 바꿀 수 있어야 인덱스를 탄다.

바꿀 수 있는지는 **`LIKE`의 비교 규칙과 인덱스의 정렬 규칙이 같은가**로 정해진다. SQLite의 `LIKE`는 기본적으로 ASCII 대소문자를 구분하지 않는데 인덱스는 `BINARY`로 정렬돼 있어, 기본 상태에서는 둘이 어긋나 변환이 막힌다. Oracle의 `LIKE`는 기본적으로 대소문자를 구분하고 인덱스도 같은 규칙으로 정렬되므로 변환이 그대로 된다.

그래서 **설정을 건드리지 않은 기본 상태에서 Oracle은 타고 SQLite는 못 탄다.** 더 눈에 띄는 것은 설정을 바꿨을 때다. SQLite에서 `PRAGMA case_sensitive_like = ON`을 주면 **못 타던 것이 타고**, Oracle에서 `NLS_COMP = LINGUISTIC`과 `NLS_SORT = BINARY_CI`를 주면 **타던 것이 못 탄다.** 방향이 반대다.

### 선행 컬럼을 생략했을 때

`(status, created_at)` 인덱스에 `WHERE created_at >= ?`만 주면 선행 컬럼이 빠진다. 이때 `status`의 서로 다른 값이 몇 개 안 되면, 그 값들을 하나씩 대입해 범위 탐색을 반복하는 **인덱스 건너뛰기 스캔**을 쓸 수 있다. 두 엔진 다 이 기능을 가지고 있다.

같은 데이터에서 SQLite는 썼고 Oracle은 쓰지 않았다. 기능이 없어서가 아니라 **비용 계산 결과가 달라서**다. 이 조건이 고른 행은 35,625행으로 전체의 18%다. 그 정도를 인덱스로 하나씩 집어 올리는 비용과 표를 통째로 읽는 비용을 견주면 후자가 싸다고 판단한 것이다.

### 인덱스 두 개를 조인해 커버링을 만든다

Oracle에만 나타난 계획이 하나 있다.

```text
>> EXPLAIN PLAN FOR SELECT user_id FROM app_user WHERE status = 'locked' AND created_at >= DATE '2025-07-29';
>> SELECT plan_table_output AS plan_line FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC'));
| Id  | Operation	       | Name			       |
----------------------------------------------------------------
|   0 | SELECT STATEMENT       |			       |
|   1 |  VIEW		       | index$_join$_001	       |
|   2 |   HASH JOIN	       |			       |
|   3 |    INDEX RANGE SCAN    | IX_APP_USER_STATUS_CREATED_AT |
|   4 |    INDEX FAST FULL SCAN| PK_APP_USER		       |
```

`SELECT user_id ... WHERE status = ? AND created_at >= ?`에서, 조건에 쓰는 컬럼은 복합 인덱스에 있고 뽑으려는 `user_id`는 기본 키 인덱스에 있다. 어느 한쪽만으로는 질의가 끝나지 않으므로 보통은 표를 다시 읽는다. Oracle은 대신 **두 인덱스를 rowid로 해시 조인해** 표 접근 없이 끝냈다.

SQLite에는 이 경로가 없다. 대신 SQLite의 인덱스 항목에는 rowid가 늘 붙어 있고 `user_id`가 rowid 그 자체라, 인덱스 하나만으로 이미 커버링이 된다. **같은 목적지에 다른 길로 간다.**

## 실습 예제

전체 소스: [`code/index_probe.sql`](code/index_probe.sql), 수행 기록: [`code/output.txt`](code/output.txt)

20만 행을 넣고 `status`를 `active` 70% · `dormant` 25% · `locked` 5%로 치우치게 만든 뒤, WHERE 절 표현만 바꿔 가며 잰다. **SQLite 판과 조건식·분포를 맞췄다.** 그래야 차이가 엔진에서 온 것인지 데이터에서 온 것인지 헷갈리지 않는다.

```sql
FOR i IN 1 .. labels.COUNT LOOP
    v_best := NULL;
    FOR r IN 1 .. 5 LOOP               -- 5회 중 최솟값을 쓴다
        v_rows := 0;
        v_t0 := SYSTIMESTAMP;
        OPEN c FOR qa(i);
        LOOP                           -- 마지막 행까지 실제로 읽는다
            FETCH c INTO v_id;
            EXIT WHEN c%NOTFOUND;
            v_rows := v_rows + 1;
        END LOOP;
        CLOSE c;
        v_ms := EXTRACT(SECOND FROM (SYSTIMESTAMP - v_t0)) * 1000;
        IF v_best IS NULL OR v_ms < v_best THEN v_best := v_ms; END IF;
    END LOOP;
END LOOP;
```

### 결과 `SELECT user_id`

| 케이스 | 결과행 | ms | 실행계획 |
|---|---:|---:|---|
| ① 단일 컬럼 등치 | 1 | 0.02 | `INDEX RANGE SCAN` + `TABLE ACCESS BY INDEX ROWID BATCHED` |
| ② 컬럼에 함수 적용 | 1 | 37.05 | **`TABLE ACCESS FULL`** |
| ③ 컬럼에 연산 적용 | 35,340 | 92.71 | **`TABLE ACCESS FULL`** |
| ④ 접두 LIKE | 10 | 0.05 | `INDEX RANGE SCAN` |
| ⑤ 접두 LIKE (`NLS_COMP=LINGUISTIC`) | 10 | 56.41 | **`TABLE ACCESS FULL`** |
| ⑥ 선행 와일드카드 LIKE | 2 | 47.49 | **`TABLE ACCESS FULL`** |
| ⑦ 복합 인덱스 선행 컬럼 사용 | 2,850 | 14.95 | `HASH JOIN` + `INDEX RANGE SCAN` + `INDEX FAST FULL SCAN` |
| ⑧ 복합 인덱스 선행 컬럼 생략 | 35,625 | 79.03 | **`TABLE ACCESS FULL`** |
| ⑨ 선택도가 낮은 등치 | 140,000 | 291.25 | **`TABLE ACCESS FULL`** |
| ⑩ 부정 조건 | 199,999 | 414.61 | **`TABLE ACCESS FULL`** |
| ⑪ OR 로 묶인 서로 다른 인덱스 | 40,001 | 93.21 | **`TABLE ACCESS FULL`** |

(계획 칸은 `DBMS_XPLAN.DISPLAY` 가 찍은 `Operation` 값이다. 전체 트리는 기록에 그대로 있다.)

`SELECT login_name`으로 바꿔 표 재접근이 필요하게 만들어도 **계획은 하나도 바뀌지 않았다.** ⑨는 291.25ms에서 291.26ms, ⑩은 414.61ms에서 417.64ms로 시간만 움직였다. 이미 표를 통째로 읽고 있었으므로 뽑는 컬럼이 늘어도 할 일이 같다.

## 다른 환경에서는

같은 11개 케이스의 결론을 나란히 둔다. SQLite 쪽 값은 [B-Tree 인덱스를 못 타는 조건들](../../sql-basics/2026-09-18-btree-index-not-used/index.md)에서 가져왔다.

| 케이스 | SQLite 3.49.1 | Oracle 19c | |
|---|---|---|---|
| ① 단일 컬럼 등치 | 사용 | 사용 | |
| ② 컬럼에 함수 적용 | 미사용 | 미사용 | |
| ③ 컬럼에 연산 적용 | 미사용 | 미사용 | |
| ④ 접두 LIKE (기본) | **미사용** | **사용** | ← |
| ⑤ 접두 LIKE (비교 규칙 변경) | **사용** | **미사용** | ← |
| ⑥ 선행 와일드카드 LIKE | 미사용 | 미사용 | |
| ⑦ 복합 인덱스 선행 컬럼 사용 | 사용 | 사용 (인덱스 조인) | |
| ⑧ 복합 인덱스 선행 컬럼 생략 | **사용** (건너뛰기 스캔) | **미사용** | ← |
| ⑨ 선택도가 낮은 등치 | **사용** | **미사용** | ← |
| ⑩ 부정 조건 | 미사용 | 미사용 | |
| ⑪ OR 로 묶인 서로 다른 인덱스 | 사용 (다중 인덱스 OR) | 미사용 | |

**시간은 견주지 않는다.** 장비도 엔진도 달라서 ms 를 맞대면 아무것도 알 수 없다. 견줄 것은 "탔는가"와 "왜 그렇게 정했는가"다.

⑨가 두 글을 잇는 자리다. SQLite 판에서는 인덱스를 탄 ⑨가 표 재접근이 필요한 질의에서 **84.92ms로, 인덱스를 안 탄 ⑩(63.10ms)보다 느렸다.** 전체의 70%를 고르는 조건에 인덱스를 쓰면 행마다 표로 되돌아가느라 더 비싸진다는 것이 그 글의 결론 중 하나였다. Oracle은 같은 자리에서 애초에 인덱스를 고르지 않았다. **그쪽 글이 함정이라고 적은 지점을, 이쪽 옵티마이저는 통계를 보고 피해 간다.**

⑧도 같은 성격이다. SQLite는 건너뛰기 스캔으로 탔지만 선행 컬럼을 제대로 쓴 ⑦보다 22배 느렸다. Oracle은 그 선택지를 두고도 표를 통째로 읽는 쪽을 골랐다.

## 실무에서 주의할 점

**비교 규칙을 세션에서 바꾸면 인덱스가 통째로 무력해진다.** `NLS_COMP = LINGUISTIC`은 대소문자를 무시한 검색을 쉽게 해 주지만, 그 세션의 모든 문자열 비교가 일반 인덱스와 어긋난다. ⑤가 0.05ms에서 56.41ms로 간 것이 그 값이다. 이 설정을 쓸 거라면 `NLSSORT` 기반 함수 기반 인덱스를 따로 만들어야 한다.

**함수 조건은 함수 기반 인덱스로 되살린다.** ②의 `lower(email)`은 표를 통째로 읽었지만, `CREATE INDEX ... ON app_user(lower(email))`을 만들자 같은 질의가 `INDEX RANGE SCAN`으로 바뀌었다. 다만 인덱스가 하나 더 느는 비용과 쓰기 비용을 같이 본다. 조건식을 고칠 수 있으면 그쪽이 먼저다.

**"인덱스를 안 탔다"를 바로 문제로 보지 않는다.** ⑧⑨⑪에서 Oracle이 표를 통째로 읽은 것은 통계를 보고 내린 판단이다. 힌트로 억지로 태우기 전에 그 판단의 근거부터 본다. 통계가 낡아 행 수 추정이 틀렸다면 고칠 것은 힌트가 아니라 통계다. 이 글의 측정도 `DBMS_STATS.GATHER_TABLE_STATS` 를 돌린 뒤에 잰 값이다.

**계획은 값에 따라 달라진다.** 이 글은 `EXPLAIN PLAN` 이 실제 값을 보고 판단하도록 전부 리터럴로 썼다. 응용에서 바인드 변수를 쓰면 첫 실행의 값으로 정해진 계획이 재사용될 수 있어(bind peeking), 같은 쿼리가 여기 표와 다르게 돌 수 있다.

## 정리

- 인덱스가 무력해지는 **원리**는 엔진과 무관하지만, **결론**은 11개 중 네 자리에서 갈렸다.
- 접두 LIKE는 기본값이 반대다. Oracle은 타고 SQLite는 못 탄다. 비교 규칙을 바꾸면 그 방향도 서로 반대로 뒤집힌다.
- 선행 컬럼 생략과 낮은 선택도에서 SQLite는 인덱스를 탔고 Oracle은 표를 통째로 읽었다. 기능이 없어서가 아니라 비용 계산 결과다.
- Oracle은 인덱스 두 개를 해시 조인해 표 접근을 피하는 경로를 쓴다. SQLite는 인덱스에 늘 붙어 있는 rowid로 같은 일을 한다.
- 엔진을 옮길 때 **조건식만 그대로 가져가면 점검을 한 번 더 해야 한다.** 고칠 필요가 없어진 자리와 새로 고쳐야 하는 자리가 함께 생긴다.

## 참고 자료

- [Oracle Database SQL Tuning Guide 19c — Optimizer Access Paths](https://docs.oracle.com/en/database/oracle/oracle-database/19/tgsql/optimizer-access-paths.html)
- [Oracle Database SQL Tuning Guide 19c — Query Optimizer Concepts](https://docs.oracle.com/en/database/oracle/oracle-database/19/tgsql/query-optimizer-concepts.html)
- [Oracle Database Globalization Support Guide 19c — Linguistic Sorting and Matching](https://docs.oracle.com/en/database/oracle/oracle-database/19/nlspg/linguistic-sorting-and-matching.html)
- [SQLite Query Optimizer Overview — The LIKE Optimization](https://www.sqlite.org/optoverview.html#the_like_optimization)
- [SQLite Query Optimizer Overview — Skip-Scan](https://www.sqlite.org/optoverview.html#skipscan)
