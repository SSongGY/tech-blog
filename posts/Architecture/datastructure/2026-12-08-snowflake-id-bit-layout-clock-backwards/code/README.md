# 예제 코드 — Snowflake ID 를 가짜 시계로 돌려 보기

Twitter `snowflake-2010` 태그의 `IdWorker.scala` 중 `nextId`·`tilNextMillis` 를 파이썬으로 옮겼다.
실제 시계 대신 가짜 시계를 써서 결과가 매번 같다. 파이썬 표준 라이브러리만 쓴다.

## 실행

```bash
python snowflake.py
```

## 바꿔 볼 값

- `show_skew()` 의 `START_MS - 3` — 어긋남을 30ms 로 늘리면 뒤집힌 쌍이 얼마나 늘어나는지 본다
- `show_sharding()` 의 `% 8` — `% 7` 처럼 2의 거듭제곱이 아닌 수로 바꾸면 한산할 때도 고르게 퍼지는지 본다
- `SEQUENCE_BITS` — 10으로 줄이면 [3]에서 몇 번째 요청부터 다음 ms 를 기다리는지 본다
