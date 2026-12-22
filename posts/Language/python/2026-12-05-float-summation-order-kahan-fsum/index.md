---
title: "부동소수 합계는 더하는 순서에 따라 달라진다 — 단순 합, Kahan 보정 합, math.fsum"
date: 2026-12-05
categories: [Language]
subcategory: python
track: general
tags: [floating-point, summation, kahan, python]
description: "크기와 부호가 섞인 float 10만 개를 정확한 분수 합과 대조했다. 반복문 단순 합은 섞을 때마다 20번 중 18가지 값을 냈고 상대 오차가 1.1e-14였다. Kahan은 1e100이 끼면 2를 0으로 냈고, Neumaier·math.fsum·Python 3.12 이후 내장 sum()은 정답을 float로 반올림한 값과 같았다. SQLite 3.49.1 sum()도 같은 결과를 냈다."
difficulty: 중급
feature: float-summation
environment: ["Python 3.13.5", "SQLite 3.49.1"]
verification: executed
verified: true
topic_id: gen-057
---

## 들어가며

이번 글에서는 같은 `float` 값들을 더해도 순서에 따라 합계가 달라지는 이유와, 그 오차를 줄이는 방법을 다룬다.

다음 상황을 가정해 보자. 한 스레드로 돌던 지표 집계를 여러 스레드로 나눠 더한 뒤 합치도록 고쳤더니, 회귀 테스트에서
합계가 소수점 아래 끝자리에서 이전과 다르게 나온다. 데이터는 같고 바뀐 것은 더하는 순서뿐이다. 보통은 비교할 때
`round(x, 6)`을 씌워 차이를 덮거나 "부동소수라 원래 그렇다"며 넘긴다. 그런데 덮은 차이는 상쇄가 큰 데이터에서 끝자리가 아니라 앞자리까지 올라온다. 1e16에 1을 더하고 1e16을 빼면 0이 나온다.

## 개념

IEEE 754 배정밀도(`float`)는 가수(significand, 유효숫자를 담는 부분) 53비트로 값을 담는다. 더할 때마다 결과를 이 자리에 맞춰 반올림하므로 **덧셈의
결합법칙이 성립하지 않는다.** `(0.1 + 0.2) + 0.3`과 `0.1 + (0.2 + 0.3)`이 다른 값이다. 그래서 같은 수들의 합도
더하는 순서에 따라 달라진다. Goldberg는 n개를 차례로 더하면 첫 항이 nε만큼, 마지막 항은 ε만큼만 흔들린다고
적는다(ε는 반올림 단위). 앞쪽 항일수록 반올림을 여러 번 거친다는 뜻이다.

이 오차를 줄이는 방법은 세 갈래다.

| 방법 | 하는 일 |
|---|---|
| 쌍별 합 | 반으로 나눠 더한다. 각 항이 거치는 반올림 횟수가 n에서 log n으로 준다 |
| 보정 합 (Kahan, Neumaier) | 덧셈마다 반올림으로 잃은 부분을 따로 모아 다음 덧셈에 되돌린다 |
| 부분합 여러 개 (`math.fsum`) | 서로 겹치지 않는 부분합 목록을 들고 다니며 잃는 자리 없이 더한다 |

## 구조

![Kahan 합의 한 걸음 — 창 밖으로 밀린 낮은 자리를 c에 받아 둔다](fig/kahan-lost-bits.svg)

> **출처**: [Goldberg, What Every Computer Scientist Should Know About Floating-Point Arithmetic — Theorem 14 and Theorem 8](https://docs.oracle.com/cd/E19957-01/806-3568/ncg_goldberg.html#1324) (Kahan 합 알고리즘), [Python 3.12 What's New — Other Language Changes](https://docs.python.org/3/whatsnew/3.12.html#other-language-changes) (내장 sum()의 Neumaier 합)

## 동작 원리

**Kahan 합**은 네 줄이다. `y = x − c`, `t = s + y`, `c = (t − s) − y`, `s = t`. 큰 누적값 s에 작은 y를 더하면 y의 낮은
자리가 가수 창 밖으로 밀려 사라진다. `t − s`는 실제로 더해진 y의 높은 자리이고, 거기서 y를 빼면 사라진 낮은 자리가
부호만 바뀌어 c에 남는다. 다음 항에서 그만큼을 되돌려 넣는다. Goldberg의 Kahan 합 공식 정리(Theorem 8)는
이렇게 하면 각 항의 상대 오차가 항 개수와 무관하게 2ε 안으로 묶인다고 적는다.

**Neumaier 합**은 Kahan이 놓치는 경우를 고친다. Kahan은 늘 "s가 크고 새 항이 작다"고 가정한다. 새 항이 s보다 크면
잃는 쪽은 s의 낮은 자리인데, Kahan 식은 그것을 받지 못한다. Neumaier는 `|s| ≥ |x|`인지로 갈라 어느 쪽이 잃었든 보정값에
모으고, 끝에 한 번 더한다. Python 3.12 What's New는 내장 `sum()`이 이 Neumaier 합으로 바뀌었다고 적는다(gh-100425).

**`math.fsum`**은 Python 문서에 여러 중간 부분합을 추적해 정밀도 손실을 피한다고 적혀 있다. 정확도는 IEEE 754 연산과
짝수 반올림 모드를 전제로 한다고 함께 적혀 있다.

## 실습 예제

전체 소스: [`code/`](code/) · 실행 기록: [`code/output.txt`](code/output.txt)

부호가 섞이고 크기가 10<sup>−6</sup>~10<sup>6</sup>인 float 10만 개를 시드를 고정해 만들고, `fractions.Fraction`으로 구한
**정확한 합**과 대조했다. 단순 합은 내장 `sum()`이 아니라 `for` 반복문으로 더한 것이다.

```text
[3] 10만 개, 상대 오차 (정확한 합 = 62810437.056518257)
    방법                     만든 순서   절댓값 오름차순   절댓값 내림차순
    단순 합(반복문)          1.144e-14         7.656e-16         7.290e-15
    쌍별 합                  4.206e-16         5.386e-17         1.834e-16
    Kahan                    6.476e-17         5.386e-17         5.386e-17
    Neumaier                 5.386e-17         5.386e-17         5.386e-17
    math.fsum                5.386e-17         5.386e-17         5.386e-17
    내장 sum()               5.386e-17         5.386e-17         5.386e-17
    정확한 합을 float 하나로 반올림한 값의 오차 = 5.386e-17
    math.fsum == float(정확한 합) : True
```

5.386e-17은 정확한 합을 float 하나로 반올림할 때 생기는
오차이고, 어떤 방법도 이보다 작을 수 없다. Neumaier·`fsum`·내장 `sum()`은 세 순서 모두에서 이 값에 닿았다.
단순 합은 만든 순서에서 그보다 200배 넘게 컸고, **절댓값이 작은 것부터** 더하자 약 15배 줄었다. 큰 것부터 더하면 다시 커졌다.
Kahan은 만든 순서에서 반올림 한계를 조금 넘었다.

```text
[4] 같은 10만 개를 20번 섞어 단순 합
    서로 다른 결과 18가지, 최솟값 62810437.0565168, 최댓값 62810437.05651833
    fsum 은 섞어도 62810437.05651826 (만든 순서와 같음: True)
```

순서만 바꾼 20번이 18가지 값을 냈다. 병렬 집계가 단일 스레드와 안 맞는 이유가 이것이다.

## 실무에서 주의할 점

**① Kahan은 상쇄가 큰 입력에서 실패한다.** `[1.0, 1e100, 1.0, −1e100]`의 정확한 합은 2다.

```text
    단순 합(반복문)  0.0
    쌍별 합          0.0
    Kahan            0.0
    Neumaier         2.0
    math.fsum        2.0
    내장 sum()       2.0
```

1e100을 더하는 순간 새 항이 누적값 1보다 커서, 잃는 쪽이 누적값의 1이다. Kahan의 보정식은 이것을 받지 못한다.
Kahan을 직접 구현했다면 Neumaier로 바꾸거나 `math.fsum`을 쓴다.

**② 내장 `sum()`의 결과는 Python 버전에 따라 다르다.** 3.13.5에서 `0.1`을 열 번 더하면 반복문은
`0.9999999999999999`, 내장 `sum()`은 `1.0`이었다. 3.12 미만에서 돌던 집계를 올리면 끝자리가 바뀌므로, 버전을
올린 뒤 결과 비교가 깨지면 이것부터 의심한다. 반대로 `functools.reduce(operator.add, …)`나 반복문은 여전히 단순 합이다.

**③ SQLite `sum()`도 단순 합처럼 동작하지 않았다.** SQLite 3.49.1에서 같은 입력을 넣었다.

```text
>> DELETE FROM measure
>> -- 위와 같은 문장을 값만 바꿔 3번 더
>> SELECT sum(val), total(val) FROM measure
    SQLite 1e16,1,-1e16      sum() 1.0                  total() 1.0
    SQLite 1,1e100,1,-1e100  sum() 2.0                  total() 2.0
>> INSERT INTO measure VALUES (-725.800688623233)
>> INSERT INTO measure VALUES (-0.0189791890714387)
>> SELECT sum(val) FROM measure
    SQLite 10만 개 sum() 상대 오차 5.386e-17
```

Neumaier와 같은 답이다. 다만 SQLite 집계 함수 문서는 알고리즘을 밝히지 않고 크기가 크게 다른 값을 더하면 부정확할 수
있다고만 적는다. 문서가 보장하지 않는 동작이므로 정확한 합이 필요하면 문서가 권하는 `decimal_sum()` 확장을 쓴다.

**④ 정확도에는 값이 든다.** 10만 개 한 번에 반복문 1.19ms, Kahan 3.20ms, Neumaier 4.95ms, 쌍별 합 7.46ms였다.
C로 구현된 `math.fsum`은 1.46ms, 내장 `sum()`은 0.40ms였다(측정 시간은 환경마다 흔들린다). 파이썬에서는 보정 합을
직접 짤 이유가 거의 없다. 돈 계산처럼 십진 자리가 정확해야 하면 이 글의 방법이 아니라 `decimal`을 쓴다.

## 정리

- float 덧셈은 결합법칙이 성립하지 않는다. 같은 10만 개를 섞을 때마다 단순 합은 20번에 18가지 값을 냈다.
- 단순 합은 작은 것부터 더하면 오차가 줄지만, 보정 합만큼 줄지는 않는다.
- Kahan은 새 항이 누적값보다 큰 경우를 놓친다. `[1, 1e100, 1, −1e100]`에서 0을 냈다.
- Neumaier·`math.fsum`·Python 3.12 이후 내장 `sum()`은 정답을 float로 반올림한 값과 같았다.
- SQLite 3.49.1 `sum()`도 같은 결과였지만 문서가 보장하는 동작은 아니다.

## 참고 자료

- [D. Goldberg, What Every Computer Scientist Should Know About Floating-Point Arithmetic, ACM Computing Surveys 23(1), 1991 (Oracle 재게재본)](https://docs.oracle.com/cd/E19957-01/806-3568/ncg_goldberg.html#1324) — Errors In Summation 절의 단순 합 오차, Theorem 8 Kahan 합 공식과 2ε 오차 한계
- [Python — math.fsum](https://docs.python.org/3/library/math.html#math.fsum) — 여러 중간 부분합을 추적한다는 설명과 IEEE 754·짝수 반올림 전제
- [Python — Built-in Functions: sum](https://docs.python.org/3/library/functions.html#sum) — 3.12에서 float 합 알고리즘이 바뀌었다는 변경 기록
- [Python 3.12 What's New — Other Language Changes](https://docs.python.org/3/whatsnew/3.12.html#other-language-changes) — sum()이 Neumaier 합을 쓴다는 문장
- [CPython gh-100425 — Improve accuracy of builtin sum() for float inputs](https://github.com/python/cpython/issues/100425) — Neumaier의 보정 합 변형을 쓰자는 제안
- [SQLite — Built-in Aggregate Functions: sum()·total()](https://www.sqlite.org/lang_aggfunc.html#sumunc) — 크기가 크게 다른 값의 합이 부정확할 수 있다는 경고와 decimal_sum() 안내
- A. Neumaier, "Rundungsfehleranalyse einiger Verfahren zur Summation endlicher Summen", *ZAMM* 54(1), 39–51 (1974) — Neumaier 합의 원 논문 (본문 미확인)
- 같은 저장소: [부동소수 돈 계산과 decimal](../2026-10-31-float-money-rounding-decimal/index.md)
