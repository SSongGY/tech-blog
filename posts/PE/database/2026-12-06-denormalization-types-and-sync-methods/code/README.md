# 반정규화 동기화 방안 비교

표준 라이브러리 `sqlite3`만 쓴다. 설치할 것이 없다.

## 실행

```bash
python denorm_sync.py
```

- `denorm_sync.py` — 중복 컬럼의 조회 실행계획, 갱신 행 수, 응용 로직·트리거·배치의 불일치 건수
- `dbshow.py` — 표 정의와 데이터를 찍는 도우미 (`references/dbshow.py` 사본)
