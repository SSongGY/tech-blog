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
