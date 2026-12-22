---
title: "퓨니코드 — 한글 도메인이 xn-- 로 시작하는 문자열로 바뀌는 계산 과정"
date: 2026-11-29
categories: [Backend]
subcategory: network
track: general
tags: [punycode, idna, rfc3492, unicode, dns]
description: "한글 도메인 '한국어'가 xn--3e0bk47br7k가 되는 과정을 RFC 3492의 Bootstring 알고리즘으로 직접 구현해 RFC 예시 4개와 무작위 문자열 2,000개에서 표준 코덱과 대조했다. 63자 레이블 제한에 한글은 반복 문자 56자, 무작위 음절 19자까지 들어갔고, 파이썬 idna 코덱은 IDNA 2003이라 straße를 strasse로 바꿨다."
difficulty: 중급
environment: ["Python 3.13.5", "Windows 11"]
verification: executed
verified: true
topic_id: gen-051
---

## 들어가며

이번 글에서는 한글 도메인이 `xn--` 로 시작하는 영문·숫자 문자열로 바뀌는 계산, 퓨니코드를 다룬다.

다음 상황을 가정해 보자. 한글 도메인을 등록한 고객에게서 DB에 저장된 도메인과 요청 헤더의 도메인이
일치하지 않는다는 문의를 받았다. 로그에는 `xn--3e0b707e` 같은 문자열이 찍혀 있는데, 지금까지는 "한글을
어떻게든 인코딩한 것"으로 넘기고 외부 라이브러리를 그대로 불러 왔다. 어느 쪽이 무엇으로 바뀌었는지 몰라
라이브러리 세 개의 출력을 번갈아 찍어 보게 된다. 퓨니코드 변환은 RFC 한 편, 함수 두 개(인코딩·디코딩)로 끝나는 계산이다.
직접 한 번 구현해 보면 위 문자열에서 무엇을 읽을 수 있는지가 보인다.

## 개념

DNS 레이블(label, 도메인 이름을 점으로 나눈 한 토막)에는 영문자·숫자·하이픈만 들어간다. 그래서 IDNA(Internationalized Domain Names in
Applications)는 유니코드 레이블을 이 문자들로 바꿔 DNS에 넣고, 화면에 보일 때 되돌린다.
그 변환 규칙이 **퓨니코드**(Punycode, RFC 3492)이고, 변환된 레이블 앞에는 **ACE 접두어** `xn--`를
붙인다(RFC 3490 ACE 접두어 절).

퓨니코드는 Bootstring이라는 일반 알고리즘에 매개변수 7개를 정해 준 것이다.

| 매개변수 | 값 | 뜻 |
|---|---|---|
| `base` | 36 | 출력 한 자리가 나타내는 값의 개수 (a~z, 0~9) |
| `tmin`, `tmax` | 1, 26 | 자리마다 정하는 문턱값의 하한·상한 |
| `skew`, `damp` | 38, 700 | bias를 조정하는 상수 |
| `initial_bias` | 72 | 첫 delta의 bias |
| `initial_n` | 128 | ASCII 다음부터 센다 |

> 값: [RFC 3492 §5 Parameter values for Punycode](https://www.rfc-editor.org/rfc/rfc3492.html#section-5)

UTF-8을 그대로 16진수로 적는 방식과 다른 점은 두 가지다. 출력이 DNS에 들어가는 문자만으로
이뤄지고, 같은 글자가 반복되거나 코드 포인트(code point, 유니코드가 글자마다 붙인 번호)가 몰려 있으면 훨씬 짧아진다.

## 구조

퓨니코드는 문자열을 왼쪽부터 읽지 않는다. ASCII 글자를 먼저 그대로 적고, 나머지 글자는
**코드 포인트가 작은 것부터** "지금까지 만든 문자열의 몇 번째 자리에 끼우는가"를 숫자 하나(delta)로
적는다. 디코더는 빈 문자열에서 시작해 그 숫자대로 글자를 끼워 넣으며 원래 문자열을 다시 만든다.

![한국어를 세 번의 삽입으로 인코딩하는 과정](fig/insertion-steps.svg)

> **출처**: [RFC 3492 §3.2 Insertion unsort coding](https://www.rfc-editor.org/rfc/rfc3492.html#section-3.2), [§6.3 Encoding procedure](https://www.rfc-editor.org/rfc/rfc3492.html#section-6.3) — 각 단계의 delta는 실습 [2]의 출력값이다

`한국어`의 코드 포인트는 한 U+D55C, 국 U+AD6D, 어 U+C5B4다. 가장 작은 `국`을 먼저 빈 문자열에
끼우고, `어`를 그 뒤(위치 1)에, `한`을 맨 앞(위치 0)에 끼운다. delta 하나에 "코드 포인트를 얼마나
올리는가"와 "몇 번째 자리에 끼우는가"가 함께 들어 있다. 디코더는 delta를 `(현재 글자 수 + 1)`로 나눠
몫은 코드 포인트 증가분으로, 나머지는 삽입 위치로 쓴다.

## 동작 원리

**delta 계산.** 인코더는 상태 `(n, i)`를 갖는다. n은 지금 넣을 코드 포인트, i는 삽입 위치다.
다음 코드 포인트 m으로 n을 올리면 문자열 길이 `h + 1`가지 위치를 그만큼 건너뛰므로
`delta += (m − n) × (h + 1)`이고, 그다음 문자열에서 m보다 작은 글자를 하나 지날 때마다 1을 더한다.
RFC는 이 상태가 "항상 단조 증가한다"고 적는다. 그래서 delta는 음수가 되지 않는다.

**일반화된 가변 길이 정수.** delta는 36진수로 적되 자리마다 **문턱값 t**가 있다. 자리 값이 t보다
작으면 그 자리가 마지막이고, t 이상이면 다음 자리가 이어진다. 구분자 없이도 delta들이 서로
끊기는 이유다. 자리는 작은 쪽부터 적는다(리틀 엔디언).

```python
def encode_varint(q, bias):
    out, k = [], BASE
    while True:
        t = threshold(k, bias)        # tmin..tmax 사이로 자른 k - bias
        if q < t:
            out.append(digit_to_char(q))
            return "".join(out)
        out.append(digit_to_char(t + (q - t) % (BASE - t)))
        q = (q - t) // (BASE - t)
        k += BASE
```

**bias 조정.** 문턱값은 `k − bias`로 정해지고, bias는 delta 하나를 적을 때마다 `adapt()`가 다시
계산한다. 방금 delta가 컸으면 다음 delta도 클 것으로 보고 bias를 올려 첫 자리부터 큰 값을 담게 한다.
첫 delta만 `damp`(700)로 나누는 것은, 첫 delta가 `initial_n`에서 첫 글자까지의 거리를 담아 유난히
크기 때문이다. 전체 소스는 [`code/punycode_by_hand.py`](code/punycode_by_hand.py)에 있다.

## 실습 예제

전체 소스: [`code/`](code/) · 실행 기록: [`code/output.txt`](code/output.txt)

먼저 RFC 3492의 예시 문자열(7.1절)에 대조했다. 직접 만든 인코더 출력, RFC가 적은 기대값,
파이썬 표준 라이브러리 `punycode` 코덱 출력을 비교하고 디코더로 되돌렸다.

```text
[1] RFC 3492 7.1 예시 — 직접 구현 vs 기대값 vs 표준 라이브러리 punycode 코덱
    (A) Arabic (Egyptian)
      입력 17자 -> 출력 22자 egbpdaj6bu4bxfgehfvwxn
      기대값과 같음=True  코덱과 같음=True  디코드 왕복=True
    (H) Korean (Hangul syllables)
      입력 24자 -> 출력 69자 989aomsvi5e83db1d2a355cv1e0vak1dwrv93d5xbh15a0dt30a5jpsd879ccm6fea98c
      기대값과 같음=True  코덱과 같음=True  디코드 왕복=True
    (S) -> $1.00 <-
      입력 11자 -> 출력 12자 -> $1.00 <--
      기대값과 같음=True  코덱과 같음=True  디코드 왕복=True
```

(B) 중국어까지 넷 모두 같았다. 무작위 문자열 2,000개(영문·한글·한자·키릴·이모지를 섞어 1~20자,
시드 고정)도 코덱과 불일치 0건이었다. (S)는 전부 ASCII라 원문 뒤에 구분자 `-`만 붙었다. 원문에
하이픈이 있어도 **마지막** 하이픈이 구분자다.

다음은 `한국어`를 단계별로 찍은 것이다.

```text
[2] '한국어' 를 단계별로 인코딩
    국 U+AD6D  delta= 44,269  bias= 72  자리=[t=1:29, t=1:4, t=26:26, t=26:1]  -> '3e0b'
    어 U+C5B4  delta= 12,430  bias= 27  자리=[t=9:10, t=26:30, t=26:33, t=26:1]  -> 'k47b'
    한 U+D55C  delta= 12,022  bias= 67  자리=[t=1:17, t=5:33, t=26:10]  -> 'r7k'
    결과: xn--3e0bk47br7k
    idna 코덱: b'xn--3e0bk47br7k.kr'
```

첫 delta 44,269는 `0xAD6D − 0x80`이다. 첫 자리 문턱값이 1이라 첫 자리에 29(`3`)가 나와도 끝나지 않고,
마지막 자리 1(`b`)이 문턱값 26보다 작아서야 끝났다. 첫 delta를 적은 뒤 bias는 72에서 27로 내려갔다.
`damp`로 크게 나눴기 때문이다.

예상과 달랐던 것은 **63자 레이블 제한**(RFC 1035 크기 제한 절)에 한글이 몇 자 들어가느냐였다.
`xn--`를 포함해 63자 안에 들어가는 가장 긴 앞부분을 찾았다.

```text
[4] 레이블 63 옥텟 제한 — 'xn--' 포함 63자 안에 들어가는 최대 글자 수
    RFC (H) 문장 앞부분   20자 -> 63자  UTF-8 60바이트
    '가' 반복           56자 -> 63자  UTF-8 168바이트
    무작위 한글 음절        19자 -> 63자  UTF-8 57바이트
    영문 소문자           63자 -> 63자  UTF-8 63바이트
```

같은 글자를 반복하면 56자가 들어갔다. 두 번째 `가`부터는 코드 포인트를 올릴 필요가 없어 delta가
"몇 번째 자리"만 담고, 그 값이 작아 한 자리로 끝나기 때문이다. 무작위 음절은 19자에서 멈췄다.
**한글 도메인의 길이 한도는 글자 수로 정해지지 않고 글자 구성에 따라 세 배 가까이 갈린다.**

## 실무에서 주의할 점

**① 파이썬 `idna` 코덱은 IDNA 2003이다.** 퓨니코드 앞에 Nameprep(RFC 3491, 대소문자·전각 문자 등을 한 가지 표기로 맞추는 규칙) 매핑을 거친다.
CPython 3.13의 `Lib/encodings/idna.py` 첫 줄이 RFC 3490과 3491을 구현한다고 적는다.

```text
[5] idna 코덱(IDNA 2003 nameprep)이 퓨니코드 전에 바꾸는 것
    'Bücher'     punycode 코덱 'Bcher-kva'  idna 코덱 'xn--bcher-kva'
    'BÜCHER'     punycode 코덱 'BCHER-2pa'  idna 코덱 'xn--bcher-kva'
    'straße'     punycode 코덱 'strae-oqa'  idna 코덱 'strasse'
    'ＡＢＣ한국'      punycode 코덱 '3e0b707esz1aeaf'  idna 코덱 'xn--abc-ot8lk11n'
```

대문자를 접고, 전각 `ＡＢＣ`를 `abc`로 바꾸고, `ß`를 `ss`로 바꿨다. `straße`는 결과가 ASCII라
`xn--`도 붙지 않았다. IDNA 2008(RFC 5891)은 이 매핑을 프로토콜에서 빼서 응용의 몫으로 남겼고,
RFC 5892는 `ß`(U+00DF)를 PVALID(그대로 쓸 수 있는 문자)로 정했다. 그러면 `straße`는 `xn--strae-oqa`가
된다. **같은 입력이 쓰는 라이브러리에 따라 다른 도메인이 된다.** 비교할 도메인은 한 라이브러리,
한 규칙으로 정규화한 값을 저장한다.

**② `punycode` 코덱을 레이블에 바로 쓰지 않는다.** [5]의 첫 두 줄처럼 순수 퓨니코드는 대소문자를
그대로 두므로 `Bücher`와 `BÜCHER`가 다른 문자열이 된다. 퓨니코드는 IDNA의 한 단계일 뿐이고,
매핑·검사·`xn--` 접두어·길이 검사는 IDNA 쪽 일이다.

**③ 디코더는 대문자를 받아들인다.** RFC는 자리 값으로 대소문자를 둘 다 허용한다.

```text
[6] 디코더에 넣은 이상한 입력 — 대문자, 끊긴 정수, 숫자가 아닌 문자
    '3E0BK47BR7K': 받아들임 -> '한국어'
      코덱: 받아들임 -> '한국어'
    'ihqwcrb4cv8a8dqg056pqjy': 거부 — 가변 길이 정수가 중간에 끊겼다
      코덱: 거부 — UnicodeDecodeError
```

그래서 `xn--` 레이블을 문자열 그대로 비교하면 `XN--3E0B...`와 `xn--3e0b...`가 다르게 나온다.
ACE 레이블도 소문자로 맞춘 뒤 비교한다. RFC 3490도 ACE 접두어를 "대소문자 무관"으로 정의한다.

**④ 길이는 변환 뒤에 잰다.** [4]처럼 한글 몇 자가 들어갈지는 미리 정할 수 없다. 입력 폼에서
"한글 20자 이하" 같은 규칙을 두면 통과한 값이 DNS에서 거부되거나, 반대로 들어갈 수 있는 값을 막는다.
변환한 결과가 63자 이하인지로 검사한다.

## 정리

- 퓨니코드는 ASCII를 먼저 적고, 나머지 글자를 코드 포인트 순서로 "어느 자리에 끼우는가"를 delta로 적는다.
- delta는 자리마다 문턱값이 다른 36진 가변 길이 정수라 구분자 없이 이어 붙고, bias가 문턱값을 조정한다.
- 직접 구현한 인코더·디코더가 RFC 예시 4개와 무작위 2,000개에서 표준 코덱과 모두 일치했다.
- 63자 레이블에 한글은 반복 문자면 56자, 무작위 음절이면 19자까지 들어갔다.
- 파이썬 `idna` 코덱은 IDNA 2003이라 대소문자·전각·`ß`를 매핑하고, IDNA 2008 라이브러리와 결과가 갈릴 수 있다.

## 참고 자료

- [RFC 3492 — Punycode: A Bootstring encoding of Unicode for IDNA (2003-03)](https://www.rfc-editor.org/rfc/rfc3492.html) — §3.2 삽입 위치 부호화(insertion unsort coding), §3.3 일반화된 가변 길이 정수, §3.4 bias 조정, §5 매개변수, §6.1 adapt, §6.3 인코딩 절차, §7.1 예시 문자열
- [RFC 3490 §5 ACE prefix](https://www.rfc-editor.org/rfc/rfc3490.html#section-5) — `xn--` 접두어, 대소문자 무관. §4.1 ToASCII 단계 2(Nameprep)·단계 8(1~63 코드 포인트)
- [RFC 1035 §2.3.4 Size limits](https://www.rfc-editor.org/rfc/rfc1035.html#section-2.3.4) — 레이블 63옥텟 이하
- [RFC 5891 Appendix A](https://www.rfc-editor.org/rfc/rfc5891.html#appendix-A) — IDNA2008이 매핑·정규화 단계를 프로토콜에서 뺀 변경 요약
- [RFC 5892 §2.6 Exceptions](https://www.rfc-editor.org/rfc/rfc5892.html#section-2.6) — U+00DF를 PVALID로 분류
- [CPython 3.13 Lib/encodings/idna.py](https://github.com/python/cpython/blob/3.13/Lib/encodings/idna.py) — 첫 줄 주석이 RFC 3490(IDNA)·3491(Nameprep) 구현이라고 적는다
- [Python 3 문서 — encodings.idna](https://docs.python.org/3/library/codecs.html#module-encodings.idna)
