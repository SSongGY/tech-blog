# 예제 코드 — TCP 재전송 타임아웃(RTO) 계산

파이썬 표준 라이브러리(`random`, `statistics`)만 쓴다. 설치할 것은 없다. 실제 소켓은 열지 않는다.

## 실행

```bash
python rto_estimator.py
```

## 파일

- `rto_estimator.py` — RFC 6298 의 SRTT·RTTVAR·RTO 규칙, RFC 793 의 예시 절차, 고정 타임아웃을 같은 RTT 표본열에 돌려 헛 재전송 횟수를 센다
- `output.txt` — `blog.py run-example` 로 남긴 실행 기록

## 바꿔 볼 값

- `jittery_samples` 의 지터 폭 `0.25` 를 `0.5` 로 키우면 [2]에서 하한 없는 방식의 헛 재전송이 얼마나 느는지 본다
- 지연 급증 확률 `0.01` 을 0 으로 두면 하한 없는 RFC 6298 과 하한 1초의 차이가 지터만으로 얼마나 나는지 본다
- [3]의 `1.5` 를 `0.9` 로 낮추면 1초 하한 아래라 세 방식 모두 헛 재전송이 없다
- `Rfc6298Estimator.K` 를 2로 줄이면 RTO 가 SRTT 에 더 붙고 헛 재전송이 는다
