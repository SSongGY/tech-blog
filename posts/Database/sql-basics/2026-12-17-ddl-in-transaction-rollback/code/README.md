# 예제 코드 — 트랜잭션 안의 DDL — CREATE·ALTER·DROP도 ROLLBACK 되는가

## 실행

```bash
python ddl_rollback.py
```

## 바꿔볼 값

- `[2]`의 `ALTER TABLE`을 `RENAME COLUMN`이나 `DROP COLUMN`으로 바꿔 같은 결과가 나오는지 본다
- `isolation_level=None`을 지우면 파이썬이 DML 앞에서 `BEGIN`을 끼워 넣는 모습이 달라진다
