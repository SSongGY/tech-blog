# 예제 코드 — 여러 컬럼 조합의 고유 개수 세기

## 실행

```bash
python count_distinct_pairs.py
```

표준 라이브러리만 쓴다. `dbshow.py`는 표 정의와 행을 찍는 도우미로, 저장소 `references/`의 사본이다.

## 바꿔볼 값

- `VISITS`에 `("A", "1|2")`와 `("A|1", "2")`를 더 넣어 구분자 방식이 몇 개를 더 잃는지 본다
- 구분자를 `char(31)`(단위 구분 문자)처럼 데이터에 나오지 않는 글자로 바꿔 [4]의 값이 [1]과 같아지는지 본다
- `customer_code`를 `COALESCE(customer_code, '')`로 감싸 NULL 행이 다시 세어지는지, 빈 문자열 고객과 겹치는지 본다
