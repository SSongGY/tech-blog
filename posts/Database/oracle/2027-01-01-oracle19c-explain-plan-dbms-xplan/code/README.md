# 예제 코드 — Oracle 19c 실행계획 보기

`explain_plan.sql` 하나가 계획을 보는 세 경로(`EXPLAIN PLAN` + `DBMS_XPLAN.DISPLAY`,
`DBMS_XPLAN.DISPLAY_CURSOR`, SQL\*Plus `AUTOTRACE`)를 차례로 돌린다.

| 묶음 | 확인하는 것 |
|---|---|
| [0] | 예제 데이터 20,000행, 이 계정의 권한과 롤 |
| [1] | `EXPLAIN PLAN` — `PLAN_TABLE`, `STATEMENT_ID`, 형식, 수행 여부, `ROLLBACK`, 바인드 변수, 예측 행 수 |
| [2] | `DISPLAY_CURSOR` — 필요한 뷰를 읽을 수 없는 계정에서 나오는 것 |
| [3] | `AUTOTRACE` — 계획만, 수행 후 계획, 통계, DML |

수행 기록은 `output.txt` 에 있다.

## 요구 사항

- Oracle Database 19c 인스턴스와 `sqlplus`
- 표와 인덱스를 만들고 지울 수 있는 계정

**빈 스키마에서 돌린다.** 만든 표는 마지막 정리 블록이 지우고, `TAB_LEFT` 가 0 이면
정리까지 끝난 것이다.

## 실행

```bash
sqlplus <사용자>/<비밀번호>@<접속문자열> @explain_plan.sql
```

## 일부러 일으킨 오류

`WHENEVER SQLERROR CONTINUE` 를 걸어 두었다. [1-D] 의 없는 형식 이름, [1-F] 의 `ROLLBACK` 뒤 조회,
[2] 와 [3-C] 의 권한 오류는 의도한 것이다. `V$` 뷰를 읽을 수 있는 계정으로 돌리면 [2] 와 [3-C] 는
오류 대신 계획과 통계가 나온다.

## 바꿔 볼 값

- [0] 의 `method_opt` 를 `'FOR ALL COLUMNS SIZE AUTO'` 로 바꾸고 `status` 조건으로 한 번 조회한 뒤
  통계를 다시 모으면 [1-H] 의 예측 행 수가 달라지는지 볼 수 있다
- [1-G] 의 조건을 `emp_name = :v_dept` 로 바꾸면 조건식에 변환 함수가 붙는 자리가 달라진다
