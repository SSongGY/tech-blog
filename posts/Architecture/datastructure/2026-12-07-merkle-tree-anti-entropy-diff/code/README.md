# 예제 코드 — 머클 트리와 복제본 비교

파이썬 표준 라이브러리(`hashlib`, `math`, `random`)만 쓴다. 설치할 것이 없다.
해시는 RFC 6962 와 같은 SHA-256 이다.

## 실행

```bash
python merkle.py
```

## 바꿔 볼 값

- `anti_entropy()` 의 `n` — 키 수를 10만으로 늘리면 비교한 해시 수가 log 로만 늘어나는지 본다
- `buckets` — 버킷을 늘리면 [6]의 전송 대상 키가 줄고 비교한 해시가 늘어난다
- `LEAF_PREFIX`·`NODE_PREFIX` — 둘을 같은 값으로 두면 [7]의 RFC 쪽 결과도 같아지는지 본다
