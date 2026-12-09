# 예제 코드 — Adler-32 와 CRC-32 비교

파이썬 표준 라이브러리(`zlib`·`random`)만 쓴다. 난수는 시드를 고정했다.
[5]의 속도는 기계마다 다르다. 구조적 결과([1]~[4])는 같아야 한다.

## 실행

```bash
python adler32_check.py
```

## 바꿔 볼 값

- `SAMPLE_COUNT` — 늘리면 CRC-32 충돌은 기대값(표본 수의 제곱 ÷ 2^33) 근처에서 늘고, 짧은 Adler-32 충돌은 훨씬 빨리 는다
- `LENGTHS` — 257 바이트 앞뒤를 넣어 s1 이 모듈러에 닿는 경계를 본다
- `adler32_reference` 의 `MOD_ADLER` 를 65535 로 바꾸면 zlib 값과 어긋난다
