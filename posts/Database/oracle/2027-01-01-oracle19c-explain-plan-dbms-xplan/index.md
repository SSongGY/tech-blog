---
title: "Oracle 19c 실행계획 보기 — EXPLAIN PLAN과 DBMS_XPLAN"
date: 2027-01-01
categories: [Database]
subcategory: oracle
track: product
tags: [oracle, explain-plan, dbms-xplan, autotrace, sql]
description: "Oracle 19c에서 실행계획을 보는 세 경로(EXPLAIN PLAN과 DISPLAY, DISPLAY_CURSOR, SQL*Plus AUTOTRACE)를 기본 권한만 가진 계정으로 직접 돌렸다. EXPLAIN PLAN은 문장을 수행하지 않았고 ROLLBACK 하면 계획도 사라졌다. AUTOTRACE TRACEONLY EXPLAIN은 UPDATE를 실제로 수행했다."
difficulty: 중급
product: Oracle
product_version: "19c"
feature: explain-plan
environment: ["Oracle Database 19c Enterprise Edition 19.3.0.0.0"]
verification: executed
verified: true
topic_id: or-008
---

<!-- related:start -->
> **같은 기능을 다른 환경에서 다룬 글** (`explain-plan`)
> - [실행계획의 비용(cost)은 무엇을 세는 숫자인가](../../sql-basics/2026-09-30-optimizer-cost-stale-statistics/index.md) — SQLite 3.49.1, Python 3.13.5, Windows 11
> - [EXPLAIN QUERY PLAN 읽는 법 — 표를 전부 읽는지 일부만 읽는지 구분하기](../../sql-basics/2026-10-08-explain-query-plan-reading/index.md) — SQLite 3.49.1, Python 3.13.5, Windows 11
> - [Tibero 7 실행계획 보기 — EXPLAIN PLAN과 DBMS_XPLAN](../../tibero/2026-09-30-tibero7-explain-plan-dbms-xplan/index.md) — Tibero 7
<!-- related:end -->

## 들어가며

이번 글에서는 Oracle 19c에서 실행계획을 보는 세 가지 방법과, 각각이 무엇을 보여 주고 무엇을 요구하는지를 다룬다.

다음 상황을 가정해 보자. 개발 계정으로 느린 조회의 계획을 보려고 `EXPLAIN PLAN`을 돌린다. 계획에는 테이블 전체 읽기와 예측 10,000행이 나온다. 그런데 그 조건에 맞는 행은 실제로 200건이다. 실제 행 수가 찍힌 계획을 보려고 `DBMS_XPLAN.DISPLAY_CURSOR`를 부르면 계획 대신 권한이 없다는 한 줄이 나온다. 여기서 대개는 조건을 하나씩 떼어 `COUNT(*)`를 따로 돌려 가며 예측과 실제를 손으로 맞춘다. 계획의 단계가 다섯이면 조회도 다섯 번이다. 세 경로가 각각 어디를 읽고 어떤 권한이 필요한지 알면, 어느 경로를 쓸 수 있고 무엇을 요청해야 하는지가 한 번에 정해진다.

## 개념

실행계획은 옵티마이저(실행계획을 고르는 엔진 구성요소)가 문장을 어떤 순서와 방법으로 처리할지 정한 결과다. Oracle 19c에서 이것을 보는 경로는 세 가지다.

| 경로 | 쓰는 문장 | 보는 대상 |
|---|---|---|
| ① `EXPLAIN PLAN` + `DISPLAY` | `EXPLAIN PLAN FOR 문장` 뒤 `DBMS_XPLAN.DISPLAY` | 옵티마이저가 지금 고를 계획 |
| ② `DISPLAY_CURSOR` | 문장을 수행한 뒤 `DBMS_XPLAN.DISPLAY_CURSOR` | 이미 수행한 문장이 실제로 쓴 계획 |
| ③ SQL\*Plus `AUTOTRACE` | `SET AUTOTRACE …` 뒤 문장 수행 | 수행 결과에 붙는 계획과 세션 통계 |

`DBMS_XPLAN`에는 이 밖에도 AWR(Automatic Workload Repository, 성능 정보를 주기적으로 모아 두는 저장소), SQL 튜닝 세트, SQL 계획 기준선의 계획을 보여 주는 함수가 있다. 이 글은 위 세 경로만 다룬다.

①과 ②의 차이는 **문장을 수행하는가**에 있다. SQL Tuning Guide는 수행 환경과 `EXPLAIN PLAN` 환경이 달라 두 계획이 다를 수 있다고 적는다. ①은 예측이고, ②는 수행한 기록이다.

## 구조

![Oracle 19c에서 실행계획을 보는 세 경로](fig/plan-three-paths.svg)

> **출처**: ①과 ②가 읽는 곳은 [Oracle Database 19c SQL Tuning Guide — Explaining and Displaying Execution Plans](https://docs.oracle.com/en/database/oracle/oracle-database/19/tgsql/generating-and-displaying-execution-plans.html#GUID-948FF9B7-F728-46C3-98B4-AC3EFD362E65)의 About PLAN_TABLE 절과 DBMS_XPLAN Display Functions 표, ②의 권한은 [PL/SQL Packages and Types Reference — DBMS_XPLAN](https://docs.oracle.com/en/database/oracle/oracle-database/19/arpls/DBMS_XPLAN.html#GUID-0EE333AF-E9AC-40A4-87D5-F6CF59D6C47B)의 보안 모델, ③이 계획을 만드는 방법은 [SQL\*Plus User's Guide — About Tracing Statements](https://docs.oracle.com/en/database/oracle/oracle-database/19/sqpug/tuning-SQL-Plus.html#GUID-1425180A-9917-429E-B908-B217C0CAC3DD)를 따랐다. 수행 여부와 "기본 권한만으로 됐다", "통계는 PLUSTRACE 롤이 필요하다"는 아래 실습에서 확인한 것이다.

## 동작 원리

### EXPLAIN PLAN은 계획을 테이블에 넣는 DML이다

`EXPLAIN PLAN`은 계획의 단계마다 한 행씩 `PLAN_TABLE`에 넣는다. SQL Tuning Guide는 이 문장이 DDL이 아니라 DML이고, 암묵적으로 커밋하지 않는다고 적는다. `PLAN_TABLE`은 실제 테이블이 아니라 `SYS.PLAN_TABLE$`을 가리키는 공용 시노님(다른 객체를 가리키는 이름)이고, 그 대상은 전역 임시 테이블이다. 그래서 세션마다 자기 계획만 보인다.

`DBMS_XPLAN.DISPLAY`는 이 테이블을 읽어 사람이 읽는 모양으로 바꾼다. 인자는 넷이다. `table_name`(기본 `PLAN_TABLE`), `statement_id`(기본 `NULL`), `format`(기본 `TYPICAL`), `filter_preds`다. `statement_id`가 `NULL`이면 가장 최근에 `EXPLAIN PLAN`을 한 문장의 계획이 나온다.

### DISPLAY_CURSOR는 커서 캐시를 읽는다

수행한 문장의 계획은 공유 SQL 영역에 남고 `V$SQL_PLAN` 뷰로 보인다. `DISPLAY_CURSOR(sql_id, cursor_child_no, format)`은 이것을 읽는다. `sql_id`가 `NULL`이면 그 세션이 마지막으로 수행한 커서의 계획이 나온다.

단계별 실제 행 수 같은 수행 통계는 따로 모아야 한다. `DBMS_XPLAN` 설명서는 `GATHER_PLAN_STATISTICS` 힌트를 쓰거나 `STATISTICS_LEVEL` 파라미터를 `ALL`로 두라고 적는다. 그러면 형식 `ALLSTATS LAST`로 예측 행 수(`E-Rows`)와 실제 행 수(`A-Rows`)를 한 계획에서 볼 수 있다.

이 함수는 부른 사용자의 권한으로 돈다. 설명서는 `V$SQL_PLAN`, `V$SESSION`, `V$SQL_PLAN_STATISTICS_ALL`, `V$SQL`에 대한 `SELECT` 또는 `READ` 권한이 필요하다고 적는다.

### 형식 문자열

`format`은 묶음 하나에 세부 항목을 더하거나 빼는 식으로 쓴다. 묶음은 네 가지다.

| 묶음 | 설명서가 적은 내용 |
|---|---|
| `BASIC` | 단계 번호, 연산 이름, 옵션만 |
| `TYPICAL` | 기본값. 예측 행 수·바이트·비용이 붙는다. `PROJECTION`, `ALIAS`, `REMOTE`만 빠진다 |
| `SERIAL` | `TYPICAL`에서 병렬 정보를 뺀 것 |
| `ALL` | `TYPICAL`에 `PROJECTION`, `ALIAS`, `REMOTE`를 더한 것 |

세부 항목은 `ROWS`, `BYTES`, `COST`, `PARTITION`, `PARALLEL`, `PREDICATE`, `PROJECTION`, `ALIAS`, `REMOTE`, `NOTE`이고, 앞에 `-`를 붙이면 뺀다. `DISPLAY_CURSOR`에는 수행 통계용 `IOSTATS`, `MEMSTATS`, `ALLSTATS`, `LAST`가 더 있다.

## 실습 예제

전체 소스: [`code/explain_plan.sql`](code/explain_plan.sql), 수행 기록: [`code/output.txt`](code/output.txt)

사원 20,000행을 만든다. 부서는 100개이고, `status`는 100행에 하나만 `LEAVE`다. 통계는 히스토그램(값별 분포 통계) 없이 모은다.

```sql
SET LINESIZE 100
SET PAGESIZE 100
COLUMN plan_line FORMAT A96

CREATE TABLE xp_emp (
  emp_id   NUMBER       NOT NULL,
  emp_name VARCHAR2(20) NOT NULL,
  dept_id  NUMBER       NOT NULL,
  status   VARCHAR2(10) NOT NULL,
  CONSTRAINT pk_xp_emp PRIMARY KEY (emp_id)
);
INSERT INTO xp_emp
SELECT LEVEL, 'EMP' || LEVEL, MOD(LEVEL, 100) + 1,
       CASE WHEN MOD(LEVEL, 100) = 0 THEN 'LEAVE' ELSE 'ACTIVE' END
  FROM dual CONNECT BY LEVEL <= 20000;
COMMIT;
CREATE INDEX ix_xp_emp_dept ON xp_emp (dept_id);
CREATE INDEX ix_xp_emp_status ON xp_emp (status);
EXEC DBMS_STATS.GATHER_TABLE_STATS(USER, 'XP_EMP', method_opt => 'FOR ALL COLUMNS SIZE 1')
```

예제 계정의 권한은 아래가 전부다. 롤은 하나도 없다.

```sql
SELECT privilege FROM session_privs ORDER BY privilege;
```

**실행 결과**

```text
PRIVILEGE
----------------------------
CREATE PROCEDURE
CREATE SEQUENCE
CREATE SESSION
CREATE TABLE
CREATE VIEW

5 rows selected.
```

### 1. EXPLAIN PLAN과 DISPLAY

```sql
EXPLAIN PLAN FOR
SELECT emp_name FROM xp_emp WHERE dept_id = 7;
SELECT plan_table_output AS plan_line FROM TABLE(DBMS_XPLAN.DISPLAY);
```

**실행 결과**

```text
Explained.

PLAN_LINE
------------------------------------------------------------------------------------------------
Plan hash value: 1923855983

----------------------------------------------------------------------------
| Id  | Operation         | Name   | Rows  | Bytes | Cost (%CPU)| Time     |
----------------------------------------------------------------------------
|   0 | SELECT STATEMENT  |        |   200 |  2400 |    23   (0)| 00:00:01 |
|*  1 |  TABLE ACCESS FULL| XP_EMP |   200 |  2400 |    23   (0)| 00:00:01 |
----------------------------------------------------------------------------

Predicate Information (identified by operation id):
---------------------------------------------------

   1 - filter("DEPT_ID"=7)
```

권한을 따로 받지 않고도 됐다. `Id` 앞의 `*`는 그 단계에 조건식이 있다는 표시이고, 조건식은 아래 `Predicate Information`에 같은 번호로 나온다. `Rows`는 옵티마이저의 예측이다. 이 문장은 수행되지 않았다.

`PLAN_TABLE`이 무엇인지도 조회로 확인했다.

```sql
SELECT synonym_name, table_owner, table_name FROM all_synonyms
 WHERE synonym_name = 'PLAN_TABLE' AND owner = 'PUBLIC';
SELECT table_name, temporary, duration FROM all_tables
 WHERE owner = 'SYS' AND table_name = 'PLAN_TABLE$';
```

**실행 결과**

```text
SYNONYM_NAME   TABLE_OWNER  TABLE_NAME
-------------- ------------ --------------
PLAN_TABLE     SYS          PLAN_TABLE$

TABLE_NAME     TEMPORARY DURATION
-------------- --------- ----------------
PLAN_TABLE$    Y         SYS$SESSION
```

`DURATION`이 `SYS$SESSION`이므로 커밋한 행은 세션이 끝날 때까지 남는다.

### 2. STATEMENT_ID로 계획을 구별한다

```sql
EXPLAIN PLAN SET STATEMENT_ID = 'by_dept' FOR
SELECT emp_name FROM xp_emp WHERE dept_id = 7;
EXPLAIN PLAN SET STATEMENT_ID = 'by_pk' FOR
SELECT emp_name FROM xp_emp WHERE emp_id = 7;
SELECT plan_table_output AS plan_line FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC'));
SELECT plan_table_output AS plan_line FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, 'by_dept', 'BASIC'));
```

**실행 결과**

```text
PLAN_LINE
------------------------------------------------------------------------------------------------
Plan hash value: 3433912907

-------------------------------------------------
| Id  | Operation                   | Name      |
-------------------------------------------------
|   0 | SELECT STATEMENT            |           |
|   1 |  TABLE ACCESS BY INDEX ROWID| XP_EMP    |
|   2 |   INDEX UNIQUE SCAN         | PK_XP_EMP |
-------------------------------------------------

PLAN_LINE
------------------------------------------------------------------------------------------------
Plan hash value: 1923855983

------------------------------------
| Id  | Operation         | Name   |
------------------------------------
|   0 | SELECT STATEMENT  |        |
|   1 |  TABLE ACCESS FULL| XP_EMP |
------------------------------------
```

`statement_id`를 `NULL`로 두면 마지막에 넣은 `by_pk`가 나오고, 이름을 주면 그 계획이 나온다. 이름 없이 `EXPLAIN PLAN`을 여러 번 하면 앞의 계획은 테이블에 남아 있어도 `DISPLAY`로는 고를 수 없다.

### 3. 형식을 바꾼다

`by_dept` 계획을 세 가지 형식으로 출력했다. 나온 항목은 다음과 같다.

| `format` | 계획 표의 컬럼 | 표 아래에 붙은 것 |
|---|---|---|
| `'BASIC +PREDICATE +ROWS'` | Id, Operation, Name, Rows | Predicate Information |
| `'TYPICAL -BYTES -COST'` | Id, Operation, Name, Rows, Time | Predicate Information |
| `'ALL'` | Id, Operation, Name, Rows, Bytes, Cost, Time | Query Block Name / Object Alias, Predicate Information, Column Projection Information |

없는 항목 이름을 쓰면 오류가 아니라 결과 행으로 알려 준다.

```sql
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, 'by_dept', 'BASIC +NOSUCH'));
```

**실행 결과**

```text
PLAN_LINE
------------------------------------------------------------------------------------------------
Error: format 'BASIC +NOSUCH' not valid for DBMS_XPLAN.DISPLAY()

1 row selected.
```

`ORA-` 오류가 아니므로 스크립트의 오류 검사에 걸리지 않는다.

### 4. EXPLAIN PLAN은 문장을 수행하지 않는다

```sql
EXPLAIN PLAN SET STATEMENT_ID = 'upd' FOR
UPDATE xp_emp SET status = 'LEAVE' WHERE dept_id = 7;
SELECT plan_table_output AS plan_line FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, 'upd', 'BASIC +ROWS'));
SELECT COUNT(*) AS leave_in_dept7 FROM xp_emp WHERE dept_id = 7 AND status = 'LEAVE';
```

**실행 결과**

```text
Explained.

PLAN_LINE
------------------------------------------------------------------------------------------------
Plan hash value: 4291646392

---------------------------------------------
| Id  | Operation          | Name   | Rows  |
---------------------------------------------
|   0 | UPDATE STATEMENT   |        |   200 |
|   1 |  UPDATE            | XP_EMP |       |
|   2 |   TABLE ACCESS FULL| XP_EMP |   200 |
---------------------------------------------

LEAVE_IN_DEPT7
--------------
             0
```

7번 부서의 `LEAVE`는 0건 그대로다. `UPDATE`는 수행되지 않았다.

### 5. ROLLBACK 하면 계획도 사라진다

```sql
SELECT COUNT(*) AS plan_rows FROM plan_table;
ROLLBACK;
SELECT COUNT(*) AS plan_rows FROM plan_table;
SELECT plan_table_output AS plan_line FROM TABLE(DBMS_XPLAN.DISPLAY);
```

**실행 결과**

```text
 PLAN_ROWS
----------
        10

Rollback complete.

 PLAN_ROWS
----------
         0

PLAN_LINE
------------------------------------------------------------------------------------------------
Error: cannot fetch last explain plan from PLAN_TABLE
```

지금까지 넣은 계획 네 개의 10행이 `ROLLBACK` 한 번에 모두 없어졌다. `EXPLAIN PLAN`이 커밋하지 않는 DML이라는 설명과 같은 결과다. 반대로, 수행 중인 트랜잭션에서 계획만 보고 `ROLLBACK`으로 정리하면 그 트랜잭션의 다른 변경도 함께 되돌려진다.

### 6. 바인드 변수와 예측 행 수

SQL\*Plus에서 `NUMBER`로 선언한 변수를 조건에 쓴다.

```sql
VARIABLE v_dept NUMBER
EXEC :v_dept := 7
EXPLAIN PLAN FOR
SELECT emp_name FROM xp_emp WHERE dept_id = :v_dept;
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +PREDICATE'));
```

**실행 결과**

```text
------------------------------------
| Id  | Operation         | Name   |
------------------------------------
|   0 | SELECT STATEMENT  |        |
|*  1 |  TABLE ACCESS FULL| XP_EMP |
------------------------------------

Predicate Information (identified by operation id):
---------------------------------------------------

   1 - filter("DEPT_ID"=TO_NUMBER(:V_DEPT))
```

변수는 숫자로 선언했는데 조건식에 `TO_NUMBER`가 붙었다. 이 결과만 보면 `EXPLAIN PLAN`은 변수의 선언 타입을 쓰지 않은 것이다. SQL Tuning Guide도 바인드 변수가 있으면 `EXPLAIN PLAN`의 출력이 실제 계획을 나타내지 않을 수 있다고 적는다. 이 예제에서는 변환이 변수 쪽에 붙어 계획이 바뀌지 않았다.

다음은 예측 행 수다. `LEAVE`는 200건인데 계획은 10,000행으로 예측한다.

```sql
EXPLAIN PLAN FOR
SELECT emp_name FROM xp_emp WHERE status = 'LEAVE';
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +ROWS +PREDICATE'));
SELECT COUNT(*) AS actual_rows FROM xp_emp WHERE status = 'LEAVE';
```

**실행 결과**

```text
--------------------------------------------
| Id  | Operation         | Name   | Rows  |
--------------------------------------------
|   0 | SELECT STATEMENT  |        | 10000 |
|*  1 |  TABLE ACCESS FULL| XP_EMP | 10000 |
--------------------------------------------

Predicate Information (identified by operation id):
---------------------------------------------------

   1 - filter("STATUS"='LEAVE')

ACTUAL_ROWS
-----------
        200
```

히스토그램이 없어서 옵티마이저는 값 2개가 고르게 퍼져 있다고 보고 20,000행의 절반으로 계산했다. `EXPLAIN PLAN`만으로는 이 차이가 보이지 않는다. 실제 행 수를 따로 세어야 알 수 있다.

### 7. DISPLAY_CURSOR — 권한이 없을 때

실제 행 수를 계획과 함께 보려고 수행 통계 힌트를 붙여 수행한 뒤 `DISPLAY_CURSOR`를 부른다.

```sql
SELECT /*+ GATHER_PLAN_STATISTICS */ COUNT(emp_name) AS leave_count
  FROM xp_emp WHERE status = 'LEAVE';
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY_CURSOR(NULL, NULL, 'ALLSTATS LAST'));
```

**실행 결과**

```text
LEAVE_COUNT
-----------
        200

PLAN_LINE
------------------------------------------------------------------------------------------------
User has no SELECT privilege on V$SESSION

1 row selected.
```

계획 대신 권한 안내가 결과 행으로 나왔다. 이것도 `ORA-` 오류가 아니다. 같은 계정으로 `v$session`, `v$sql`, `v$sql_plan`, `v$sql_plan_statistics_all`을 직접 조회하면 넷 다 `ORA-00942`가 났다. **이 글에서는 `DISPLAY_CURSOR`가 계획을 출력하는 데까지는 돌리지 못했다.** `E-Rows`와 `A-Rows`가 나란히 나오는 출력은 설명서에 적힌 내용이고, 여기서 확인한 것은 권한이 없을 때의 동작이다.

### 8. AUTOTRACE

SQL\*Plus의 `AUTOTRACE`는 문장을 수행한 뒤 계획과 통계를 붙여 준다. 먼저 계획만 요청한다.

```sql
SET AUTOTRACE TRACEONLY EXPLAIN
UPDATE xp_emp SET status = 'LEAVE' WHERE dept_id = 7;
SET AUTOTRACE OFF
SELECT COUNT(*) AS leave_in_dept7 FROM xp_emp WHERE dept_id = 7 AND status = 'LEAVE';
ROLLBACK;
```

**실행 결과**

```text
200 rows updated.


Execution Plan
----------------------------------------------------------
Plan hash value: 4291646392

-----------------------------------------------------------------------------
| Id  | Operation          | Name   | Rows  | Bytes | Cost (%CPU)| Time     |
-----------------------------------------------------------------------------
|   0 | UPDATE STATEMENT   |        |   200 |  2000 |    23   (0)| 00:00:01 |
|   1 |  UPDATE            | XP_EMP |       |       |            |          |
|*  2 |   TABLE ACCESS FULL| XP_EMP |   200 |  2000 |    23   (0)| 00:00:01 |
-----------------------------------------------------------------------------

Predicate Information (identified by operation id):
---------------------------------------------------

   2 - filter("DEPT_ID"=7)

LEAVE_IN_DEPT7
--------------
           200
```

4번과 같은 `UPDATE`인데 이번에는 **200행이 실제로 바뀌었다.** `TRACEONLY EXPLAIN`이라는 이름과 달리 DML은 수행된다. 계획 자체는 롤 없이도 나왔다. SQL\*Plus 설명서는 이 계획이 `EXPLAIN PLAN`과 `DBMS_XPLAN`으로 만들어진다고 적는다. 즉 여기에 나온 `Rows`도 예측값이다.

통계를 요청하면 결과가 달라진다.

```sql
SET AUTOTRACE ON STATISTICS
SELECT COUNT(emp_name) AS leave_count FROM xp_emp WHERE status = 'LEAVE';
SET AUTOTRACE OFF
```

**실행 결과**

```text
SP2-0618: Cannot find the Session Identifier.  Check PLUSTRACE role is enabled
SP2-0611: Error enabling STATISTICS report

LEAVE_COUNT
-----------
        200

1 row selected.
```

설정 단계에서 오류가 났고, 뒤의 조회는 통계 없이 수행됐다. 설명서는 `PLUSTRACE` 롤을 만드는 스크립트로 `$ORACLE_HOME/sqlplus/admin/plustrce.sql`을 들고, 이 롤을 주려면 DBA 권한이 필요하다고 적는다.

## 다른 환경에서는

같은 주제를 [Tibero 7에서 다룬 글](../../tibero/2026-09-30-tibero7-explain-plan-dbms-xplan/index.md)과 나란히 둔다. **Oracle 쪽은 이 글에서 19.3으로 돌린 결과와 19c 설명서이고, Tibero 쪽은 7.2.6 매뉴얼에 적힌 내용이다.** Tibero 쪽은 실행으로 확인한 값이 아니다.

| 항목 | Oracle 19c | Tibero 7 (7.2.6 매뉴얼) |
|---|---|---|
| `EXPLAIN PLAN`의 커밋 | 커밋하지 않는다. `ROLLBACK` 뒤 계획이 사라졌다(실행) | 자동 커밋이 없다 |
| `DISPLAY`의 기본 형식 | `TYPICAL`. 예측 행 수와 조건식이 나왔다(실행) | `BASIC LAST SQL`. `ROWS`와 `PREDICATE`가 없다 |
| 형식의 `ROWS` | 옵티마이저 **예측** 행 수(실행) | **실제** 처리 행 수. 예측은 `CARDS` |
| 수행 통계를 모으는 설정 | `GATHER_PLAN_STATISTICS` 힌트 또는 `STATISTICS_LEVEL = ALL`(설명서) | `GATHER_SQL_PLAN_STAT = Y`. 기본값 `N` |
| 없는 형식 이름 | `Error: format '…' not valid for DBMS_XPLAN.DISPLAY()`(실행) | `Error: input format '<format>' is not valid.` |
| `AUTOTRACE` 권한 | 계획만이면 롤 없이 됐다. 통계는 `PLUSTRACE`(실행) | DBA 권한이나 `PLUSTRACE` 롤 |

같은 이름 `ROWS`가 두 제품에서 다른 값을 가리킨다. 한쪽에서 쓰던 형식 문자열을 다른 쪽에 그대로 옮기면 예측값을 실제값으로 읽게 된다. SQLite의 `EXPLAIN QUERY PLAN`은 행 수와 비용을 출력하지 않고 접근 방법만 보여 주므로, 이 비교 항목 대부분이 해당하지 않는다.

## 실무에서 주의할 점

- **`EXPLAIN PLAN`의 `Rows`는 예측이다.** 6번에서 예측은 10,000행, 실제는 200행이었다. 계획이 이상하면 단계별 실제 행 수부터 확인한다. 그 수단이 `DISPLAY_CURSOR`의 `ALLSTATS LAST`다.
- **`DISPLAY_CURSOR`를 쓸 계정에는 권한을 미리 받아 둔다.** `V$SESSION`, `V$SQL`, `V$SQL_PLAN`, `V$SQL_PLAN_STATISTICS_ALL` 조회 권한이 필요하다. 권한이 없어도 `ORA-` 오류가 나지 않고 안내 한 줄이 결과로 나오므로, 자동화한 스크립트는 실패를 알아채지 못한다.
- **`AUTOTRACE TRACEONLY EXPLAIN`으로 DML의 계획을 보지 않는다.** 8번에서 `UPDATE`가 실제로 수행됐다. 수행하지 않고 계획만 보려면 `EXPLAIN PLAN`을 쓴다.
- **계획을 본 뒤 습관처럼 `ROLLBACK` 하지 않는다.** `PLAN_TABLE`의 행뿐 아니라 같은 트랜잭션의 다른 변경도 되돌려진다. 반대로 커밋한 계획 행은 세션이 끝날 때까지 남는다.
- **여러 문장의 계획을 비교할 때는 `STATEMENT_ID`를 붙인다.** 붙이지 않으면 `DISPLAY`는 마지막 것만 보여 준다. SQL Tuning Guide는 같은 이름을 다시 쓰기 전에 그 이름의 기존 행을 지우라고 적는다.
- **바인드 변수가 있는 문장은 `EXPLAIN PLAN`의 조건식을 확인한다.** 6번처럼 변환 함수가 붙는다. 변환이 컬럼 쪽에 붙은 계획이 나오면 실제 수행 계획과 다를 수 있으므로 수행 후의 계획으로 다시 확인한다.

## 정리

- 계획을 보는 경로는 3가지다: `EXPLAIN PLAN` + `DISPLAY`, 수행 후 `DISPLAY_CURSOR`, SQL\*Plus `AUTOTRACE`.
- `EXPLAIN PLAN`은 문장을 수행하지 않고 예측값만 보여 준다. 커밋하지 않으므로 `ROLLBACK` 하면 계획도 사라진다.
- `DISPLAY_CURSOR`는 수행한 문장의 계획을 읽고, `V$` 뷰 4개의 조회 권한이 필요하다.
- `AUTOTRACE`의 계획은 `EXPLAIN PLAN`으로 만든 예측이고, `TRACEONLY EXPLAIN`이어도 DML은 수행된다. 통계에는 `PLUSTRACE` 롤이 필요하다.
- `DISPLAY`의 형식은 묶음 4개(`BASIC`, `TYPICAL`, `SERIAL`, `ALL`)에 항목을 더하고 빼서 정한다.

## 참고 자료

- [Oracle Database 19c SQL Tuning Guide — Explaining and Displaying Execution Plans](https://docs.oracle.com/en/database/oracle/oracle-database/19/tgsql/generating-and-displaying-execution-plans.html#GUID-948FF9B7-F728-46C3-98B4-AC3EFD362E65) — `EXPLAIN PLAN`이 DML이라는 점, `PLAN_TABLE`, `STATEMENT_ID`, 표시 함수 목록, 계획이 달라지는 이유
- [Oracle Database 19c PL/SQL Packages and Types Reference — DBMS_XPLAN](https://docs.oracle.com/en/database/oracle/oracle-database/19/arpls/DBMS_XPLAN.html#GUID-0EE333AF-E9AC-40A4-87D5-F6CF59D6C47B) — `DISPLAY`·`DISPLAY_CURSOR`의 인자와 기본값, 형식 묶음과 항목, 필요한 권한
- [Oracle Database 19c SQL\*Plus User's Guide — Tuning SQL\*Plus](https://docs.oracle.com/en/database/oracle/oracle-database/19/sqpug/tuning-SQL-Plus.html#GUID-1425180A-9917-429E-B908-B217C0CAC3DD) — `AUTOTRACE` 설정 5가지, 계획을 만드는 방법, `PLUSTRACE` 롤
