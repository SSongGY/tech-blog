---
title: "파이썬 set에 정수 3만 2천 개를 넣는 데 3.5초가 걸리는 경우 — dict·set의 해시 충돌"
date: 2026-11-30
categories: [Language]
subcategory: python
track: general
tags: [python, dict, hash, hash-flooding, siphash]
description: "CPython의 정수 해시는 2**61-1로 나눈 나머지라서 그 배수는 전부 해시 0이다. 이런 정수 n개를 set에 넣으면 __eq__ 비교가 정확히 n(n-1)/2번 일어나고, 3만 2천 개에서 3.56초가 걸렸다. 문자열은 프로세스마다 시드가 바뀌는 SipHash-1-3이라 같은 값을 str로 바꿔 넣으면 1.4밀리초였다. Python 3.13.5에서 실측했다."
difficulty: 심화
feature: hash-flooding
environment: ["Python 3.13.5"]
verification: executed
verified: true
topic_id: gen-052
---

## 들어가며

이번 글에서는 파이썬 `dict`·`set`에 해시가 같은 키가 몰렸을 때 삽입이 얼마나 느려지고, 어떤 키가 그렇게 되는지를
다룬다.

다음 상황을 가정해 보자. API 하나가 "상품 번호 목록"을 받아 중복을 걸러 내려고 `set(int(x) for x in ids)`를 한 줄 쓴다.
평소에는 수백 개가 들어오고 1밀리초도 안 걸린다. 그런데 어느 날 요청 하나에 숫자 3만 2천 개가 실려 오고,
그 한 줄이 3.5초 동안 CPU 하나를 붙잡는다. 같은 크기의 평범한 숫자라면 1밀리초 안팎인 일이다.
보통은 "요청이 커서 느렸다"로 넘기고 타임아웃을 늘린다. 하지만 원인은 개수가 아니라 **값**이다.
숫자를 골라 보내면 해시 표의 평균 O(1) 삽입이 O(n)이 되고, 전체가 제곱 시간이 된다.

## 개념

**해시 표**는 키의 해시 값으로 칸을 정해 저장하는 자료구조다. 서로 다른 키가 같은 칸을 원하는 것을
**충돌**이라 하고, 파이썬 `dict`·`set`은 충돌하면 정해진 순서로 다른 칸을 찾아가는 **개방 주소법**
(open addressing, 빈 칸을 찾을 때까지 표 안의 다른 칸을 차례로 들르는 방식)을 쓴다.

해시가 고르게 퍼지면 한두 칸만 들르면 된다. 그러나 해시 값이 **완전히 같은** 키들은 들르는 칸의 순서까지
같다. k번째로 넣는 키는 앞서 넣은 k−1개 키가 차지한 칸을 전부 지나가며 하나하나 `==`로 비교한다.
일부러 해시를 같게 만든 키를 보내 서버를 이 상태로 만드는 공격을 **해시 플러딩**(hash flooding) 또는
해시 충돌 서비스 거부라고 한다.

CPython은 이 공격을 문자열·바이트열에 대해 막아 두었다. 같은 값이라도 프로세스마다 다른 무작위 시드로
해시를 계산하므로, 공격자가 충돌하는 문자열을 미리 계산해 둘 수 없다(PEP 456). 정수는 사정이 다르다.

| | 해시 규칙 | 충돌 키를 미리 만들 수 있나 |
|---|---|---|
| `int` | `n mod (2**61 − 1)` (64비트 빌드) | 있다 — 법의 배수는 전부 해시 0 |
| `str`·`bytes` | SipHash-1-3, 프로세스마다 무작위 128비트 시드 | 시드를 모르면 없다 |

정수 해시가 단순한 데는 이유가 있다. `1 == 1.0 == Fraction(1)`처럼 값이 같은 수는 타입이 달라도 해시가
같아야 하므로, 파이썬은 모든 수의 해시를 같은 소수 P에 대한 나머지로 정의한다. 문서는 이것을
CPython 구현 세부라고 밝히고 P를 `sys.hash_info.modulus`로 내보인다.

## 구조

![해시가 다른 키와 모두 0인 키가 인덱스 표에서 들르는 칸](fig/same-hash-probe-sequence.svg)

> **출처**: [CPython v3.13.0 Objects/dictobject.c](https://github.com/python/cpython/blob/v3.13.0/Objects/dictobject.c) — 파일 머리의 `PyDictKeysObject` 주석(`dk_indices`가 실제 해시 표), 탐사 순서 주석(`j = ((5*j) + 1) mod 2**i`, `perturb >>= PERTURB_SHIFT`), `compare_generic`의 비교 순서

파이썬 3.6부터 `dict`는 키·값을 넣은 순서대로 담는 **항목 배열**과, 해시로 칸을 정하는 **인덱스 표**를
따로 둔다. 충돌은 인덱스 표에서 일어난다. 첫 칸은 `hash & (표 크기 − 1)`이고, 차 있으면 다음 칸을
`j = 5j + 1 + perturb`로 정하며 `perturb`는 해시 값에서 시작해 매번 5비트씩 오른쪽으로 민다. 해시의
윗자리 비트를 칸 선택에 섞으려는 장치다. 해시가 0이면 `perturb`도 0이라 섞을 것이 없고,
8칸 표에서 순서는 0 → 1 → 6 → 7 → 4 → … 로 고정된다. 해시가 같은 키는 모두 이 순서를 그대로 밟는다.

## 동작 원리

칸을 들를 때마다 무엇을 비교하는지가 비용을 정한다. `compare_generic`은 세 단계로 본다.

1. **같은 객체인가** (`ep->me_key == key`) — 같으면 바로 찾은 것이다
2. **저장해 둔 해시가 같은가** (`ep->me_hash == hash`) — 다르면 `__eq__`를 부르지 않고 다음 칸으로 간다
3. **`==`가 참인가** (`PyObject_RichCompareBool`) — 여기서 비로소 `__eq__`가 불린다

해시가 다르면 2단계에서 걸러지므로 `__eq__`는 거의 불리지 않는다. 해시가 같으면 3단계까지 내려간다.
이것을 숫자로 확인하려고 해시를 마음대로 정하고 `__eq__` 호출을 세는 키 클래스를 만들었다.

```python
class CountingKey:
    eq_calls = 0

    def __init__(self, value, hash_value):
        self.value = value
        self.hash_value = hash_value

    def __hash__(self):
        return self.hash_value

    def __eq__(self, other):
        CountingKey.eq_calls += 1
        return self.value == other.value
```

```text
[3] dict 에 키 n 개를 넣는 동안 __eq__ 가 불린 횟수
         n       해시 모두 다름        해시 모두 0       n(n-1)/2
       500              0        124,750        124,750
     1,000              0        499,500        499,500
     2,000              0      1,999,000      1,999,000
     4,000              0      7,998,000      7,998,000
```

해시가 모두 다르면 한 번도 불리지 않았고, 모두 0이면 **정확히** `n(n−1)/2`번 불렸다. 표가 차서 커질 때
(재배치)는 비교가 한 번도 끼지 않았다는 뜻이기도 하다. 재배치는 저장해 둔 해시로 새 칸만 정하고 키끼리
비교하지 않는다.

## 실습 예제

전체 소스: [`code/`](code/) · 실행 기록: [`code/output.txt`](code/output.txt)

먼저 이 인터프리터의 해시 설정과 정수 해시 규칙을 찍었다.

```text
[1] sys.hash_info
    width      64
    modulus    2305843009213693951
    algorithm  siphash13
    hash_bits  64
    seed_bits  128
    cutoff     0
    modulus == 2**61 - 1 : True

[2] 정수 해시 — n mod (2**61-1), 단 -1 은 -2 로 바뀐다
    hash(1       ) = 1
    hash(M       ) = 0
    hash(2*M     ) = 0
    hash(M+1     ) = 1
    hash(12345*M ) = 0
    hash(-1      ) = -2
    hash(-2      ) = -2
```

문자열 해시 알고리즘이 `siphash13`으로 나왔다. PEP 456이 정한 기본값은 SipHash-2-4였는데,
파이썬 3.11에서 더 가벼운 SipHash-1-3으로 바뀌었다(bpo-29410). `M`(= 2**61 − 1)의 배수는 몇 배든 해시가 0이다.
`-1`과 `-2`의 해시가 둘 다 −2인 것은 문서가 정한 대로 계산 결과가 −1이면 −2로 바꾸기 때문이다.

이제 `M`의 배수 n개와 평범한 정수 `0..n−1` n개로 `set`을 만드는 시간을 쟀다(세 번 중 최솟값).

```text
[4] set(정수 n 개) 만드는 시간 — 세 번 중 최솟값, 초
          n     0..n-1       M 의 배수       배율
      2,000    0.00002       0.0118      635
      4,000    0.00003       0.0491    1,799
      8,000    0.00022       0.1919      869
     16,000    0.00029       0.8013    2,776
     32,000    0.00094       3.5597    3,787
```

배수 쪽은 n이 두 배가 될 때마다 0.0118 → 0.0491 → 0.1919 → 0.8013 → 3.5597초로 매번 약 4배가 됐다.
제곱 시간 그대로다. 평범한 정수 쪽은 측정값이 마이크로초 단위라 흔들림이 커서 배율 칸도 고르지 않다.
배율의 크기보다 **n이 커질수록 벌어진다**는 점을 보면 된다. 3만 2천 개에서 비교 횟수는
`32000 × 31999 / 2 ≈ 5억 1천만` 번이다. 정수끼리의 `==`는 C 함수 한 번이라 빠르지만, 5억 번이면 3.5초가 된다.

## 실무에서 주의할 점

**① 사용자가 보낸 값을 정수로 바꿔 `set`·`dict` 키로 쓰는 코드가 표적이다.** 문자열 키는 막혀 있다는 말이
"파이썬 해시 표는 안전하다"로 퍼지기 쉽다. 쿼리 문자열의 ID 목록, JSON 배열의 숫자, CSV 한 열을 `int()`로
바꿔 중복을 거르는 코드는 흔하다. 같은 값을 문자열 그대로 키로 쓰면 이렇게 된다.

```text
[6] 같은 값 32,000 개를 str 로 바꿔 넣으면
    서로 다른 해시 수  32,000
    set 만드는 시간    0.00141 초
```

같은 3만 2천 개가 1.4밀리초에 끝났다. 정수로 바꾸는 일을 중복 제거 **뒤로** 미루거나, 받는 개수에 상한을
두는 것이 대응이다. 상한이 있으면 최악의 비교 횟수도 `상한²/2`로 묶인다.

**② 문자열 해시가 프로세스마다 다르다는 것을 테스트나 저장 형식이 기대면 안 된다.** 같은 문자열의 해시를
자식 프로세스에서 찍었다.

```text
[5] 자식 프로세스에서 hash('order-1001'), hash(1001)
    시드 지정 없음 #1          -3469442991884087696 1001
    시드 지정 없음 #2          -7488683404037116843 1001
    PYTHONHASHSEED=0 #1  1157323237437508038 1001
    PYTHONHASHSEED=0 #2  1157323237437508038 1001
    PYTHONHASHSEED=1     1943431532519261284 1001
```

시드를 지정하지 않으면 실행마다 달랐고, `PYTHONHASHSEED=0`이면 무작위화가 꺼져 두 번 다 같았다. 정수
1001의 해시는 어떤 경우에도 1001이었다. `hash()` 값을 파일에 저장하거나 프로세스 사이 샤딩 키로 쓰면
재시작할 때마다 결과가 바뀐다. 그렇다고 운영 환경에서 `PYTHONHASHSEED=0`으로 고정하면 문자열 키까지
해시 플러딩에 다시 열린다. 프로세스를 넘는 해시가 필요하면 `hashlib`처럼 결과가 고정된 함수를 쓴다.

**③ 직접 만든 클래스의 `__hash__`도 같은 함정을 판다.** 필드 하나만 해시에 넣거나, 값이 몇 가지뿐인 필드로
해시를 만들면 [3]의 "해시 모두 0"과 같은 모양이 된다. 해시에는 `__eq__`가 비교하는 필드를 모두 넣어
`hash((self.a, self.b))`처럼 만드는 것이 기본이다.

**④ 해시를 같게 만드는 데 큰 수가 필요하지 않다는 점도 본다.** `M`의 배수는 19자리가 넘지만,
[2]처럼 `-1`과 `-2`는 작은 수인데도 해시가 같다. 해시가 같다는 것만으로는 문제가 아니고, 같은 해시가
**한 표에 수천 개** 모일 때 문제가 된다. 키 수에 상한을 두는 대응이 값의 크기와 무관하게 통하는 이유다.

## 정리

- CPython의 정수 해시는 `n mod (2**61 − 1)`이라 그 배수는 전부 해시 0이고, 이런 키는 인덱스 표에서 같은 순서로 칸을 돈다.
- 해시가 같은 키 n개를 넣으면 `__eq__`가 정확히 `n(n−1)/2`번 불렸고, 정수 3만 2천 개 `set`이 3.56초 걸렸다.
- 문자열·바이트열은 프로세스마다 시드가 다른 SipHash-1-3(3.11부터 기본)이라 같은 공격이 통하지 않았다.
- 사용자 입력을 정수 키로 쓰는 코드는 개수 상한을 두거나 중복 제거를 문자열 단계에서 끝낸다.
- `hash()` 값은 프로세스를 넘어 쓰지 않는다. `PYTHONHASHSEED=0`은 무작위화를 끈다.

## 참고 자료

- [Python 3.13 — Built-in Types: Hashing of numeric types](https://docs.python.org/3.13/library/stdtypes.html#hashing-of-numeric-types) — 64비트 빌드의 P = 2**61 − 1, 결과가 −1이면 −2로 바꾸는 규칙, `sys.hash_info.modulus`
- [Python 3.13 — sys.hash_info](https://docs.python.org/3.13/library/sys.html#sys.hash_info) — `width`·`modulus`·`algorithm`·`hash_bits`·`seed_bits`·`cutoff` 필드
- [PEP 456 — Secure and interchangeable hash algorithm](https://peps.python.org/pep-0456/) — 문자열·바이트열 해시를 SipHash로 바꾼 근거(해시 충돌 서비스 거부), 파이썬 3.4
- [What's New In Python 3.11 — Other CPython Implementation Changes](https://docs.python.org/3.11/whatsnew/3.11.html#other-cpython-implementation-changes) — siphash13을 기본 해시 알고리즘으로 바꾼 변경(bpo-29410)
- [Python 3.13 — Command line and environment: PYTHONHASHSEED](https://docs.python.org/3.13/using/cmdline.html#envvar-PYTHONHASHSEED) — 0이면 무작위화를 끄고, 값 범위는 0~4294967295
- [CPython v3.13.0 Objects/dictobject.c](https://github.com/python/cpython/blob/v3.13.0/Objects/dictobject.c) — 인덱스 표·항목 배열 구조, 탐사 순서와 `PERTURB_SHIFT` 5, `compare_generic`의 비교 순서
