# 예제 코드 — Oracle 19c 분석 함수의 윈도우 절

`window_probe.sql` 하나가 **일자에 구멍이 있는** 매출 표와 **정렬 키에 같은 값이 여럿인**
표를 만들고, `ROWS` 와 `RANGE` 가 어디서 갈리는지 확인한다.

| 묶음 | 확인하는 것 |
|---|---|
| [1] | 윈도우 절을 생략하면 무엇이 기본값이 되는가 |
| [2] | 구멍이 있을 때 `ROWS 2 PRECEDING` 과 `RANGE 2 PRECEDING` |
| [3] | 같은 값이 여럿일 때 `RANGE` 가 묶는 범위, `ROW_NUMBER`·`RANK`·`DENSE_RANK` |
| [4] | `LAST_VALUE` 가 마지막 값을 안 돌려주는 이유 |
| [5] | `RANGE` 에 숫자 경계를 주면서 정렬 키를 둘로 하면 |
| [6] | 실행계획에 찍히는 `WINDOW` 연산 |

수행 기록은 `output.txt` 에 있다.

## 요구 사항

- Oracle Database 19c 인스턴스와 `sqlplus`
- 표를 만들고 지울 수 있는 계정

**빈 스키마에서 돌린다.** 만드는 것은 표 `daily_sale`·`tie_sale` 둘뿐이고,
마지막 정리 블록이 지운다.

## 실행

```bash
sqlplus <사용자>/<비밀번호>@<접속문자열> @window_probe.sql
```

이 저장소에서는 `scripts/blog.py run-example` 이 원격 인스턴스로 보내 돌린다.

```bash
python scripts/blog.py run-example posts/Database/oracle/2026-12-22-oracle19c-window-clause/
```

## 일부러 일으킨 오류

`WHENEVER SQLERROR CONTINUE` 를 걸어 두었다. (5-1)은 **의도한 실패**다 —
`RANGE` 에 숫자 경계를 주면서 `ORDER BY` 를 두 개로 두었다. 바로 아래 (5-2)가
같은 질의를 `ROWS` 로 바꾼 것이라 둘을 나란히 보면 차이가 드러난다.

## 데이터를 이렇게 만든 이유

- `daily_sale` 의 3·6·7 일을 비워 두었다. **구멍이 없으면 `ROWS` 와 `RANGE` 가
  같은 값을 내므로** 둘을 구분할 수 없다.
- `tie_sale` 의 등급 2 를 세 행으로 두었다. `RANGE` 는 정렬 키가 같은 행을 한 덩어리로
  보기 때문에, 같은 값이 없으면 역시 차이가 안 보인다.
