# 예제 코드 — Oracle 19c 계층 질의

`hierarchy_probe.sql` 하나가 조직도 한 그루와 고리를 이룬 표를 만들고, `CONNECT BY`의
동작을 여섯 묶음으로 확인한다.

| 묶음 | 확인하는 것 |
|---|---|
| [1] | `LEVEL`·`CONNECT_BY_ROOT`·`CONNECT_BY_ISLEAF`·`SYS_CONNECT_BY_PATH`·`ORDER SIBLINGS BY` |
| [2] | 같은 조건을 `WHERE` 에 둘 때와 `CONNECT BY` 에 둘 때 |
| [3] | `PRIOR` 가 0개·2개일 때 |
| [4] | 순환 참조 — `NOCYCLE`, `CONNECT_BY_ISCYCLE`, 깊이 제한의 자리 |
| [5] | 재귀 `WITH` 로 같은 일을 했을 때 |
| [6] | 실행계획 |

수행 기록은 `output.txt` 에 있다.

## 요구 사항

- Oracle Database 19c 인스턴스와 `sqlplus`
- 표를 만들고 지울 수 있는 계정

**빈 스키마에서 돌린다.** 만드는 것은 표 `org_member`·`cyc_member` 둘뿐이고,
마지막 정리 블록이 지운다.

## 실행

```bash
sqlplus <사용자>/<비밀번호>@<접속문자열> @hierarchy_probe.sql
```

이 저장소에서는 `scripts/blog.py run-example` 이 원격 인스턴스로 보내 돌린다.
접속 지점은 `.local/oracle.json` 에 있고 저장소에 올라가지 않는다.

```bash
python scripts/blog.py run-example posts/Database/oracle/2026-12-22-oracle19c-connect-by-hierarchy/
```

## 일부러 일으킨 오류

`WHENEVER SQLERROR CONTINUE` 를 걸어 두었다. 아래는 **의도한 실패**이므로 기록에
오류 코드가 있어도 정상이다.

| 자리 | 무엇을 하면 | 기대 |
|---|---|---|
| (4-1) | 고리를 이룬 표를 `NOCYCLE` 없이 내려간다 | 순환 탐지 오류 |
| (4-3) | `NOCYCLE` 없이 `CONNECT_BY_ISCYCLE` 만 쓴다 | 오류 |
| (4-5) | 깊이 제한을 `WHERE` 절에 둔다 | 순환 탐지 오류 |

(3-1)·(3-2)는 오류가 날지 아닐지를 확인하는 자리다. 어느 쪽이든 그대로 기록한다.
