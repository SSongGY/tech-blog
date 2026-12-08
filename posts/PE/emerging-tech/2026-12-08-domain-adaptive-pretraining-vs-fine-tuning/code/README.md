# 계산 — Gururangan 외(ACL 2020) 표 3·5·9 다시 세기

모델을 다시 학습하지 않는다. 논문 표에 실린 숫자를 옮겨 적고, 본문 문장
("DAPT+TAPT 가 모든 과업에서 가장 좋다", "TAPT 가 약 60배 빠르다", "저장 공간 5.8M 배")을
그 숫자로 다시 계산해 본다. 파이썬 표준 라이브러리만 쓴다.

## 실행

```bash
python dapt_tables.py
```

## 바꿔 볼 값

- `TASKS` — 표 15(개발 세트) 값으로 바꾸면 HyperPartisan 에서 DAPT 가 RoBERTa 보다 낮아진다
- `TAPT_COST["storage"]` — `("8", "KB")` 로 두면 저장 공간 비율이 본문의 5.8M 에 가까워지는지 본다
