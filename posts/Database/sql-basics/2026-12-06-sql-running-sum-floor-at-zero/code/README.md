# 예제 코드 — 0 아래로 내려가지 않는 누적 합

파이썬 표준 라이브러리(`sqlite3`, `random`)만 쓴다. 설치할 것이 없다.
창 함수를 쓰므로 SQLite 3.25.0 이상이 필요하다.

## 실행

```bash
python floor_running_sum.py
```

## 바꿔 볼 값

- `MOVE_ROWS` — 출고 요청 수량을 키워 부족분(`short_total`)이 언제 늘어나는지 본다
- `make_bulk_rows()` 호출 인자 — 품목당 기록 수를 늘리면 재귀 CTE 의 VDBE 명령 수가 어떻게 늘어나는지 본다
- `CAPACITY` — 용량을 20 으로 올리면 [7-1]과 [7-2]가 같아진다
