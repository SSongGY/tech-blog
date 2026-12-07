# 예제 코드 — 방향 없는 쌍의 중복을 min·max로 정규화하기

파이썬 표준 라이브러리(`sqlite3`)만 쓴다. 설치할 것이 없다.
식 인덱스(SQLite 3.9.0 이상)를 쓴다.

## 실행

```bash
python symmetric_pairs.py
```

## 바꿔 볼 값

- `FRIEND_ROWS` — 반대 방향 행을 더 넣어 [2-1]의 세 숫자가 어떻게 벌어지는지 본다
- [5]의 `MIN(rowid)` 를 `MAX(rowid)` 로 바꾸면 2-3 쌍에서 날짜가 다른 행이 남는다
- [8]의 `friend_null` 에 `(NULL, NULL)` 을 넣으면 정규화 결과가 몇 행이 되는지 본다
