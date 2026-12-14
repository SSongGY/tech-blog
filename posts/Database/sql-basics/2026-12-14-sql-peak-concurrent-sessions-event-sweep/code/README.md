# 예제 코드 — 동시에 열려 있던 세션의 최대치 — 시작 +1, 종료 -1 사건으로 풀어 누적 합

파이썬 표준 라이브러리(`sqlite3`)만 쓴다. 설치할 것은 없다.

## 실행

```bash
python peak_concurrency.py
```

## 파일

- `peak_concurrency.py` — 세션 구간 표(`session_log`)를 사건으로 풀어 누적 합을 내고, 자기 조인 방식과 답·비용을 대조한다
- `dbshow.py` — 표 정의와 데이터를 찍는 도우미 (저장소 `references/dbshow.py` 사본)
- `output.txt` — `blog.py run-example` 로 남긴 실행 기록

## 바꿔 볼 값

- `SESSIONS` 에서 세션 4의 시작을 `09:30` 에서 `09:31` 로 바꾸면 같은 시각에 끝나고 시작하는 쌍이 하나 줄어든다. [3-2]의 행이 어떻게 바뀌는지 본다
- `load_big_sessions` 의 세션 길이 상한 120분을 늘리면 겹치는 세션이 많아져 자기 조인의 명령 수가 더 빨리 는다
- `PROGRESS_STEP` 을 1로 줄이면 명령 수가 100 단위가 아니라 낱개로 세어진다 (대신 느려진다)
