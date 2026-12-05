# 예제 코드 — 부동소수 합계의 순서와 보정 합

파이썬 표준 라이브러리(`math`, `fractions`, `random`, `sqlite3`)만 쓴다. 설치할 것이 없다.
[3]·[6]의 내장 `sum()` 결과는 Python 3.12 이상과 그 아래가 다르다.

## 실행

```bash
python float_sum.py
```

## 바꿔 볼 값

- `make_values()`의 `randint(-6, 6)` — 자릿수 폭을 좁히면 단순 합의 오차가 줄고, 넓히면 커진다
- `make_values()`의 부호 — 전부 양수로 바꾸면 상쇄가 없어 [3]의 상대 오차가 크게 준다
- [5]의 `tricky` — 큰 수끼리 상쇄되는 다른 입력을 넣어 Kahan과 Neumaier가 갈리는지 본다
