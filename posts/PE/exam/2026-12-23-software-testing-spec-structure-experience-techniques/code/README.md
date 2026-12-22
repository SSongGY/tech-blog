# 배송비 계산 — 세 갈래 테스트 기법이 잡는 결함 비교

배송비 명세 하나에 명세 기반(결정 테이블·경계값), 구조 기반(분기 테스트),
경험 기반(오류 추정) 케이스를 따로 만들어 결함이 다른 구현 셋에 돌린다.
결함은 갈래마다 놓치는 것이 무엇인지 보이려고 일부러 하나씩 심었다.

- `fee_omission.py` — 제주 추가 요금을 구현하지 않은 구현
- `fee_extra_branch.py` — 명세에 없는 할증 갈래가 남은 구현
- `fee_missing_input.py` — 지역이 비어 들어오면 예외가 나는 구현
- `run_tests.py` — 케이스 정의, 실행, 분기 커버리지 측정

## 준비

```bash
python -m pip install -r requirements.txt
```

## 실행

```bash
python run_tests.py
```
