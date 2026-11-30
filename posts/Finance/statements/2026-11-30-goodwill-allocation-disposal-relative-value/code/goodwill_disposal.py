"""영업권이 배분된 현금창출단위 안의 영업 처분과 조직 재편 (K-IFRS 제1036호 문단 80~87·90·104).

가상 회사 차카식품의 음료사업부는 영업권 300 이 배분된 현금창출단위다.
사업부 안에 생수·주스·커피 세 영업이 있다. 주스 영업을 팔고(문단 86),
남은 둘을 별도 단위로 나눈다(문단 87). 단위는 억원, 법인세는 없다고 둔다.
"""

GOODWILL = 300.0
NET_ASSETS = {"생수": 600.0, "주스": 280.0, "커피": 430.0}   # 순자산 장부금액
SALE_PRICE = 420.0           # 주스 영업 처분대가 (처분부대원가 차감 후)
RETAINED_RECOVERABLE = 1260.0  # 처분 시점에 남는 부분(생수+커피)의 회수가능액
NEW_UNIT_RECOVERABLE = {"생수": 700.0, "커피": 560.0}  # 재편 후 새 단위의 회수가능액


def disposal():
    print("[1] 주스 영업 처분 — 처분손익에 넣을 영업권 (문단 86)")
    relative_share = SALE_PRICE / (SALE_PRICE + RETAINED_RECOVERABLE)
    goodwill_out = GOODWILL * relative_share
    carrying_share = NET_ASSETS["주스"] / sum(NET_ASSETS.values())
    goodwill_by_carrying = GOODWILL * carrying_share
    print(f"    상대적 가치: 처분 {SALE_PRICE:.2f} / (처분 {SALE_PRICE:.2f} + 잔여 {RETAINED_RECOVERABLE:.2f})"
          f" = {relative_share:.4f}")
    print(f"    처분 영업에 딸린 영업권 = {GOODWILL:.2f} × {relative_share:.4f} = {goodwill_out:.2f}")
    print()
    print("    처분손익 비교")
    rows = [
        ("영업권을 넣지 않음 (기준서와 다름)", 0.0),
        ("순자산 장부금액 비율 (기준서 기본 방법 아님)", goodwill_by_carrying),
        ("상대적 가치 (문단 86)", goodwill_out),
    ]
    for label, gw in rows:
        gain = SALE_PRICE - NET_ASSETS["주스"] - gw
        print(f"      {label:<30} 영업권 {gw:7.2f} → 처분이익 {gain:7.2f}")
    return GOODWILL - goodwill_out


def reorganise(remaining_goodwill):
    print()
    print(f"[2] 남은 영업권 {remaining_goodwill:.2f}을 새 단위 생수·커피에 재배분 (문단 87)")
    total_recoverable = sum(NEW_UNIT_RECOVERABLE.values())
    total_carrying = NET_ASSETS["생수"] + NET_ASSETS["커피"]
    methods = {
        "상대적 가치": {u: NEW_UNIT_RECOVERABLE[u] / total_recoverable for u in NEW_UNIT_RECOVERABLE},
        "순자산 장부금액 비율": {u: NET_ASSETS[u] / total_carrying for u in NEW_UNIT_RECOVERABLE},
    }
    for method, weights in methods.items():
        print(f"    방법: {method}")
        total_loss = 0.0
        for unit, weight in weights.items():
            goodwill = remaining_goodwill * weight
            carrying = NET_ASSETS[unit] + goodwill
            loss = max(0.0, carrying - NEW_UNIT_RECOVERABLE[unit])
            total_loss += loss
            print(f"      {unit}: 영업권 {goodwill:7.2f}, 장부금액 {carrying:8.2f}"
                  f" / 회수가능액 {NEW_UNIT_RECOVERABLE[unit]:8.2f} → 손상차손 {loss:6.2f}")
        print(f"      손상차손 합계 {total_loss:6.2f}")
    combined = total_carrying + remaining_goodwill
    print(f"    (참고) 재편 전처럼 하나의 단위로 보면: {combined:8.2f} / {total_recoverable:8.2f}"
          f" → 손상차손 {max(0.0, combined - total_recoverable):6.2f}")


def main():
    remaining = disposal()
    reorganise(remaining)


if __name__ == "__main__":
    main()
