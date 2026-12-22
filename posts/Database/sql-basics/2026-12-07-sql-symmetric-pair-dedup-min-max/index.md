---
title: "친구 관계가 양쪽 방향으로 저장됐을 때 한 번만 세기 — min·max로 순서 맞추기"
date: 2026-12-07
categories: [Database]
subcategory: sql-basics
track: basics
tags: [sql, dedup, self-join, basics]
description: "친구 관계처럼 방향이 없는 쌍이 양쪽으로 저장된 표를 SQLite 3.49.1로 다뤘다. DISTINCT는 8행을 7행으로만 줄였고 min·max로 정규화하자 5쌍이 됐다. 식 UNIQUE 인덱스로 반대 방향 입력을 막을 수 있지만, 질의에서 인자 순서만 바꿔도 그 인덱스를 쓰지 않았고 NULL이 섞이면 정규화가 사람 번호를 지웠다."
difficulty: 입문
environment: ["SQLite 3.49.1", "Python 3.13.5"]
verification: executed
verified: true
topic_id: db-145
---

## 들어가며

이번 글에서는 `(1, 2)`와 `(2, 1)`처럼 순서만 다른 같은 쌍을 하나로 세고, 중복 저장을 막는 방법을 다룬다.

다음 상황을 가정해 보자. 사내 메신저의 "누가 누구와 친구인가"를 표 하나에 담았는데, 1번이 2번에게 친구 신청을
하고 2번도 1번에게 신청해 `1 → 2`와 `2 → 1`이 둘 다 저장됐다. 그 상태에서 "친구 관계가 모두 몇 개인가"를
`SELECT DISTINCT user_a, user_b`로 세면 같은 관계가 두 번 세어진다. 흔히 결과를 엑셀로 옮겨 두 칸을 눈으로
비교하며 지우거나, 애플리케이션에서 행마다 반대 방향 행이 있는지 한 번씩 다시 조회한다. 행이 1만 개면 조회도
1만 번이다. SQL 안에서 두 번호의 순서를 하나로 맞추면 한 문장으로 끝난다.

## 개념

**방향이 없는 쌍**은 순서를 바꿔도 같은 것이다. 친구, 두 도시 사이 거리, 두 상품을 함께 산 기록이 그렇다.
반면 "팔로우"나 "송금"은 방향이 있어서 `1 → 2`와 `2 → 1`이 다른 사실이다. 이 글은 방향이 없는 경우만 다룬다.

`DISTINCT`는 **모든 칸의 값이 같은 행**만 하나로 합친다. `(1, 2)`와 `(2, 1)`은 칸 값이 다르므로 다른 행으로 남는다.
그래서 비교하기 전에 쌍을 **정규화**(같은 것을 늘 같은 모양으로 바꾸는 일)한다. 방법은 간단하다.
두 값 중 작은 쪽을 앞에, 큰 쪽을 뒤에 둔다.

| 함수 | 뜻 | 예 |
|---|---|---|
| `min(a, b)` | 인자 둘 중 작은 값 (스칼라 함수) | `min(2, 1)` → 1 |
| `max(a, b)` | 인자 둘 중 큰 값 (스칼라 함수) | `max(2, 1)` → 2 |

인자를 두 개 이상 받는 `min`·`max`는 **한 행 안에서** 값을 고르는 스칼라 함수다.
인자 하나를 받아 여러 행을 하나로 줄이는 집계 함수 `MIN(컬럼)`과는 이름만 같다.

## 구조

![저장된 8행이 min·max 정규화로 5개의 키에 모이는 모습](fig/normalize-pairs.svg)

> **출처**: [SQLite — Built-in Scalar SQL Functions: min(X,Y,...)](https://www.sqlite.org/lang_corefunc.html#min_scalar) · [max(X,Y,...)](https://www.sqlite.org/lang_corefunc.html#max_scalar), 행과 개수는 이 글의 실습 [2]·[2-2] 출력

왼쪽이 실제로 저장된 행이고 오른쪽이 정규화한 키다. 반대 방향으로 저장된 행(주황)과 완전히 같은 행(빨강)이
모두 같은 키로 모인다. `DISTINCT user_a, user_b`는 빨강 하나만 걸러 7행을 남기고, 정규화한 뒤의 `DISTINCT`는 5행을 남긴다.

## 동작 원리

**① 정규화는 순서를 하나로 정하는 일이다.** `(a, b)`든 `(b, a)`든 `min`은 같은 값을, `max`도 같은 값을 돌려준다.
그러니 `(min(a,b), max(a,b))`는 방향과 무관하게 한 가지 모양이 된다. 이 모양을 **정규화 키**라 부르겠다.
이 키로 `DISTINCT`, `GROUP BY`, `UNIQUE`를 걸면 방향 없는 관계 단위로 동작한다.

**② 자기 조인은 다른 질문에 답한다.** 표를 자기 자신과 이어 `r.user_a = f.user_b AND r.user_b = f.user_a`로
붙이면 "반대 방향 행이 **함께 있는** 쌍"이 나온다. 정규화는 "관계가 몇 개인가"를 세고, 자기 조인은 "양쪽 모두
신청한 쌍이 어느 것인가"를 찾는다. 이 표에서는 1-2와 2-3이었다.

**③ 정규화 키로 무결성(규칙에 어긋난 데이터가 들어오지 않게 지키는 것)도 걸 수 있다.** SQLite는 컬럼뿐 아니라 **식**(계산한 값)에도 인덱스를 만들 수 있다.
`min(user_a, user_b), max(user_a, user_b)`에 `UNIQUE` 인덱스를 걸면 반대 방향 행이 들어올 때 같은 키가 이미 있어
거부된다. 다른 방법은 `CHECK (user_a < user_b)`로 아예 정규화된 모양만 받는 것이다.

## 실습 예제

전체 소스: [`code/`](code/) · 실행 기록: [`code/output.txt`](code/output.txt)

친구 관계 표 `friend`(8행)를 쓴다. 1-2와 2-3이 반대 방향으로도 들어 있고, 2-3은 같은 방향으로 한 번 더 있다.
`3 → 3`은 자기 자신과의 쌍이다. 컬럼 정의와 행 전체는 `output.txt` 앞부분에 있다.

```text
[2] min·max 로 정규화한 뒤 DISTINCT
>> SELECT DISTINCT min(user_a, user_b) AS lo, max(user_a, user_b) AS hi
>> FROM friend ORDER BY lo, hi
    ('lo', 'hi')
    (1, 2)
    (1, 3)
    (1, 4)
    (2, 3)
    (3, 3)

[2-1] 행 수 비교
>> SELECT (SELECT COUNT(*) FROM friend) AS all_rows,
>> (SELECT COUNT(*) FROM (SELECT DISTINCT user_a, user_b FROM friend)) AS distinct_rows,
>> (SELECT COUNT(*) FROM (SELECT DISTINCT min(user_a, user_b), max(user_a, user_b)
>>                        FROM friend)) AS undirected_pairs
    ('all_rows', 'distinct_rows', 'undirected_pairs')
    (8, 7, 5)

[2-2] 정규화 키마다 몇 행이 들어 있나
>> SELECT min(user_a, user_b) AS lo, max(user_a, user_b) AS hi, COUNT(*) AS n,
>>        group_concat(user_a || '->' || user_b, ', ') AS stored_as
>> FROM friend GROUP BY lo, hi HAVING COUNT(*) > 1 ORDER BY lo, hi
    ('lo', 'hi', 'n', 'stored_as')
    (1, 2, 2, '1->2, 2->1')
    (2, 3, 3, '2->3, 3->2, 2->3')
```

`4 → 1`로 저장된 행이 `(1, 4)`로 바뀐 것을 볼 수 있다. `[2-2]`처럼 `GROUP BY`에 정규화 키를 쓰고
`HAVING COUNT(*) > 1`을 붙이면 중복이 있는 관계와 실제로 어떤 모양으로 저장됐는지가 한 번에 나온다.

사람별 친구 수를 셀 때도 정규화가 필요하다.

```text
[4-1] 사람별 친구 수 — user_a 로만 세기 (틀림)
>> SELECT user_a AS person, COUNT(DISTINCT user_b) AS friends FROM friend GROUP BY user_a ORDER BY 1
    ('person', 'friends')
    (1, 2)
    (2, 2)
    (3, 2)
    (4, 1)

[4-2] 사람별 친구 수 — 정규화한 쌍을 양쪽으로 펼쳐 세기
>> WITH pair AS (
>>     SELECT DISTINCT min(user_a, user_b) AS lo, max(user_a, user_b) AS hi
>>     FROM friend WHERE user_a <> user_b
>> ),
>> side AS (
>>     SELECT lo AS person, hi AS other FROM pair
>>     UNION ALL
>>     SELECT hi, lo FROM pair
>> )
>> SELECT person, COUNT(*) AS friends, group_concat(other, ',') AS who
>> FROM side GROUP BY person ORDER BY person
    ('person', 'friends', 'who')
    (1, 3, '2,3,4')
    (2, 2, '3,1')
    (3, 2, '1,2')
    (4, 1, '1')
```

`user_a` 기준으로만 세면 1번의 친구가 2명으로 나온다. `4 → 1`은 1번이 `user_b` 자리에 있어서 빠졌다.
3번의 2도 맞아 보이지만 내용이 틀렸다. `3 → 2`와 자기 자신 `3 → 3`을 센 값이고, 실제 친구인 1번은 빠져 있다.
`[4-2]`는 자기 자신 쌍을 빼고 정규화한 쌍을 `UNION ALL`로 양쪽 방향으로 펼친 뒤 센다.
`UNION ALL`은 두 결과를 중복 제거 없이 이어 붙이는 연산이다.

중복을 지울 때는 정규화 키마다 한 행만 남긴다. `rowid`는 SQLite가 행마다 붙이는 내부 번호다.

```sql
DELETE FROM friend
WHERE rowid NOT IN (
    SELECT MIN(rowid) FROM friend
    GROUP BY min(user_a, user_b), max(user_a, user_b)
);
```

```text
[5] 정규화 키마다 rowid 가 가장 작은 행만 남기고 지움 — 3행 삭제
```

다시 못 들어오게 막는 두 방법을 같은 입력으로 시험했다.

```text
[6] 다시 못 들어오게 막기
>> CREATE UNIQUE INDEX friend_loose_pair
>>     ON friend_loose (min(user_a, user_b), max(user_a, user_b));
    friend_strict (1,2) 정방향        → 들어감
>> INSERT INTO friend_strict VALUES (2, 1, '2026-12-07')
    friend_strict (2,1) 반대 방향 그대로  → IntegrityError: CHECK constraint failed: user_a < user_b
>> INSERT INTO friend_strict VALUES (3, 3, '2026-12-07')
    friend_strict (3,3) 자기 자신      → IntegrityError: CHECK constraint failed: user_a < user_b
>> INSERT INTO friend_loose VALUES (1, 2, '2026-12-07')
    friend_loose  (1,2) 정방향        → 들어감
>> INSERT INTO friend_loose VALUES (2, 1, '2026-12-07')
    friend_loose  (2,1) 반대 방향 그대로  → IntegrityError: UNIQUE constraint failed: index 'friend_loose_pair'
>> INSERT INTO friend_loose VALUES (3, 3, '2026-12-07')
    friend_loose  (3,3) 자기 자신      → 들어감
```

`friend_strict`는 `PRIMARY KEY (user_a, user_b)`와 `CHECK (user_a < user_b)`를 건 표다. 반대 방향 입력은
정규화 여부와 무관하게 막히므로, 넣는 쪽이 `VALUES (min(?1, ?2), max(?1, ?2), …)`처럼 바꿔서 넣어야 한다.
`friend_loose`는 식 `UNIQUE` 인덱스만 건 표라 원래 방향 그대로 저장하되 같은 관계의 두 번째 입력을 막는다.
두 표는 자기 자신 쌍 `(3,3)`에서 갈렸다. `3 < 3`은 거짓이라 `CHECK`가 막고, 식 인덱스는 처음 들어온 `(3,3)`을 받는다.

## 실무에서 주의할 점

**① 식 인덱스는 질의에 같은 식을 써야 쓰인다.** 인자 순서만 바꿔 봤다.

```text
[7-3] 실행계획 — 식 인덱스가 있는 friend_loose 에서 같은 식으로 찾기
>> EXPLAIN QUERY PLAN SELECT * FROM friend_loose
>> WHERE min(user_a, user_b) = 1 AND max(user_a, user_b) = 2
    QUERY PLAN
    `--SEARCH friend_loose USING INDEX friend_loose_pair (<expr>=? AND <expr>=?)

[7-4] 실행계획 — 인자 순서만 바꿔 min(user_b, user_a) 로 쓰면
>> EXPLAIN QUERY PLAN SELECT * FROM friend_loose
>> WHERE min(user_b, user_a) = 1 AND max(user_b, user_a) = 2
    QUERY PLAN
    `--SCAN friend_loose
```

`min(user_b, user_a)`는 값으로는 같지만 옵티마이저(optimizer, 질의를 어떤 방법으로 실행할지 정하는 부분)는 인덱스의 식과 글자 그대로 같은지를 본다. SQLite 문서도
식 인덱스는 질의의 식이 `CREATE INDEX`에 쓴 것과 똑같을 때만 쓰고, 뜻이 같은 식으로 바꿔 맞춰 보지는 않는다고 적는다
(`x+y` 인덱스를 `y+x`로 찾는 예). 조회 쪽 SQL을 여러 사람이 쓰면
정규화 식을 뷰(이름을 붙여 저장해 둔 질의)나 생성 컬럼(다른 컬럼으로 계산한 값을 갖는 컬럼) 하나로 고정해 두는 편이 안전하다.

**② NULL이 섞이면 정규화가 사람을 지운다.** 한쪽이 비어 있는 행으로 돌렸다.

```text
[8] NULL 이 섞인 행을 min·max 로 정규화
>> INSERT INTO friend_null VALUES (5, NULL), (NULL, 6), (5, 6);
>> SELECT user_a, user_b, min(user_a, user_b) AS lo, max(user_a, user_b) AS hi
>> FROM friend_null
    ('user_a', 'user_b', 'lo', 'hi')
    (5, None, None, None)
    (None, 6, None, None)
    (5, 6, 5, 6)

[8-1] 그 상태로 DISTINCT
>> SELECT DISTINCT min(user_a, user_b) AS lo, max(user_a, user_b) AS hi FROM friend_null
    ('lo', 'hi')
    (None, None)
    (5, 6)
```

SQLite의 스칼라 `min`·`max`는 인자에 NULL이 하나라도 있으면 NULL을 돌려줬다. 문서에는 이 규칙이
`max` 항목에만 적혀 있고 `min` 항목에는 없지만, 실측으로는 둘 다 같았다. `(5, NULL)`과 `(NULL, 6)`은
서로 다른 행인데 둘 다 `(NULL, NULL)`이 되어 하나로 합쳐졌고, 5와 6이라는 번호는 결과에서 사라졌다.
이 정규화를 쓰는 표는 두 컬럼에 `NOT NULL`을 걸어 둔다.

**③ 지울 때 어느 행을 남길지 정한다.** `[5]`는 2-3 쌍에서 `2026-03-01` 행을 남기고 `3 → 2`(`2026-03-02`)를 지웠다.
방향만 다른 행이라도 다른 칸 값은 다를 수 있다. `MIN(rowid)`는 "먼저 들어온 행"이라는 규칙일 뿐이므로,
가장 이른 `since`를 남겨야 한다면 그 기준으로 고르는 질의를 따로 쓴다.

**④ 자기 자신 쌍을 받을지 먼저 정한다.** `CHECK (user_a < user_b)`는 자기 자신 쌍을 막고 식 인덱스는 받는다.
친구 관계라면 막는 쪽이 맞고, "같은 상품을 두 개 산 기록"처럼 자기 자신이 뜻을 가지면 `<=`로 바꾼다.

## 정리

- `DISTINCT`는 칸 값이 모두 같은 행만 합친다. `(1,2)`와 `(2,1)`을 합치려면 `min`·`max`로 정규화한 뒤 비교한다.
- 정규화 키는 `DISTINCT`·`GROUP BY`·`DELETE`·`UNIQUE` 어디에나 같은 식으로 쓴다. 이 표에서 8행이 5쌍이 됐다.
- 막는 방법은 `CHECK (a < b)`와 식 `UNIQUE` 인덱스 두 가지다. 자기 자신 쌍에서 결과가 갈린다.
- 식 인덱스는 인자 순서까지 같은 식에만 쓰인다. NULL이 섞이면 정규화가 번호를 지우므로 `NOT NULL`을 건다.

## 참고 자료

- [SQLite — Built-in Scalar SQL Functions: min(X,Y,...)](https://www.sqlite.org/lang_corefunc.html#min_scalar) — 인자 여러 개를 받는 스칼라 `min`
- [SQLite — Built-in Scalar SQL Functions: max(X,Y,...)](https://www.sqlite.org/lang_corefunc.html#max_scalar) — 인자 여러 개를 받는 스칼라 `max`, 인자에 NULL이 있으면 NULL
- [SQLite — Indexes On Expressions](https://www.sqlite.org/expridx.html) — 식 인덱스를 만드는 법과, 질의의 식이 인덱스 정의와 같아야 쓰인다는 사용 조건
- [SQLite — CREATE TABLE: CHECK constraints](https://www.sqlite.org/lang_createtable.html#ckconst) — `CHECK` 제약이 거짓이면 입력을 거부하는 규칙
- [SQLite — Rowid Tables](https://www.sqlite.org/rowidtable.html) — `rowid`가 무엇인지
- 같은 저장소: [스칼라 max와 집계 MAX](../2026-11-07-scalar-max-vs-aggregate-max/index.md), [중복 행 찾아 지우기](../2026-10-13-sql-find-delete-duplicate-rows/index.md), [자기 조인으로 한 표 안의 행 비교](../2026-11-03-self-join-compare-rows-in-one-table/index.md), [식 인덱스](../2026-10-15-expression-index-function-on-column/index.md)
