# 예제 코드 — Raft 리더 선출과 선거 타임아웃

파이썬 표준 라이브러리(`heapq`, `random`, `statistics`)만 쓴다. 설치할 것은 없다. 실제 시간을 기다리지 않고 가짜 시계로 이벤트를 차례로 처리한다.

## 실행

```bash
python raft_election.py
```

## 파일

- `raft_election.py` — 서버 5대의 선출을 이벤트 시뮬레이션으로 돌려 타임아웃 구간별 리더 부재 시간과 분할 투표 횟수를 센다
- `output.txt` — `blog.py run-example` 로 남긴 실행 기록

## 바꿔 볼 값

- `DELAY_MS` — 메시지 지연을 늘리면 같은 타임아웃에서도 분할 투표가 늘어난다
- `SERVERS` — 7대·9대로 늘려 본다. 논문은 9대도 비슷했다고 적는다
- `RANDOMNESS_CASES` — 무작위 폭을 더 잘게 나눠 분할 투표가 사라지는 지점을 찾는다
