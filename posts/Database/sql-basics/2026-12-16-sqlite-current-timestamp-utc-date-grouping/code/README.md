# 예제 코드 — CURRENT_TIMESTAMP 는 UTC 다

파이썬 표준 라이브러리(`sqlite3`)만 쓴다. 설치할 것은 없다.

## 실행

```bash
python utc_date_grouping.py
```

## 파일

- `utc_date_grouping.py` — 주문 표(`purchase`)에 UTC 시각 8행을 넣고 날짜별 집계·하루치 조회·실행계획을 차례로 찍는다
- `dbshow.py` — 표 정의와 데이터를 찍는 도우미 (저장소 `references/dbshow.py` 사본)
- `output.txt` — `blog.py run-example` 로 남긴 실행 기록

## 주의

- [1]의 저장된 문자열은 실행할 때마다 바뀐다. 비교하는 것은 "파이썬 UTC 시각과 2초 이내인가"다
- [1]·[4]의 `'localtime'` 결과는 **운영체제 시간대**를 따른다. 이 기록은 한국 표준시(UTC+9) 컴퓨터에서 뽑았다.
  다른 시간대에서 돌리면 [4]의 `by_localtime` 칸이 `by_offset` 과 달라진다

## 바꿔 볼 값

- `KST_OFFSET` 을 `'+0 hours'` 로 바꾸면 [2-B] 가 [2-A] 와 같아진다
- [3-D] 의 `probe` 에 값을 더해 경계 근처에서 두 조건이 같은 답을 내는지 본다
