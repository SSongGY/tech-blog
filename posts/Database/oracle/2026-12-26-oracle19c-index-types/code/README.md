# 예제 코드 — Oracle 19c 인덱스 종류

`index_types.sql` 하나가 인덱스 종류별로 인덱스를 만들고, 사전 뷰에 어떻게 기록되는지와
조건에 따라 실행계획이 어떻게 달라지는지 확인한다.

| 묶음 | 확인하는 것 |
|---|---|
| [0] | 예제 데이터 — 회원 100,000행 |
| [1] | UNIQUE — 제약이 만든 인덱스, 같은 컬럼 목록 중복, 중복 키, NULL |
| [2] | 함수 기반 — `UPPER(email)`, `SYSDATE`, `DETERMINISTIC`, 함수를 다시 만든 뒤의 상태 |
| [3] | 비트맵 — B-Tree 와의 크기 비교, 두 비트맵을 겹쳐 쓰는 계획, 막히는 조합 |
| [4] | 리버스 키 — 등치 조건과 범위 조건의 계획 |
| [5] | 내림차순 키 — 사전 뷰에 기록되는 모양과 정렬 없는 계획 |
| [6] | `INVISIBLE` |

수행 기록은 `output.txt` 에 있다.

## 요구 사항

- Oracle Database 19c Enterprise Edition 인스턴스와 `sqlplus` (비트맵 인덱스는 Enterprise Edition 기능이다)
- 표·인덱스·함수를 만들고 지울 수 있는 계정

**빈 스키마에서 돌린다.** 만든 객체는 마지막 정리 블록이 전부 지우고, `TAB_LEFT` 가 0 이면
정리까지 끝난 것이다.

## 실행

```bash
sqlplus <사용자>/<비밀번호>@<접속문자열> @index_types.sql
```

## 일부러 일으킨 오류

`WHENEVER SQLERROR CONTINUE` 를 걸어 두었다. 1-B, 1-C, 1-D 의 마지막 `INSERT`, 2-C, 2-D 의
`CREATE INDEX`, 2-I 의 `INSERT`, 3-D 의 세 문장은 의도한 실패다.

## 바꿔 볼 값

- 3-A 의 `grade` 대신 `joined_at`(값 1,000가지)으로 바꾸면 비트맵과 B-Tree 의 크기 차이가 어떻게 줄어드는지 볼 수 있다
- 4-B 의 범위를 `BETWEEN 500 AND 500` 으로 좁혀도 계획이 그대로인지 확인해 볼 수 있다
