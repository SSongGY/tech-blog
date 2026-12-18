# 예제 코드 — 패턴 검색 세 가지: LIKE, GLOB, REGEXP

## 실행

```bash
python pattern_search.py
```

표준 라이브러리만 쓴다. `dbshow.py`는 표 정의와 데이터를 찍는 보조 모듈이다.

## 바꿔볼 값

- `[5]`의 패턴을 `'Kim%'`, `'%kim'`으로 바꿔 실행계획이 어떻게 달라지는지 본다
- `PRAGMA case_sensitive_like = ON`을 `[6]` 앞에 넣으면 LIKE 가 어느 인덱스를 고르는지 본다
- `regexp_null_safe`에서 `re.search`를 `re.fullmatch`로 바꿔 부분 일치와 전체 일치의 차이를 본다
