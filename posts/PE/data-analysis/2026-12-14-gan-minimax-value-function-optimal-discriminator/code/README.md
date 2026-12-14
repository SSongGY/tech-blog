# 예제 코드 — 생성적 적대 신경망(GAN) 가치 함수 검산

파이썬 표준 라이브러리(`math`)만 쓴다. 설치할 것은 없다.

## 실행

```bash
python gan_value_check.py
```

## 파일

- `gan_value_check.py` — x 가 다섯 값만 갖는 이산 분포에서 최적 판별자, C(G), 기울기 크기, 알고리즘 1 의 수렴을 계산한다
- `output.txt` — `blog.py run-example` 로 남긴 실행 기록

## 바꿔 볼 값

- `P_DATA` 를 바꿔도 [2]의 `p_g = p_data` 줄은 항상 `-log 4` 가 나온다
- `LEARNING_RATE` 를 키우면 [4]에서 `k = 1` 줄의 수렴이 어떻게 달라지는지 본다
- `train()` 의 `generator_step` 을 `log D` 를 올리는 꼴로 바꾸면 [3]의 비포화 손실로 학습하는 셈이 된다
