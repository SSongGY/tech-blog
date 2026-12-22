"""섀도 테스트를 메모리 안에서 흉내 내, 쓰기 처리 방식과 잡음이 결과에 주는 영향을 센다.

네트워크와 프록시는 만들지 않는다. 요청 하나를 v1 과 v2 가 각각 한 번씩 처리하고,
사용자에게는 v1 의 응답만 돌아간다고 본다. 복제 요청의 유실과 지연은 다루지 않는다.
"""

import random
from dataclasses import dataclass, field

from dbshow import print_rows

SEED = 20261222
REQUEST_COUNT = 1000
ACCOUNT_COUNT = 50
OPENING_BALANCE = 1_000_000


@dataclass
class Store:
    """계좌 잔액과 결제 원장. v1 과 v2 가 같이 쓸 수도, 따로 쓸 수도 있다."""

    balances: dict = field(
        default_factory=lambda: {i: OPENING_BALANCE for i in range(ACCOUNT_COUNT)}
    )
    payments: list = field(default_factory=list)
    replies_by_key: dict = field(default_factory=dict)


@dataclass
class Service:
    version: str
    store: Store
    sent_notices: list
    uses_idempotency_key: bool = False

    def handle(self, request: dict) -> int:
        account = request["account"]
        if request["kind"] == "read":
            return self.store.balances[account]

        key = request["key"]
        if self.uses_idempotency_key and key in self.store.replies_by_key:
            return self.store.replies_by_key[key]
        self.store.balances[account] -= request["amount"]
        self.store.payments.append((key, self.version))
        self.sent_notices.append(key)
        self.store.replies_by_key[key] = self.store.balances[account]
        return self.store.balances[account]


def make_requests() -> list[dict]:
    rng = random.Random(SEED)
    return [
        {
            "key": f"req-{i:04d}",
            "kind": "pay" if rng.random() < 0.2 else "read",
            "account": rng.randrange(ACCOUNT_COUNT),
            "amount": rng.randrange(1, 100) * 100,
        }
        for i in range(REQUEST_COUNT)
    ]


def run_mirroring(label, *, shares_store, mirrors_writes, uses_key=False) -> tuple:
    """v1 과 v2 의 코드는 같다. 따라서 불일치가 나오면 전부 시험 구성이 만든 것이다."""
    live_store = Store()
    live_notices, stub_notices = [], []
    v1 = Service("v1", live_store, live_notices, uses_key)
    v2 = Service(
        "v2",
        live_store if shares_store else Store(),
        live_notices if shares_store else stub_notices,
        uses_key,
    )
    arrival = random.Random(SEED + 1)
    compared = {"read": 0, "pay": 0}
    mismatched = {"read": 0, "pay": 0}
    for request in make_requests():
        kind = request["kind"]
        # 사본이 원본보다 먼저 처리될 수도 있다
        copy_first = arrival.random() < 0.5
        if kind == "pay" and not mirrors_writes:
            v1.handle(request)
            continue
        if copy_first:
            v2_reply = v2.handle(request)
            v1_reply = v1.handle(request)
        else:
            v1_reply = v1.handle(request)
            v2_reply = v2.handle(request)
        compared[kind] += 1
        mismatched[kind] += v1_reply != v2_reply

    made_by_v2 = sum(version == "v2" for _key, version in live_store.payments)
    return (
        label,
        len(live_store.payments),
        made_by_v2,
        len(live_notices),
        f"{mismatched['read']}/{compared['read']}",
        f"{mismatched['pay']}/{compared['pay']}",
    )


def discount_v1(price: int) -> int:
    return (price * 85 + 50) // 100  # 반올림


def discount_v2(price: int) -> int:
    return price * 85 // 100  # 심어 둔 결함: 버림


def quote(price: int, discount, rng: random.Random) -> dict:
    return {
        "price": discount(price),
        "currency": "KRW",
        "trace_id": rng.getrandbits(64),
        "banner": rng.choice(["A", "B", "C", "D"]),
    }


def compare_quotes() -> tuple[int, list[tuple]]:
    """primary·secondary 는 같은 v1, candidate 는 v2. 필드마다 불일치율을 센다."""
    price_rng = random.Random(SEED)
    primary_rng, secondary_rng, candidate_rng = (
        random.Random(SEED + n) for n in (11, 12, 13)
    )
    fields = ["price", "currency", "trace_id", "banner"]
    noise = dict.fromkeys(fields, 0)
    raw = dict.fromkeys(fields, 0)
    whole_mismatch = 0
    for _ in range(REQUEST_COUNT):
        price = price_rng.randrange(1000, 100_000)
        primary = quote(price, discount_v1, primary_rng)
        secondary = quote(price, discount_v1, secondary_rng)
        candidate = quote(price, discount_v2, candidate_rng)
        whole_mismatch += primary != candidate
        for name in fields:
            raw[name] += primary[name] != candidate[name]
            noise[name] += primary[name] != secondary[name]
    rows = [
        (name, f"{raw[name] / REQUEST_COUNT:.1%}", f"{noise[name] / REQUEST_COUNT:.1%}")
        for name in fields
    ]
    return whole_mismatch, rows


def main() -> None:
    requests = make_requests()
    pay_count = sum(r["kind"] == "pay" for r in requests)
    print(f"요청 {len(requests)}건 = 결제 {pay_count}건 + 잔액 조회 "
          f"{len(requests) - pay_count}건, 난수 시드 {SEED}\n")
    print_rows(
        ["구성", "원장 행", "v2가 쓴 행", "실제 알림", "조회 불일치", "결제 불일치"],
        [
            run_mirroring("A 그대로 복제", shares_store=True, mirrors_writes=True),
            run_mirroring("B 멱등 키 공유", shares_store=True, mirrors_writes=True,
                          uses_key=True),
            run_mirroring("C 쓰기 제외", shares_store=True, mirrors_writes=False),
            run_mirroring("D 쓰기 제외+분리", shares_store=False,
                          mirrors_writes=False),
            run_mirroring("E 분리+대역", shares_store=False, mirrors_writes=True),
        ],
        label="1 쓰기 처리 방식 - v1 과 v2 는 같은 코드",
    )
    whole_mismatch, rows = compare_quotes()
    print(f"응답 전체를 비교하면 불일치 {whole_mismatch}/{REQUEST_COUNT}건\n")
    print_rows(
        ["필드", "v1 대 v2", "v1 대 v1"],
        rows,
        label="2 잡음 분리 - v2 의 price 에 결함을 심음",
    )


if __name__ == "__main__":
    main()
