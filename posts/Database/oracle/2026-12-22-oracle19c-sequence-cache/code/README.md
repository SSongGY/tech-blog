# 예제 코드 — Oracle 19c 시퀀스

`sequence_examples.sql` 하나로 시퀀스의 기본값, 생성 단계에서 막히는 조합,
캐시가 소진되는 지점, CYCLE과 NOCYCLE의 차이, IDENTITY 컬럼, 그리고 `ALTER`가
무엇을 바꾸고 무엇을 못 바꾸는지까지 한 번에 확인한다.

수행 기록은 `output.txt`에 있다.

## 요구 사항

- Oracle Database 19c 인스턴스와 `sqlplus` 클라이언트
- 객체를 만들고 지울 수 있는 계정 (`CREATE SEQUENCE`, `CREATE TABLE`)

**빈 스키마에서 돌리는 것을 권한다.** 스크립트가 만드는 이름은 아래와 같고,
같은 이름이 이미 있으면 `ORA-00955`로 막힌다.

```
테이블   emp_identity
시퀀스   order_seq, countdown_seq, tiny_seq, ring_seq, wall_seq, alt_seq
```

마지막 정리 블록이 이것들을 전부 지운다.

## 실행

```bash
sqlplus <사용자>/<비밀번호>@<접속문자열> @sequence_examples.sql
```

마지막 두 카운트가 `0`이면 정리까지 끝난 것이다.

```text
  SEQ_LEFT
----------
	 0

  TAB_LEFT
----------
	 0
```

## 일부러 일으킨 에러 8개

전부 문법·제약을 보여주려고 넣은 것이다. 스크립트가 중간에 멈추지 않는다.

| 번호 | 어디서 | 왜 |
|---|---|---|
| `ORA-08002` | 2절 | `NEXTVAL` 없이 `CURRVAL`을 먼저 불렀다 |
| `ORA-04015` | 4절 | 오름차순 `CYCLE`인데 `MAXVALUE`가 없다 |
| `ORA-04013` | 4절 | 캐시 20개가 한 사이클(12개)보다 크다 |
| `ORA-04005` | 4절 | `INCREMENT`가 `MAXVALUE − MINVALUE`보다 크다 |
| `ORA-04006` | 4절 | `START WITH`가 `MINVALUE`보다 작다 |
| `ORA-08004` | 7절 | `NOCYCLE`이 끝에 닿았다 |
| `ORA-32795` | 8절 | `GENERATED ALWAYS` 컬럼에 값을 직접 넣었다 |
| `ORA-02283` | 9절 | `ALTER SEQUENCE`로 `START WITH`를 바꾸려 했다 |
| `ORA-64602` | 11절 | `CREATE SEQUENCE`에 `RESTART`를 붙였다 |

## `sqlplus -S`를 쓰지 않은 이유

`-S`(silent)는 배너와 프롬프트뿐 아니라 **문장 echo까지 막는다.** `SET ECHO ON`을
켜도 성공한 문장이 출력에 남지 않아, 기록만 보면 어떤 문장의 결과인지 알 수 없다.
그래서 `-S` 없이 돌렸다. 대신 배너가 앞에 붙는데, 버전이 찍히므로 그대로 둔다.

## 환경에 따라 달라지는 값

- `ISEQ$$_73061` — IDENTITY 컬럼이 만드는 시퀀스 이름이다. 뒤 숫자는 객체 ID라서
  **환경마다 다르다.** 이름을 고정해 두고 쓰는 코드를 만들지 않는다.
- `LAST_NUMBER` — 캐시 상태에 따라 달라진다. 본문 5절에 설명이 있다.
