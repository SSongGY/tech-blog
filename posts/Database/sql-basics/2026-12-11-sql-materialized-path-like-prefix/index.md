---
title: "분류 트리를 경로 문자열로 저장하기 — LIKE로 하위 분류를 찾을 때 색인을 타는 조건"
date: 2026-12-11
categories: [Database]
subcategory: sql-basics
track: basics
tags: [sql, hierarchy, like, index]
description: "SQLite 3.49.1로 분류 트리를 '/1/2/5/' 같은 경로 문자열로 저장해 하위 전체를 골랐다. LIKE 접두사는 기본 설정에서 색인을 못 타 재귀 CTE와 VDBE 명령 수가 거의 같았고(17,195 대 17,191), GLOB·범위 조건·NOCASE 색인을 쓰면 5분의 1 아래로 줄었다."
difficulty: 중급
environment: ["SQLite 3.49.1", "Python 3.13.5"]
verification: executed
verified: true
topic_id: db-149
---

## 들어가며

이번 글에서는 트리 모양의 분류를 `/1/2/5/` 같은 경로 문자열로 저장해 두고, 하위 분류를 한 번에 찾는 방법을 다룬다.

다음 상황을 가정해 보자. 쇼핑몰 상품 분류를 표에 넣으면서 `parent_id`(부모 id) 컬럼 하나를 두었는데,
"컴퓨터 아래에 있는 분류를 전부 보여 달라"는 요청이 온다. 대부분은 재귀 CTE(`WITH RECURSIVE`, 앞에서 찾은 행으로
다음 행을 이어 찾는 문법)를 쓰거나, 애플리케이션에서
자식을 조회하고 다시 그 자식의 자식을 조회하는 반복문을 짠다. 깊이가 다섯 단계면 질의도 다섯 번 이상 나가고,
노드(트리를 이루는 항목 하나)가 수백 개면 부모마다 색인을 한 번씩 찾는다. 경로를 문자열로 함께 저장해 두면 같은 결과를 색인의
연속 구간 하나로 읽을 수 있다.

## 개념

**경로 열거**(path enumeration, materialized path)는 각 행에 뿌리부터 자기까지의 id를 구분자로 이은 문자열을
저장하는 방식이다. 컴퓨터(2) 아래 주변기기(5)의 경로는 `/1/2/5/`다.

| 방식 | 저장하는 것 | 하위 전체 조회 | 서브트리 이동 |
|---|---|---|---|
| 부모 id | `parent_id` | 재귀 CTE로 한 단계씩 | `parent_id` 한 행만 고친다 |
| 경로 열거 | `parent_id` + `path` | `path LIKE '/1/2/%'` 한 번 | 옮긴 노드와 그 아래 경로를 모두 고친다 |

**접두사**(prefix)는 문자열의 앞부분이다. 하위 노드의 경로는 모두 조상의 경로로 시작하므로, "컴퓨터 아래 전부"는
"경로가 `/1/2/`로 시작하는 행 전부"와 같은 말이 된다. 실습 [1]에서 재귀 CTE와 `LIKE '/1/2/%'`가 같은
id 목록(2, 3, 4, 5, 6, 7)을 냈다.

## 구조

![정렬된 path 색인에서 /1/2/ 아래가 연속 구간이 되는 모습](fig/path-index-range.svg)

> **출처**: [SQLite Query Optimizer Overview §5 The LIKE Optimization](https://www.sqlite.org/optoverview.html#the_like_optimization) (접두사를 범위 조건 두 개로 바꾸는 규칙), 경로 값은 이 글의 실습 [1]·[2-2] 출력

색인은 값을 정렬해 둔다. 같은 접두사로 시작하는 문자열은 정렬하면 붙어 있으므로, 하위 전체는 색인 안의
**연속된 한 구간**이다. 그림 왼쪽에서 `/1/2/`부터 `/1/2/5/7/`까지 6행이 이어져 있다.

## 동작 원리

SQLite 문서는 `LIKE`·`GLOB`의 앞부분이 와일드카드(wildcard, `%`나 `*`처럼 아무 글자에나 맞는 기호)가 아닌 문자열이면 이것을 범위 조건 두 개로 바꿀 수 있다고
적는다. 접두사 `x`에 대해, 길이가 같으면서 `x`보다 큰 가장 작은 문자열 `y`를 만들어 `path >= x AND path < y`를
더한다. `/1/2/`의 마지막 글자 `/`(0x2F)를 다음 글자 `0`(0x30)으로 올린 `/1/20`이 상한이다. 이 범위가 색인을
타면 계획에 `SEARCH ... (path>? AND path<?)`가 찍힌다.

다만 조건이 있다. 문서가 드는 조건 중 이 글에서 갈린 것은 **대조 순서**(collation, 문자열을 비교·정렬하는 규칙)다.

- `GLOB`은 늘 대소문자를 가리므로 색인이 `BINARY`(바이트 그대로 비교)여야 한다.
- `LIKE`는 기본으로 ASCII 대소문자를 가리지 않는다. 그래서 색인이 `NOCASE`여야 하고,
  `PRAGMA case_sensitive_like = ON`을 켰을 때만 `BINARY` 색인을 쓴다.

## 실습 예제

전체 소스: [`code/`](code/) · 실행 기록: [`code/output.txt`](code/output.txt)

`category` 표(14행)에 `parent_id`와 `path`를 같이 둔다. 실행계획과 명령 수는 5갈래로 깊이 6까지 만든
`big_category`(3,906행)에서 본다. `path`에는 `UNIQUE` 제약이 있어 `BINARY` 색인이 자동으로 생긴다.

먼저 구분자의 역할이다. 구분자 없이 `1`, `1/2`, `10`처럼 저장하고 `'1%'`로 찾으면 도서(10) 쪽까지 잡혔다.

```text
[2] 구분자 없이 저장한 경로에서 전자제품(1) 아래를 '1%' 로 찾으면
>> SELECT category_id, path FROM category_no_slash WHERE path LIKE '1%' ORDER BY category_id
    ('category_id', 'path')
    (1, '1')
    (2, '1/2')
    (3, '1/2/3')
    (4, '1/2/4')
    (5, '1/2/5')
    (6, '1/2/5/6')
    (7, '1/2/5/7')
    (8, '1/8')
    (9, '1/8/9')
    (10, '10')
    (11, '10/11')
    (12, '10/11/12')
    (13, '10/13')
    (14, '14')
```

`'1/%'`로 바꾸면 10번 쪽은 빠지지만 자기 자신(1)도 빠졌다([2-1]). 경로 앞뒤에 `/`를 두고 `'/1/%'`로 찾으면
자기 자신을 포함한 9행만 나왔다([2-2]).

다음은 실행계획이다(`EXPLAIN QUERY PLAN`의 `detail`을 CLI와 같은 트리로 찍었다).

```text
[4] LIKE — 기본 설정, path 의 UNIQUE 색인(BINARY)만 있을 때
>> CREATE INDEX idx_big_parent ON big_category(parent_id)
>> INSERT INTO big_category VALUES (1, NULL, '/1/')
>> INSERT INTO big_category VALUES (2, 1, '/1/2/')
    SELECT category_id FROM big_category WHERE path LIKE '/1/2/%'
    QUERY PLAN
    `--SCAN big_category USING COVERING INDEX sqlite_autoindex_big_category_1
[4-1] GLOB — 같은 BINARY 색인
    SELECT category_id FROM big_category WHERE path GLOB '/1/2/*'
    QUERY PLAN
    `--SEARCH big_category USING COVERING INDEX sqlite_autoindex_big_category_1 (path>? AND path<?)
[4-3] PRAGMA case_sensitive_like = ON 뒤의 LIKE
    `--SEARCH big_category USING COVERING INDEX sqlite_autoindex_big_category_1 (path>? AND path<?)
[4-4] path COLLATE NOCASE 색인을 더 만든 뒤의 LIKE
>> PRAGMA case_sensitive_like = OFF
>> CREATE INDEX idx_big_path_nocase ON big_category(path COLLATE NOCASE)
    `--SEARCH big_category USING COVERING INDEX idx_big_path_nocase (path>? AND path<?)
```

`LIKE`는 기본 설정에서 색인을 처음부터 끝까지 훑었다(`SCAN`). 범위 조건을 직접 쓴 [4-2]와 바인딩 변수(질의에 `?` 자리만 두고 값은 실행할 때 넣는 방식)로
패턴을 넘긴 [4-5]도 `SEARCH`였다. 실제 일의 양은 VDBE(SQLite가 질의를 실행하는 가상 기계) 명령 수로 셌다.

```text
[5] 큰 트리(3,906개)에서 노드 2 아래 전체 — 행 수와 VDBE 명령 수
    LIKE (NOCASE 색인 없음, SCAN) :   781행   17,195
>> CREATE INDEX idx_big_path_nocase ON big_category(path COLLATE NOCASE)
    LIKE (NOCASE 색인)             :   781행    3,923
    GLOB                           :   781행    3,141
    범위 조건                      :   781행    3,141
    재귀 CTE (parent_id 색인)      :   781행   17,191
```

예상과 달랐던 것은 두 가지다. 재귀 CTE는 `parent_id` 색인을 쓰는데도 전체를 훑는 `LIKE`와 명령 수가 거의 같았다.
노드 781개마다 자식을 찾는 색인 탐색을 한 번씩 하기 때문이다. 또 문서는 끝에 `%` 하나만 있는 패턴이면 원래
`LIKE` 검사를 끈다고 적는데, `NOCASE` 색인을 탄 `LIKE`가 `GLOB`보다 782개 더 돌았다. 행마다 하나꼴이다.
무엇이 더 돌았는지까지는 확인하지 않았다.

## 실무에서 주의할 점

**① 경로 앞뒤에 구분자를 둔다.** 구분자가 없으면 `1`로 시작하는 `10`, `14`까지 하위로 잡힌다([2]).
`/1/` 형태로 저장하면 접두사 하나로 자기 자신과 하위가 함께 나온다.

**② `LIKE`가 색인을 타는지 계획으로 확인한다.** 기본 설정의 `LIKE`는 `BINARY` 색인을 못 쓴다. `NOCASE` 색인을
따로 만들거나, `GLOB '/1/2/*'`이나 범위 조건을 직접 쓴다. `PRAGMA case_sensitive_like`는 문서가 **사용 중단**
(deprecated)으로 표시했고, 색인·CHECK 제약에 `LIKE`를 쓴 DB를 손상된 것처럼 보이게 할 수 있다고 경고한다.
이 글에서는 계획 비교용으로만 켰다.

**③ 서브트리(subtree, 한 노드와 그 아래 전부)를 옮기면 경로를 전부 고친다.** 주변기기(5)를 휴대폰(8) 아래로 옮기자 `parent_id`는 한 행만
바뀌었지만 경로는 5·6·7 세 행을 고쳐야 했다([6]). 노드가 자주 옮겨지는 트리라면 이 비용을 먼저 따진다.
`parent_id` 갱신과 경로 갱신은 한 트랜잭션에 넣어 어긋나지 않게 한다.

**④ id에 와일드카드 글자가 들어가지 않게 한다.** 경로에 id 대신 이름을 쓰면 `_`·`%`가 섞일 수 있고,
`LIKE`는 이 글자를 패턴으로 읽는다. 숫자 id를 쓰거나 `ESCAPE` 절을 붙인다.

## 정리

- 경로 열거는 각 행에 뿌리부터의 id를 이은 문자열을 저장하고, 하위 전체를 접두사 하나로 고른다.
- 정렬된 색인에서 같은 접두사의 값은 연속 구간이라, 범위 조건으로 바뀌면 한 구간만 읽는다.
- SQLite 3.49.1 기본 설정의 `LIKE`는 `BINARY` 색인을 못 타서 재귀 CTE와 일의 양이 거의 같았다.
- `GLOB`·범위 조건·`NOCASE` 색인을 쓰면 VDBE 명령 수가 5분의 1 아래로 줄었다.
- 대신 서브트리를 옮길 때마다 하위 경로를 모두 고쳐야 한다.

## 참고 자료

- [SQLite Query Optimizer Overview §5 The LIKE Optimization](https://www.sqlite.org/optoverview.html#the_like_optimization) — 접두사를 범위 조건으로 바꾸는 규칙, `GLOB`은 `BINARY`·`LIKE`는 `NOCASE` 색인 조건, 바인딩 변수 허용
- [SQLite — PRAGMA case_sensitive_like](https://www.sqlite.org/pragma.html#pragma_case_sensitive_like) — 사용 중단 표시와 경고
- [SQLite — The WITH Clause: Recursive Common Table Expressions](https://www.sqlite.org/lang_with.html#recursive_common_table_expressions) — 재귀 CTE의 동작
- 같은 저장소: [재귀 CTE로 계층 펼치기](../2026-10-07-recursive-cte-hierarchy/index.md), [자기 참조 외래 키](../2026-10-22-self-referencing-foreign-key/index.md), [LIKE 와일드카드와 ESCAPE](../2026-10-06-sql-like-wildcard-escape/index.md), [EXPLAIN QUERY PLAN 읽기](../2026-10-08-explain-query-plan-reading/index.md)
