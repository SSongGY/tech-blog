# 예제 코드 — 두 날짜 사이 영업일 세기

파이썬 표준 라이브러리(`sqlite3`)만 쓴다. 설치할 것이 없다.
재귀 CTE는 SQLite 3.8.3 이상에서 돈다.

## 실행

```bash
python business_days.py
```

## 바꿔 볼 값

- `HOLIDAY_ROWS` — 토요일 휴무일(`2026-03-28`)을 평일로 옮기면 [3-1]의 틀린 값이 [3]과 같아진다
- `WEEKDAYS_BEFORE` 의 기준일 `2001-01-01` 을 월요일이 아닌 날로 바꾸면 [5]의 `mismatched` 가 0이 아니게 된다
- [6]의 `OFFSET 2` 를 `OFFSET 4` 로 바꾸면 5영업일째 기한이 나온다
