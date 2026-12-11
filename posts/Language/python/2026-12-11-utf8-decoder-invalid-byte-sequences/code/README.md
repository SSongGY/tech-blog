# 예제 코드 — UTF-8 디코더가 거르는 바이트열

파이썬 표준 라이브러리(`codecs`, `sqlite3`)만 쓴다. 설치할 것이 없다.

## 실행

```bash
python utf8_invalid.py
```

## 바꿔 볼 값

- `INVALID_SAMPLES` 에 `F8 88 80 80 80`(옛 5바이트 형식)을 더해 [2]·[3]에서 어떻게 다뤄지는지 본다
- [5]의 입력을 `errors="backslashreplace"` 로 바꿔 어느 바이트가 한 덩어리로 묶이는지 본다
- [7]에 `X'61F4908080'`(U+110000 자리)을 더해 `length()` 가 몇을 세는지 본다
