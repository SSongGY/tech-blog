# 예제 코드 — 상태 변경 이력으로 상태별 머문 시간 구하기

파이썬 표준 라이브러리(`sqlite3`)만 쓴다. 설치할 것은 없다. 시간 차이는 `unixepoch()` 로 구한다.

## 실행

```bash
python state_duration.py
```

## 파일

- `state_duration.py` — 티켓 상태 이력(`ticket_status_log`)을 만들고 LEAD·LAG 질의를 차례로 돌린다
- `dbshow.py` — 표 정의와 데이터를 찍는 도우미 (저장소 `references/dbshow.py` 사본)
- `output.txt` — `blog.py run-example` 로 남긴 실행 기록

## 바꿔 볼 값

- `AS_OF` 를 하루 뒤로 미루면 아직 끝나지 않은 상태(티켓 2의 in_progress, 티켓 3의 open)만 시간이 늘어난다
- `PERIOD_START` 를 `2026-11-30 00:00` 으로 당기면 티켓 2의 첫 open 구간이 그만큼 길어진다
- `STATUS_LOG` 에 같은 상태를 한 줄 더 넣어도 [5] 의 visits 는 그대로이고 [3] 의 visits 만 늘어난다
