# 예제 코드 — 퍼널 전환율을 사람 수로 세기

파이썬 표준 라이브러리(`sqlite3`)만 쓴다. 설치할 것이 없다.
`group_concat(DISTINCT x)`(인자 하나)와 `FILTER` 없는 `MIN(CASE ...)` 만 쓰므로 SQLite 3.x 어느 판에서도 돈다.

## 실행

```bash
python funnel.py
```

## 바꿔 볼 값

- `EVENT_ROWS` — 2번 사용자의 `view` 를 더 늘려 [1]의 이벤트 수만 커지고 [2]의 사람 수는 그대로인 것을 본다
- [4]의 `first_cart > first_view` 를 `first_cart IS NOT NULL` 로 바꾸면 순서를 무시한 [2]와 같은 숫자가 나온다
- [5]의 `* 1.0` 을 지우면 소수 전환율이 0 이 된다
