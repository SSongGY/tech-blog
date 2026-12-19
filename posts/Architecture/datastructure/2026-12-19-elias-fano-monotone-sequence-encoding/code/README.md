# 예제 코드 — Elias-Fano 부호화

파이썬 표준 라이브러리만 쓴다(`math`, `random`, `bisect`). 난수는 시드를 고정했다.
비트 배열은 비트 하나를 1바이트에 담아 두었다 — 속도가 아니라 쓴 비트와 읽은 비트를 세기 위한 구현이다.

## 실행

```bash
python elias_fano.py
```

## 바꿔 볼 값

- `part4_access()`의 `quantum`을 32·16으로 더 줄여 읽는 비트와 포인터 공간이 어떻게 맞바뀌는지 본다
- `part2_space()`의 비율에 2의 거듭제곱(4, 8, 1024)을 넣어 상한식이 꼭 맞는 경우를 본다
- `part3_distribution()`의 묶음 안 간격 `randint(1, 8)`을 `randint(1, 200)`으로 바꾸면 varint 쪽만 커진다
