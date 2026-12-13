# 예제 코드 — 누진 요금 계산 — 구간 표와 조인해 구간마다 나눠 곱하기

파이썬 표준 라이브러리(`sqlite3`)만 쓴다. 설치할 것은 없다.

## 실행

```bash
python tiered_pricing.py
```

## 파일

- `tiered_pricing.py` — 구간 표(`rate_band`)와 사용량(`meter_usage`)을 만들고 오답·정답 질의를 차례로 돌린다
- `dbshow.py` — 표 정의와 데이터를 찍는 도우미 (저장소 `references/dbshow.py` 사본)
- `output.txt` — `blog.py run-example` 로 남긴 실행 기록

## 바꿔 볼 값

- `RATE_BANDS` 의 상한을 하나 더 늘려 4구간으로 만들어도 정답 질의는 고칠 곳이 없다
- `USAGES` 에 구간 경계값(400, 401)을 더 넣어 오답 `BETWEEN` 이 두 행을 내는 자리를 늘려 본다
- 마지막 구간 상한을 `NULL` 대신 아주 큰 수(예: 999999999)로 바꾸면 [3]의 NULL 문제는 사라지지만, 그 수를 넘는 사용량에서 다시 틀린다
