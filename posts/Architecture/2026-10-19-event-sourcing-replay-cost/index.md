---
title: "이벤트 소싱에서 복원 비용이 늘어나는 지점"
date: 2026-10-19
categories: [Architecture]
tags: [event-sourcing, cqrs, replay, snapshot]
description: "40만 건짜리 이벤트 저장소를 SQL로 만들어 복원 비용이 어디서 선형으로 늘고 스냅샷이 무엇을 막지 못하는지 셌다. 스냅샷은 복원 비용을 상수로 만들지 않고 상한만 간격으로 바꾸며, 읽기 모델 재구축은 스냅샷이 아무리 많아도 전체 이벤트를 다시 읽는다. 업캐스터가 이벤트마다 얼마를 더 쓰는지도 함께 확인한다."
difficulty: 심화
environment: ["SQLite 3.55.0", "Windows 11"]
verification: executed
verified: true
topic_id: arch-002
---

## 들어가며

이번 글에서는 이벤트 소싱을 도입한 뒤 복원 비용이 어디서 늘어나는지, 그리고 스냅샷이
그중 무엇을 줄여 주지 못하는지를 다룬다.

다음 상황을 가정해 보자. 운영 반년째, 고객센터에서 "계좌 상세 화면이 느려졌다"는 문의가
올라온다. 장애가 난 것도 아니고 질의를 바꾼 적도 없다. 그사이 달라진 것은 계좌 하나에 쌓인
이벤트 수뿐인데, 그 수가 여덟 배가 되는 동안 화면을 띄우는 데 드는 일도 여덟 배가 됐다. 팀은
"스냅샷을 넣으면 된다"는 결론을 내리고 실제로 넣지만, 야간에 도는 통계 재집계가 느린 것은
그대로 남는다. 늘어나는 비용이 한 종류가 아니기 때문이다. 어떤 비용이 스냅샷으로 줄고
어떤 비용이 안 줄어드는지를 40만 건짜리 저장소를 만들어 직접 셌다.

## 개념

- **이벤트 소싱(event sourcing)**: 현재 상태 대신 그 상태에 이르기까지 일어난 **행위의 순서**를
  추가 전용(append-only) 저장소에 남기는 방식이다. 저장소가 기록의 원본이 된다.
- **애그리거트(aggregate)**: 이벤트 스트림 하나를 가지는 묶음 단위다. 이 글의 예제에서는
  계좌 하나가 애그리거트 하나이고, 그 계좌에 일어난 입출금이 그 스트림에 순서대로 쌓인다.
- **재수화(rehydration)**: 한 애그리거트의 이벤트를 처음부터 다시 적용해 현재 상태를
  만들어 내는 일이다. 아래에서는 **복원**이라고 쓴다. Azure 아키텍처 센터의 패턴 문서가
  이 이름을 쓴다.
- **스냅샷(snapshot)**: *N*건마다 그 시점의 상태를 따로 저장해 둔 것이다. 복원할 때
  가장 최근 스냅샷을 읽고 **그 뒤에 일어난 이벤트만** 적용한다.
- **투영(projection) / 읽기 모델**: 이벤트를 훑어 질의하기 좋은 형태로 미리 집계해 둔
  읽기 전용 표다. 구체화 뷰(materialized view)라고도 한다. 원본이 이벤트 쪽에 있으므로
  언제든 지우고 다시 만들 수 있다.
- **업캐스터(upcaster)**: 옛 버전 형식으로 저장된 이벤트를 읽는 순간 최신 형식으로 바꿔
  주는 변환 코드다. 이벤트를 고쳐 쓰는 대신 읽을 때마다 변환한다.

## 구조

읽기 경로가 하나가 아니라는 것이 이 글의 출발점이다. 스냅샷이 짧게 만드는 경로와 그렇지
않은 경로가 따로 있다.

![이벤트 소싱의 세 가지 읽기 경로](fig/replay-paths.svg)

> **출처**: [Azure Architecture Center — Event Sourcing pattern, "Problems and considerations" 중 Entity state re-creation 및 Versioning events 항목](https://learn.microsoft.com/en-us/azure/architecture/patterns/event-sourcing#problems-and-considerations)

## 동작 원리

복원 비용은 **적용할 이벤트 수 × 이벤트 하나의 처리 비용**이다. 두 번째 항이 일정하면 총비용은
이벤트 수에 비례한다. 즉 **엔티티가 오래 살아 있을수록 그 엔티티를 띄우는 비용이 비례해 늘어난다.**
주문처럼 수명이 짧은 엔티티는 문제가 안 되지만, 계좌·재고·구독처럼 몇 년을 사는 엔티티에서는
스트림이 수만 건으로 자란다.

스냅샷은 이 곱셈의 첫 항에 **상한**을 건다. *N*건마다 스냅샷을 두면 적용할 이벤트는 많아야
*N*−1건이다. 상수가 되는 것이 아니라 상한이 *N*으로 바뀌는 것이고, 평균은 대략 *N*/2다.

읽기 모델 재구축은 성격이 다르다. 입력이 "어느 엔티티의 현재 상태"가 아니라 **"모든 이벤트의
순서"**다. 스냅샷은 엔티티 단위로 만든 것이라 이 경로에서는 읽히지도 않는다.

## 실습 예제

`sqlite3` 명령줄 도구를 아래처럼 열고 SQL 블록을 위에서부터 차례로 붙여 넣으면 같은 결과가
나온다. JSON에서 값을 꺼내는 `->>` 연산자를 쓰므로 SQLite 3.38.0 이상이 필요하다.
전체 소스: [`code/replay_cost.sql`](code/replay_cost.sql), 실행 기록: [`code/output.txt`](code/output.txt)

```bash
sqlite3 -table -nullvalue NULL
```

### 예제 데이터 만들기

계좌 20개에 이벤트를 2만 건씩, 모두 40만 건을 넣는다. 먼저 표 두 개를 만든다.

```sql
-- 이벤트 저장소. 계좌 하나가 이벤트 스트림 하나이고, version 이 그 안의 순서다
CREATE TABLE event_log (
    seq          INTEGER PRIMARY KEY,
    aggregate_id TEXT    NOT NULL,
    version      INTEGER NOT NULL,
    event_type   TEXT    NOT NULL,
    schema_ver   INTEGER NOT NULL,
    payload      TEXT    NOT NULL
);
CREATE INDEX ix_event_log_aggregate ON event_log (aggregate_id, version);

-- 스냅샷. 그 version 까지 적용한 잔액을 남겨 둔다
CREATE TABLE snapshot (
    aggregate_id TEXT    NOT NULL,
    version      INTEGER NOT NULL,
    balance      INTEGER NOT NULL,
    PRIMARY KEY (aggregate_id, version)
);
```

이벤트를 채우고 앞부분과 건수를 확인한다.

```sql
-- 계좌 20개에 2만 건씩. 홀수 번째는 300 입금, 짝수 번째는 100 출금이다
WITH RECURSIVE
    account(a) AS (SELECT 0 UNION ALL SELECT a + 1 FROM account WHERE a < 19),
    step(v)    AS (SELECT 1 UNION ALL SELECT v + 1 FROM step WHERE v < 20000)
INSERT INTO event_log
SELECT a * 20000 + v,
       PRINTF('acct-%03d', a),
       v,
       CASE WHEN v % 2 = 1 THEN 'Deposited' ELSE 'Withdrawn' END,
       2,
       CASE WHEN v % 2 = 1 THEN '{"amount": 300}' ELSE '{"amount": 100}' END
FROM account CROSS JOIN step;

SELECT * FROM event_log WHERE aggregate_id = 'acct-000' ORDER BY version LIMIT 4;
SELECT COUNT(DISTINCT aggregate_id) AS accounts, COUNT(*) AS events FROM event_log;
```

**실행 결과**

```text
+-----+--------------+---------+------------+------------+-----------------+
| seq | aggregate_id | version | event_type | schema_ver |     payload     |
+-----+--------------+---------+------------+------------+-----------------+
|   1 | acct-000     |       1 | Deposited  |          2 | {"amount": 300} |
|   2 | acct-000     |       2 | Withdrawn  |          2 | {"amount": 100} |
|   3 | acct-000     |       3 | Deposited  |          2 | {"amount": 300} |
|   4 | acct-000     |       4 | Withdrawn  |          2 | {"amount": 100} |
+-----+--------------+---------+------------+------------+-----------------+
+----------+--------+
| accounts | events |
+----------+--------+
|       20 | 400000 |
+----------+--------+
```

### 복원 비용은 이벤트 수에 비례한다

복원은 계좌 하나의 이벤트를 전부 읽어 입금은 더하고 출금은 빼는 일이다. 실제 서비스에서는
애플리케이션이 이벤트를 하나씩 받아 적용하지만, 여기서는 같은 계산을 SQL 집계로 했다.
비용은 `.stats vmstep`이 찍는 `VM-steps`로 본다. SQLite 가상 머신(VM, SQL을 작은 명령으로 바꿔
실행하는 내부 구성 요소)이 그 문장을 끝낼 때까지 수행한 명령 수다. 시간과 달리 다시 돌려도
같은 값이 나온다.

```sql
-- 여기부터 문장마다 가상 머신이 수행한 명령 수를 같이 찍는다
.stats vmstep

-- 1-A 2,500번째 이벤트까지 복원
SELECT COUNT(*) AS applied,
       SUM(CASE event_type WHEN 'Deposited' THEN 1 ELSE -1 END
           * (payload ->> '$.amount')) AS balance
FROM event_log
WHERE aggregate_id = 'acct-000' AND version <= 2500;

-- 1-B 20,000번째 이벤트까지 복원
SELECT COUNT(*) AS applied,
       SUM(CASE event_type WHEN 'Deposited' THEN 1 ELSE -1 END
           * (payload ->> '$.amount')) AS balance
FROM event_log
WHERE aggregate_id = 'acct-000' AND version <= 20000;
```

**실행 결과**

```text
+---------+---------+
| applied | balance |
+---------+---------+
|    2500 |  250000 |
+---------+---------+
VM-steps: 28767
+---------+---------+
| applied | balance |
+---------+---------+
|   20000 | 2000000 |
+---------+---------+
VM-steps: 230017
```

이벤트가 2,500건에서 20,000건으로 여덟 배가 되자 명령 수도 28,767개에서 230,017개로 여덟 배가 됐다.
이벤트 하나에 드는 명령은 양쪽 다 11.5개로 같다. 이벤트당 비용이 일정하니 총비용이 이벤트 수를
그대로 따라간다.

### 스냅샷은 복원을 상수로 만들지 않는다

1만 건마다 그때까지의 잔액을 스냅샷으로 남긴다. 만드는 문장의 명령 수는 볼 일이 없어 잠시 껐다.

```sql
-- 2. 1만 건마다 스냅샷을 만든다
.stats off
INSERT INTO snapshot
SELECT aggregate_id, version, balance
FROM (
    SELECT aggregate_id, version,
           SUM(CASE event_type WHEN 'Deposited' THEN 1 ELSE -1 END
               * (payload ->> '$.amount'))
               OVER (PARTITION BY aggregate_id ORDER BY version) AS balance
    FROM event_log
)
WHERE version % 10000 = 0;
SELECT * FROM snapshot LIMIT 4;
SELECT COUNT(*) AS snapshots FROM snapshot;
.stats vmstep
```

**실행 결과**

```text
+--------------+---------+---------+
| aggregate_id | version | balance |
+--------------+---------+---------+
| acct-000     |   10000 | 1000000 |
| acct-000     |   20000 | 2000000 |
| acct-001     |   10000 | 1000000 |
| acct-001     |   20000 | 2000000 |
+--------------+---------+---------+
+-----------+
| snapshots |
+-----------+
|        40 |
+-----------+
```

이제 가장 가까운 스냅샷을 먼저 찾고, 그 뒤에 일어난 이벤트만 더한다. 먼저 스냅샷 바로 다음
지점이다.

```sql
-- 2-A 스냅샷 바로 다음인 10,001번째까지 복원
WITH base AS (
    SELECT version, balance FROM snapshot
    WHERE aggregate_id = 'acct-000' AND version <= 10001
    ORDER BY version DESC LIMIT 1
)
SELECT base.version AS from_snapshot,
       COUNT(*)     AS applied,
       base.balance + SUM(CASE event_type WHEN 'Deposited' THEN 1 ELSE -1 END
                          * (payload ->> '$.amount')) AS balance
FROM base JOIN event_log AS e
  ON e.aggregate_id = 'acct-000'
 AND e.version > base.version AND e.version <= 10001;
```

**실행 결과**

```text
+---------------+---------+---------+
| from_snapshot | applied | balance |
+---------------+---------+---------+
|         10000 |       1 | 1000300 |
+---------------+---------+---------+
VM-steps: 58
```

다음은 반대쪽 끝, 다음 스냅샷 바로 앞 지점이다. 같은 지점을 스냅샷 없이도 복원해 비교한다.

```sql
-- 2-B 다음 스냅샷 바로 앞인 19,999번째까지 복원
WITH base AS (
    SELECT version, balance FROM snapshot
    WHERE aggregate_id = 'acct-000' AND version <= 19999
    ORDER BY version DESC LIMIT 1
)
SELECT base.version AS from_snapshot,
       COUNT(*)     AS applied,
       base.balance + SUM(CASE event_type WHEN 'Deposited' THEN 1 ELSE -1 END
                          * (payload ->> '$.amount')) AS balance
FROM base JOIN event_log AS e
  ON e.aggregate_id = 'acct-000'
 AND e.version > base.version AND e.version <= 19999;

-- 2-C 같은 지점을 스냅샷 없이 복원
SELECT COUNT(*) AS applied,
       SUM(CASE event_type WHEN 'Deposited' THEN 1 ELSE -1 END
           * (payload ->> '$.amount')) AS balance
FROM event_log
WHERE aggregate_id = 'acct-000' AND version <= 19999;
```

**실행 결과**

```text
+---------------+---------+---------+
| from_snapshot | applied | balance |
+---------------+---------+---------+
|         10000 |    9999 | 2000100 |
+---------------+---------+---------+
VM-steps: 135031
+---------+---------+
| applied | balance |
+---------+---------+
|   19999 | 2000100 |
+---------+---------+
VM-steps: 230006
```

**스냅샷 직후는 명령 58개로 끝나지만 다음 스냅샷 직전은 여전히 1만 건에 가깝다.** 2만 건짜리
애그리거트에 1만 건 간격 스냅샷을 두면 최악의 경우 적용할 이벤트가 19,999건에서 9,999건으로
절반이 될 뿐이다. 명령 수로는 1.7배 차이에 그쳤다. 스냅샷과 이벤트를 이어 붙이는 쿼리라 이벤트
하나에 드는 명령이 11.5개에서 13.5개로 늘었기 때문이다. 스냅샷의 이득은
`스트림 길이 ÷ 스냅샷 간격`에 비례하므로, 20만 건짜리 스트림이라면 같은 간격에서 적용할 이벤트가
20분의 1이 된다. **간격을 정하기 전에 스트림이 얼마나 길어질지를 먼저 봐야 한다는 뜻이다.**

### 읽기 모델 재구축은 스냅샷이 줄여 주지 않는다

계좌별 잔액 표를 이벤트에서 처음부터 다시 만든다. 스냅샷 40개가 이미 있는 상태다.

```sql
-- 3. 읽기 모델 재구축 — 계좌별 잔액 표를 이벤트에서 다시 만든다
CREATE TABLE account_balance AS
SELECT aggregate_id,
       COUNT(*) AS applied,
       SUM(CASE event_type WHEN 'Deposited' THEN 1 ELSE -1 END
           * (payload ->> '$.amount')) AS balance
FROM event_log
GROUP BY aggregate_id;
.stats off
SELECT COUNT(*) AS accounts, SUM(applied) AS events_read FROM account_balance;
```

**실행 결과**

```text
VM-steps: 6200451
+----------+-------------+
| accounts | events_read |
+----------+-------------+
|       20 |      400000 |
+----------+-------------+
```

재구축 쿼리에는 `WHERE`가 없고 `snapshot`도 나오지 않는다. 스냅샷 40개가 있어도 읽은 건수는
40만 건 그대로이고, 명령은 620만 개가 들었다. 야간 배치가 느려지는 현상이 스냅샷
도입 뒤에도 그대로인 이유가 이것이다. 재구축 비용을 줄이려면 스냅샷이 아니라 **투영 단위의
체크포인트**(어디까지 반영했는지 기록해 두고 그 뒤부터 이어 읽는 것)가 필요하다.

### 업캐스터는 한 번 생기면 지워지지 않는다

이벤트 스키마가 v1에서 v2로 바뀐 계좌를 하나 만든다. v1은 금액을 `amount_str` 문자열에,
v2는 `amount` 정수에 담는다. 500 입금, 200 출금, 300 입금이니 맞는 잔액은 600이다.

```sql
-- 4. 옛 형식(v1)과 새 형식(v2)이 섞인 계좌. v1 은 금액을 amount_str 문자열에 담았다
INSERT INTO event_log VALUES
    (400001, 'acct-legacy', 1, 'Deposited', 1, '{"amount_str": "500"}'),
    (400002, 'acct-legacy', 2, 'Withdrawn', 1, '{"amount_str": "200"}'),
    (400003, 'acct-legacy', 3, 'Deposited', 2, '{"amount": 300}');

-- 4-A 새 형식만 아는 쿼리로 복원
SELECT COUNT(*) AS applied,
       SUM(CASE event_type WHEN 'Deposited' THEN 1 ELSE -1 END
           * (payload ->> '$.amount')) AS balance
FROM event_log
WHERE aggregate_id = 'acct-legacy';

-- 4-B 업캐스터를 끼워 복원 — v1 이면 amount_str 을 숫자로 바꿔 읽는다
SELECT COUNT(*) AS applied,
       SUM(CASE event_type WHEN 'Deposited' THEN 1 ELSE -1 END
           * CASE schema_ver
                 WHEN 1 THEN CAST(payload ->> '$.amount_str' AS INTEGER)
                 ELSE payload ->> '$.amount'
             END) AS balance
FROM event_log
WHERE aggregate_id = 'acct-legacy';
```

**실행 결과**

```text
+---------+---------+
| applied | balance |
+---------+---------+
|       3 |     300 |
+---------+---------+
+---------+---------+
| applied | balance |
+---------+---------+
|       3 |     600 |
+---------+---------+
```

4-A는 오류 없이 300이라는 **틀린 잔액**을 돌려줬다. v1 이벤트에는 `amount`가 없어 `->>`가 NULL을
주고, `SUM`은 NULL을 건너뛰기 때문이다. 이벤트 세 건을 읽었다고 나오므로 건수만 봐서는 알아챌 수
없다. 4-B처럼 버전을 보고 옛 형식을 바꿔 읽어야 600이 나온다. 이 변환이 업캐스터다.

옛 이벤트가 하나도 없는 계좌에도 이 변환은 비용을 더한다. 1-B와 같은 2만 건을 업캐스터를 끼워
다시 복원했다.

```sql
-- 4-C 옛 이벤트가 하나도 없는 계좌에 같은 업캐스터를 끼우면 (1-B 와 비교)
.stats vmstep
SELECT COUNT(*) AS applied,
       SUM(CASE event_type WHEN 'Deposited' THEN 1 ELSE -1 END
           * CASE schema_ver
                 WHEN 1 THEN CAST(payload ->> '$.amount_str' AS INTEGER)
                 ELSE payload ->> '$.amount'
             END) AS balance
FROM event_log
WHERE aggregate_id = 'acct-000' AND version <= 20000;
```

**실행 결과**

```text
+---------+---------+
| applied | balance |
+---------+---------+
|   20000 | 2000000 |
+---------+---------+
VM-steps: 270019
```

결과는 1-B와 같은데 명령은 230,017개에서 270,019개로 17% 늘었다. 이벤트마다 버전을 확인하는 데
명령이 2개씩 더 들어서다. 이벤트는 불변이라 v1 레코드는 **지워지지 않는다.** 따라서 v1을 아는
변환 코드도 그 이벤트가 저장소에 남아 있는 한 계속 유지해야 하고, 스키마를 바꿀 때마다 확인할
갈래가 늘어난다. 이것이 복원 비용의 **두 번째 항**, 즉 이벤트 하나의 처리 비용을 올리는 경로다.

## 실무에서 주의할 점

- **스냅샷 간격은 스트림 길이를 보고 정한다.** 간격 *N*은 복원 비용의 상한을 정하는 값이지
  성능을 켜는 스위치가 아니다. 스트림이 짧으면 스냅샷을 만드는 비용과 보관 비용만 늘고
  이득이 거의 없다. 위 예제에서 2만 건짜리 스트림에 1만 건 간격을 두니 최악의 지점에서
  적용할 이벤트가 절반으로 주는 데 그쳤다.
- **스냅샷은 진실의 원본이 아니다.** 원본은 이벤트 스트림이고 스냅샷은 언제든 다시 만들 수
  있는 캐시다. 애그리거트의 적용 로직에 버그가 있었다면 **스냅샷에 그 버그가 굳어 있으므로**
  고친 뒤 전부 다시 만들어야 한다. 스냅샷에 스키마 버전을 같이 남겨 두지 않으면 이때 어느
  것을 버려야 하는지 알 수 없다.
- **투영 재구축 시간을 운영 지표로 잡아 둔다.** 이 값은 이벤트 총량을 따라 단조 증가하고
  스냅샷으로 줄지 않는다. "장애가 나면 읽기 모델을 다시 만들면 된다"는 복구 계획은
  재구축이 몇 시간짜리가 되는 순간 계획이 아니게 된다. 저장소가 커지기 전에 재어 둔다.
- **옛 형식을 못 읽을 때 조용히 넘어가지 않게 한다.** 4-A처럼 없는 필드를 NULL로 읽는 코드는
  오류 대신 틀린 값을 낸다. 모르는 버전을 만나면 멈추게 하고, 맞는 잔액을 아는 옛 계좌
  하나를 테스트에 넣어 둔다.
- **스키마 변경 전략을 처음에 정한다.** 관용적 역직렬화(모르는 필드 무시), 이벤트 버저닝,
  업캐스팅, 그리고 최후 수단인 제자리 마이그레이션 중 무엇을 쓸지를 정해 두지 않으면
  첫 변경 때 제자리 마이그레이션으로 기운다. 그건 불변성을 깨서 감사 추적을 무너뜨린다.
- **개인정보는 이벤트 밖에 둔다.** 추가 전용 저장소는 삭제 요구와 정면으로 부딪힌다.
  식별자만 이벤트에 남기고 실제 값은 밖에 두거나, 분리할 수 없으면 주체별 키로 암호화해
  두고 키를 지우는 방식을 쓴다. 이벤트를 직접 지우면 스트림이 깨진다.
- **전부에 적용하지 않는다.** 결제 원장이나 주문 처리처럼 이력 자체가 요구사항인 곳에만
  쓰고, 사용자 프로필이나 설정 같은 곳은 그냥 CRUD로 둔다.

## 정리

- 복원 비용은 `적용 이벤트 수 × 이벤트당 처리 비용`이고, 예제에서 두 번째 항은 이벤트 수와
  상관없이 명령 11.5개로 일정했다. 그래서 총비용이 이벤트 수에 비례한다.
- 스냅샷은 첫 항에 상한을 걸 뿐이다. 간격 *N*이면 최악 *N*−1건, 평균 *N*/2건이다.
  2만 건 스트림에 1만 건 간격은 최악의 지점에서 적용할 이벤트를 절반으로 줄였다.
- 읽기 모델 재구축은 스냅샷 40개가 있어도 40만 건 전부를 읽었다. 이 경로에는
  투영별 체크포인트가 필요하다.
- 업캐스터는 그 버전의 이벤트가 저장소에 남아 있는 한 지워지지 않는다. 옛 이벤트가 없는
  계좌를 복원할 때도 이벤트마다 버전을 확인하는 비용이 붙었다.

## 참고 자료

- [Azure Architecture Center — Event Sourcing pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/event-sourcing)
- [Azure Architecture Center — CQRS pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/cqrs)
- [Azure Architecture Center — Materialized View pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/materialized-view)
- [SQLite — JSON Functions And Operators](https://www.sqlite.org/json1.html#jptr) — `->>` 연산자
- [SQLite — Command Line Shell For SQLite](https://www.sqlite.org/cli.html) — `.stats`
