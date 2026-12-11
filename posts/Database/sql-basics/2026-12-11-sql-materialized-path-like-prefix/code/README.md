# 예제 코드 — 계층을 경로 문자열로 저장하기

파이썬 표준 라이브러리(`sqlite3`)만 쓴다. 설치할 것이 없다.

## 실행

```bash
python materialized_path.py
```

## 바꿔 볼 값

- `build_big_tree()` 의 `range(5)` 를 `range(4)` 로 줄이면 [5]의 SCAN 과 SEARCH 차이가 어떻게 줄어드는지 본다
- [2]의 `LIKE '1%'` 를 `LIKE '1/%'` 와 `path = '1' OR path LIKE '1/%'` 로 바꿔 자기 자신 포함 여부를 비교한다
- [4-4]의 `COLLATE NOCASE` 색인을 지우고 `PRAGMA case_sensitive_like = ON` 을 켠 채 [5]를 돌려 본다
