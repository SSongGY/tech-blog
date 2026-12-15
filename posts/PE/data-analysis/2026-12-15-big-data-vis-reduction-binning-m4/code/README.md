# 예제 코드 — 빅데이터 시각화의 데이터 축소

파이썬 표준 라이브러리(`random`, `sqlite3`)만 쓴다. 설치할 것은 없다.

## 실행

```bash
python m4_check.py
```

## 파일

- `m4_check.py` — imMens 큐브 분해 레코드 수 계산, 시계열 10만 건에 PAA·첫 행 표본·무작위 표본·MinMax·M4 다섯 가지 축소를 SQLite 질의로 돌려 원본 그림과 화소 단위로 비교
- `output.txt` — `blog.py run-example` 로 남긴 실행 기록

## 바꿔 볼 값

- `WIDTHS` — 화면 폭을 바꿔도 M4 의 어긋난 화소는 0 이어야 한다(M4 논문 정리 1)
- `make_series` 의 공백 구간(30,000 ~ 34,000)을 없애면 MinMax 의 오차가 얼마나 줄어드는지 본다
- `SEED` — 난수 씨앗. 바꾸면 행 수와 화소 수가 조금씩 바뀌지만 M4 가 0 인 것은 그대로다
