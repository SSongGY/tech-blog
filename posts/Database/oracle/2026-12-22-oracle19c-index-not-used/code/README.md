# 예제 코드 — Oracle 19c 인덱스를 못 타는 조건들

`index_probe.sql` 하나가 20만 행짜리 표를 만들고, WHERE 절 표현만 바꿔 가며
11개 케이스의 실행계획과 시간을 잰다. SQLite 로 쓴 같은 주제의 글과 **같은 순서·
같은 조건**이라 두 글의 표를 나란히 놓고 볼 수 있다.

수행 기록은 `output.txt` 에 있다.

## 요구 사항

- Oracle Database 19c 인스턴스와 `sqlplus` 클라이언트
- 표·인덱스를 만들고 지울 수 있는 계정, 그리고 `DBMS_STATS` 실행 권한

**빈 스키마에서 돌린다.** 만드는 이름은 표 `app_user` 와 인덱스 네 개
(`ix_app_user_email`, `ix_app_user_status_created_at`, `ix_app_user_region_code`,
`ix_app_user_email_lower`)뿐이고, 마지막 정리 블록이 전부 지운다.

## 실행

```bash
sqlplus <사용자>/<비밀번호>@<접속문자열> @index_probe.sql
```

마지막 두 카운트가 `0`이면 정리까지 끝난 것이다.

```text
  TAB_LEFT
----------
	 0

  IDX_LEFT
----------
	 0
```

## 돌릴 때 걸린 것 두 가지

**한글 라벨이 물음표로 깨진다.** 클라이언트 쪽 `NLS_LANG` 이 한글을 담지 못하는
문자집합이면 `DBMS_OUTPUT` 의 한글이 전부 `?` 로 나온다. 컨테이너에서 돌릴 때는
환경변수로 준다.

```bash
podman exec -e NLS_LANG=AMERICAN_AMERICA.AL32UTF8 <컨테이너> \
    bash -lc "sqlplus -S /nolog @/tmp/run.sql"
```

**`PROMPT` 줄 끝에 `-` 를 두지 않는다.** SQL\*Plus 는 줄 끝의 `-` 를 **줄 연결
문자**로 읽는다. 구분선으로 `PROMPT --- 제목 ---` 을 쓰면 바로 다음 줄의
`EXPLAIN PLAN` 까지 그 `PROMPT` 의 일부로 삼켜서, 계획이 한 건도 안 잡히고
`Error: cannot fetch last explain plan from PLAN_TABLE` 만 나온다.

## 측정 방식

- 케이스마다 **5회 돌린 최솟값**이다. 커서를 열어 마지막 행까지 페치하므로
  결과를 실제로 다 읽는 시간이 들어간다.
- 시간은 `SYSTIMESTAMP` 차이로 재고 `EXTRACT(SECOND ...)` 로 ms 를 뽑는다.
  1분을 넘는 질의에는 쓸 수 없는 방식이지만, 여기 케이스는 전부 1초 미만이다.
- 조건에 **바인드 변수가 아니라 리터럴**을 썼다. `EXPLAIN PLAN` 이 값을 보고
  판단하게 하려는 것이다. 바인드 변수를 쓰면 첫 실행의 값에 따라 계획이
  달라질 수 있다(bind peeking).
- `DBMS_STATS.GATHER_TABLE_STATS` 로 통계를 모은 뒤에 잰다. 통계가 없으면
  동적 샘플링으로 돌아가 계획이 흔들린다.
