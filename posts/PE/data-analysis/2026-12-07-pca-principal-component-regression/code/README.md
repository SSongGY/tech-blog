# 예제 코드 — 주성분 분석과 주성분 회귀 검산

파이썬 표준 라이브러리(`math`, `random`, `statistics`)만 쓴다. 설치할 것이 없다.
고유분해는 야코비 회전법으로 직접 구현했다.

## 실행

```bash
python pca_pcr.py
```

## 바꿔 볼 값

- `WAFER_ROWS` — NIST 예제 자료. 한 행을 바꾸면 고유값 합은 그대로 3이고 곱(행렬식)만 바뀐다
- `monte_carlo()` 의 `noise_x2` — 0.1 을 1.0 으로 키우면 공선성이 약해져 OLS 계수의 흩어짐이 줄어든다
- `fit_pcr()` 의 `keep` — 3 으로 두면 PCR 이 OLS 와 같은 계수를 낸다
