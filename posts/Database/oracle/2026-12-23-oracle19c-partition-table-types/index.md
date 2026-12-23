---
title: "Oracle 19c 파티션 테이블 — 종류별로 언제 쓰는가"
date: 2026-12-23
categories: [Database]
subcategory: oracle
track: product
tags: [oracle, table-partitioning, partition-pruning, sql]
description: "Oracle 19c에서 RANGE·INTERVAL·LIST·HASH·복합 파티션을 직접 만들어, 맞는 칸이 없는 값과 NULL이 어디로 가는지, 파티션 키를 가공하면 무엇을 읽는지, DROP PARTITION 뒤 기본 키 인덱스가 어떻게 되는지 확인했다."
difficulty: 심화
product: Oracle
product_version: "19c"
feature: table-partitioning
environment: ["Oracle Database 19c Enterprise Edition 19.3.0.0.0"]
verification: executed
verified: true
topic_id: or-005
---

<!-- related:start -->
> **같은 기능을 다른 환경에서 다룬 글** (`table-partitioning`)
> - [파티션을 나눈 뒤 느려지는 조회가 생기는 이유 — 파티션 프루닝이 안 될 때의 비용](../../sql-basics/2026-10-13-partition-pruning-global-index-cost/index.md) — SQLite 3.49.1, Python 3.13.5, Windows 11
> - [Tibero 7 파티션 테이블 — 종류별로 언제 쓰는가](../../tibero/2026-09-23-tibero7-partition-table-types/index.md) — Tibero 7
<!-- related:end -->

## 들어가며

이번 글에서는 Oracle 19c의 파티션 테이블을 RANGE·INTERVAL·LIST·HASH·복합으로 나눠, 어떤 데이터에 무엇을 쓰는지 다룬다.

다음 상황을 가정해 보자. 매출 테이블에서 보관 기한이 지난 달을 매달 지우는 일을 맡았다. 처음에는 `DELETE`로 지웠는데, 한 달 치를 지울 때마다 행 수만큼 언두와 리두가 쌓여 배치가 길어졌다. 그래서 월별 파티션으로 바꾸고 `DROP PARTITION` 한 문장으로 대신했더니, 이번에는 지우자마자 신규 매출 `INSERT`가 `ORA-01502`로 전부 실패한다. 이때 보통은 인덱스를 급히 다시 만들고 넘어가는데, 테이블이 크면 그동안 적재가 계속 멈춰 있다. 절 하나만 붙였으면 일어나지 않았을 일이다.

## 개념

파티션은 테이블 하나를 여러 저장 단위로 나눈 것이다. 질의는 테이블 하나를 보지만 저장은 파티션마다 따로 된다. 그래서 파티션 하나만 지우거나, 조건에 맞는 파티션만 읽을 수 있다. 뒤의 동작을 **파티션 프루닝**(partition pruning, 볼 필요 없는 파티션을 읽기 대상에서 빼는 일)이라고 한다.

행을 어느 파티션에 넣을지 정하는 기본 방식은 RANGE·LIST·HASH 세 가지다. INTERVAL은 RANGE를, 복합은 둘을 겹쳐 쓰는 확장이다.

| 종류 | 행이 가는 곳 | 맞는 데이터 | 주로 얻는 것 |
|---|---|---|---|
| **RANGE** | 값이 경계보다 작은 첫 파티션 | 날짜처럼 순서가 있는 값 | 오래된 구간 삭제, 기간 조회 |
| **INTERVAL** | RANGE와 같고, 없는 구간은 자동 생성 | 계속 들어오는 날짜 데이터 | 새 파티션을 미리 만드는 일이 없어진다 |
| **LIST** | 값이 목록에 있는 파티션 | 지역·채널처럼 종류가 정해진 값 | 값 단위 분리와 삭제 |
| **HASH** | 해시 값이 가리키는 파티션 | 회원번호처럼 나눌 기준이 없는 값 | 고른 분산 |
| **복합** | 한 번 나눈 뒤 다른 기준으로 다시 나눈다 | 두 컬럼 조건이 함께 붙는 큰 테이블 | 두 기준 모두로 프루닝 |

복합은 RANGE·LIST·HASH를 두 단계로 겹친 9가지 조합을 모두 쓸 수 있다.

## 구조

![파티션 종류별로 행이 들어갈 자리를 정하는 방식](fig/partition-types.svg)

> **출처**: [Oracle Database 19c VLDB and Partitioning Guide — 2.3.1 Single-Level Partitioning](https://docs.oracle.com/en/database/oracle/oracle-database/19/vldbg/partition-concepts.html#GUID-1A6B6658-BCBE-438C-AF5A-C0AAEB08FE87), [같은 문서 2.3.2 Composite Partitioning](https://docs.oracle.com/en/database/oracle/oracle-database/19/vldbg/partition-concepts.html#GUID-BE424ACC-F746-4CA8-973C-F578CF98FF10), [SQL Language Reference 19c — CREATE TABLE](https://docs.oracle.com/en/database/oracle/oracle-database/19/sqlrf/CREATE-TABLE.html). 경계와 오류 코드는 아래 실습의 출력이다.

## 동작 원리

행을 넣을 때는 파티션 키 값으로 **들어갈 파티션을 먼저 정한다.** 맞는 파티션이 없으면 문장이 실패한다. 그래서 RANGE와 LIST는 나머지 값을 어떻게 처리할지를 설계할 때 정해야 한다. 방법은 둘이다. `MAXVALUE`·`DEFAULT` 파티션에 모으거나, `INTERVAL`·`AUTOMATIC`으로 그때그때 새 파티션을 만든다. HASH는 어떤 값이든 갈 곳이 있어 이 고민이 없다.

조회할 때는 조건을 파티션 경계와 견준다. RANGE와 LIST는 범위·`LIKE`·등치·`IN` 조건으로 프루닝하지만, HASH는 등치와 `IN`만 된다. 이웃한 두 값이 서로 다른 칸에 흩어지므로 범위를 알아도 칸을 좁힐 수 없기 때문이다.

인덱스는 두 종류로 갈린다. **로컬 인덱스**는 파티션마다 따로 있어 파티션과 함께 지워진다. **글로벌 인덱스**는 여러 파티션의 행을 함께 가리키므로, 파티션 하나를 지우면 이미 없는 행을 가리키는 항목이 남는다. 이것을 어떻게 처리하느냐가 도입부 장애의 원인이다.

## 실습 예제

전체 소스: [`code/partition_types.sql`](code/partition_types.sql), 수행 기록: [`code/output.txt`](code/output.txt)

출력 폭과 `NULL` 표시를 먼저 맞춘다.

```sql
SET TAB OFF
SET LINESIZE 100
SET PAGESIZE 100
SET LONG 60
SET NULL (null)
COLUMN partition_name FORMAT A16
COLUMN high_value FORMAT A44 TRUNCATED
COLUMN pos FORMAT 999
COLUMN region FORMAT A10
COLUMN index_name FORMAT A16
COLUMN status FORMAT A10
COLUMN orphaned FORMAT A8
COLUMN plan_line FORMAT A96
```

### 1. RANGE — 경계와 같은 값, 그리고 NULL

```sql
CREATE TABLE sale_range (
  sale_id NUMBER NOT NULL,
  sold_on DATE,
  amount  NUMBER NOT NULL
)
PARTITION BY RANGE (sold_on) (
  PARTITION p2026q1 VALUES LESS THAN (DATE '2026-04-01'),
  PARTITION p2026q2 VALUES LESS THAN (DATE '2026-07-01'),
  PARTITION p2026q3 VALUES LESS THAN (DATE '2026-10-01')
);
INSERT INTO sale_range VALUES (1, DATE '2026-02-10', 100);
INSERT INTO sale_range VALUES (2, DATE '2026-03-31', 200);
INSERT INTO sale_range VALUES (3, DATE '2026-04-01', 300);
INSERT INTO sale_range VALUES (4, DATE '2026-08-15', 400);
```

마지막 경계와 같은 `10-01`과 `NULL`을 넣어 본다.

```sql
INSERT INTO sale_range VALUES (5, DATE '2026-10-01', 500);
INSERT INTO sale_range VALUES (6, NULL, 600);
```

**실행 결과**

```text
INSERT INTO sale_range VALUES (5, DATE '2026-10-01', 500)
            *
ERROR at line 1:
ORA-14400: inserted partition key does not map to any partition


INSERT INTO sale_range VALUES (6, NULL, 600)
            *
ERROR at line 1:
ORA-14400: inserted partition key does not map to any partition
```

경계는 "보다 작은"이므로 `10-01`은 3분기에 들어가지 못한다. `MAXVALUE` 파티션을 더하면 둘 다 들어간다.

```sql
ALTER TABLE sale_range ADD PARTITION pmax VALUES LESS THAN (MAXVALUE);
INSERT INTO sale_range VALUES (5, DATE '2026-10-01', 500);
INSERT INTO sale_range VALUES (6, NULL, 600);
COMMIT;
SELECT sale_id, TO_CHAR(sold_on, 'YYYY-MM-DD') AS sold_on
  FROM sale_range PARTITION (pmax) ORDER BY sale_id;
```

**실행 결과**

```text
   SALE_ID SOLD_ON
---------- ------------------------------
         5 2026-10-01
         6 (null)
```

대신 그 뒤로는 새 분기를 `ADD`로 붙일 수 없다. `MAXVALUE` 뒤에는 더 큰 경계가 없기 때문이다.

```sql
ALTER TABLE sale_range ADD PARTITION p2026q4 VALUES LESS THAN (DATE '2027-01-01');
```

**실행 결과**

```text
ALTER TABLE sale_range ADD PARTITION p2026q4 VALUES LESS THAN (DATE '2027-01-01')
                                     *
ERROR at line 1:
ORA-14074: partition bound must collate higher than that of the last partition
```

이때는 `MAXVALUE` 파티션을 쪼갠다.

```sql
ALTER TABLE sale_range SPLIT PARTITION pmax AT (DATE '2027-01-01')
  INTO (PARTITION p2026q4, PARTITION pmax);
```

파티션 키를 바꾸는 `UPDATE`도 기본 상태에서는 막힌다. 행이 다른 파티션으로 옮겨 가야 하는데 행 이동이 꺼져 있어서다.

```sql
UPDATE sale_range SET sold_on = DATE '2026-05-10' WHERE sale_id = 1;
```

**실행 결과**

```text
UPDATE sale_range SET sold_on = DATE '2026-05-10' WHERE sale_id = 1
       *
ERROR at line 1:
ORA-14402: updating partition key column would cause a partition change
```

`ENABLE ROW MOVEMENT`를 켜면 같은 문장이 성공한다.

```sql
ALTER TABLE sale_range ENABLE ROW MOVEMENT;
UPDATE sale_range SET sold_on = DATE '2026-05-10' WHERE sale_id = 1;
COMMIT;
SELECT sale_id FROM sale_range PARTITION (p2026q2) ORDER BY sale_id;
```

**실행 결과**

```text
   SALE_ID
----------
         1
         3
```

### 2. 프루닝 — 키를 가공하면 전부 읽는다

위에서 파티션은 5개가 됐다. 2분기를 키 그대로 비교해 조회한다.

```sql
EXPLAIN PLAN FOR
SELECT sale_id FROM sale_range
 WHERE sold_on >= DATE '2026-04-01' AND sold_on < DATE '2026-07-01';
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +PARTITION +PREDICATE'));
```

**실행 결과**

```text
PLAN_LINE
------------------------------------------------------------------------------------------------
Plan hash value: 3990587037

-------------------------------------------------------------
| Id  | Operation              | Name       | Pstart| Pstop |
-------------------------------------------------------------
|   0 | SELECT STATEMENT       |            |       |       |
|   1 |  PARTITION RANGE SINGLE|            |     2 |     2 |
|   2 |   TABLE ACCESS FULL    | SALE_RANGE |     2 |     2 |
-------------------------------------------------------------
```

`Pstart`와 `Pstop`은 읽기 시작하는 파티션과 끝나는 파티션의 번호다. 2번만 읽는다. 조건을 다시 검사하는 `filter`도 없다. 요청한 범위가 파티션 경계와 정확히 같아 2번의 모든 행이 조건을 만족하기 때문이다.

이번에는 `DATE` 컬럼을 `TIMESTAMP` 값과 비교한다. SQL에는 함수가 보이지 않는다.

```sql
EXPLAIN PLAN FOR
SELECT sale_id FROM sale_range WHERE sold_on = TIMESTAMP '2026-05-10 00:00:00';
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +PARTITION +PREDICATE'));
```

**실행 결과**

```text
PLAN_LINE
------------------------------------------------------------------------------------------------
Plan hash value: 2302950478

----------------------------------------------------------
| Id  | Operation           | Name       | Pstart| Pstop |
----------------------------------------------------------
|   0 | SELECT STATEMENT    |            |       |       |
|   1 |  PARTITION RANGE ALL|            |     1 |     5 |
|*  2 |   TABLE ACCESS FULL | SALE_RANGE |     1 |     5 |
----------------------------------------------------------

Predicate Information (identified by operation id):
---------------------------------------------------

   2 - filter(INTERNAL_FUNCTION("SOLD_ON")=TIMESTAMP' 2026-05-10
              00:00:00.000000000')
```

하루를 찾는데 5개를 모두 읽는다. 타입을 맞추려고 Oracle이 컬럼 쪽에 변환(`INTERNAL_FUNCTION`)을 씌웠기 때문이다. `TO_CHAR(sold_on, 'YYYYMM')`, `TRUNC(sold_on)`, `TRUNC(sold_on, 'MM')`도 돌려 봤는데 셋 다 똑같이 1~5번을 읽었다.

### 3. INTERVAL — 행이 들어온 달만 생긴다

```sql
CREATE TABLE sale_interval (
  sale_id NUMBER NOT NULL,
  sold_on DATE
)
PARTITION BY RANGE (sold_on)
INTERVAL (NUMTOYMINTERVAL(1, 'MONTH')) (
  PARTITION p202609 VALUES LESS THAN (DATE '2026-10-01')
);
INSERT INTO sale_interval VALUES (1, DATE '2026-10-05');
INSERT INTO sale_interval VALUES (2, DATE '2027-01-20');
COMMIT;
SELECT partition_position AS pos, partition_name, interval, high_value
  FROM user_tab_partitions
 WHERE table_name = 'SALE_INTERVAL' ORDER BY partition_position;
```

**실행 결과**

```text
 POS PARTITION_NAME   INTERVAL  HIGH_VALUE
---- ---------------- --------- --------------------------------------------
   1 P202609          NO        TO_DATE(' 2026-10-01 00:00:00', 'SYYYY-MM-DD
   2 SYS_P261         YES       TO_DATE(' 2026-11-01 00:00:00', 'SYYYY-MM-DD
   3 SYS_P262         YES       TO_DATE(' 2027-02-01 00:00:00', 'SYYYY-MM-DD
```

10월과 1월만 생기고 11월·12월은 없다. 이름은 엔진이 붙인다. `NULL`은 INTERVAL에서도 들어가지 못하는데, 오류가 앞과 다르다.

```sql
INSERT INTO sale_interval VALUES (3, NULL);
```

**실행 결과**

```text
INSERT INTO sale_interval VALUES (3, NULL)
            *
ERROR at line 1:
ORA-14300: partitioning key maps to a partition outside maximum permitted number of partitions
```

문구는 "허용된 최대 파티션 수를 넘었다"이지만 이 테이블의 파티션은 3개뿐이다. **이 오류를 보면 파티션 개수보다 키 값이 `NULL`인지부터 확인한다.**

자동으로 붙은 이름 대신 날짜로 파티션을 가리킬 수도 있다.

```sql
SELECT sale_id FROM sale_interval PARTITION FOR (DATE '2027-01-01');
```

**실행 결과**

```text
   SALE_ID
----------
         2
```

### 4. LIST — 새 값마다 파티션을 만드는 AUTOMATIC

LIST도 목록에 없는 값과 `NULL`은 `ORA-14400`으로 막히고, `DEFAULT` 파티션을 두면 그리로 간다. `DEFAULT` 대신 `AUTOMATIC`을 쓰면 새 값이 올 때마다 파티션이 생긴다.

```sql
CREATE TABLE store_auto (
  store_id NUMBER NOT NULL,
  region   VARCHAR2(10)
)
PARTITION BY LIST (region) AUTOMATIC (
  PARTITION p_seoul VALUES ('SEOUL')
);
INSERT INTO store_auto VALUES (1, 'SEOUL');
INSERT INTO store_auto VALUES (2, 'JEJU');
INSERT INTO store_auto VALUES (3, 'Jeju');
INSERT INTO store_auto VALUES (4, NULL);
COMMIT;
SELECT partition_position AS pos, partition_name, high_value
  FROM user_tab_partitions
 WHERE table_name = 'STORE_AUTO' ORDER BY partition_position;
```

**실행 결과**

```text
 POS PARTITION_NAME   HIGH_VALUE
---- ---------------- --------------------------------------------
   1 P_SEOUL          'SEOUL'
   2 SYS_P263         'JEJU'
   3 SYS_P264         'Jeju'
   4 SYS_P265         ''
```

`NULL`도 자기 파티션을 받았다. 그런데 대소문자만 다른 `Jeju`도 따로 생겼다. 오타 하나가 파티션 하나가 되므로, 값이 깨끗하게 관리되는 컬럼에만 맞는다.

### 5. HASH — 3개로 나누면 한 칸에 절반이 몰린다

1부터 1000까지를 파티션 개수만 바꾼 네 테이블에 넣었다.

```sql
CREATE TABLE member_hash3 (member_id NUMBER NOT NULL)
  PARTITION BY HASH (member_id) PARTITIONS 3;
CREATE TABLE member_hash4 (member_id NUMBER NOT NULL)
  PARTITION BY HASH (member_id) PARTITIONS 4;
CREATE TABLE member_hash5 (member_id NUMBER NOT NULL)
  PARTITION BY HASH (member_id) PARTITIONS 5;
CREATE TABLE member_hash8 (member_id NUMBER NOT NULL)
  PARTITION BY HASH (member_id) PARTITIONS 8;
INSERT INTO member_hash3 SELECT LEVEL FROM dual CONNECT BY LEVEL <= 1000;
INSERT INTO member_hash4 SELECT LEVEL FROM dual CONNECT BY LEVEL <= 1000;
INSERT INTO member_hash5 SELECT LEVEL FROM dual CONNECT BY LEVEL <= 1000;
INSERT INTO member_hash8 SELECT LEVEL FROM dual CONNECT BY LEVEL <= 1000;
COMMIT;
EXEC DBMS_STATS.GATHER_TABLE_STATS(USER, 'MEMBER_HASH3')
EXEC DBMS_STATS.GATHER_TABLE_STATS(USER, 'MEMBER_HASH4')
EXEC DBMS_STATS.GATHER_TABLE_STATS(USER, 'MEMBER_HASH5')
EXEC DBMS_STATS.GATHER_TABLE_STATS(USER, 'MEMBER_HASH8')
SELECT partition_position AS pos,
       MAX(CASE table_name WHEN 'MEMBER_HASH3' THEN num_rows END) AS hash3,
       MAX(CASE table_name WHEN 'MEMBER_HASH4' THEN num_rows END) AS hash4,
       MAX(CASE table_name WHEN 'MEMBER_HASH5' THEN num_rows END) AS hash5,
       MAX(CASE table_name WHEN 'MEMBER_HASH8' THEN num_rows END) AS hash8
  FROM user_tab_partitions
 WHERE table_name LIKE 'MEMBER_HASH%'
 GROUP BY partition_position ORDER BY partition_position;
```

**실행 결과**

```text
 POS      HASH3      HASH4      HASH5      HASH8
---- ---------- ---------- ---------- ----------
   1        234        234        122        122
   2        505        244        244        123
   3        261        261        261        126
   4 (null)            261        261        117
   5 (null)     (null)            112        112
   6 (null)     (null)     (null)            121
   7 (null)     (null)     (null)            135
   8 (null)     (null)     (null)            144
```

![같은 1,000행을 HASH 파티션 개수만 바꿔 나눈 결과](fig/hash-partition-count.svg)

> **출처**: 숫자는 바로 위 출력이다. 파티션 수를 2의 거듭제곱으로 두라는 권고는 [Oracle Database 19c VLDB and Partitioning Guide — 3.5.2 When to Use Hash Partitioning](https://docs.oracle.com/en/database/oracle/oracle-database/19/vldbg/recommendations-partition-strategy.html).

3개로 나누면 333행 안팎씩 갈 것 같지만 2번 칸이 505행을 받았다. 4개일 때의 2번과 4번을 합친 수(244 + 261)와 같다. 5개일 때는 4개일 때의 1번만 122와 112로 갈라지고 나머지는 그대로다. **2의 거듭제곱 사이의 개수는 일부 칸만 쪼개진 중간 상태**가 되는 것이다. 문서의 권고가 필요한 이유가 이 표에 그대로 보인다.

### 6. 복합 — 채널 조건만으로도 읽는 양이 준다

```sql
CREATE TABLE order_comp (
  order_id   NUMBER NOT NULL,
  ordered_on DATE NOT NULL,
  channel    VARCHAR2(10)
)
PARTITION BY RANGE (ordered_on)
SUBPARTITION BY LIST (channel)
SUBPARTITION TEMPLATE (
  SUBPARTITION s_web   VALUES ('WEB'),
  SUBPARTITION s_store VALUES ('STORE'),
  SUBPARTITION s_etc   VALUES (DEFAULT)
) (
  PARTITION p2026h1 VALUES LESS THAN (DATE '2026-07-01'),
  PARTITION p2026h2 VALUES LESS THAN (DATE '2027-01-01')
);
INSERT INTO order_comp VALUES (1, DATE '2026-03-02', 'WEB');
INSERT INTO order_comp VALUES (2, DATE '2026-08-11', 'PHONE');
COMMIT;
EXPLAIN PLAN FOR SELECT order_id FROM order_comp WHERE channel = 'WEB';
SELECT plan_table_output AS plan_line
  FROM TABLE(DBMS_XPLAN.DISPLAY(NULL, NULL, 'BASIC +PARTITION'));
```

**실행 결과**

```text
PLAN_LINE
------------------------------------------------------------------------------------------------
Plan hash value: 1187740355

-------------------------------------------------------------
| Id  | Operation              | Name       | Pstart| Pstop |
-------------------------------------------------------------
|   0 | SELECT STATEMENT       |            |       |       |
|   1 |  PARTITION RANGE ALL   |            |     1 |     2 |
|   2 |   PARTITION LIST SINGLE|            |   KEY |   KEY |
|   3 |    TABLE ACCESS FULL   | ORDER_COMP |   KEY |   KEY |
-------------------------------------------------------------
```

날짜 조건이 없어 반기 파티션은 둘 다 보지만(`RANGE ALL`), 각각에서 서브파티션은 하나만 읽는다(`LIST SINGLE`).

### 7. DROP PARTITION과 글로벌 인덱스

기본 키 인덱스는 글로벌, 날짜 인덱스는 로컬로 둔다.

```sql
CREATE TABLE sale_drop (
  sale_id NUMBER NOT NULL,
  sold_on DATE NOT NULL,
  CONSTRAINT pk_sale_drop PRIMARY KEY (sale_id)
)
PARTITION BY RANGE (sold_on) (
  PARTITION p1 VALUES LESS THAN (DATE '2026-02-01'),
  PARTITION p2 VALUES LESS THAN (DATE '2026-03-01'),
  PARTITION p3 VALUES LESS THAN (DATE '2026-04-01')
);
CREATE INDEX ix_sale_drop_sold_on ON sale_drop (sold_on) LOCAL;
INSERT INTO sale_drop
  SELECT LEVEL, DATE '2026-01-01' + MOD(LEVEL, 90) FROM dual CONNECT BY LEVEL <= 9000;
COMMIT;
ALTER TABLE sale_drop DROP PARTITION p1;
INSERT INTO sale_drop VALUES (9001, DATE '2026-03-05');
```

**실행 결과**

```text
INSERT INTO sale_drop VALUES (9001, DATE '2026-03-05')
*
ERROR at line 1:
ORA-01502: index 'BLOGDEMO.PK_SALE_DROP' or partition of such index is in unusable state
```

3월 파티션은 건드리지도 않았는데 3월 행이 안 들어간다. 기본 키 인덱스 전체가 `UNUSABLE`(다시 만들기 전에는 못 쓰는 상태)이 됐기 때문이다. 로컬 인덱스의 남은 두 파티션은 `USABLE` 그대로였다. 인덱스를 다시 만들고, 이번에는 `UPDATE INDEXES`를 붙여 지운다.

```sql
ALTER INDEX pk_sale_drop REBUILD;
ALTER TABLE sale_drop DROP PARTITION p2 UPDATE INDEXES;
SELECT index_name, status, orphaned_entries AS orphaned
  FROM user_indexes WHERE index_name = 'PK_SALE_DROP';
```

**실행 결과**

```text
INDEX_NAME       STATUS     ORPHANED
---------------- ---------- --------
PK_SALE_DROP     VALID      YES
```

인덱스는 `VALID`이고, 같은 `INSERT`도 성공했다. `ORPHANED`가 `YES`인 것은 지운 파티션을 가리키던 항목이 아직 인덱스에 남아 있다는 뜻이다. `DROP` 시점에는 메타데이터만 바꾸고 실제 청소는 스케줄러 작업(`SYS.PMO_DEFERRED_GIDX_MAINT_JOB`)으로 미루기 때문이다. 직접 치울 수도 있다.

```sql
ALTER INDEX pk_sale_drop COALESCE CLEANUP;
SELECT index_name, status, orphaned_entries AS orphaned
  FROM user_indexes WHERE index_name = 'PK_SALE_DROP';
```

**실행 결과**

```text
INDEX_NAME       STATUS     ORPHANED
---------------- ---------- --------
PK_SALE_DROP     VALID      NO
```

## 다른 환경에서는

같은 실험을 [Tibero 7.2에서 돌린 글](../../tibero/2026-09-23-tibero7-partition-table-types/index.md)과 나란히 둔다. 양쪽 다 직접 돌려 확인한 것만 적었다.

| 항목 | Oracle 19c (19.3) | Tibero 7.2 |
|---|---|---|
| 맞는 파티션이 없는 값 | `ORA-14400` | `TBR-10018` |
| 키를 바꾸는 `UPDATE` (행 이동 꺼짐) | `ORA-14402` | `TBR-10019` |
| RANGE의 `NULL` | `MAXVALUE` 파티션 | `MAXVALUE` 파티션 |
| INTERVAL이 붙이는 이름 | `SYS_P…` | `_TIBERO_P…` |
| LIST 키 컬럼 두 개 | **된다** | `TBR-7230`으로 거부 |
| 키에 `TO_CHAR`를 씌운 조회 | 전체 파티션 | 전체 파티션 |
| 1,000행을 HASH 3개로 | 234 / **505** / 261 | 262 / **511** / 227 |

HASH의 행 수는 다르지만 쏠리는 모양은 같다. 두 제품 모두 3개일 때 2번 칸이 4개일 때의 2번과 4번을 합친 크기였다. 옮길 때 실제로 걸리는 것은 다중 컬럼 LIST와 오류 코드를 잡는 코드다.

## 실무에서 주의할 점

- **`DROP PARTITION`에는 `UPDATE INDEXES`를 붙인다.** 빠뜨리면 기본 키 인덱스가 `UNUSABLE`이 되어 상관없는 파티션의 적재까지 멈춘다. 운영 스크립트에서는 지운 뒤 `USER_INDEXES.STATUS`를 확인하는 단계도 넣는다.
- **날짜 키는 `DATE` 값의 범위로 비교한다.** 함수뿐 아니라 타입이 다른 바인드 값도 프루닝을 없앤다. 응용이 `TIMESTAMP`로 바인드하면 SQL만 봐서는 드러나지 않으므로 계획의 `Pstart`·`Pstop`과 `INTERNAL_FUNCTION`을 본다.
- **HASH 파티션 수는 2의 거듭제곱으로 잡는다.** 3개에서 한 칸이 전체의 절반을 받았다. 범위 조회가 많은 컬럼이라면 HASH 자체가 맞지 않는다.
- **파티션 키는 되도록 `NOT NULL`로 둔다.** `NULL`은 RANGE의 `MAXVALUE`나 LIST의 `DEFAULT`로 조용히 들어가고, INTERVAL에서는 원인을 짐작하기 어려운 `ORA-14300`을 낸다.
- **자동 생성된 이름을 스크립트에 적지 않는다.** `PARTITION FOR (날짜)`로 가리키면 이름을 몰라도 된다.

## 정리

- 순서가 있으면 RANGE(계속 들어오면 INTERVAL), 종류가 정해졌으면 LIST, 나눌 기준이 없으면 HASH, 두 조건이 함께 붙으면 복합이다.
- 맞는 파티션이 없는 값은 `ORA-14400`으로 실패한다. 나머지를 모을지 자동으로 만들지를 먼저 정한다.
- 파티션 키를 가공하면 전부 읽는다. `TIMESTAMP`와 비교하는 것도 가공이다.
- HASH는 4개·8개에서 비교적 고르게, 3개·5개에서는 한쪽으로 쏠려 나뉘었다.
- `UPDATE INDEXES` 하나가 파티션 삭제 뒤 적재가 되느냐를 가른다.

## 참고 자료

- [Oracle Database 19c VLDB and Partitioning Guide — Partitioning Concepts](https://docs.oracle.com/en/database/oracle/oracle-database/19/vldbg/partition-concepts.html)
- [같은 문서 — 3.1 Partition Pruning](https://docs.oracle.com/en/database/oracle/oracle-database/19/vldbg/partition-pruning.html) — 프루닝이 되는 조건, 함수와 타입 변환
- [같은 문서 — 3.5 Recommendations for Choosing a Partitioning Strategy](https://docs.oracle.com/en/database/oracle/oracle-database/19/vldbg/recommendations-partition-strategy.html) — HASH 파티션 수
- [같은 문서 — 4.1 Specifying Partitioning When Creating Tables and Indexes](https://docs.oracle.com/en/database/oracle/oracle-database/19/vldbg/partition-create-tables-indexes.html) — INTERVAL, 행 이동
- [같은 문서 — 4.3 Maintenance Operations Supported on Partitions](https://docs.oracle.com/en/database/oracle/oracle-database/19/vldbg/maintenance-partition-can-be-performed.html) — 글로벌 인덱스의 비동기 유지 관리
- [같은 문서 — 4.4 Maintenance Operations for Partitioned Tables and Indexes](https://docs.oracle.com/en/database/oracle/oracle-database/19/vldbg/maintenance-partition-tables-indexes.html) — `DROP PARTITION`과 `UPDATE INDEXES`
- [Oracle Database 19c SQL Language Reference — CREATE TABLE](https://docs.oracle.com/en/database/oracle/oracle-database/19/sqlrf/CREATE-TABLE.html) — `AUTOMATIC`, 다중 컬럼 LIST, `MAXVALUE`
