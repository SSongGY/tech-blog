---
title: "반정규화 — 절차 3단계와 15가지 유형, 복사해 둔 값을 원본과 맞추는 방법"
date: 2026-12-06
categories: [PE]
subcategory: database
track: pe
tags: [정보관리기술사, database, denormalization, data-modeling, 개념정리]
description: "반정규화를 정규화와의 트레이드오프로 정의하고, 대상 조사·대안 검토·적용의 3단계 절차, 테이블 9·컬럼 5·관계 1의 15가지 유형을 정리한 뒤, 응용 로직·트리거·배치 동기화가 언제 불일치를 남기는지 SQLite로 실행해 비교한다."
difficulty: 중급
feature:
environment: ["SQLite 3.49.1", "Python 3.13.5", "IBM Db2 13 for z/OS 문서", "Oracle Database 23ai Data Warehousing Guide", "Oracle Database 19c PL/SQL Language Reference"]
verification: executed
verified: true
topic_id: pe-331
---

> 정의와 비용·문서화 권고는 IBM Db2 13 문서, 구체화 뷰와 트리거의 동작은 Oracle 문서를 근거로 썼다.
> **절차 3단계와 유형 15가지는 국제 표준이 아니라 국내 데이터 모델링 교재(『SQL 전문가 가이드』 계열)의
> 분류다.** 원서를 직접 열람하지 못해 그 분류를 옮긴 학습 기록 3건(2012·2013·2016)을 대조했다. 동기화 방안
> 비교는 SQLite로 실행해 출력을 실었고, 시간 측정 대신 **고친 행 수와 불일치 건수**처럼 다시 돌려도 같은 값만 썼다.

## 들어가며

이번 글에서는 조회를 빠르게 하려고 데이터를 일부러 중복해 두는 반정규화의 절차와 유형, 그리고 중복된 값을 원본과 맞추는 방법을 다룬다.

다음 상황을 가정해 보자. 주문 목록이 느려 조인을 없애려고 주문 테이블에 고객 이름을 복사해 두었다. 얼마 뒤 고객센터가
관리 도구에서 고객 이름을 바꿨는데, 고객 화면에는 새 이름이, 주문 목록에는 옛 이름이 나온다. 담당자는 어긋난 행을 찾아
손으로 고치지만, 사본을 모르는 갱신 경로가 하나라도 남아 있으면 같은 일이 되풀이된다. 주문이 1,000건인 고객이라면 이름 한 번을
바꾸는 데 1,001행을 고쳐야 한다. 시험은 **대안을 먼저 검토하는 절차**, **테이블·컬럼·관계 세 단위의 유형**,
**중복된 값을 누가 맞추는가**를 묻는다.

## 정의

**반정규화(denormalization)** 는 정규화된 엔터티·속성·관계를 **조회 성능 향상과 개발·운영 단순화를 위해
의도적으로 중복·통합·분리**하는 물리 데이터 모델링 기법이다(국내 교재 계열 정의).

IBM Db2 문서는 범위를 더 좁혀 **여러 테이블에 컬럼을 의도적으로 중복**시키는 일로 정의하고, 그 결과가 데이터 중복의
증가라고 적는다. 국내 정의는 테이블 병합·분할까지 포함하므로 넓다. 답안 첫 줄에는 넓은 정의를 쓰고 "중복만이
반정규화는 아니다"를 덧붙이면 두 정의를 모두 담는다.

**비정규화(정규화를 하지 않은 상태)** 와 다르다. 반정규화는 정규화를 마친 뒤에 내리는 결정이다.

## 등장 배경

정규화 규칙은 성능을 따지지 않는다. 그래서 정규화 결과에서 조인이 많고 큰 테이블을 인덱스 없이 잇는 질의가 생기면
성능 문제가 된다(IBM Db2 문서). 반정규화는 이 조인·계산 비용을 **중복 데이터의 갱신 비용과 무결성 위험**으로
맞바꾸는 결정이다.

다만 같은 문서는 조인이 느리다고 단정하지 말라고 하며, 조인이 오히려 가장 효율적인 접근 방법인 경우가 많다고 적는다.
반정규화의 절차가 "대안 검토"를 가운데에 두는 이유다. 최근 DBMS는 **구체화 뷰**(materialized view, 질의 결과를 실제 데이터로 저장해 두는 뷰)로 조인·집계 결과를 저장하고 질의를
그쪽으로 자동으로 돌리므로(Oracle 질의 재작성), 손으로 만드는 반정규화가 필요한 범위는 좁아지는 쪽이다.

## 구성요소 / 절차

### 절차 — 3단계

| 단계 | 하는 일 | 세부 |
|---|---|---|
| ① 대상 조사 | 반정규화가 필요한 곳을 찾는다 | 범위 처리 빈도, 대량 범위 처리, 통계성 프로세스, 조인 과다의 **4가지 기준** |
| ② 다른 방법 검토 | 구조를 바꾸지 않는 대안으로 풀리는지 본다 | 뷰, 클러스터링·인덱스 조정, 파티셔닝, 응용 로직 변경의 **4가지 대안** |
| ③ 반정규화 적용 | 단위를 골라 적용하고 동기화 방안과 문서를 남긴다 | 테이블·컬럼·관계 중 필요한 최소 단위 |

IBM 문서는 반정규화 전에 업무 트랜잭션과 그 테이블을 읽고 갱신하는 **모든 프로그램**을 따져 보고, 적용했으면 무엇을 왜
중복했는지 **문서로 남기라**고 권고한다. ①의 입력과 ③의 출력이 여기서 나온다.

### 유형 — 3단위 15가지

표의 슈퍼·서브타입은 공통 속성을 모은 상위 엔터티와 종류마다 다른 속성을 가진 하위 엔터티를, 파생 컬럼은 다른 값에서 계산해 저장한 컬럼을 뜻한다.

| 단위 | 개수 | 기법 |
|---|---|---|
| 테이블 | 9 | **병합 3**(1:1, 1:M, 슈퍼·서브타입) · **분할 2**(수직, 수평) · **추가 4**(중복, 통계, 이력, 부분 테이블) |
| 컬럼 | 5 | 중복 컬럼, 파생 컬럼, 이력 테이블 기능 컬럼, PK에 의한 컬럼, 응용 오작동 대비 컬럼 |
| 관계 | 1 | 중복 관계 추가 |

개수는 기록마다 조금 다르다. 2016년 학습 기록은 병합을 한 항목으로 세어 테이블을 7가지로, 2012년 기록은 컬럼을 중복·파생
2가지로만 든다. 가장 자세한 9·5·1을 쓰되, 개수보다 **세 단위와 하위 이름**을 빠짐없이 쓰는 편이 점수에 직접적이다.

### 동기화 방안 — 4가지

| 방안 | 누가, 언제 맞추나 | 불일치가 남는 경우 |
|---|---|---|
| ① 응용 로직 | 개발자가 원본과 사본을 같은 트랜잭션에서 | 갱신 경로가 하나라도 사본을 빠뜨릴 때 |
| ② 트리거 | DBMS가 원본 DML마다 | 트리거를 만들기 **전에** 이미 어긋난 행 |
| ③ DBMS 기능(구체화 뷰) | DBMS가 커밋 시 또는 요청 시 | 요청 시 갱신이면 다음 갱신까지 |
| ④ 배치 | 작업 일정이 정해진 시각에 | 주기와 주기 사이 |

Oracle 문서는 트리거가 **새로 들어오는 데이터에만** 작동한다고 적고, 커밋 시 갱신하는 구체화 뷰는 여러 사용자가 동시에
기반 테이블을 바꾸는 환경에 맞지 않을 수 있다고 경고한다.

## 도식

![반정규화를 테이블 9·컬럼 5·관계 1의 세 단위로 나누고, 아래에 응용 로직·트리거·구체화 뷰·배치의 동기화 방안을 사본이 어긋나 있는 시간 순으로 놓은 그림](fig/denormalization-types-sync.svg)

> **출처**: [구루비, SQL 전문가 가이드 2013 스터디 — 반정규화와 성능 (2013-09-01)](https://www.gurubee.net/lecture/2361) · [Oracle Database 23ai Data Warehousing Guide — Basic Materialized Views](https://docs.oracle.com/en/database/oracle/oracle-database/23/dwhsg/basic-materialized-views.html) · [Oracle Database 19c PL/SQL Language Reference — Reasons to Use Triggers](https://docs.oracle.com/en/database/oracle/oracle-database/19/lnpls/reasons-use-triggers.html) (유형 분류는 2차 자료 기반)

답안지에는 위쪽 트리(세 단위와 개수)만 그려도 유형 문항이 끝난다. 고려사항 문항이면 아래쪽 축을 덧붙여 **동기화 책임자와
어긋남이 남는 시간**을 함께 보인다.

### 실행으로 본 동기화 방안

주문 1,005건 중 1,000건이 고객 1에 몰린 테이블에서 `orders.customer_name`을 `customer.name`의 사본으로 두었다.
전체 소스는 [code/denorm_sync.py](code/denorm_sync.py), 실행 기록은 [code/output.txt](code/output.txt)에 있다.

조회 쪽에서는 조인이 사라진다. `sqlite3` 실행계획 원문이다.

```text
-- 정규화 상태: 고객 이름을 얻으려면 조인한다
>> EXPLAIN QUERY PLAN SELECT o.order_id, c.name, o.amount FROM orders o JOIN customer c ON c.customer_id = o.customer_id WHERE o.amount >= 900
QUERY PLAN
|--SCAN o
`--SEARCH c USING INTEGER PRIMARY KEY (rowid=?)
-- 반정규화 상태: 주문 테이블만 읽는다
>> EXPLAIN QUERY PLAN SELECT order_id, customer_name, amount FROM orders WHERE amount >= 900
QUERY PLAN
`--SCAN orders
```

대가는 갱신 쪽에서 나온다. 고객 이름 하나를 바꾸는 데 정규화 상태면 1행이지만, 사본이 있으면 **1,001행**을 고친다.
그리고 사본을 모르는 갱신 경로가 끼면 방안마다 불일치가 다르게 남는다.

```text
== 2. 갱신 비용: 고객 1의 이름을 바꿀 때 고치는 행 수 ==
>> UPDATE orders SET customer_name = '가나상사(주)' WHERE customer_id = 1
반정규화 + 응용 로직: 1001행 변경
>> SELECT COUNT(*) FROM orders o JOIN customer c ON c.customer_id = o.customer_id
>> WHERE o.customer_name <> c.name
불일치 건수: 0
== 3. 동기화 방안 A — 응용 로직 ==
관리 도구가 고객 2 이름 변경: 1행 변경
불일치 건수: 3  <- 사본을 고치는 경로가 하나 빠졌다
== 4. 동기화 방안 B — 트리거 ==
>> CREATE TRIGGER trg_customer_name_sync AFTER UPDATE OF name ON customer
>> BEGIN
>>     UPDATE orders SET customer_name = NEW.name WHERE customer_id = NEW.customer_id;
>> END
트리거 생성 직후 불일치 건수: 3  <- 이미 어긋난 행은 고치지 않는다
관리 도구가 고객 3 이름 변경: 3행 변경
불일치 건수: 3  <- 고객 3은 트리거가 맞췄고, 고객 2는 그대로다
== 5. 동기화 방안 C — 배치 ==
관리 도구가 고객 3 이름 변경: 1행 변경
배치 전 불일치 건수: 5  <- 다음 배치까지 어긋난 채로 조회된다
배치 실행: 5행 보정
배치 후 불일치 건수: 0
```

응용 로직은 경로가 모두 협조할 때만 맞는다. 트리거는 경로를 놓치지 않지만(관리 도구가 원본 1행만 고쳤는데 사본 2행까지
3행이 바뀌었다) **만들기 전의 어긋남은 그대로** 둔다. 그래서 트리거를 도입할 때는 일괄 보정을 한 번 같이 돌려야 한다.
배치는 결국 맞추지만 그 사이에는 틀린 값이 조회된다. SQLite에는 구체화 뷰가 없어 ③은 실행하지 않았다.

## 비교

| 구분 | 반정규화 | 인덱스 | 파티셔닝 | 구체화 뷰 |
|---|---|---|---|---|
| 데이터 중복 | 있음 | 키만 중복 | 없음 | 있음 |
| 동기화 책임 | 설계자가 정한다 | DBMS | DBMS | DBMS |
| 응용 변경 | 질의를 고쳐야 한다 | 없음 | 없음 | 질의 재작성이면 없음 |
| 모델 구조 변경 | 있음 | 없음 | 논리 구조는 그대로 | 없음 |
| 절차상 위치 | ③ 적용 | ② 대안 | ② 대안 | ②와 ③ 사이 |

정규화와의 대비도 함께 쓴다. 정규화는 논리 모델링에서 입력·수정·삭제에 유리하고 무결성을 **구조로** 보장한다.
반정규화는 물리 모델링에서 조회에 유리하고 무결성을 **동기화 장치로 따로** 보장한다.

## 적용 시 고려사항

① **대안을 먼저 소진한다.** 인덱스·파티션·구체화 뷰로 풀리는 문제를 반정규화로 풀면 무결성 비용만 남는다.
절차 ②단계를 건너뛰지 않는다.

② **조회와 갱신의 빈도를 함께 잰다.** 중복된 값을 바꾸려면 여러 테이블을 고쳐야 하므로 자주 갱신되는 테이블일수록
갱신 프로그램이 느려진다(IBM Db2 문서). 위 실행에서 이름 변경 한 번이 1,001행 갱신이 됐다. 거의 바뀌지 않는 기준 정보가
중복 후보로 가장 적합하다.

③ **동기화 방안과 점검 질의를 함께 정한다.** 4가지 방안 중 하나를 고르고, 위 예제의 불일치 건수 질의처럼 원본과 사본을
비교하는 점검을 운영 감시 항목에 넣는다. 트리거를 고르면 도입 시점의 일괄 보정까지 계획한다.

④ **파생 컬럼은 연쇄 갱신을 따진다.** 순위나 누적 합계처럼 앞뒤 행에 영향을 주는 값은 한 행이 바뀔 때 뒤의 행을 전부
다시 계산해야 한다. 이런 값은 되도록 중복 저장하지 않는다.

⑤ **설계 단계에서 결정하고 문서로 남긴다.** 중복 이유·동기화 방법·되돌리는 방법을 모델 문서와 데이터 사전에 기록해야
나중에 다시 정규화하는 사람이 근거를 갖는다.

## 정리

- **정의**: 성능·단순화를 위해 정규화된 모델을 의도적으로 중복·통합·분리하는 물리 모델링 기법
- **절차 3단계**: 조사 → **대안 검토** → 적용 — "조·대·적", 대안은 뷰·인덱스·파티션·응용 4가지
- **유형 15가지**: 테이블 9(병합 3·분할 2·추가 4) · 컬럼 5 · 관계 1 — "**9·5·1**"
- **동기화 4방안**: 응용·트리거·구체화 뷰·배치 — "**응·트·뷰·배**", 어긋남이 남는 시간이 차례로 길어진다
- **핵심 대가**: 조인 1회를 없앤 대신 갱신 1회가 사본 수만큼 늘어난다

> 기출 답안: [기출문제 — 반정규화의 절차, 유형, 고려사항](../../exam/2026-12-05-denormalization-procedure-types-considerations/index.md)
>
> 관련 개념: [정규화 1NF부터 BCNF까지 — 단계마다 어떤 함수 종속을 없애는가](../2026-09-23-normalization-1nf-to-bcnf/index.md)

## 참고 자료

- [IBM Db2 13 for z/OS — Denormalization of tables](https://www.ibm.com/docs/en/SSEPEK_13.0.0/admin/src/tpc/db2z_denormalization.html) — 정의, 갱신 비용, 조인을 느리다고 단정하지 말 것, 문서화 권고
- [IBM Db2 13 for z/OS — Database design with denormalization](https://www.ibm.com/docs/en/SSEPEK_13.0.0/intro/src/tpc/db2z_denormalizationforperformance.html) — 반정규화 전 확인할 것(업무 트랜잭션, 모든 프로그램, 갱신 빈도)
- [Oracle Database 23ai Data Warehousing Guide — Basic Materialized Views](https://docs.oracle.com/en/database/oracle/oracle-database/23/dwhsg/basic-materialized-views.html) — 구체화 뷰, 질의 재작성, ON COMMIT·ON DEMAND 갱신과 동시 변경 시 주의
- [Oracle Database 19c PL/SQL Language Reference — Reasons to Use Triggers](https://docs.oracle.com/en/database/oracle/oracle-database/19/lnpls/reasons-use-triggers.html) — 트리거는 새 데이터에만 적용, 제약조건과의 차이
- [SQLite — CREATE TRIGGER](https://www.sqlite.org/lang_createtrigger.html) — 예제의 `AFTER UPDATE OF` 트리거 문법
- [구루비, SQL 전문가 가이드 2013 스터디 — 반정규화와 성능 (2013-09-01)](https://www.gurubee.net/lecture/2361) — 절차 3단계, 대상 조사 4기준, 대안 4가지, 유형 9·5·1 (2차 자료)
- [데브기어 DB전문가 기술자료, 데이터모델링이란 9. 반정규화 (2012-01-04)](https://tech.devgear.co.kr/db_kb/339) — 절차, 테이블 9가지, 파생 컬럼의 연쇄 갱신 위험 (2차 자료)
- [윤석준, SQLP 1-2 데이터 모델과 성능 (2016-01-20)](https://devstarsj.github.io/development/2016/01/20/01.02.modeling_performance/) — 컬럼 5가지·관계 1가지 (2차 자료)
