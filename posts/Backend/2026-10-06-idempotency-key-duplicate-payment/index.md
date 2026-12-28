---
title: "멱등키(Idempotency Key)로 중복 결제를 막는 설계"
date: 2026-10-06
categories: [Backend]
track: general
tags: [idempotency, retry, api, payment, sqlite]
description: "결제 API 서버 구현 세 가지를 재시도·같은 키 다른 금액·처리 중 중복 요청·결제 후 서버 사망 네 상황에 넣고 실제 승인 건수를 셌다. 키를 조회한 뒤 결제하는 구현은 재시도는 막았지만 처리 중 중복 요청과 서버 사망에서 두 번 결제했다. 키를 먼저 선점하는 구현도 결제사가 키를 무시하면 서버 사망 뒤 두 번 결제했다."
difficulty: 중급
environment: ["Python 3.13.5", "SQLite 3.49.1", "Windows 11"]
verification: executed
verified: true
topic_id: be-002
---

## 들어가며

이번 글에서는 같은 결제 요청이 여러 번 들어와도 결제는 한 번만 일어나게 만드는 멱등키 설계를 다룬다.

다음 상황을 가정해 보자. 주문 화면의 결제 버튼을 누르고 응답을 기다리는데, 모바일 네트워크가 잠깐 끊겨 앱이 "시간 초과"를 띄운다.
사용자는 버튼을 한 번 더 누르고, 앱의 재시도 로직도 같은 요청을 다시 보낸다. 서버 쪽에서 첫 요청은 이미
결제사 승인까지 끝났으므로, 이 주문은 두 번 결제된다. 흔히 하는 대응은 "같은 주문 번호로 결제가 있으면 막는다"인데,
조회와 결제 사이에 두 번째 요청이 끼어들면 둘 다 조회에서 아무것도 못 보고 결제한다. 이 글의 예제에서 그 구현은
네 상황 가운데 두 상황에서 승인을 2건 냈다.

## 개념

**멱등**(idempotent)은 같은 요청을 여러 번 보내도 서버에 남는 효과가 한 번 보낸 것과 같다는 성질이다.
HTTP 표준은 PUT·DELETE와 안전한 메서드(GET 등)를 멱등 메서드로 정하고, POST는 그 목록에 넣지 않는다(RFC 9110). 결제 생성은 POST다.

**멱등키**는 POST를 멱등하게 만들려고 클라이언트가 요청마다 붙이는 유일한 값이다. 서버는 그 키로 들어온
첫 요청의 결과를 저장해 두고, 같은 키가 다시 오면 처리하지 않고 저장한 결과를 돌려준다. IETF는 이를 `Idempotency-Key`
요청 헤더로 표준화하는 초안을 냈고(2025-10 개정 07판, 현재 만료 상태), Stripe 같은 결제 API가 같은 방식을 쓴다.

초안이 정한 오류 응답은 세 가지다.

| 상황 | 응답 |
|---|---|
| 키가 필요한 요청에 키가 없다 | 400 |
| 같은 키가 **다른 본문**으로 다시 왔다 | 422 |
| 같은 키의 첫 요청이 **아직 처리 중**이다 | 409 |

## 구조

![키를 먼저 선점하고, 충돌하면 저장된 행의 지문·상태·선점 시각으로 422·재생·409·넘겨받기를 가른다](fig/claim-first-flow.svg)

> **출처**: 오류 응답 400·422·409는 [IETF draft-ietf-httpapi-idempotency-key-header-07 §2.7 Error Handling](https://www.ietf.org/archive/id/draft-ietf-httpapi-idempotency-key-header-07.html#section-2.7),
> 요청 본문 지문은 [같은 초안 §2.4 Idempotency Fingerprint](https://www.ietf.org/archive/id/draft-ietf-httpapi-idempotency-key-header-07.html#section-2.4)를 따랐다.
> 선점·만료·넘겨받기 흐름은 이 글 예제(`claim_first`)의 구현이다. 결과는 [`code/output.txt`](code/output.txt)에 있다.

## 동작 원리

비교한 구현은 셋이다.

- `naive` — 키를 받지 않는다. 요청마다 결제한다
- `check_then_act` — 키로 저장된 응답을 조회하고, 없으면 결제한 뒤 키와 응답을 저장한다
- `claim_first` — 결제 **전에** 키를 `processing` 상태로 INSERT 한다. 키 컬럼은 기본 키라서 같은 키의 두 번째 INSERT는
  UNIQUE 위반으로 실패한다. 선점에 성공한 요청만 결제사를 부르고, 끝나면 `done`과 응답을 저장한다

`check_then_act`의 약점은 **조회와 저장 사이에 결제가 있다**는 것이다. 그 사이에 같은 키가 오면 조회가 비어 있고,
결제 뒤 저장 전에 서버가 죽으면 키가 영영 저장되지 않는다. `claim_first`는 판정을 DB의 UNIQUE 제약 하나에 맡겨,
"조회하고 쓰기" 두 단계를 "쓰기" 한 단계로 줄인다. SQLite는 쓰기를 한 번에 하나씩 처리하므로 같은 키의 INSERT 둘 중 하나만 성공한다.

남는 문제는 결제사가 우리 DB 트랜잭션 밖에 있다는 점이다. 결제 승인 뒤 `done`을 쓰기 전에 죽으면 행은 `processing`으로 남는다.
`claim_first`는 선점 시각을 같이 저장해, 선점이 `LEASE_TICKS`(예제에서는 30)보다 오래되면 주인이 죽은 것으로 보고 넘겨받아 다시 처리한다.
이때 결제사를 **같은 키로** 다시 불러야 결제사가 중복을 걸러 준다.

## 실습 예제

전체 소스: [`code/idempotency_key.py`](code/idempotency_key.py), 실행 기록: [`code/output.txt`](code/output.txt).

결제 건수는 결제사 객체가 실제로 승인한 건수로 센다. 시각은 정수 틱이다.
아래 코드 블록은 한 파일의 구간들이고, 위에서부터 이어 붙인 파일을 다음 명령으로 돌린다.

```bash
python idempotency_key.py
```

### 키 표와 결제사 만들기

머리 부분과 결제사 객체다. 결제사는 승인할 때마다 `charges`에 한 건을 더하고, `honors_key`가 참이면 같은 키의 두 번째 호출에 첫 승인 번호를 돌려준다.

```python
import hashlib
import json
import sqlite3
import tempfile
import threading
from pathlib import Path

LEASE_TICKS = 30  # '처리 중' 선점이 이보다 오래되면 주인이 죽은 것으로 보고 다시 처리한다


class PaymentGateway:
    """외부 결제사 흉내. 우리 DB 트랜잭션 밖에 있으므로 함께 롤백되지 않는다."""

    def __init__(self, honors_key: bool) -> None:
        self.honors_key = honors_key
        self.charges: list[tuple[str, int]] = []
        self._by_key: dict[str, str] = {}
        self._lock = threading.Lock()
        # 첫 호출만 응답을 붙잡아 두어 "결제사 응답이 느린 동안"을 만든다
        self.hold_first = False
        self.entered = threading.Event()
        self.release = threading.Event()

    def charge(self, amount: int, key: str | None = None) -> str:
        if self.hold_first:
            self.hold_first = False
            self.entered.set()
            self.release.wait()
        with self._lock:
            if self.honors_key and key in self._by_key:
                return self._by_key[key]
            charge_id = f"ch_{len(self.charges) + 1}"
            self.charges.append((charge_id, amount))
            if key:
                self._by_key[key] = charge_id
            return charge_id
```

서버는 만들어질 때 키 표 `idempotency_key`를 새로 만든다. `idem_key`가 기본 키다.

```python
class Crash(Exception):
    """응답을 저장하기 직전에 프로세스가 죽은 상황."""


def fingerprint(body: dict) -> str:
    canonical = json.dumps(body, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()[:16]


class PaymentServer:
    def __init__(self, mode: str, gateway: PaymentGateway, db_path: Path) -> None:
        self.mode = mode
        self.gateway = gateway
        self.db_path = db_path
        self.crash_before_save = False
        conn = self._connect()
        try:
            conn.execute("DROP TABLE IF EXISTS idempotency_key")
            conn.execute("""
CREATE TABLE idempotency_key (
    idem_key    TEXT PRIMARY KEY,
    fingerprint TEXT,
    status      TEXT NOT NULL,      -- processing | done
    started_at  INTEGER NOT NULL,
    response    TEXT
)""")
        finally:
            conn.close()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path, timeout=5, isolation_level=None)
```

### 세 구현의 처리 코드

`naive`는 `handle` 안에서 바로 결제하고, `check_then_act`는 조회 → 결제 → 저장 순서로 문장을 수행한다.

```python
    def handle(self, key: str | None, body: dict, now: int) -> tuple[int, dict]:
        if self.mode == "naive":
            charge_id = self.gateway.charge(body["amount"])
            return 201, {"charge_id": charge_id}
        # 요청마다 연결을 따로 연다 — 스레드가 연결을 나눠 쓰지 않게
        conn = self._connect()
        try:
            if self.mode == "check_then_act":
                return self._check_then_act(conn, key, body, now)
            return self._claim_first(conn, key, body, now)
        finally:
            conn.close()

    def _check_then_act(
        self, conn: sqlite3.Connection, key: str, body: dict, now: int
    ) -> tuple[int, dict]:
        row = conn.execute(
            "SELECT response FROM idempotency_key WHERE idem_key = ?", (key,)
        ).fetchone()
        if row:
            return 201, json.loads(row[0])
        charge_id = self.gateway.charge(body["amount"])
        response = {"charge_id": charge_id}
        if self.crash_before_save:
            raise Crash
        conn.execute(
            "INSERT OR REPLACE INTO idempotency_key VALUES (?, NULL, 'done', ?, ?)",
            (key, now, json.dumps(response)),
        )
        return 201, response
```

`claim_first`는 `INSERT`를 먼저 수행하고, UNIQUE 위반이 나면 저장된 행을 읽어 422·재생·409·넘겨받기를 가른다.

```python
    def _claim_first(
        self, conn: sqlite3.Connection, key: str, body: dict, now: int
    ) -> tuple[int, dict]:
        body_fp = fingerprint(body)
        try:
            conn.execute(
                "INSERT INTO idempotency_key VALUES (?, ?, 'processing', ?, NULL)",
                (key, body_fp, now),
            )
        except sqlite3.IntegrityError:
            stored_fp, status, started_at, response = conn.execute(
                "SELECT fingerprint, status, started_at, response "
                "FROM idempotency_key WHERE idem_key = ?",
                (key,),
            ).fetchone()
            if stored_fp != body_fp:
                return 422, {"error": "이 키는 다른 요청 본문에 이미 쓰였다"}
            if status == "done":
                return 201, json.loads(response)
            if now - started_at <= LEASE_TICKS:
                return 409, {"error": "같은 키의 요청이 아직 처리 중이다"}
            # 선점한 쪽이 죽었다 — 선점을 넘겨받아 같은 키로 다시 처리한다
            conn.execute(
                "UPDATE idempotency_key SET started_at = ? WHERE idem_key = ?",
                (now, key),
            )
        charge_id = self.gateway.charge(body["amount"], key=key)
        response = {"charge_id": charge_id}
        if self.crash_before_save:
            raise Crash
        conn.execute(
            "UPDATE idempotency_key SET status = 'done', response = ? WHERE idem_key = ?",
            (json.dumps(response), key),
        )
        return 201, response
```

### A. 응답 유실 후 재시도

```python
def new_server(mode: str, workdir: Path, honors_key: bool = True) -> PaymentServer:
    return PaymentServer(mode, PaymentGateway(honors_key), workdir / f"{mode}.db")


def scenario_a(workdir: Path) -> None:
    print("\n==== A. 응답 유실 후 재시도 ====")
    body = {"order_id": "ORD-1", "amount": 30000}
    for mode in ("naive", "check_then_act", "claim_first"):
        server = new_server(mode, workdir)
        first = server.handle("key-A", body, now=0)   # 이 응답이 클라이언트에 닿지 못했다
        retry = server.handle("key-A", body, now=5)
        print(f"  {mode:<15} 첫 요청 {first}  재시도 {retry}"
              f"  → 승인 {len(server.gateway.charges)}건")
```

**실행 결과**

```text
==== A. 응답 유실 후 재시도 ====
  naive           첫 요청 (201, {'charge_id': 'ch_1'})  재시도 (201, {'charge_id': 'ch_2'})  → 승인 2건
  check_then_act  첫 요청 (201, {'charge_id': 'ch_1'})  재시도 (201, {'charge_id': 'ch_1'})  → 승인 1건
  claim_first     첫 요청 (201, {'charge_id': 'ch_1'})  재시도 (201, {'charge_id': 'ch_1'})  → 승인 1건
```

순차 재시도는 키를 조회만 해도 막힌다. 여기까지는 두 구현의 차이가 보이지 않는다.

### B. 같은 키, 다른 금액

```python
def scenario_b(workdir: Path) -> None:
    print("\n==== B. 같은 키, 다른 금액 ====")
    for mode in ("check_then_act", "claim_first"):
        server = new_server(mode, workdir)
        server.handle("key-B", {"order_id": "ORD-2", "amount": 30000}, now=0)
        second = server.handle("key-B", {"order_id": "ORD-2", "amount": 50000}, now=5)
        print(f"  {mode:<15} 두 번째(50000원) 요청 응답 {second}"
              f"  → 승인 {server.gateway.charges}")
```

**실행 결과**

```text
==== B. 같은 키, 다른 금액 ====
  check_then_act  두 번째(50000원) 요청 응답 (201, {'charge_id': 'ch_1'})  → 승인 [('ch_1', 30000)]
  claim_first     두 번째(50000원) 요청 응답 (422, {'error': '이 키는 다른 요청 본문에 이미 쓰였다'})  → 승인 [('ch_1', 30000)]
```

`check_then_act`는 50,000원 요청에 30,000원 결제 결과를 성공으로 돌려줬다. 클라이언트가 키를 재사용하는 버그가 있으면
이 응답만 보고는 알 수 없다. `claim_first`는 본문의 SHA-256 지문을 같이 저장해 두었다가 422로 막았다.

### C. 첫 요청이 결제사 응답을 기다리는 동안 같은 키 요청이 또 온다

```python
def scenario_c(workdir: Path) -> None:
    print("\n==== C. 첫 요청이 결제사 응답을 기다리는 동안 같은 키 요청이 또 온다 ====")
    body = {"order_id": "ORD-3", "amount": 30000}
    for mode in ("check_then_act", "claim_first"):
        server = new_server(mode, workdir)
        server.gateway.hold_first = True
        first = []
        worker = threading.Thread(
            target=lambda: first.append(server.handle("key-C", body, now=0)))
        worker.start()
        server.gateway.entered.wait()      # 첫 요청이 결제사 안에 들어갈 때까지
        second = server.handle("key-C", body, now=1)
        server.gateway.release.set()
        worker.join()
        print(f"  {mode:<15} 첫 요청 {first[0]}  두 번째 요청 {second}"
              f"  → 승인 {len(server.gateway.charges)}건")
```

**실행 결과**

```text
==== C. 첫 요청이 결제사 응답을 기다리는 동안 같은 키 요청이 또 온다 ====
  check_then_act  첫 요청 (201, {'charge_id': 'ch_2'})  두 번째 요청 (201, {'charge_id': 'ch_1'})  → 승인 2건
  claim_first     첫 요청 (201, {'charge_id': 'ch_1'})  두 번째 요청 (409, {'error': '같은 키의 요청이 아직 처리 중이다'})  → 승인 1건
```

예제는 결제사의 첫 호출을 붙잡아 두고 그 사이에 두 번째 요청을 보낸다. `check_then_act`는 두 번 결제했고,
**같은 키로 받은 두 응답의 `charge_id`가 서로 달랐다.** 키 테이블에는 나중에 저장한 쪽 하나만 남으므로, 다른 한 건은 키로 추적할 수도 없다.

### D. 결제 후, 응답 저장 전에 서버가 죽음

```python
def scenario_d(workdir: Path) -> None:
    print("\n==== D. 외부 결제 후, 응답 저장 전에 서버가 죽음 ====")
    body = {"order_id": "ORD-4", "amount": 30000}
    cases = [
        ("check_then_act", True, [5]),
        ("claim_first", True, [5, 40]),
        ("claim_first", False, [5, 40]),
    ]
    for mode, honors_key, retry_times in cases:
        server = new_server(mode, workdir, honors_key=honors_key)
        server.crash_before_save = True
        try:
            server.handle("key-D", body, now=0)
        except Crash:
            pass
        server.crash_before_save = False
        if mode == "check_then_act":
            label = f"{mode} (결제사에 키를 넘기지 않음)"
        else:
            label = f"{mode} (결제사가 키를 {'인식' if honors_key else '무시'})"
        print(f"  {label}")
        for now in retry_times:
            print(f"    t={now:<3} 재시도 {server.handle('key-D', body, now=now)}")
        print(f"    → 승인 {len(server.gateway.charges)}건 {server.gateway.charges}")


def main() -> None:
    print(f"Python sqlite3 / SQLite {sqlite3.sqlite_version}")
    print(f"선점 유효 시간 LEASE_TICKS = {LEASE_TICKS}")
    with tempfile.TemporaryDirectory() as tmp:
        workdir = Path(tmp)
        scenario_a(workdir)
        scenario_b(workdir)
        scenario_c(workdir)
        scenario_d(workdir)


if __name__ == "__main__":
    main()
```

**실행 결과**

```text
==== D. 외부 결제 후, 응답 저장 전에 서버가 죽음 ====
  check_then_act (결제사에 키를 넘기지 않음)
    t=5   재시도 (201, {'charge_id': 'ch_2'})
    → 승인 2건 [('ch_1', 30000), ('ch_2', 30000)]
  claim_first (결제사가 키를 인식)
    t=5   재시도 (409, {'error': '같은 키의 요청이 아직 처리 중이다'})
    t=40  재시도 (201, {'charge_id': 'ch_1'})
    → 승인 1건 [('ch_1', 30000)]
  claim_first (결제사가 키를 무시)
    t=5   재시도 (409, {'error': '같은 키의 요청이 아직 처리 중이다'})
    t=40  재시도 (201, {'charge_id': 'ch_2'})
    → 승인 2건 [('ch_1', 30000), ('ch_2', 30000)]
```

예상과 달랐던 것은 마지막 줄이다. 선점·지문·만료를 다 갖춘 `claim_first`도 **결제사가 키를 무시하면** 두 번 결제했다.
우리 서버는 결제사 호출이 끝났는지 알 수 없는 상태로 남기 때문이다. 넘겨받은 요청이 할 수 있는 일은 다시 부르는 것뿐이고,
그 재호출을 한 번으로 만드는 것은 결제사 쪽의 멱등 처리다.

## 실무에서 주의할 점

- **키 저장과 판정은 UNIQUE 제약으로 한다.** 애플리케이션에서 조회한 뒤 쓰면 그 사이가 경합 구간이다(C).
  여러 DB 노드로 나뉜 저장소라면 키가 항상 같은 노드로 가는지부터 확인한다.
- **본문 지문을 저장한다.** 키만 보면 다른 요청을 같은 요청으로 착각한다(B). 초안은 지문을 선택 사항으로 두지만,
  금액이 걸린 API에서는 빼지 않는다. 지문은 키 순서를 정렬한 정규화 본문으로 만든다.
- **외부 호출에는 같은 키를 넘긴다.** 결제사·송금 API가 멱등키를 받는다면 우리 키를 그대로 넘기거나 그 키에서 만든 값을 넘긴다(D).
  받지 않는다면 결제사의 조회 API로 "이 주문에 승인이 있는가"를 먼저 묻는 복구 경로가 필요하다.
- **선점 유효 시간은 결제사 최대 응답 시간보다 길게 잡는다.** 짧으면 아직 살아 있는 첫 요청의 선점을 두 번째 요청이 넘겨받는다.
  예제에서 t=5 재시도는 409, t=40 재시도는 넘겨받기였다.
- **키의 보관 기간을 정하고 공개한다.** 초안은 서버가 키 만료 정책을 문서로 밝히라고 하고, Stripe는 24시간이 지난 키를
  지울 수 있으며 지워진 뒤 같은 키가 오면 새 요청으로 처리한다고 적는다. 클라이언트의 재시도 기간이 이보다 길면 안 된다.
- **키에 개인정보를 넣지 않는다.** Stripe는 V4 UUID처럼 충돌하지 않는 무작위 값을 권하고, 이메일 같은 식별 정보를 키로 쓰지 말라고 한다.

## 정리

- POST는 멱등이 아니므로, 재시도가 있는 결제 API는 클라이언트가 붙인 멱등키로 첫 결과를 저장하고 재생한다.
- 키는 결제 **전에** UNIQUE 제약으로 선점한다. 조회 후 결제하는 구현은 처리 중 중복 요청과 서버 사망에서 두 번 결제했다.
- 같은 키·다른 본문은 422, 처리 중은 409로 막고, 선점 시각으로 죽은 요청을 넘겨받는다.
- 우리 DB 밖의 결제사까지 한 번으로 만들려면 결제사에도 같은 키를 넘겨야 한다.

## 참고 자료

- [IETF draft-ietf-httpapi-idempotency-key-header-07, *The Idempotency-Key HTTP Header Field* (2025-10, 만료)](https://www.ietf.org/archive/id/draft-ietf-httpapi-idempotency-key-header-07.html) — [§2.2 Uniqueness of Idempotency Key](https://www.ietf.org/archive/id/draft-ietf-httpapi-idempotency-key-header-07.html#section-2.2), [§2.4 Idempotency Fingerprint](https://www.ietf.org/archive/id/draft-ietf-httpapi-idempotency-key-header-07.html#section-2.4), [§2.5.2 Resource](https://www.ietf.org/archive/id/draft-ietf-httpapi-idempotency-key-header-07.html#section-2.5.2), [§2.7 Error Handling](https://www.ietf.org/archive/id/draft-ietf-httpapi-idempotency-key-header-07.html#section-2.7)
- [RFC 9110 HTTP Semantics §9.2.2 Idempotent Methods](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.2) — 멱등 메서드의 정의와 목록(POST는 없다)
- [SQLite — File Locking And Concurrency In SQLite Version 3](https://www.sqlite.org/lockingv3.html) — 한 번에 하나의 쓰기만 허용하는 잠금
- [Stripe API Reference — Idempotent requests](https://docs.stripe.com/api/idempotent_requests) — 첫 결과(500 포함) 저장과 재생, 매개변수 비교, 24시간 뒤 정리, 키 길이 255자, 동시 요청 충돌 시 결과 미저장
- [Python 3.13 — sqlite3](https://docs.python.org/3.13/library/sqlite3.html) — 연결별 스레드 사용, `IntegrityError`
