"""초인플레이션 경제의 해외사업장 환산 — K-IFRS 제1021호 42·43, 제1029호 3·11~15·19·26~28.

가상 회사 가나전자(표시통화 원화)의 종속기업 가나HC(지분 100%, 기능통화 HC)가 있는 나라의
물가가 3년 사이 네 배가 됐다. 제1029호로 먼저 재작성하고(43) 모든 금액을 마감환율로
환산하는(42) 기준서의 방식과, 재작성 없이 보통의 해외사업장처럼 환산하는 방식을 견준다.

금액 단위: HC는 백만 HC, 원화는 억원. 1백만 HC × r원 = r/100 억원.
숫자는 예제용 가정이다. 2026년 손익은 모두 물가지수 320인 시점에 기록됐다고 두고,
순화폐성부채는 연중 300으로 일정했다고 둔다. 자본 변동 내역의 맞춤은 다루지 않는다.
"""

INDEX = {"2023-12": 100, "2024-12": 160, "2025-12": 250, "2026-중간": 320, "2026-12": 400}
RATE = {"2023-12": 8.0, "2025-12": 3.2, "2026-평균": 2.7, "2026-12": 2.2}   # 원/HC

# 2026-12-31 역사적원가 장부 (백만 HC): (금액, 화폐성 여부, 취득·기록 시점)
BOOK = {
    "토지": (1_000.0, False, "2023-12"),
    "재고자산": (600.0, False, "2026-중간"),
    "현금": (500.0, True, None),
    "차입금": (-800.0, True, None),
}
REVENUE = 2_000.0
EXPENSES = 1_500.0
NET_MONETARY_LIABILITY = 300.0
RECOVERABLE_LAND = 3_600.0     # [5]에서만 쓰는 가정


def krw(hc, rate):
    return hc * rate / 100


def restate(amount, since):
    """제1029호 15: 취득일부터 보고기간말까지의 일반물가지수 변동을 적용한다."""
    return amount * INDEX["2026-12"] / INDEX[since]


def check_indicator():
    cumulative = INDEX["2026-12"] / INDEX["2023-12"] - 1
    print("[1] 초인플레이션 징후 (제1029호 문단 3⑸)")
    print("  일반물가지수 " + ", ".join(f"{k} {v}" for k, v in INDEX.items()))
    print(f"  3년 누적 인플레이션율 {cumulative:.0%} → 100%에 근접하거나 초과")
    print()


def restate_balance_sheet():
    print("[2] 재무상태표 재작성 — 2026-12-31 측정단위 (백만 HC)")
    print(f"  {'항목':<8}{'역사적원가':>10}{'재작성':>10}  근거")
    restated = {}
    for name, (amount, monetary, since) in BOOK.items():
        if monetary:
            restated[name] = amount
            note = "화폐성 — 재작성하지 않음 (문단 12)"
        else:
            restated[name] = restate(amount, since)
            note = f"× {INDEX['2026-12']}/{INDEX[since]} (문단 15)"
        print(f"  {name:<8}{amount:>10,.0f}{restated[name]:>10,.0f}  {note}")
    print(f"  {'순자산':<8}{sum(a for a, _, _ in BOOK.values()):>10,.0f}{sum(restated.values()):>10,.0f}")
    print()
    return restated


def restate_income():
    gain = NET_MONETARY_LIABILITY * (INDEX["2026-12"] / INDEX["2025-12"] - 1)
    rev = restate(REVENUE, "2026-중간")
    exp = restate(EXPENSES, "2026-중간")
    print("[3] 손익 재작성 (문단 26~28, 백만 HC)")
    print(f"  수익 {REVENUE:,.0f} → {rev:,.0f}, 비용 {EXPENSES:,.0f} → {exp:,.0f} (× 400/320)")
    print(f"  순화폐성부채 {NET_MONETARY_LIABILITY:,.0f} × (400/250 − 1) = 순화폐성포지션 이득 {gain:,.0f} (당기손익)")
    ni = rev - exp + gain
    print(f"  당기순이익: 재작성 전 {REVENUE - EXPENSES:,.0f} → 재작성 후 {ni:,.0f}")
    print()
    return ni


def translate(restated, ni):
    closing = RATE["2026-12"]
    print(f"[4] 원화 환산 — 기준서(재작성 후 모두 마감환율 {closing}원) 대 재작성 없는 일반 환산 (억원)")
    print(f"  {'항목':<8}{'기준서':>10}{'재작성 없음':>12}")
    for name, (amount, _, _) in BOOK.items():
        print(f"  {name:<8}{krw(restated[name], closing):>10.2f}{krw(amount, closing):>12.2f}")
    hist_net = sum(a for a, _, _ in BOOK.values())
    print(f"  {'순자산':<8}{krw(sum(restated.values()), closing):>10.2f}{krw(hist_net, closing):>12.2f}")
    hist_ni = REVENUE - EXPENSES
    print(f"  {'당기순이익':<7}{krw(ni, closing):>10.2f}{krw(hist_ni, RATE['2026-평균']):>12.2f}  (일반 환산은 평균환율 {RATE['2026-평균']}원)")
    print(f"  참고: 토지를 산 날의 원화 금액 {BOOK['토지'][0]:,.0f} × {RATE['2023-12']}원 = {krw(BOOK['토지'][0], RATE['2023-12']):.2f}")
    print()

    land_2025 = BOOK["토지"][0] * INDEX["2025-12"] / INDEX["2023-12"]
    reported_2025 = krw(land_2025, RATE["2025-12"])
    rerun = krw(restate(land_2025, "2025-12"), closing)
    print("  비교표시 2025-12-31 토지 (문단 42⑵)")
    print(f"    전기 보고액 {land_2025:,.0f} × {RATE['2025-12']}원 = {reported_2025:.2f} → 표시통화 원화는 초인플레이션이 아니므로 그대로")
    print(f"    (2026 측정단위로 다시 재작성해 2026 마감환율로 바꾸면 {rerun:.2f} — 42⑴의 방식, 원화 표시에는 쓰지 않는다)")
    print()


def impairment(restated):
    loss = max(0.0, restated["토지"] - RECOVERABLE_LAND)
    print(f"[5] 재작성액이 회수가능액을 넘으면 감액 (제1029호 문단 19) — 토지 회수가능액 {RECOVERABLE_LAND:,.0f}이라면")
    print(f"  재작성 {restated['토지']:,.0f} − 회수가능액 {RECOVERABLE_LAND:,.0f} = 손상차손 {loss:,.0f} (백만 HC), 원화 {krw(loss, RATE['2026-12']):.2f}억")
    print()


def main():
    check_indicator()
    restated = restate_balance_sheet()
    ni = restate_income()
    translate(restated, ni)
    impairment(restated)


if __name__ == "__main__":
    main()
