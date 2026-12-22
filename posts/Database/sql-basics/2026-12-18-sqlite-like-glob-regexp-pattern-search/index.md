---
title: "SQLite 패턴 검색 — LIKE·GLOB·REGEXP의 차이와 인덱스를 쓰는 조건"
date: 2026-12-18
categories: [Database]
subcategory: sql-basics
track: basics
tags: [sql, like, glob, regexp, basics]
description: "SQLite의 LIKE·GLOB·REGEXP를 같은 표에 돌려 대소문자, NULL, 인덱스 사용이 어떻게 갈리는지 본다. REGEXP는 문법만 있고 함수가 없어 그대로 쓰면 에러가 나며, 붙인 함수는 인덱스를 못 타고 행마다 호출된다."
difficulty: 입문
feature: pattern-matching
environment: ["SQLite 3.49.1", "Python 3.13.5"]
verification: executed
verified: true
topic_id: db-155
---

## 들어가며

이번 글에서는 SQLite에서 글자 모양으로 값을 찾는 연산자 세 가지가 무엇이 다르고, 인덱스를 언제 쓰는지 다룬다.

다음 상황을 가정해 보자. 회원 표에서 "이메일이 kim으로 시작하는 사람"을 찾아 달라는 요청을 받았다. 처음에는 `LIKE 'kim%'`를 쓰는데, 숫자가 섞인 아이디만 골라 달라는 요청이 이어지면 `LIKE`로는 표현이 안 된다. 그래서 다른 DB에서 쓰던 `REGEXP`를 그대로 적어 본다. SQLite에서는 여기서 `no such function: REGEXP` 에러가 난다. 에러를 피하려고 전체 행을 파이썬으로 가져와 정규식(regular expression, 글자의 모양을 규칙으로 적는 표기)으로 거르기 시작하면, 회원이 백만 명일 때 백만 행을 매번 네트워크와 메모리로 옮기게 된다.

## 개념

패턴 검색은 "값이 이런 모양인가"를 묻는 조건이다. `=`가 값 전체가 같은지를 본다면, 패턴 검색은 일부만 정해 두고 나머지는 아무 글자나 허용한다. 비워 둔 자리를 나타내는 기호를 와일드카드(wildcard)라고 한다.

| 연산자 | 와일드카드 | 대소문자 | 함수 |
|---|---|---|---|
| `LIKE` | `%`(0글자 이상), `_`(1글자) | ASCII만 구분하지 않음 | 내장 |
| `GLOB` | `*`(0글자 이상), `?`(1글자), `[...]`(글자 집합) | 구분함 | 내장 |
| `REGEXP` | 정규식 | 붙인 함수가 정함 | **기본으로 없음** |

SQLite 문서의 연산자 절은 `LIKE`가 기본적으로 ASCII 글자의 대소문자만 이해한다고 적고, `GLOB`는 유닉스 파일 이름 패턴 문법을 쓰며 대소문자를 구분한다고 적는다. `REGEXP`에 대해서는 `regexp()` 사용자 함수를 부르는 특별한 문법일 뿐이고, 기본으로 정의된 `regexp()`가 없어서 보통은 에러가 난다고 적는다. 앱이 `regexp`라는 이름의 함수를 붙이면 `X REGEXP Y`는 `regexp(Y, X)`로 바뀌어 호출된다. **패턴이 첫 번째 인자, 검사할 값이 두 번째 인자**다. 글로 쓰는 순서와 반대다.

## 구조

![세 연산자가 처리되는 길](fig/pattern-operators-index-path.svg)

> **출처**: [SQLite — SQL Language Expressions §5 The LIKE, GLOB, REGEXP, MATCH, and extract operators](https://www.sqlite.org/lang_expr.html#the_like_glob_regexp_match_and_extract_operators)(연산자별 함수와 대소문자 규칙), [SQLite — The SQLite Query Optimizer Overview §5 The LIKE Optimization](https://www.sqlite.org/optoverview.html#the_like_optimization)(인덱스를 쓰는 조건)

맨 오른쪽 실행계획 칸은 아래 실습 [5]·[6]에서 실제로 나온 결과다. `LIKE`와 `GLOB`는 조건이 맞으면 인덱스로 범위만 읽고, `REGEXP`는 어떤 패턴이든 모든 행을 읽는다.

## 동작 원리

`LIKE`가 인덱스를 쓰는 방식은 "패턴 앞부분의 고정된 글자로 범위를 만든다"이다. `'kim%'`에서 와일드카드 앞의 `kim`은 고정이므로, `email >= 'kim' AND email < 'kin'` 같은 범위 조건을 하나 더 만들어 그 범위만 인덱스에서 읽는다. 최적화 문서는 이 범위 조건을 덧붙인 뒤에도 각 행에 원래 패턴 검사를 한 번 더 한다고 적는다. 그래서 결과는 바뀌지 않고 읽는 양만 준다.

이 범위가 맞으려면 인덱스의 정렬 순서와 연산자의 비교 규칙이 같아야 한다. 문서가 드는 조건은 이렇다.

1. 패턴이 문자열 상수(또는 문자열을 바인딩한 변수)이고 **와일드카드로 시작하지 않는다**
2. 컬럼이 TEXT 친화도(affinity, 값을 어떤 타입으로 저장하려 하는지에 대한 성향)를 가진 인덱스 컬럼이다
3. `GLOB`는 **BINARY** 정렬 인덱스여야 한다(대소문자를 구분하는 비교와 같은 순서)
4. `LIKE`는 기본 모드(대소문자 무시)일 때 **NOCASE** 정렬 인덱스여야 한다. `PRAGMA case_sensitive_like`를 켜면 반대로 BINARY다

`REGEXP`는 이 목록에 없다. 엔진 입장에서 `regexp()`는 앱이 넘긴 임의의 함수라 안에서 무엇을 하는지 알 수 없다. `'^kim'`이 "kim으로 시작"이라는 뜻이라는 것도 모른다. 그래서 모든 행을 읽으며 함수를 한 번씩 부른다.

## 실습 예제

이메일 7건(그중 하나는 NULL)을 넣은 `member` 표로 시작한다. 전체 소스: [`code/`](code/) · 아래 출력은 전부 수행 기록 [`code/output.txt`](code/output.txt)에서 가져왔다.

```text
[member]  7행
  member_id | email
  ----------+--------------------
          1 | kim@example.com
          2 | Kim.Lee@example.com
          3 | KIMCHI@shop.kr
          4 | park99@example.com
          5 | lee_2@example.com
          6 | ÄPFEL@obst.de
          7 | NULL
```

함수를 붙이기 전에 `REGEXP`를 쓰면 문서대로 에러가 난다. 이어서 세 연산자의 대소문자 규칙을 본다.

```text
[1] 함수를 붙이기 전의 REGEXP
  에러: no such function: REGEXP

[2] 'kim' 으로 시작하는 행 — 세 연산자의 대소문자 규칙
  LIKE 'kim%'  : [1, 2, 3]
  GLOB 'kim*'  : [1]
>> SELECT member_id FROM member WHERE email GLOB '[kK]im*'
  GLOB '[kK]im*': [1, 2]
>> SELECT 'ÄPFEL@obst.de' LIKE 'äpfel%'
  'ÄPFEL@obst.de' LIKE 'äpfel%' : 0
```

`LIKE`는 `Kim`·`KIMCHI`까지 세 건을 찾았고 `GLOB`는 소문자 `kim` 한 건만 찾았다. `GLOB`에서 대문자도 받으려면 `[kK]`처럼 글자 집합을 쓴다. `LIKE`의 대소문자 무시는 ASCII 범위에서만 통해서 `Ä`와 `ä`는 다른 글자로 봤다(0은 거짓).

다음은 파이썬에서 `regexp()`를 붙이는 부분이다. 처음에는 NULL을 생각하지 않은 함수를 붙였다.

```python
def regexp_naive(pattern, value):
    CALL_LOG.append((pattern, value))
    return re.search(pattern, value) is not None

conn.create_function("regexp", 2, regexp_naive)
```

```text
[3] NULL 을 처리하지 않은 regexp() 를 붙이면
  에러: user-defined function raised exception
  마지막 호출 인자 (pattern, value): ('^kim', None)
```

7번 행의 NULL이 그대로 `re.search`에 들어가 예외가 났고, SQLite는 질의 전체를 실패시켰다. `LIKE`는 NULL을 만나면 NULL을 돌려줘 그 행만 빠지는데, 직접 붙인 함수는 이 처리를 스스로 해야 한다. 값이 `None`이면 `None`을 돌려주도록 고친 뒤 다시 돌렸다.

```text
[4] NULL 을 NULL 로 돌려주게 고친 뒤
  REGEXP '^kim'      : [1]
>> SELECT member_id FROM member WHERE email REGEXP '(?i)^kim'
  REGEXP '(?i)^kim'  : [1, 2, 3]
>> SELECT member_id FROM member WHERE email REGEXP '[0-9]@'
  REGEXP '[0-9]@'    : [4, 5]
  첫 호출 인자 (pattern, value): ('^kim', 'kim@example.com')
  regexp() 호출 횟수 : 21 (질의 3개 × 7행)
>> SELECT NULL REGEXP 'a', 'abc' REGEXP 'b', 'abc' LIKE NULL
  NULL REGEXP 'a', 'abc' REGEXP 'b', 'abc' LIKE NULL : (None, 1, None)
```

첫 호출 인자가 `('^kim', 'kim@example.com')`으로, 패턴이 앞에 온다는 문서 내용과 맞는다. 파이썬 `re`는 대소문자를 구분하므로 `'^kim'`은 `GLOB`처럼 한 건, `(?i)`를 붙이면 `LIKE`처럼 세 건이다. 처음 요청이던 "@ 바로 앞이 숫자"는 `'[0-9]@'`로 4·5번을 골랐다. 호출 횟수 21은 질의 세 개가 7행씩 전부 함수를 불렀다는 뜻이다.

이제 이메일 컬럼에 기본(BINARY) 인덱스를 하나 만들고 실행계획을 본다.

```text
[5] 이메일 인덱스(BINARY) 하나만 있을 때의 실행계획
  SELECT member_id FROM member WHERE email LIKE 'kim%'
    QUERY PLAN
    `--SCAN member
  SELECT member_id FROM member WHERE email GLOB 'kim*'
    QUERY PLAN
    `--SEARCH member USING COVERING INDEX ix_member_email (email>? AND email<?)
  SELECT member_id FROM member WHERE email GLOB '*kim*'
    QUERY PLAN
    `--SCAN member
  SELECT member_id FROM member WHERE email REGEXP '^kim'
    QUERY PLAN
    `--SCAN member
```

같은 인덱스 앞에서 `GLOB 'kim*'`만 `SEARCH`가 됐다. `email>? AND email<?`가 위에서 말한 범위 조건이다. `LIKE 'kim%'`는 SCAN인데, 기본 LIKE는 대소문자를 무시하는 비교라 BINARY 순서로 정렬된 인덱스와 맞지 않기 때문이다. `GLOB`도 패턴이 `*`로 시작하면 범위를 만들 수 없어 SCAN이다. `REGEXP`는 `^`로 앞을 고정했는데도 SCAN이다.

```text
[6] NOCASE 인덱스를 더한 뒤 LIKE
  SELECT member_id FROM member WHERE email LIKE 'kim%'
    QUERY PLAN
    `--SEARCH member USING COVERING INDEX ix_member_email_nocase (email>? AND email<?)
  결과: [2, 1, 3]
```

`COLLATE NOCASE` 인덱스를 더하자 `LIKE`도 `SEARCH`로 바뀌었다. 결과 순서가 `[1, 2, 3]`에서 `[2, 1, 3]`으로 바뀐 것도 눈여겨볼 만하다. `ORDER BY`가 없어서 인덱스를 읽은 순서가 그대로 나왔다. 대소문자를 무시하면 `kim.lee@`가 `kim@`보다 앞선다(`.`의 코드가 `@`보다 작다).

`REGEXP`가 인덱스를 못 탄다면, 인덱스를 타는 조건으로 먼저 좁히면 된다. "대문자 K로 시작하고 @ 앞에 점이 있는 이메일"을 두 가지로 찾았다.

```text
[7] 인덱스를 타는 조건과 REGEXP 를 함께 쓰면
  SELECT member_id FROM member WHERE email REGEXP '^K[^@]*[.][^@]*@'
    결과: [2] · regexp() 호출 7 번
  SELECT member_id FROM member WHERE email GLOB 'K*' AND email REGEXP '^K[^@]*[.][^@]*@'
    결과: [2] · regexp() 호출 2 번

[8] 함수를 붙이지 않은 다른 연결에서
  에러: no such function: REGEXP
```

결과는 같고 함수 호출이 7번에서 2번으로 줄었다. `GLOB 'K*'`가 인덱스에서 K로 시작하는 2행만 꺼내고, 그 두 행에만 정규식을 돌렸다. [8]은 함수가 등록한 연결에만 붙는다는 것을 보여 준다.

## 실무에서 주의할 점

- **`LIKE`에 인덱스를 기대한다면 인덱스의 정렬 규칙부터 본다.** 기본 인덱스(BINARY)만 있으면 `LIKE 'kim%'`도 SCAN이었다. `COLLATE NOCASE` 인덱스를 따로 두거나, 대소문자 구분이 필요 없는 데이터라면 `GLOB`로 쓰는 방법이 있다. `PRAGMA case_sensitive_like`는 연결 전체의 `LIKE` 의미를 바꾸므로 한 질의를 위해 켜지 않는다.
- **직접 붙인 `regexp()`는 NULL을 스스로 처리해야 한다.** [3]처럼 예외 하나가 질의 전체를 실패시킨다. 비교 연산자와 같은 결과를 원하면 NULL을 받았을 때 NULL을 돌려준다.
- **`REGEXP`는 걸러낼 범위를 다른 조건으로 먼저 좁힌다.** 단독으로 쓰면 모든 행에서 함수가 불린다. [7]처럼 인덱스를 탈 수 있는 조건을 함께 쓰면 함수가 불리는 행 수가 준다.
- **결과 순서가 필요하면 `ORDER BY`를 쓴다.** [6]처럼 인덱스 하나를 더한 것만으로 같은 질의의 출력 순서가 바뀌었다.
- **함수는 연결마다 붙여야 한다.** [8]처럼 등록하지 않은 연결에서는 [1]의 에러가 다시 난다. 연결 풀(connection pool, 연결을 미리 만들어 두고 돌려 쓰는 장치)을 쓰는 앱이라면 연결을 만드는 자리에서 등록한다.

## 정리

- `LIKE`는 ASCII 대소문자를 무시하고, `GLOB`는 구분한다. `GLOB`의 `[...]`로 글자 집합을 쓸 수 있다.
- SQLite 3.49.1에서 `REGEXP`는 문법만 있고 함수가 없어 `no such function: REGEXP`가 난다. 붙인 함수는 `regexp(패턴, 값)` 순서로 불린다.
- 직접 붙인 함수는 NULL을 처리하지 않으면 질의 전체가 실패한다.
- 인덱스는 패턴이 와일드카드로 시작하지 않고 정렬 규칙이 맞을 때만 쓰인다. `GLOB`는 BINARY, 기본 `LIKE`는 NOCASE 인덱스다. `REGEXP`는 언제나 SCAN이다.

## 참고 자료

- [SQLite — SQL Language Expressions §5 The LIKE, GLOB, REGEXP, MATCH, and extract operators](https://www.sqlite.org/lang_expr.html#the_like_glob_regexp_match_and_extract_operators)
- [SQLite — The SQLite Query Optimizer Overview §5 The LIKE Optimization](https://www.sqlite.org/optoverview.html#the_like_optimization)
- [Python 3 — sqlite3 `Connection.create_function`](https://docs.python.org/3/library/sqlite3.html#sqlite3.Connection.create_function)
