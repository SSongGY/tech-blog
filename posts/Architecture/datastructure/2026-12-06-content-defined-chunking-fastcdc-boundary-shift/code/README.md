# 예제 코드 — 콘텐츠 정의 청킹(CDC)

파이썬 표준 라이브러리(`hashlib`, `random`, `statistics`, `math`)만 쓴다. 설치할 것이 없다.
`random.Random.randbytes()` 를 쓰므로 Python 3.9 이상이 필요하다.

## 실행

```bash
python cdc_chunking.py
```

순수 파이썬으로 바이트마다 해시를 굴리므로 몇십 초 걸린다.

## 바꿔 볼 값

- `DATA_SEED`, `GEAR_SEED` — 다른 데이터·다른 Gear 표에서도 [3]의 재사용 비율이 비슷한지 본다
- `MIN_SIZE` — 4KB·8KB로 키우면 [2]의 평균이 얼마나 커지는지 본다(논문은 평균 = 기대 크기 + 최소 크기라고 적는다)
- `versions` — 삽입 위치를 끝으로 옮기면 고정 크기 청킹도 대부분을 재사용한다
