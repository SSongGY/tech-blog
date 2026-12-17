# 예제 코드 — 파이썬 sqlite3 모듈의 암묵 트랜잭션

## 실행

```bash
python autocommit_modes.py
```

Python 3.12 이상이어야 `autocommit` 인자가 있다.

## 바꿔볼 값

- `INSERT` 대신 `CREATE TABLE`을 넣어 legacy 모드에서 `BEGIN`이 끼는지 본다
- `autocommit=False`에서 `commit()`을 빼고 `close()`만 하면 행이 남는지 본다
