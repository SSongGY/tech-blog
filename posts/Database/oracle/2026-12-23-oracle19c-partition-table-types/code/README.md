# 예제 코드 — Oracle 19c 파티션 테이블

`partition_types.sql` 하나가 파티션 종류별로 표를 만들고, 행이 어느 파티션으로 가는지와
조건에 따라 읽는 파티션이 어떻게 달라지는지 확인한다.

| 묶음 | 확인하는 것 |
|---|---|
| [1] | RANGE — 경계 밖 값과 NULL, `MAXVALUE`, `SPLIT`, 키를 바꾸는 `UPDATE` |
| [2] | 프루닝 — 키에 `TO_CHAR`·`TRUNC` 를 씌울 때와 `TIMESTAMP` 와 비교할 때 |
| [3] | INTERVAL — 자동으로 생기는 파티션과 NULL |
| [4] | LIST — `DEFAULT`, 키 컬럼 두 개, `AUTOMATIC` |
| [5] | HASH — 파티션 개수별 행 수, 등치와 범위 조건 |
| [6] | 복합 — RANGE 아래 LIST |
| [7] | `DROP PARTITION` 뒤 글로벌 인덱스의 상태 |

수행 기록은 `output.txt` 에 있다.

## 요구 사항

- Oracle Database 19c Enterprise Edition 인스턴스와 `sqlplus`
- 표를 만들고 지울 수 있는 계정

**빈 스키마에서 돌린다.** 만든 표는 마지막 정리 블록이 전부 지우고, `TAB_LEFT` 가 0 이면
정리까지 끝난 것이다.

## 실행

```bash
sqlplus <사용자>/<비밀번호>@<접속문자열> @partition_types.sql
```

## 일부러 일으킨 오류

`WHENEVER SQLERROR CONTINUE` 를 걸어 두었다. 1-A, 1-C 의 첫 문장, 1-D 의 첫 `UPDATE`,
3-A, 4 의 앞부분 `INSERT` 두 건, 7-A 의 마지막 `INSERT` 는 의도한 실패다.

## 바꿔 볼 값

- `member_hash5` 의 파티션 개수를 6·7·16 으로 바꾸면 어느 칸이 쪼개지는지 볼 수 있다
- 7-A 의 `DROP PARTITION` 에 `UPDATE INDEXES` 를 붙이면 7-B 와 같은 결과가 된다
