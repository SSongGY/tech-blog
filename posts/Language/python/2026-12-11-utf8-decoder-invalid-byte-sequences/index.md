---
title: "UTF-8로 읽을 때 오류가 나는 바이트열의 종류 — 파이썬과 SQLite는 어떻게 처리하는가"
date: 2026-12-11
categories: [Language]
subcategory: python
track: general
tags: [utf-8, unicode, encoding, rfc3629]
description: "RFC 3629와 유니코드 표준 표 3-7대로 잘못된 UTF-8 바이트열 11종을 만들어 파이썬 3.13.5 디코더에 넣었다. errors='replace'는 표준 표 3-8~3-11의 U+FFFD 개수와 네 표 모두 일치했고, SQLite 3.49.1은 같은 바이트를 TEXT로 그대로 저장해 length()가 C0 AF를 한 글자로 셌으며 파이썬이 읽는 순간에야 오류가 났다."
difficulty: 중급
environment: ["Python 3.13.5", "SQLite 3.49.1"]
verification: executed
verified: true
topic_id: gen-063
---

## 들어가며

이번 글에서는 어떤 바이트열이 잘못된 UTF-8이고, 디코더가 그것을 만났을 때 무엇을 하는지를 다룬다.

다음 상황을 가정해 보자. 매장 단말기가 올린 메모를 매일 밤 DB에 적재하는 배치가 몇 달에 한 번
`UnicodeDecodeError: invalid continuation byte`로 멈춘다. 급한 마음에 `errors="ignore"`를 붙여 넘기거나, 그 줄을 건너뛰는 예외 처리를 넣는다. 그러면 어떤
바이트가 왜 거부됐는지는 기록에 남지 않고, 다음 달에는 같은 파일이 DB에 들어간 뒤 조회 화면에서 다시 터진다.
RFC 3629가 정한 바이트 범위는 한 장짜리 표다. 그 표를 알면 오류 메시지 한 줄로 원인이 무엇인지 바로 가린다.

## 개념

UTF-8은 코드 포인트(유니코드가 글자마다 붙인 번호, U+0000~U+10FFFF) 하나를 1~4바이트로 적는 인코딩이다. 첫 바이트의 앞 비트가 길이를 정하고,
뒤따르는 **후속 바이트**는 모두 `10xxxxxx`(80~BF) 꼴이다. RFC 3629는 같은 문자를 적는 방법이 **하나뿐**이어야
한다고 못 박고, 디코더는 잘못된 바이트열을 디코딩하지 않도록 막아야 한다(MUST)고 적는다.

비트 모양만 맞는다고 다 올바른 것은 아니다. 거부해야 하는 경우가 세 갈래다.

| 갈래 | 무엇 | 예 |
|---|---|---|
| 과잉 길이(overlong) | 더 짧게 적을 수 있는 값을 길게 적었다 | `C0 AF` = `/`(2F)를 2바이트로 |
| 서로게이트 | UTF-16 전용 영역 U+D800~DFFF를 적었다 | `ED A0 80` = U+D800 |
| 범위 초과 | U+10FFFF를 넘는다 | `F4 90 80 80` = U+110000 |

여기에 잘린 바이트열(`E1 80`), 홀로 선 후속 바이트(`80`), 어디에도 쓰이지 않는 바이트(C0·C1·F5~FF)가 더해진다.

## 구조

![첫 바이트 구간과 두 번째 바이트 허용 범위](fig/utf8-lead-byte-map.svg)

> **출처**: [RFC 3629 §4 Syntax of UTF-8 Byte Sequences](https://www.rfc-editor.org/rfc/rfc3629.html#section-4) (UTF8-2~UTF8-4 문법) · [The Unicode Standard 16.0, 3.9 Unicode Encoding Forms, Table 3-7 Well-Formed UTF-8 Byte Sequences](https://www.unicode.org/versions/Unicode16.0.0/core-spec/chapter-3/#G27506)

과잉 길이·서로게이트·범위 초과는 모두 **두 번째 바이트의 허용 범위를 좁혀서** 막는다. 첫 바이트가 E0이면 두 번째는
A0~BF만 허용된다. 80~9F를 허용하면 U+0800 미만, 즉 2바이트로 적었어야 할 값이 나오기 때문이다. ED 뒤는 80~9F만
허용되는데, A0 이상이면 서로게이트가 된다. F0과 F4도 같은 방식으로 과잉 길이와 범위 초과를 막는다.

## 동작 원리

디코더는 첫 바이트로 길이와 다음 바이트의 허용 범위를 정하고, 범위를 벗어난 바이트를 만나면 거기서 멈춘다.
파이썬 strict 모드(잘못된 바이트를 만나면 바로 예외를 내는 기본 설정)의 결과가 그 지점을 그대로 보여 준다(11종 중 7줄, 전체는 `output.txt`).

```text
[2] strict 디코딩 — 오류 위치와 이유
    C0 AF        과잉 길이 2바이트 '/'         0~1바이트: invalid start byte
    E0 80 AF     과잉 길이 3바이트 '/'         0~1바이트: invalid continuation byte
    ED A0 80     서로게이트 U+D800           0~1바이트: invalid continuation byte
    F4 90 80 80  범위 초과 U+110000         0~1바이트: invalid continuation byte
    F5 80 80 80  쓰이지 않는 선두 F5           0~1바이트: invalid start byte
    80           홀로 선 후속 바이트            0~1바이트: invalid start byte
    E1 80        잘린 3바이트                0~2바이트: unexpected end of data
```

이유 문구는 세 가지뿐이다. **invalid start byte**는 첫 바이트 자체가 허용되지 않는 경우(C0·C1·F5~FF·후속 바이트),
**invalid continuation byte**는 첫 바이트는 괜찮은데 두 번째 이후가 허용 범위 밖인 경우,
**unexpected end of data**는 바이트열이 끝나 버린 경우다. 과잉 길이·서로게이트·범위 초과가 모두
"invalid continuation byte"로 나오는 이유가 그림의 주황 칸이다.

위치가 `0~1`인 것도 눈여겨볼 점이다. `E0 80 AF`에서 E0은 올바른 첫 바이트인데 오류 구간은 E0 한 바이트다.
유니코드 표준은 이것을 **최대 부분열**(maximal subpart, 올바른 바이트열의 앞부분이 될 수 있는 가장 긴 조각)이라
부른다. E0 뒤에 80이 올 수 없으므로 E0 하나가 한 조각이다.

## 실습 예제

전체 소스: [`code/`](code/) · 실행 기록: [`code/output.txt`](code/output.txt)

**검사하지 않는 디코더.** 첫 바이트의 비트 모양으로 길이만 정하고 값을 조립하는 디코더를 따로 짜서 같은 바이트를
넣었다. 과잉 길이 세 가지가 모두 `/`(U+002F)가 됐고, 서로게이트와 U+110000도 그대로 값이 나왔다.
RFC 3629 보안 고려 절(§10)의 예시를 재현하면 문제가 분명해진다.

```text
[4] RFC 3629 보안 절의 예시 — '/../' 를 바이트로 막는 필터
    입력 바이트          2F C0 AE 2E 2F
    b'/../' 가 들어 있나  False
    검사 없는 디코더      '/../'
    파이썬 replace        '/��./'
```

바이트 필터는 `/../`를 못 찾았지만 검사 없는 디코더를 거치자 `/../`가 나왔다. RFC는 이 형태가 2001년 웹 서버를
공격한 바이러스에 실제로 쓰였다고 적는다. 검사는 **디코딩한 뒤의 문자열**에 해야 하고, 디코더는 거부해야 한다.

**U+FFFD는 몇 개 들어가는가.** `errors="replace"`는 잘못된 조각마다 U+FFFD(대체 문자) 하나를 넣는다. 조각을
어떻게 자르느냐에 따라 개수가 갈리므로, 유니코드 표준 3.9.6절의 네 표 입력을 그대로 넣어 봤다.

| 표 | 입력 | 표준이 적은 출력 | 파이썬 3.13.5 |
|---|---|---|---|
| 3-8 과잉 길이 | `C0 AF E0 80 BF F0 81 82 41` | FFFD 8개 + A | 일치 |
| 3-9 서로게이트 | `ED A0 80 ED BF BF ED AF 41` | FFFD 8개 + A | 일치 |
| 3-10 기타 | `F4 91 92 93 FF 41 80 BF 42` | FFFD 5개 + A + FFFD 2개 + B | 일치 |
| 3-11 잘림 | `E1 80 E2 F0 91 92 F1 BF 41` | FFFD 4개 + A | 일치 |

네 표 모두 개수까지 같았다. 표준은 이 방식을 적합성 요건으로 요구하지는 않는다고 적으므로, 다른 언어·라이브러리는
개수가 다를 수 있다. 잘린 바이트열(표 3-11)은 `F0 91 92`처럼 세 바이트가 FFFD 하나로 묶이고, 과잉 길이(표 3-8)는
바이트마다 하나씩 나온다.

**다른 오류 처리기.** 입력 `61 C0 AF 62 ED A0 80 63`에 넣었다.

```text
[6] 다른 오류 처리기 — 입력 61 C0 AF 62 ED A0 80 63
    ignore           'abc'
    surrogatepass    1~2바이트: invalid start byte
    surrogateescape  'a\udcc0\udcafb\udced\udca0\udc80c'
    다시 인코딩      61 C0 AF 62 ED A0 80 63  원본과 같음=True
    strict 로 인코딩 1~3글자: surrogates not allowed
```

`surrogatepass`는 이름대로 서로게이트만 통과시킨다. `C0 AF` 앞에서는 strict와 똑같이 멈췄다. `surrogateescape`는
잘못된 바이트를 U+DC80~DCFF 서로게이트에 하나씩 담아 원래 바이트로 되돌릴 수 있게 한다. 대신 그 문자열을 일반
UTF-8로 내보내려 하면 인코딩에서 오류가 난다. 오류가 사라진 것이 아니라 뒤로 미뤄진 것이다.

**SQLite에 넣으면.** `CAST(X'...' AS TEXT)`로 잘못된 바이트를 TEXT 값으로 넣었다.

```text
[7] SQLite — CAST(X'...' AS TEXT) 로 넣은 값
>> INSERT INTO note (body) VALUES (CAST(X'61C0AF62' AS TEXT))
>> INSERT INTO note (body) VALUES (CAST(X'61EDA08062' AS TEXT))
>> SELECT note_id, typeof(body), hex(body), length(body), hex(substr(body, 2, 1)), hex(upper(body)) FROM note
    (note_id, typeof, hex, length, hex(substr(body,2,1)), hex(upper))
    (1, 'text', '61E282AC62', 3, 'E282AC', '41E282AC42')
    (2, 'text', '61C0AF62', 3, 'C0AF', '41C0AF42')
    (3, 'text', '61EDA08062', 3, 'EDA080', '41EDA08042')
>> SELECT body FROM note WHERE note_id = 2
    파이썬으로 2번 행 읽기: OperationalError: Could not decode to UTF-8 column 'body' with text 'a��b'
    text_factory=bytes 로 읽기: b'a\xc0\xafb'
```

SQLite는 넣을 때 아무 말도 하지 않았다. `length()`는 `C0 AF`와 `ED A0 80`을 각각 한 글자로 세서 정상 행(€)과 같은
3을 냈고, `substr()`도 그 바이트를 한 글자처럼 잘라 줬다. 오류는 **파이썬이 그 행을 문자열로 읽는 순간** 났다.
SQLite의 잘못된 UTF 정책 문서는 텍스트 형식 규칙을 강제하지 않으며, 잘못된 UTF에 변환을 가하면 결과를 보장하지
않는다고 적는다.

## 실무에서 주의할 점

**① 오류 이유 문구로 갈래를 가린다.** CP949로 저장된 "가나"(`B0 A1 B3 AA`)를 UTF-8로 읽으면 첫 바이트 B0이
후속 바이트 구간이라 0번 위치에서 "invalid start byte"가 났다([2-1]). "unexpected end of data"는 조각 경계에서
다중 바이트 문자가 잘린 경우에도 난다. `a€b`를 `61 E2` / `82 AC 62`로 나눠 조각마다 `decode()`하자 첫 조각에서
이 오류가 났고, `codecs.getincrementaldecoder("utf-8")`는 남은 바이트를 들고 있다가 `['a', '€b']`로 이었다([2-2]).

**② `errors="ignore"`는 쓰지 않는다.** 바이트가 조용히 사라져 `a/b`가 `ab`가 된다. 대체가 필요하면 `replace`로
흔적을 남기고, 원본을 보존해야 하면 `surrogateescape`로 읽되 내보내는 지점에서 다시 결정한다.

**③ 보안 검사는 디코딩한 뒤에 한다.** 경로·SQL·HTML 필터를 바이트에 걸면 과잉 길이로 우회된다([4]).
검사 없는 자체 디코더나 오래된 라이브러리를 쓰고 있지 않은지 확인한다.

**④ DB는 입구에서 막는다.** SQLite는 잘못된 UTF-8을 TEXT로 그대로 받는다. 적재 전에 파이썬 strict 디코딩으로
걸러 내거나, 원본 보존이 필요하면 BLOB 컬럼에 따로 둔다. 이미 들어간 값은 `text_factory=bytes`로 꺼내 고친다.

## 정리

- UTF-8은 같은 문자를 적는 방법이 하나뿐이고, 과잉 길이·서로게이트·범위 초과는 두 번째 바이트 범위를 좁혀 막는다.
- 파이썬 3.13.5의 오류 이유는 세 가지(start / continuation / end of data)이고, 오류 구간은 최대 부분열 단위다.
- `errors="replace"`의 U+FFFD 개수는 유니코드 표준 표 3-8~3-11과 네 표 모두 일치했다.
- 검사 없는 디코더는 `2F C0 AE 2E 2F`를 `/../`로 읽어 바이트 필터를 우회시킨다.
- SQLite 3.49.1은 잘못된 UTF-8을 TEXT로 저장하고 `length()`로 세며, 오류는 읽는 쪽에서 난다.

## 참고 자료

- [RFC 3629 — UTF-8, a transformation format of ISO 10646](https://www.rfc-editor.org/rfc/rfc3629.html#section-3) — §3 인코딩 표와 C0·C1·F5~FF·서로게이트 금지, [§4 문법](https://www.rfc-editor.org/rfc/rfc3629.html#section-4), [§10 보안 고려사항](https://www.rfc-editor.org/rfc/rfc3629.html#section-10)의 `C0 80`·`2F C0 AE 2E 2F` 예
- [The Unicode Standard 16.0, Chapter 3 Conformance — 3.9 Unicode Encoding Forms](https://www.unicode.org/versions/Unicode16.0.0/core-spec/chapter-3/#G7404) — Table 3-7, 3.9.6 U+FFFD Substitution of Maximal Subparts, Table 3-8~3-11
- [Python 3.13 — codecs: Error Handlers](https://docs.python.org/3.13/library/codecs.html#error-handlers) — `replace`·`ignore`·`surrogateescape`·`surrogatepass`
- [SQLite — Invalid UTF Policy](https://www.sqlite.org/invalidutf.html) — 텍스트 형식 규칙을 강제하지 않음, 변환 결과 비보장
- 같은 저장소: [유니코드 정규화 NFC·NFD와 한글](../2026-11-25-unicode-nfc-nfd-hangul-normalization/index.md), [Base64 패딩과 URL 안전 변형](../../../Architecture/datastructure/2026-11-20-base64-padding-url-safe-rfc4648/index.md)
