# 예제 코드 — Oracle 19c MERGE 문

`merge_probe.sql` 하나가 재고 표와 들어오는 자료 표를 만들고, `MERGE` 의 각 절이
어느 행을 어떻게 다루는지 확인한다.

| 묶음 | 확인하는 것 |
|---|---|
| [1] | 기본형 — 맞으면 갱신, 안 맞으면 넣기 |
| [2] | `WHEN MATCHED` 만, `WHEN NOT MATCHED` 만 써도 되는가 |
| [3] | `UPDATE` 에 `WHERE` 를 달면 걸러진 행은 어떻게 되는가 |
| [4] | `DELETE` 가 보는 행 — `UPDATE` 의 `WHERE` 에 걸러진 행도 보는가 |
| [5] | 같은 대상 행을 두 번 맞히면, `ON` 절의 컬럼을 바꾸려 하면 |
| [6] | 타깃에만 있는 행 |
| [7] | 실행계획 |

**묶음마다 `ROLLBACK` 으로 되돌린다.** 그래야 다음 묶음이 같은 출발점에서 시작한다.

수행 기록은 `output.txt` 에 있다.

## 요구 사항

- Oracle Database 19c 인스턴스와 `sqlplus`
- 표를 만들고 지울 수 있는 계정

**빈 스키마에서 돌린다.** 만드는 것은 표 `stock_item`·`stock_feed` 둘뿐이고,
마지막 정리 블록이 지운다.

## 실행

```bash
sqlplus <사용자>/<비밀번호>@<접속문자열> @merge_probe.sql
```

이 저장소에서는 `scripts/blog.py run-example` 이 원격 인스턴스로 보내 돌린다.

```bash
python scripts/blog.py run-example posts/Database/oracle/2026-12-22-oracle19c-merge-upsert/
```

## 일부러 일으킨 오류

`WHENEVER SQLERROR CONTINUE` 를 걸어 두었다. 아래는 **의도한 실패**다.

| 자리 | 무엇을 하면 | 기대 |
|---|---|---|
| (5-1) | 들어오는 자료에 같은 `item_id` 를 두 행 두고 갱신한다 | 대상 행이 중복으로 맞아 오류 |
| (5-2) | `ON` 절에 쓴 `item_id` 를 `UPDATE SET` 으로 바꾼다 | 오류 |

## 데이터를 이렇게 만든 이유

들어오는 자료의 3번 수량을 **0** 으로 두었다. `DELETE WHERE` 가 **갱신된 뒤의 값**을
보는지 확인하려는 것이다. 또 3번은 수량이 30에서 0으로 **줄어드는** 행이라,
`UPDATE ... WHERE s.qty > t.qty` 를 달면 걸러진다. 이 둘을 겹쳐 두면 (4-2)에서
"걸러진 행도 `DELETE` 판정을 받는가"를 한 질의로 볼 수 있다.

타깃의 1번은 들어오는 자료에 **없다.** `MERGE` 가 타깃에만 있는 행을 다루지 못한다는
것을 [6]에서 보기 위한 자리다.
