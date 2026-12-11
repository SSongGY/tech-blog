"""세무상결손금의 이연법인세자산 — K-IFRS 제1012호 문단 34~37·56.

같은 세무상결손금 500 을 가진 가상 회사 셋(가나전자·다라물산·마바산업)이
인식 근거에 따라 이연법인세자산을 얼마나 올리는지, 공제 기한이 인식액을 어떻게
깎는지, 재검토가 법인세비용을 어떻게 흔드는지 계산한다. 금액 단위는 백만원,
세율은 단일 20%, 결손금 공제 기한은 예제용 가정이다.
"""

TAX_RATE = 0.20
TAX_LOSS = 500


def won(value):
    return f"{value:>8,.0f}"


def usable_within_expiry(loss, forecast, expiry_years):
    # 기한이 지난 해의 과세소득은 이 결손금을 쓰는 데 보탤 수 없다
    usable = 0
    for income in forecast[:expiry_years]:
        usable += min(income, loss - usable)
    return usable


def three_companies():
    print(f"[1] 세무상결손금 {TAX_LOSS} — 근거에 따라 인식액이 갈린다 (제1012호 문단 35·36)")
    print(f"    이연법인세자산 후보 = {TAX_LOSS} x {TAX_RATE:.0%} = {TAX_LOSS * TAX_RATE:,.0f}")
    cases = [
        ("가나전자", "같은 과세당국의 가산할 일시적차이 300 이 기한 안에 풀림 (36⑴)", 300),
        ("다라물산", "결손 원인이 화재로 식별되고 수주잔고로 과세소득 전망 (36⑵⑶)", 500),
        ("마바산업", "3년 연속 결손, 가산할 일시적차이·다른 증거 없음", 0),
    ]
    pretax_loss = -TAX_LOSS
    print("    회사       인식 근거가 되는 금액   이연법인세자산   법인세비용(수익)   당기순손실")
    results = {}
    for name, reason, supported in cases:
        asset = min(supported, TAX_LOSS) * TAX_RATE
        # -0.0 이 "-0" 으로 찍히지 않게 0.0 에서 뺀다
        tax_expense = 0.0 - asset
        net = pretax_loss - tax_expense
        results[name] = asset
        print(f"    {name}         {won(supported)}          {won(asset)}          {won(tax_expense)}       {won(net)}")
    for name, reason, _ in cases:
        print(f"      {name}: {reason}")
    print()
    return results


def expiry_effect():
    forecast = [80, 90, 100, 110, 120]
    print("[2] 다라물산 — 공제 기한 안에서 쓸 수 있는 만큼만 (제1012호 문단 36⑵)")
    print(f"    연도별 과세소득 전망: {', '.join(str(v) for v in forecast)} (합계 {sum(forecast)})")
    print("    공제 기한   기한 안 사용 가능액   이연법인세자산   미인식 결손금")
    for expiry in (5, 4, 3):
        usable = usable_within_expiry(TAX_LOSS, forecast, expiry)
        print(f"      {expiry}년       {won(usable)}             {won(usable * TAX_RATE)}       {won(TAX_LOSS - usable)}")
    print()


def remeasurement_dara():
    # 20X2 실적 부진으로 전망을 낮추면 이미 올린 자산을 감액한다
    opening_asset = TAX_LOSS * TAX_RATE
    pretax = 0
    revised_forecast = [40, 50, 60, 70]
    usable = usable_within_expiry(TAX_LOSS, revised_forecast, 4)
    closing_asset = usable * TAX_RATE
    write_down = opening_asset - closing_asset
    print("[3] 다라물산 20X2 — 전망을 낮추면 감액한다 (제1012호 문단 56)")
    print(f"    기초 이연법인세자산 {won(opening_asset)}")
    print(f"    수정 전망 {', '.join(str(v) for v in revised_forecast)} (남은 기한 4년) → 사용 가능액 {usable:,.0f}")
    print(f"    기말 이연법인세자산 {won(closing_asset)}  감액 {won(write_down)}")
    print(f"    세전이익 {pretax:,.0f} 인데 법인세비용 {write_down:,.0f}, 당기순손실 {pretax - write_down:,.0f}")
    print()


def remeasurement_maba():
    # 미인식 결손금을 쓰는 해에는 당기법인세가 0 이 되고, 증거가 생기면 남은 결손금을 한꺼번에 인식한다
    years = [
        ("20X1", -500, False),
        ("20X2", -100, False),
        ("20X3", 200, True),
    ]
    loss_pool = 0
    recognised_asset = 0
    print("[4] 마바산업 — 결손 누적, 흑자 전환, 미인식 자산의 인식 (제1012호 문단 37)")
    print("    연도    세전손익   결손금 잔액   당기법인세   이연법인세   법인세비용   당기순손익   유효세율")
    for year, pretax, convincing in years:
        if pretax < 0:
            loss_pool += -pretax
            current_tax = 0
        else:
            used = min(pretax, loss_pool)
            loss_pool -= used
            current_tax = (pretax - used) * TAX_RATE
        target_asset = loss_pool * TAX_RATE if convincing else 0
        deferred_tax = recognised_asset - target_asset
        recognised_asset = target_asset
        tax_expense = current_tax + deferred_tax
        net = pretax - tax_expense
        rate = f"{tax_expense / pretax:>7.1%}" if pretax > 0 else "     - "
        print(f"    {year}   {won(pretax)}    {won(loss_pool)}     {won(current_tax)}     {won(deferred_tax)}     {won(tax_expense)}     {won(net)}    {rate}")
    print(f"    20X3 말 이연법인세자산 {recognised_asset:,.0f} (남은 결손금 {loss_pool:,.0f} x {TAX_RATE:.0%})")
    print()


def main():
    three_companies()
    expiry_effect()
    remeasurement_dara()
    remeasurement_maba()


if __name__ == "__main__":
    main()
