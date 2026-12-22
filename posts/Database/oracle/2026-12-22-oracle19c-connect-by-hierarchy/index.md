---
title: "Oracle 19c 계층 질의 — 조건을 WHERE에 두느냐 CONNECT BY에 두느냐"
date: 2026-12-22
categories: [Database]
subcategory: oracle
track: product
tags: [oracle, hierarchical-query, connect-by, sql]
description: "같은 LEVEL <= 3 조건이 CONNECT BY에서는 답을 주고 WHERE에서는 ORA-01436을 낸다. 조직도와 고리를 이룬 표로 그 차이를 Oracle 19c에서 직접 확인했다."
difficulty: 중급
product: Oracle
product_version: "19c"
feature: hierarchical-query
environment: ["Oracle Database 19c Enterprise Edition 19.3.0.0.0"]
verification: executed
verified: true
topic_id: or-002
---

<!-- related:start -->
> **같은 기능을 다른 환경에서 다룬 글** (`hierarchical-query`)
> - [재귀 CTE — 몇 단계인지 모르는 조직도를 한 질의로 조회하는 법](../../sql-basics/2026-10-07-recursive-cte-hierarchy/index.md) — SQLite 3.49.1, Python 3.13.5, Windows 11
> - [Tibero 7 계층 질의 — CONNECT BY로 조직도를 조회하고 순환 참조를 다루는 방법](../../tibero/2026-09-22-tibero7-connect-by-hierarchy/index.md) — Tibero 7
<!-- related:end -->

## 들어가며

이번 글에서는 `CONNECT BY` 계층 질의에서 **조건을 어느 절에 두느냐가 결과를 어떻게 바꾸는지**를 다룬다.

다음 상황을 가정해 보자. 조직도 화면에 "퇴사자는 빼 달라"는 요청이 들어온다. 기존 질의에 `WHERE emp_name <> '오세훈'` 한 줄을 넣고 배포했는데, 화면에 **팀장이 사라진 자리에 팀원들이 그대로 남아** 들여쓰기가 어긋난 채로 보인다. 이때 대부분은 애플리케이션에서 부모가 없는 행을 걸러내는 코드를 덧붙인다. 그런데 원인은 화면이 아니라 질의에 있다. `WHERE`에 둔 조건은 **다 내려간 다음에** 적용되므로, 팀장은 결과에서 빠지지만 그 아래 가지는 이미 따라 내려간 뒤다. 같은 조건을 `CONNECT BY`로 옮기면 애초에 그 가지로 내려가지 않는다.

이 차이는 행 수만 바꾸지 않는다. 뒤에서 보겠지만 **순환 참조가 있는 표에서는 한쪽이 답을 주고 다른 쪽이 오류로 끝난다.** 성능 차이가 아니라 하는 일 자체가 다르다.

## 개념

`CONNECT BY`는 한 행에서 출발해 조건을 만족하는 다음 행으로 내려가기를 반복한다. 질의를 이루는 세 조각의 역할이 다르다.

| 조각 | 언제 보는가 | 무엇을 정하는가 |
|---|---|---|
| `START WITH` | 맨 처음 한 번 | 어디서 출발할지 |
| `CONNECT BY` | 내려갈 때마다 | **다음 행으로 갈지 말지** |
| `WHERE` | 다 내려간 뒤 | 모아 놓은 결과에서 무엇을 보여줄지 |

`PRIOR`는 "바로 앞 단계의 행"을 가리킨다. `PRIOR emp_id = mgr_id`는 앞 행의 `emp_id`가 지금 행의 `mgr_id`와 같은 행으로 내려가라는 뜻, 즉 부모에서 자식으로 가라는 뜻이다. `PRIOR`를 어느 쪽에 붙이느냐로 방향이 뒤집힌다.

## 구조

![조건을 둔 자리에 따라 달라지는 탐색](fig/connect-by-filter.svg)

> **출처**: [Oracle Database SQL Language Reference 19c — Hierarchical Queries](https://docs.oracle.com/en/database/oracle/oracle-database/19/sqlrf/Hierarchical-Queries.html)
> — Oracle 이 `START WITH` 로 뿌리를 정한 뒤 `CONNECT BY` 조건으로 아래로 내려가고,
> **계층을 다 만든 다음에** `WHERE` 조건을 적용한다는 순서와, `WHERE` 조건이 개별 행만
> 걸러내고 그 자손은 남긴다는 점을 이 문서에 근거해 그렸다.

## 동작 원리

### 같은 조건, 다른 작업

조직도에서 `오세훈`(2단계)을 빼 본다. 조건식은 글자 하나 다르지 않고, 둔 자리만 다르다.

```text
-- (2-1) WHERE 에 둔다: 다 내려간 뒤에 거른다
>> SELECT LEVEL, emp_name
>>   FROM org_member
>>  WHERE emp_name <> '오세훈'
>>  START WITH mgr_id IS NULL
>>  CONNECT BY PRIOR emp_id = mgr_id
>>  ORDER SIBLINGS BY emp_id;
     LEVEL EMP_NAME
---------- ----------------------
         1 한지원
         3 노태경
         4 구민재
         3 임하윤
         2 배수진
         3 서아린

-- (2-2) CONNECT BY 에 둔다: 그 가지로 내려가지 않는다
>> SELECT LEVEL, emp_name
>>   FROM org_member
>>  START WITH mgr_id IS NULL
>>  CONNECT BY PRIOR emp_id = mgr_id AND emp_name <> '오세훈'
>>  ORDER SIBLINGS BY emp_id;
     LEVEL EMP_NAME
---------- ----------------------
         1 한지원
         2 배수진
         3 서아린
```

6행과 3행이다. 눈여겨볼 것은 (2-1)에 남은 행의 `LEVEL`이 **3과 4 그대로**라는 점이다. 부모가 결과에서 사라졌는데도 깊이는 다시 계산되지 않는다. `LEVEL`은 내려가면서 매겨진 값이고 `WHERE`는 그 뒤에 적용되기 때문이다.

### 순환 참조 — 조건의 자리가 답과 오류를 가른다

셋이 고리를 이룬 표(10 → 11 → 12 → 10)에서 그냥 내려가면 멈추지 않는다.

```text
>> SELECT LEVEL, emp_id, emp_name FROM cyc_member
>>  START WITH emp_id = 10
>>  CONNECT BY PRIOR emp_id = mgr_id;
ERROR:
ORA-01436: CONNECT BY loop in user data
```

`NOCYCLE`을 붙이면 고리를 닫는 지점에서 멈추고, `CONNECT_BY_ISCYCLE`이 그 행을 가리킨다.

```text
>> SELECT LEVEL, emp_id, emp_name, CONNECT_BY_ISCYCLE AS is_cycle
>>   FROM cyc_member
>>  START WITH emp_id = 10
>>  CONNECT BY NOCYCLE PRIOR emp_id = mgr_id;
     LEVEL     EMP_ID EMP_NAME		       IS_CYCLE
---------- ---------- ---------------------- ----------
         1         10 문가영                          0
         2         11 표진우                          0
         3         12 연수아                          1
```

`NOCYCLE` 없이 `CONNECT_BY_ISCYCLE`만 쓰면 막힌다. 오류 메시지가 무엇을 빠뜨렸는지 그대로 알려준다.

```text
>> SELECT LEVEL, emp_id, CONNECT_BY_ISCYCLE AS is_cycle
>>   FROM cyc_member
>>  START WITH emp_id = 10
>>  CONNECT BY PRIOR emp_id = mgr_id;
ORA-30930: NOCYCLE keyword is required with CONNECT_BY_ISCYCLE pseudocolumn
```

여기서 앞 절의 이야기가 오류 코드로 확인된다. 같은 순환 표에 깊이 제한을 걸어 봤다.

| 조건을 둔 자리 | 결과 |
|---|---|
| `CONNECT BY PRIOR emp_id = mgr_id AND LEVEL <= 3` | 3행이 정상 반환 |
| `WHERE LEVEL <= 3` | `ORA-01436` |

**같은 `LEVEL <= 3`인데 한쪽은 답이 나오고 한쪽은 오류다.** `CONNECT BY`에 둔 조건은 내려가는 것을 멈추므로 고리를 돌기 전에 끝난다. `WHERE`에 둔 조건은 다 내려간 다음에 적용되는데, 그 "다 내려가는" 일이 끝나지 않는다. 앞의 6행/3행 차이가 **보여줄 행을 고르는 문제가 아니라 작업 자체가 다른 문제**임을 보여주는 자리다.

### 문서의 표현과 실제 동작 — PRIOR 개수

`CONNECT BY` 조건은 `PRIOR`로 부모 행을 가리켜야 한다. 그러면 `PRIOR`가 없거나 둘이면 어떻게 되는가.

- **0개**(`CONNECT BY emp_id = mgr_id`)면 오류가 아니라 **뿌리 1행**이 돌아온다. 자식을 잇는 조건이 없으니 한 단계도 내려가지 않은 결과다.
- **2개**(`PRIOR emp_id = mgr_id AND PRIOR dept_name = dept_name`)면 두 조건이 모두 적용된다. 개발 부서장에서 출발하면 **부서가 같은 자식만 따라 내려가** 4행이 나온다.

```text
>> SELECT LEVEL, emp_name, dept_name FROM org_member
>>  START WITH emp_id = 2
>>  CONNECT BY PRIOR emp_id = mgr_id AND PRIOR dept_name = dept_name;
     LEVEL EMP_NAME		  DEPT_NAME
---------- ---------------------- ----------
         1 오세훈                 개발
         2 노태경                 개발
         3 구민재                 개발
         2 임하윤                 개발
```

**오류로 막히지 않는 쪽이 오히려 위험하다.** `PRIOR`를 빠뜨린 질의는 구문 오류 없이 조용히 1행을 돌려주므로, "데이터가 없나 보다"로 넘어가기 쉽다.

## 실습 예제

전체 소스: [`code/hierarchy_probe.sql`](code/hierarchy_probe.sql), 수행 기록: [`code/output.txt`](code/output.txt)

가지를 가리키는 연산자들을 한 질의에 모아 두면 각각이 무엇을 돌려주는지 한눈에 보인다.

```sql
SELECT LEVEL,
       LPAD(' ', (LEVEL - 1) * 2) || emp_name AS emp_name,
       CONNECT_BY_ROOT emp_name            AS root,
       CONNECT_BY_ISLEAF                   AS is_leaf,
       SYS_CONNECT_BY_PATH(emp_name, '/')  AS path
  FROM org_member
 START WITH mgr_id IS NULL
 CONNECT BY PRIOR emp_id = mgr_id
 ORDER SIBLINGS BY emp_id;
```

```text
     LEVEL EMP_NAME		  ROOT	       IS_LEAF PATH
---------- ---------------------- ---------- ---------- ----------------------------------
         1 한지원                 한지원              0 /한지원
         2   오세훈               한지원              0 /한지원/오세훈
         3     노태경             한지원              0 /한지원/오세훈/노태경
         4       구민재           한지원              1 /한지원/오세훈/노태경/구민재
         3     임하윤             한지원              1 /한지원/오세훈/임하윤
         2   배수진               한지원              0 /한지원/배수진
         3     서아린             한지원              1 /한지원/배수진/서아린
```

`ORDER SIBLINGS BY`가 **형제끼리만** 정렬한다는 점이 중요하다. 그냥 `ORDER BY`를 쓰면 계층 순서가 깨져 들여쓰기가 뜻을 잃는다.

실행계획에는 전용 연산으로 찍힌다.

```text
>> EXPLAIN PLAN FOR
>> SELECT LEVEL, emp_name FROM org_member
>>  START WITH mgr_id IS NULL
>>  CONNECT BY PRIOR emp_id = mgr_id;
>> SELECT plan_table_output AS plan_line FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC'));
--------------------------------------------------------------
| Id  | Operation				| Name	     |
--------------------------------------------------------------
|   0 | SELECT STATEMENT			|	     |
|   1 |  CONNECT BY NO FILTERING WITH START-WITH|	     |
|   2 |   TABLE ACCESS FULL			| ORG_MEMBER |
--------------------------------------------------------------
```

### 재귀 WITH 로 같은 일을 하면

Oracle 11gR2부터 표준 재귀 `WITH`도 쓸 수 있다. 같은 조직도를 같은 모양으로 뽑으려면 깊이를 직접 세고 `SEARCH` 절로 순서를 잡아야 한다.

```sql
WITH org_tree (emp_id, emp_name, mgr_id, depth) AS (
    SELECT emp_id, emp_name, mgr_id, 1
      FROM org_member WHERE mgr_id IS NULL
    UNION ALL
    SELECT c.emp_id, c.emp_name, c.mgr_id, p.depth + 1
      FROM org_tree p JOIN org_member c ON c.mgr_id = p.emp_id
)
SEARCH DEPTH FIRST BY emp_id SET ord
SELECT depth, LPAD(' ', (depth - 1) * 2) || emp_name AS emp_name
  FROM org_tree ORDER BY ord;
```

출력은 `CONNECT BY` 판과 같다. 차이는 **무엇을 직접 써야 하는가**다. `LEVEL`·`SYS_CONNECT_BY_PATH`·`CONNECT_BY_ISLEAF`에 해당하는 값을 재귀 `WITH`에서는 전부 컬럼으로 만들어 얹어야 한다. 대신 재귀 `WITH`는 표준이라 다른 엔진으로 옮기기 쉽고, 한 단계에 여러 표를 조인하는 복잡한 전개를 쓰기 좋다.

## 다른 환경에서는

같은 질의를 같은 데이터로 Tibero 7에서 돌린 결과가 [Tibero 7 계층 질의 — CONNECT BY로 조직도를 조회하고 순환 참조를 다루는 방법](../../tibero/2026-09-22-tibero7-connect-by-hierarchy/index.md)에 있다.

| 확인한 것 | Oracle 19c | Tibero 7 |
|---|---|---|
| `WHERE` 에 조건 / `CONNECT BY` 에 조건 | 6행 / 3행 | 6행 / 3행 |
| 걸러진 뒤 `LEVEL` 재계산 | 안 한다 | 안 한다 |
| 순환 참조 | `ORA-01436` | `TBR-10064` |
| `NOCYCLE` 없이 `CONNECT_BY_ISCYCLE` | `ORA-30930` | `TBR-8099` |
| 순환 표에 `CONNECT BY ... AND LEVEL <= 3` | 3행 | 3행 |
| 순환 표에 `WHERE LEVEL <= 3` | `ORA-01436` | `TBR-10064` |
| `PRIOR` 0개 | 뿌리 1행 (오류 아님) | 뿌리 1행 (오류 아님) |
| `PRIOR` 2개 | 두 조건 모두 적용, 4행 | 두 조건 모두 적용, 4행 |

**동작은 전부 같고 오류 코드만 다르다.** 두 엔진 사이에서 계층 질의를 옮길 때 고쳐야 하는 것은 질의가 아니라 **오류 코드를 보고 분기하는 애플리케이션 코드**다. `ORA-01436`을 잡던 자리가 `TBR-10064`를 못 잡으면, 순환 데이터가 들어온 날 조용히 다른 길로 샌다.

`ORA-30930`의 메시지가 빠뜨린 키워드를 그대로 적어 준다는 점은 Oracle 쪽이 낫다. 다만 이건 진단 메시지의 차이이지 동작의 차이가 아니다.

## 실무에서 주의할 점

**조건을 어디에 둘지 먼저 정한다.** "그 행만 빼고 싶다"면 `WHERE`, "그 아래로 안 내려가고 싶다"면 `CONNECT BY`다. 둘을 바꿔 쓰면 행 수가 달라지는 데서 그치지 않고, 순환이 있는 표에서는 오류로 끝난다.

**깊이 제한은 반드시 `CONNECT BY`에 둔다.** 순환이 없다고 믿는 표에도 운영 중 고리가 생길 수 있다. `WHERE LEVEL <= n`은 그때 아무 보호도 못 한다. `CONNECT BY ... AND LEVEL <= n`은 데이터가 어떻든 n단계에서 멈춘다.

**`PRIOR`를 빠뜨려도 오류가 나지 않는다.** 결과가 1행이면 데이터를 의심하기 전에 `CONNECT BY` 조건에 `PRIOR`가 있는지 본다. 자동화된 질의 생성기가 `PRIOR`를 빠뜨리는 경우가 특히 찾기 어렵다.

**계층 질의는 표를 통째로 읽는 것이 기본이다.** 실행계획의 `CONNECT BY NO FILTERING WITH START-WITH`는 조건으로 범위를 좁히지 못했다는 뜻이다. 큰 표라면 `START WITH`가 쓰는 컬럼과 `CONNECT BY`의 조인 컬럼에 인덱스가 있는지 확인한다.

## 정리

- `START WITH`는 출발점을, `CONNECT BY`는 **내려갈지 말지**를, `WHERE`는 **다 내려간 뒤 무엇을 보여줄지**를 정한다.
- 같은 조건을 `WHERE`에 두면 6행, `CONNECT BY`에 두면 3행이다. `WHERE`로 거른 뒤에도 `LEVEL`은 다시 계산되지 않는다.
- 순환 표에서 `CONNECT BY ... AND LEVEL <= 3`은 3행을 주고, `WHERE LEVEL <= 3`은 `ORA-01436`으로 끝난다. 깊이 제한은 `CONNECT BY`에 둔다.
- `NOCYCLE`은 고리를 닫는 지점에서 멈추게 하고 `CONNECT_BY_ISCYCLE`이 그 행을 가리킨다. 둘은 함께 써야 한다.
- `PRIOR`가 없으면 오류 없이 뿌리 1행만 돌아온다. 오류가 안 나는 쪽이 찾기 더 어렵다.
- Tibero 7과 동작은 같고 오류 코드만 다르다. 옮길 때 손볼 곳은 질의가 아니라 오류 코드로 분기하는 코드다.

## 참고 자료

- [Oracle Database SQL Language Reference 19c — Hierarchical Queries](https://docs.oracle.com/en/database/oracle/oracle-database/19/sqlrf/Hierarchical-Queries.html)
- [Oracle Database SQL Language Reference 19c — Hierarchical Query Pseudocolumns](https://docs.oracle.com/en/database/oracle/oracle-database/19/sqlrf/Pseudocolumns.html)
- [Oracle Database SQL Language Reference 19c — SYS_CONNECT_BY_PATH](https://docs.oracle.com/en/database/oracle/oracle-database/19/sqlrf/SYS_CONNECT_BY_PATH.html)
- [Oracle Database Error Messages 19c — ORA-01436](https://docs.oracle.com/en/database/oracle/oracle-database/19/errmg/ORA-01500.html)
