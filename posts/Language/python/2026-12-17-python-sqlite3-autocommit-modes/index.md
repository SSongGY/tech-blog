---
title: "파이썬 sqlite3로 INSERT한 행이 다른 연결에서 안 보이는 이유 — autocommit 설정별 커밋 시점"
date: 2026-12-17
categories: [Language]
subcategory: python
track: general
tags: [python, sqlite3, transaction, autocommit]
description: "같은 INSERT 한 줄이 연결 설정에 따라 다른 연결에서 보이기도 하고 안 보이기도 한다. 파이썬 3.13의 sqlite3 모듈에서 네 가지 설정을 나란히 돌려 확인한다."
difficulty: 중급
feature: python-sqlite3-autocommit
environment: ["Python 3.13.5", "SQLite 3.49.1"]
verification: executed
verified: true
topic_id: gen-067
---

## 들어가며

이번 글에서는 파이썬 `sqlite3` 모듈의 연결 설정에 따라 `INSERT`가 언제 확정되고 언제 다른 연결에 보이는지를 다룬다.

다음 상황을 가정해 보자. 배치 스크립트가 SQLite 파일에 로그를 쌓고, 같은 파일을 다른 프로세스가 읽어 화면에 보여 준다. 쓰는 쪽에서 `INSERT`는 분명히 실행됐는데 읽는 쪽에는 몇 분째 행이 보이지 않는다. 쓰는 쪽 코드에는 `commit()`이 없다. 파이썬 `sqlite3`가 알아서 확정해 줄 것이라고 생각했기 때문이다. 이런 경우 보통 읽는 쪽 쿼리를 의심하며 시간을 쓴다. 연결 두 개와 파일 하나만 있으면 원인이 쓰는 쪽에 있다는 것을 바로 확인할 수 있다.

## 개념

`sqlite3` 모듈에는 트랜잭션을 다루는 방식이 두 갈래 있다. 하나는 옛 방식(legacy)으로, 모듈이 `INSERT`·`UPDATE`·`DELETE`·`REPLACE` 앞에서 필요하면 `BEGIN`을 대신 실행한다. 확정은 사용자가 `commit()`을 불러야 한다. 연결의 `isolation_level` 속성이 이 동작을 조절하고, 기본값은 `DEFERRED`다. 다른 하나는 파이썬 3.12에 추가된 `autocommit` 속성으로, 모듈이 `BEGIN`을 끼워 넣지 않고 설정값대로만 움직인다.

`autocommit`은 세 값을 가진다. `True`는 문장마다 즉시 확정하고, `False`는 트랜잭션이 항상 열려 있게 하며, 기본값인 `LEGACY_TRANSACTION_CONTROL`은 위의 옛 방식을 따른다. 매뉴얼은 이 기본값이 앞으로 `False`로 바뀔 예정이라고 적는다(시점은 적혀 있지 않다).

## 구조

![INSERT 직후 다른 연결에서 보이는지를 연결 방식별로 비교한 표](fig/autocommit-modes.svg)

> **출처**: [Python 3.13 sqlite3 — Transaction control via the autocommit attribute](https://docs.python.org/3.13/library/sqlite3.html#transaction-control-via-the-autocommit-attribute) (표의 값은 아래 실측)

## 동작 원리

차이는 "`BEGIN`을 누가, 언제 실행하는가"에서 나온다. SQLite는 트랜잭션 밖에서 실행한 문장을 그 자리에서 확정한다. 그래서 `BEGIN`이 없으면 `INSERT`가 곧 확정이고, 있으면 `COMMIT`까지 다른 연결에 공개되지 않는다.

옛 방식에서는 모듈이 `INSERT`를 만나는 순간 `BEGIN`을 끼운다. 그래서 연결 직후에는 열린 트랜잭션이 없고(`in_transaction`이 `False`), `INSERT` 뒤에 `True`가 된다. `isolation_level=None`은 이 끼워 넣기를 끈다. `autocommit=False`는 그보다 앞서, 연결을 여는 순간부터 트랜잭션을 열어 둔다. 그래서 첫 문장을 실행하기도 전에 `in_transaction`이 이미 `True`다.

## 실습 예제

같은 표 `log`를 만들어 두고, 연결 방식만 바꿔 가며 `INSERT` 한 줄을 실행한 뒤 다른 연결에서 행 수를 센다. 전체 소스: [`code/`](code/)

```python
writer = sqlite3.connect(path, **kwargs)
reader = sqlite3.connect(path)
writer.execute("INSERT INTO log (msg) VALUES ('a')")
print(writer.in_transaction, reader.execute("SELECT COUNT(*) FROM log").fetchone()[0])
```

실행 결과(`code/output.txt`에서 가져옴):

```text
Python 3.13.5 / SQLite 3.49.1

[기본값 (legacy, isolation_level='')]  연결 인자: {}
  연결 직후 in_transaction        : False
  INSERT 뒤 in_transaction        : True
  INSERT 뒤 다른 연결에서 보이는 행: 0
  commit() 뒤 다른 연결에서 보이는 행: 1

[isolation_level=None]  연결 인자: {'isolation_level': None}
  연결 직후 in_transaction        : False
  INSERT 뒤 in_transaction        : False
  INSERT 뒤 다른 연결에서 보이는 행: 1
  commit() 뒤 다른 연결에서 보이는 행: 1

[autocommit=False]  연결 인자: {'autocommit': False}
  연결 직후 in_transaction        : True
  INSERT 뒤 in_transaction        : True
  INSERT 뒤 다른 연결에서 보이는 행: 0
  commit() 뒤 다른 연결에서 보이는 행: 1

[autocommit=True]  연결 인자: {'autocommit': True}
  연결 직후 in_transaction        : False
  INSERT 뒤 in_transaction        : False
  INSERT 뒤 다른 연결에서 보이는 행: 1
```

기본값과 `autocommit=False`는 `commit()` 전까지 0행이고, `isolation_level=None`과 `autocommit=True`는 `INSERT` 직후 1행이다. 두 갈래의 눈에 띄는 차이는 연결 직후의 `in_transaction`이다. 기본값은 `False`인데 `autocommit=False`는 `True`다. 겉으로는 둘 다 "commit()을 불러야 확정된다"로 보이지만, 앞쪽은 쓰기 문장을 만났을 때 트랜잭션을 열고 뒤쪽은 연결할 때 이미 연다.

## 실무에서 주의할 점

- **`commit()` 없이 `close()`하면 사라진다.** 기본값과 `autocommit=False` 모두 열린 트랜잭션이 확정되지 않은 채 연결이 닫히면 그 변경은 버려진다. 이 글의 예제는 이 경우를 따로 돌리지 않았으니, 쓰는 코드에서는 직접 확인한다.
- **읽기만 하는 연결도 트랜잭션을 쥔다.** `autocommit=False`에서는 `SELECT`만 해도 열린 트랜잭션이 남는다. 열린 채 오래 두면 다른 연결의 쓰기가 막히는 자리가 생길 수 있으므로, 읽은 뒤에는 `commit()`이나 `rollback()`으로 닫는다.
- **같은 코드가 연결 설정만 바뀌면 다르게 돈다.** `isolation_level=None`으로 쓰던 코드를 `autocommit=False`로 옮기면 모든 쓰기에 `commit()`이 필요해진다. 반대 방향이면 묶여 있던 여러 문장이 하나씩 즉시 확정된다.
- **파이썬 버전을 확인한다.** `autocommit` 인자는 3.12부터 있다. 3.11 이하에서는 인자를 받지 않는다.
- **기본값은 바뀔 예정이다.** 매뉴얼의 예고대로면 설정을 적지 않은 코드의 동작이 어느 버전에서 달라진다. 새 코드는 `autocommit`을 명시하는 쪽이 안전하다.

## 정리

- 같은 `INSERT`가 연결 방식에 따라 즉시 보이거나 `commit()`까지 안 보인다. 네 설정을 돌려 확인했다.
- 갈림은 `BEGIN`을 누가 언제 실행하느냐에서 나온다. 옛 방식은 쓰기 문장 앞에서, `autocommit=False`는 연결할 때, `autocommit=True`와 `isolation_level=None`은 아예 실행하지 않는다.
- 연결 직후 `in_transaction` 값이 두 갈래를 가르는 가장 빠른 점검 수단이다.
- 새 코드는 `autocommit`을 명시한다.

## 참고 자료

- [Python 3.13 sqlite3 — Transaction control](https://docs.python.org/3.13/library/sqlite3.html#transaction-control)
- [SQLite Transaction](https://www.sqlite.org/lang_transaction.html)
