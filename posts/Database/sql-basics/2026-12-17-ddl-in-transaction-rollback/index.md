---
title: "트랜잭션 안의 DDL — CREATE·ALTER·DROP도 ROLLBACK 되는가"
date: 2026-12-17
categories: [Database]
subcategory: sql-basics
track: basics
tags: [sql, transaction, ddl, basics]
description: "SQLite에서 BEGIN 안의 CREATE TABLE·ALTER·DROP이 ROLLBACK으로 되돌아가는 것을 직접 돌려 보고, DDL이 트랜잭션을 끊는 MySQL과의 차이를 매뉴얼 근거로 짚는다."
difficulty: 입문
feature: transactional-ddl
environment: ["SQLite 3.49.1", "Python 3.13.5"]
verification: executed
verified: true
topic_id: db-154
---

## 들어가며

이번 글에서는 표 정의를 바꾸는 문장(DDL, Data Definition Language)을 트랜잭션으로 감싸면 `ROLLBACK`으로 되돌아가는지를 다룬다.

다음 상황을 가정해 보자. 배포 날 밤, 운영 DB에 컬럼을 하나 추가하고, 기존 행을 채우고, 새 표에 이력을 옮기는 스크립트를 돌린다. 스크립트가 세 번째 단계에서 실패하면 앞의 두 단계를 손으로 되돌려야 한다. `UPDATE`는 `ROLLBACK`으로 되돌린다는 것을 알고 있으니, 대부분은 "전부 `BEGIN`으로 감싸 두면 되겠지"라고 생각한다. 그런데 이 생각이 맞는지는 DB마다 다르다. 감쌌다고 믿고 돌렸다가 실패한 뒤에 `ALTER TABLE`만 남아 있는 것을 확인하는 경우가 생긴다.

## 개념

SQL 문장은 크게 둘로 나뉜다. 행을 읽고 바꾸는 DML(`INSERT`·`UPDATE`·`DELETE`)과, 표·인덱스 같은 객체를 만들고 바꾸는 DDL(`CREATE`·`ALTER`·`DROP`)이다. 트랜잭션은 여러 문장을 하나로 묶어 "전부 반영되거나 전부 없던 일이 되게" 하는 장치인데, DDL을 이 묶음에 넣어 주는지는 제품이 정한다.

SQLite는 DDL도 일반 쓰기 문장처럼 같은 트랜잭션 안에서 처리한다. 반면 MySQL 8.0 매뉴얼은 `CREATE`·`ALTER`·`DROP` 같은 DDL이 실행되기 전에 진행 중인 트랜잭션을 `COMMIT` 하듯 끝낸다고 적는다. 이것을 암묵적 커밋(implicit commit)이라 부른다.

## 구조

![같은 순서로 실행했을 때 SQLite와 MySQL의 차이](fig/ddl-rollback-timeline.svg)

> **출처**: [SQLite Transaction §2 Transactions](https://www.sqlite.org/lang_transaction.html#transactions) (SQLite 쪽 경로는 아래 실측), [MySQL 8.0 Reference Manual §15.3.3 Statements That Cause an Implicit Commit](https://dev.mysql.com/doc/refman/8.0/en/implicit-commit.html)

도식의 위쪽 줄은 아래 실습에서 실제로 돌린 결과이고, 아래쪽 줄은 매뉴얼에 적힌 동작이다. 이 환경에는 MySQL이 없어 실행 검증은 하지 못했다.

## 동작 원리

SQLite에서 표의 정의는 `sqlite_master`라는 내부 표에 행으로 저장된다. `CREATE TABLE`은 이 표에 행을 하나 넣는 일이고, `DROP TABLE`은 그 행을 지우는 일이다. 정의가 일반 데이터와 같은 파일 안의 같은 페이지(page, DB가 파일을 읽고 쓰는 고정 크기 조각) 체계에 담기므로, 트랜잭션이 `ROLLBACK`되면 데이터 페이지가 되돌아가는 것과 같은 방식으로 정의도 함께 되돌아간다. 별도의 "DDL 되돌리기 기능"이 있는 것이 아니다.

MySQL은 설계가 다르다. DDL을 만나면 앞선 트랜잭션을 먼저 확정하고 DDL을 실행한다. 그래서 `BEGIN` 뒤에 `CREATE TABLE`을 쓰면 그 시점에 앞의 변경이 이미 `COMMIT`된다. 매뉴얼은 같은 항목에서 `ROLLBACK`으로 `CREATE TABLE`을 되돌릴 수 없다고 적는다. 어느 쪽이 더 낫다는 이야기가 아니라, 같은 스크립트가 다른 결과를 낸다는 이야기다.

## 실습 예제

표 `product`에 두 행을 넣어 두고, 각 DDL 앞에 `BEGIN`을 걸고 뒤에서 `ROLLBACK`한다. 파이썬이 `BEGIN`을 알아서 끼워 넣지 않도록 `isolation_level=None`으로 연결한다. 전체 소스: [`code/`](code/)

```python
conn = sqlite3.connect(":memory:", isolation_level=None)
conn.execute("BEGIN")
conn.execute("CREATE TABLE memo (memo_id INTEGER PRIMARY KEY, body TEXT)")
print("  트랜잭션 안   :", list_objects(conn))
conn.execute("ROLLBACK")
print("  ROLLBACK 뒤   :", list_objects(conn))
```

실행 결과(`code/output.txt`에서 가져옴):

```text
[1] CREATE TABLE 후 ROLLBACK
  트랜잭션 안   : ['table:memo', 'table:product']
  ROLLBACK 뒤   : ['table:product']

[2] ALTER TABLE ADD COLUMN 후 ROLLBACK
  트랜잭션 안   : ['product_id', 'name', 'price', 'stock']
  ROLLBACK 뒤   : ['product_id', 'name', 'price']

[3] DROP TABLE 후 ROLLBACK
  트랜잭션 안   : []
  ROLLBACK 뒤   : ['table:product']
  행 수         : 2
```

세 DDL이 모두 되돌아갔다. 특히 `DROP TABLE`은 표 정의만이 아니라 행 2개까지 돌아왔다. 이어서 DDL과 DML을 섞은 경우다.

```text
[4] DDL 과 DML 을 섞어 한 트랜잭션으로 묶은 뒤 ROLLBACK
>> INSERT INTO price_log SELECT product_id, price FROM product
>> UPDATE product SET price = price * 2
>> SELECT type, name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY name
>> SELECT SUM(price) FROM product
  트랜잭션 안   : ['table:price_log', 'table:product'] (90000,)
  ROLLBACK 뒤   : ['table:product'] (45000,)

[5] COMMIT 하면 DDL 도 남는다
  COMMIT 뒤     : ['table:memo', 'table:product']

[6] 다른 연결에서 보이는 시점 (파일 DB)
>> SELECT name FROM sqlite_master WHERE name = 't'
  쓰는 쪽 COMMIT 전, 읽는 쪽 : []
  쓰는 쪽 COMMIT 후, 읽는 쪽 : [('t',)]
```

[4]에서 새 표 생성, 이력 복사, 가격 2배 갱신이 한 묶음으로 사라지고 합계가 45000으로 돌아왔다. [6]에서 다른 연결은 `COMMIT` 전까지 새 표를 보지 못한다. 표 정의도 데이터처럼 확정된 뒤에야 공개된다.

## 실무에서 주의할 점

- **이식하는 스크립트에서 믿지 않는다.** SQLite에서 "전부 `BEGIN`으로 감쌌으니 안전하다"고 확인한 마이그레이션(migration, 표 구조를 바꾸고 데이터를 그에 맞게 옮기는 작업)을 MySQL에 그대로 돌리면 DDL 지점에서 앞 단계가 확정된다. 제품을 옮길 때는 DDL이 트랜잭션에 묶이는지를 매뉴얼에서 먼저 확인한다.
- **`ALTER` 직전에 백업이나 확인 지점을 둔다.** 되돌릴 수 있는 환경에서도 트랜잭션이 길어지면 쓰기 잠금을 오래 쥔다. DDL은 표 정의를 건드리므로 다른 연결의 쓰기를 막는 시간이 길어지기 쉽다.
- **`ROLLBACK` 뒤에는 객체 목록을 다시 본다.** [1]~[3]처럼 `sqlite_master`나 `PRAGMA table_info`로 실제 상태를 확인하는 습관이 필요하다. 이 글은 `ADD COLUMN`만 확인했고, 다른 `ALTER` 종류는 직접 돌려 보지 않았다.
- **DDL을 끼운 트랜잭션 안에 외부 효과를 넣지 않는다.** 파일 쓰기나 메시지 발행은 `ROLLBACK`으로 되돌릴 수 없다.

## 정리

- SQLite 3.49.1에서 `CREATE TABLE`·`ALTER TABLE ADD COLUMN`·`DROP TABLE`은 트랜잭션 안에서 실행되고 `ROLLBACK`으로 되돌아간다.
- 표 정의가 `sqlite_master`의 행으로 저장되어 데이터와 같은 방식으로 되돌려지기 때문이다.
- 다른 연결은 `COMMIT` 전까지 새 표를 보지 못한다.
- MySQL 8.0 매뉴얼은 DDL이 암묵적 커밋을 일으킨다고 적는다. 같은 스크립트가 제품마다 다르게 끝난다.

## 참고 자료

- [SQLite Transaction](https://www.sqlite.org/lang_transaction.html)
- [MySQL 8.0 Reference Manual §15.3.3 Statements That Cause an Implicit Commit](https://dev.mysql.com/doc/refman/8.0/en/implicit-commit.html)
