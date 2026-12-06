"""저가법의 적용 단위 — 항목별·묶음, 원재료 예외, 확정판매계약 수량, 환입 한도.

가상 회사 아자가구의 기말 재고를 K-IFRS 제1002호 문단 29~34 대로 평가한다.
단위: 만원, 개.
"""
import platform


def loss(cost, nrv):
    """저가법 평가손실 — 순실현가능가치가 원가보다 낮을 때만 생긴다(문단 9·28)."""
    return max(0.0, cost - nrv)


def item_vs_group():
    # (품목, 수량, 개당 원가, 개당 순실현가능가치) — 같은 의자 제품군, 같은 공장
    items = [("의자 A", 100, 50, 40), ("의자 B", 100, 30, 45), ("의자 C", 50, 20, 18)]
    print("[1] 같은 제품군 세 품목 — 항목별 적용과 묶음 적용 (문단 29)")
    print(f"    {'품목':<6} {'수량':>5} {'원가':>6} {'순실현':>6} {'원가합계':>8} "
          f"{'순실현합계':>9} {'항목별손실':>9}")
    total_cost = total_nrv = total_item_loss = 0
    for name, qty, cost, nrv in items:
        item_loss = qty * loss(cost, nrv)
        total_cost += qty * cost
        total_nrv += qty * nrv
        total_item_loss += item_loss
        print(f"    {name:<6} {qty:>6} {cost:>7} {nrv:>8} {qty * cost:>10,} "
              f"{qty * nrv:>11,} {item_loss:>12,.0f}")
    group_loss = loss(total_cost, total_nrv)
    print(f"    항목별 평가손실 합계 {total_item_loss:,.0f}")
    print(f"    묶음 적용 — 원가 {total_cost:,} 대 순실현가능가치 {total_nrv:,} "
          f"→ 평가손실 {group_loss:,.0f}")
    print("    묶음은 문단 29 의 조건(같은 제품군·같은 지역·따로 평가 불가)을 갖출 때만")
    print()


def raw_material():
    qty, wood_cost, wood_replacement = 200, 10, 7
    conversion = 15
    product_cost = wood_cost + conversion
    print("[2] 원목 200단위 — 매입가가 10 에서 7 로 떨어졌다 (문단 32)")
    print(f"    원목 1단위로 탁자 1개, 가공원가 {conversion} → 탁자 원가 {product_cost}")
    for label, product_nrv in (("가) 탁자 순실현가능가치 32", 32),
                               ("나) 탁자 순실현가능가치 22", 22)):
        if product_nrv >= product_cost:
            wood_loss = 0.0          # 제품이 원가 이상에 팔리면 원재료를 감액하지 않는다
            note = "제품이 원가 이상에 팔린다 → 원목 감액 없음"
        else:
            # 현행대체원가가 원재료 순실현가능가치의 최선의 측정치가 될 수 있다
            wood_loss = qty * loss(wood_cost, wood_replacement)
            note = f"제품 원가 {product_cost} > {product_nrv} → 원목을 대체원가 {wood_replacement} 로"
        print(f"    {label}: {note}, 평가손실 {wood_loss:,.0f}")
    print(f"    원목 값만 보고 깎았다면 두 경우 모두 {qty * loss(wood_cost, wood_replacement):,.0f}")
    print()
    return


def firm_contract():
    held, contracted, cost = 150, 100, 40
    contract_nrv = 46 - 2           # 계약가격 − 판매비용
    market_nrv = 36 - 2             # 일반 판매가격 − 판매비용
    excess = held - contracted
    contract_loss = contracted * loss(cost, contract_nrv)
    excess_loss = excess * loss(cost, market_nrv)
    print("[3] 책상 150개, 그중 100개는 확정판매계약 (문단 31)")
    print(f"    개당 원가 {cost}, 계약분 순실현가능가치 {contract_nrv}, "
          f"일반 판매분 순실현가능가치 {market_nrv}")
    print(f"    계약 수량 {contracted}개 평가손실 {contract_loss:,.0f}")
    print(f"    초과 수량 {excess}개 평가손실 {excess_loss:,.0f}")
    print(f"    150개 전부를 일반 판매가로 쟀다면 {held * loss(cost, market_nrv):,.0f}")
    carrying = cost - loss(cost, market_nrv)
    print()
    return excess, cost, carrying


def reversal(excess, cost, carrying):
    print("[4] 다음 해 초과분 50개가 남았고 일반 판매가가 올랐다 (문단 33·34)")
    for new_nrv in (37, 42):
        new_carrying = min(cost, new_nrv)          # 최초 장부금액(원가)이 환입 한도
        amount = excess * (new_carrying - carrying)
        print(f"    순실현가능가치 {new_nrv}: 새 장부금액 개당 {new_carrying}, "
              f"환입 {amount:,.0f} (그해 비용으로 인식한 재고 금액에서 차감)")
    print()


def main():
    print(f"환경: Python {platform.python_version()}, 표준 라이브러리만 사용")
    print("가상 회사 아자가구의 기말 재고 (단위: 만원, 개)")
    print()
    item_vs_group()
    raw_material()
    excess, cost, carrying = firm_contract()
    reversal(excess, cost, carrying)


if __name__ == "__main__":
    main()
