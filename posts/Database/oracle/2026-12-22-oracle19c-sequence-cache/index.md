---
title: "Oracle 19c 시퀀스 — 캐시가 번호를 건너뛰는 지점"
date: 2026-12-22
categories: [Database]
subcategory: oracle
track: product
tags: [oracle, sequence, cache, sql]
description: "Oracle 19c에서 시퀀스를 직접 돌려 속성 기본값을 뽑고, CACHE가 번호를 건너뛰게 만드는 경로를 확인했다. USER_SEQUENCES의 LAST_NUMBER는 마지막으로 준 값이 아니라 다음에 디스크에서 가져올 값이며, RESTART는 START WITH가 아니라 MINVALUE로 돌아간다."
difficulty: 입문
product: Oracle
product_version: "19c"
feature: sequence
environment: ["Oracle Database 19c Enterprise Edition 19.3.0.0.0"]
verification: executed
verified: true
topic_id: or-001
---

<!-- related:start -->
> **같은 기능을 다른 환경에서 다룬 글** (`sequence`)
> - [Tibero 7 시퀀스 — 만드는 방법과 번호가 건너뛰는 이유](../../tibero/2026-09-18-tibero7-sequence-cache/index.md) — Tibero 7
<!-- related:end -->

> **실행 검증 완료.** 이 글의 출력은 **Oracle Database 19c Enterprise Edition
> 19.3.0.0.0** 인스턴스에서 실제로 돌려 받은 것이다. 버전은 접속 배너와
> `v$version`으로 확인했다.
>
> 검증은 빈 스키마에 예제 객체만 만들고 끝나면 전부 지우는 방식으로 했다.
> 마지막 `user_sequences`·`user_tables` 카운트가 0인 것까지 확인했다.

## 들어가며

이번 글에서는 Oracle 19c 시퀀스의 속성 기본값과, 캐시 때문에 번호가 연속하지 않게
되는 지점을 직접 돌려 확인한다.

다음 상황을 가정해 보자. 주문번호를 시퀀스로 뽑아 쓰는데, 어느 날 운영팀이
"주문번호가 중간에 비었다"며 목록을 들고 온다. 확인해 보니 1,021번 다음이
1,041번이다. 그사이 스무 개가 없다. 장애 기록도 없고 실패한 트랜잭션도 없다.
이때 대부분은 애플리케이션 쪽에서 번호를 버린 자리를 찾느라 시간을 쓰는데,
기본값으로 만든 시퀀스라면 이건 버그가 아니라 설계된 동작이다. 스무 개가 빈 것과
`CACHE`의 기본값이 20인 것은 같은 이야기다.

## 개념

- **시퀀스(sequence)**: 호출할 때마다 겹치지 않는 번호를 돌려주는 객체다.
  테이블과 독립적이라 여러 테이블이 하나를 같이 쓸 수도 있다.
- **`NEXTVAL` / `CURRVAL`**: 각각 다음 번호를 받고, **이 세션이 직전에 받은 번호**를
  다시 본다. `CURRVAL`은 같은 세션에서 `NEXTVAL`을 한 번이라도 부른 뒤에만 쓸 수 있다.
- **캐시(cache)**: 번호를 하나씩 디스크에서 꺼내면 느리므로, 미리 *N*개를 메모리에
  올려 두고 그중에서 나눠 준다. **메모리에 올라간 채로 인스턴스가 내려가면 그 번호는
  사라진다.** 위 상황의 스무 개가 여기서 날아간 것이다.
- **`LAST_NUMBER`**: `USER_SEQUENCES`에 있는 칸이다. 이름과 달리 **마지막으로 준
  번호가 아니라 "다음에 디스크에서 가져올 번호"**다. 아래에서 직접 확인한다.

시퀀스가 보장하는 것은 **겹치지 않음**이지 **연속**이 아니다. 둘을 같은 것으로 보면
위와 같은 혼란이 생긴다.

## 구조

![시퀀스 캐시가 값을 나눠 주는 경로와 LAST_NUMBER가 가리키는 지점](fig/sequence-cache.svg)

> **출처**: [Oracle Database SQL Language Reference 19c — CREATE SEQUENCE](https://docs.oracle.com/en/database/oracle/oracle-database/19/sqlrf/CREATE-SEQUENCE.html)의 `CACHE` 절, [Oracle Database Administrator's Guide 19c — Managing Sequences](https://docs.oracle.com/en/database/oracle/oracle-database/19/admin/managing-views-sequences-and-synonyms.html). `LAST_NUMBER` 값과 캐시 소진 시점은 본문 실습에서 직접 측정했다.

## 동작 원리

`CACHE 2`로 만든 시퀀스에서 `LAST_NUMBER`가 어떻게 움직이는지 보면 캐시의 동작이
그대로 드러난다. 만든 직후, `NEXTVAL`을 한 번 부른 뒤, 캐시를 다 쓴 뒤를 각각 쟀다.

| 시점 | 받은 번호 | `LAST_NUMBER` |
|---|---|---|
| 생성 직후 | — | 1 |
| `NEXTVAL` 1회 | 1 | **3** |
| `NEXTVAL` 3회까지 | 1, 2, 3 | **5** |

번호 하나를 받았을 뿐인데 `LAST_NUMBER`가 3으로 뛴다. 캐시가 2개짜리라
`1`과 `2`를 한꺼번에 메모리로 올렸고, 디스크에는 **"다음에 올릴 것은 3"**이라고
적어 둔 것이다. 세 번째 호출에서 캐시가 비어 다시 2개(`3`, `4`)를 올리고
`LAST_NUMBER`는 5가 된다.

여기서 두 가지가 따라 나온다. 첫째, **`LAST_NUMBER`로 "지금까지 몇 번이 나갔는지"를
알 수 없다.** 캐시 크기만큼 앞서 있다. 둘째, 인스턴스가 내려가면 메모리에 남아 있던
번호는 그냥 없어진다. 다음에 올라올 때는 디스크에 적힌 값부터 시작하므로
**캐시 크기만큼 건너뛴다.** 기본값이 20이니 스무 개가 빈다.

## 실습 예제

전체 소스: [`code/`](code/) · 돌린 기록은 [`code/output.txt`](code/output.txt)에 있다.

### 생략한 속성의 기본값

아무 옵션 없이 만들고 바로 조회했다.

```text
SQL> SELECT sequence_name, min_value, max_value, increment_by,
  2  	    cycle_flag, order_flag, cache_size, last_number
  3    FROM user_sequences WHERE sequence_name = 'ORDER_SEQ';
SEQUENCE_NAME	MIN_VALUE		      MAX_VALUE INCREMENT_BY C O CACHE_SIZE LAST_NUMBER
-------------- ---------- ----------------------------- ------------ - - ---------- -----------
ORDER_SEQ		1  9999999999999999999999999999 	   1 N N	 20	      1
```

| 속성 | 생략했을 때 |
|---|---|
| `INCREMENT BY` | `1` |
| `MINVALUE` | `1` (오름차순 기준) |
| `MAXVALUE` | **9가 28개** (`10^28 − 1`) |
| `CYCLE` | `NOCYCLE` (`C` 칸의 `N`) |
| `ORDER` | `NOORDER` (`O` 칸의 `N`) |
| `CACHE` | **20** |

`MAXVALUE`가 `INT64_MAX`(약 9.2×10^18)가 아니라는 점을 봐 둘 만하다. 자리수가 아예
다르다. 추정하지 말고 `USER_SEQUENCES`를 조회하는 편이 맞다.

### CYCLE과 NOCYCLE은 끝에서 갈린다

`MAXVALUE 3`에 `CYCLE`을 준 시퀀스는 네 번째 호출에서 `MINVALUE`로 돌아온다.

```text
SQL> SELECT ring_seq.NEXTVAL FROM dual;
   NEXTVAL
----------
	 1
	 2
	 3
	 1
```

`NOCYCLE`은 돌아오지 않고 **에러로 멈춘다.** 값을 돌려주지 않는다는 점이 중요하다.

```text
SQL> SELECT wall_seq.NEXTVAL FROM dual;
ORA-08004: sequence WALL_SEQ.NEXTVAL exceeds MAXVALUE and cannot be instantiated
```

### 생성 단계에서 막히는 조합

전부 일부러 일으킨 것이고, 각각 어떤 제약인지 에러 문구가 그대로 말해 준다.

| 에러 | 무엇을 어겼나 |
|---|---|
| `ORA-04015` | 오름차순 `CYCLE`인데 `MAXVALUE`가 없다 |
| `ORA-04013` | 캐시(20)가 한 사이클(12)보다 크다 |
| `ORA-04005` | `INCREMENT`가 `MAXVALUE − MINVALUE`보다 크다 |
| `ORA-04006` | `START WITH`가 `MINVALUE`보다 작다 |

`ORA-04013`은 캐시 크기를 키울 때 실제로 만난다. 사이클을 짧게 둔 시퀀스에
기본 캐시(20)가 그대로 붙으면 생성 자체가 막힌다.

### RESTART는 START WITH로 돌아가지 않는다

`START WITH 1000`으로 만들어 1000을 한 번 받은 뒤 `RESTART`를 걸었다.

```text
SQL> SELECT back_seq.NEXTVAL FROM dual;
   NEXTVAL
----------
      1000

SQL> ALTER SEQUENCE back_seq RESTART;
Sequence altered.

SQL> SELECT back_seq.NEXTVAL FROM dual;
   NEXTVAL
----------
	 1
```

**1000이 아니라 1이다.** `RESTART`는 `START WITH`로 준 값이 아니라 `MINVALUE`로
되돌린다. 처음 값으로 돌리고 싶으면 `RESTART START WITH 1000`처럼 명시해야 한다.

`CREATE` 단계에서는 `RESTART`를 쓸 수 없다.

```text
SQL> CREATE SEQUENCE bad_restart_seq RESTART START WITH 5;
ORA-64602: CREATE SEQUENCE cannot have a RESTART clause
```

## 실무에서 주의할 점

1. **번호가 비는 것을 장애로 보지 않는다.** 캐시 유실 말고도 롤백한 트랜잭션이
   받은 번호는 돌아오지 않는다. 시퀀스는 겹치지 않음을 보장하지 연속을 보장하지 않는다.
   연속된 번호가 꼭 필요하면 시퀀스가 아니라 다른 설계를 써야 한다.
2. **감사·정산용 번호에 `CACHE`를 그대로 두지 않는다.** 인스턴스가 내려갈 때마다
   캐시 크기만큼 빈다. `NOCACHE`는 호출마다 디스크를 쓰므로 느려진다 —
   비는 것을 줄일지 처리량을 지킬지를 정하고 캐시 크기를 고른다.
3. **`LAST_NUMBER`로 발행량을 세지 않는다.** 캐시 크기만큼 앞서 있는 값이다.
   모니터링 쿼리를 이 칸으로 짜 두면 항상 실제보다 크게 나온다.
4. **`GENERATED ALWAYS` IDENTITY 컬럼은 값을 직접 못 넣는다.** 이관이나 복구처럼
   원래 키를 그대로 넣어야 하는 작업에서 `ORA-32795`로 막힌다. 그 가능성이 있으면
   `GENERATED BY DEFAULT`를 쓴다.
5. **IDENTITY가 만드는 시퀀스 이름(`ISEQ$$_<객체번호>`)을 코드에 적지 않는다.**
   뒤 숫자는 객체 ID라서 환경마다 다르다.

## 다른 환경에서는

같은 기능을 Tibero 7에서 다룬 글이 있다. 두 제품은 **동작이 거의 같고 에러 코드가
다르다.** 문법을 옮길 때 실제로 걸리는 자리는 에러 처리 쪽이다.

| 확인한 것 | Oracle 19c | Tibero 7 |
|---|---|---|
| `CACHE` 기본값 | 20 | 20 |
| `MAXVALUE` 기본값(오름차순) | 9가 28개 | 9가 28개 |
| `RESTART`가 돌아가는 곳 | `MINVALUE` | `MINVALUE` |
| `CREATE`에 `RESTART` | `ORA-64602` | `TBR-7615` |
| `CURRVAL`을 먼저 호출 | `ORA-08002` | `TBR-6003` |
| 오름차순 `CYCLE`에 `MAXVALUE` 없음 | `ORA-04015` | `TBR-7136` |
| 캐시가 사이클보다 큼 | `ORA-04013` | `TBR-7340` |
| `INCREMENT`가 범위보다 큼 | `ORA-04005` | `TBR-7424` |

기본값과 되돌아가는 지점이 같다는 것은, **한쪽에서 쓴 시퀀스 정의를 그대로 옮겨도
번호가 다르게 나오지는 않는다**는 뜻이다. 대신 에러 번호로 분기하는 코드는 전부
손봐야 한다. 어느 쪽이 낫다는 이야기가 아니라, 옮길 때 무엇을 보면 되는지의 문제다.

## 정리

- Oracle 19c 시퀀스의 `CACHE` 기본값은 20이고, 인스턴스가 내려가면 메모리에 남은
  번호는 사라진다. 번호가 스무 개씩 비는 이유가 이것이다.
- `USER_SEQUENCES.LAST_NUMBER`는 마지막으로 준 번호가 아니라 **다음에 디스크에서
  가져올 번호**다. 캐시 크기만큼 앞서 있다.
- `CYCLE`은 끝에서 `MINVALUE`로 돌아오고, `NOCYCLE`은 `ORA-08004`로 멈춘다.
- `RESTART`는 `START WITH`가 아니라 `MINVALUE`로 되돌린다. `CREATE`에는 붙일 수 없다.
- 시퀀스는 겹치지 않음만 보장한다. 연속이 필요하면 다른 설계를 쓴다.

## 참고 자료

- [Oracle Database SQL Language Reference 19c — CREATE SEQUENCE](https://docs.oracle.com/en/database/oracle/oracle-database/19/sqlrf/CREATE-SEQUENCE.html)
- [Oracle Database SQL Language Reference 19c — ALTER SEQUENCE](https://docs.oracle.com/en/database/oracle/oracle-database/19/sqlrf/ALTER-SEQUENCE.html)
- [Oracle Database Administrator's Guide 19c — Managing Sequences](https://docs.oracle.com/en/database/oracle/oracle-database/19/admin/managing-views-sequences-and-synonyms.html)
- [Oracle Database Reference 19c — USER_SEQUENCES](https://docs.oracle.com/en/database/oracle/oracle-database/19/refrn/ALL_SEQUENCES.html)
