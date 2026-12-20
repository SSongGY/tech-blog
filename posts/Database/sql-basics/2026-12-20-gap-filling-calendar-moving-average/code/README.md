# 빈 날짜 채우기와 7일 이동 평균

표준 라이브러리만 쓴다. 파이썬 내장 SQLite 3.49.1에서 돌렸다.

## 실행

```bash
python gap_filling.py
```

## 바꿔 볼 값

- `SALES`에 날짜를 더 비우거나 채워 [3]과 [5]의 `frame_start`가 어떻게 달라지는지 본다
- `PERIOD`의 시작·끝을 데이터 밖으로 넓혀 앞뒤 빈 날이 0으로 붙는지 본다
- [4]의 `RANGE BETWEEN 6 PRECEDING`을 `3 PRECEDING`으로 바꿔 분모가 어떻게 변하는지 본다
