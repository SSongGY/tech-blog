"""협상에 의한 계약체결기준(재정경제부계약예규 제40호, 2026.1.2. 시행)의
협상적격자 선정(제8조)과 입찰가격 평점(별표 주1 가)을 가상의 입찰자로 계산한다.

- 배점: 별표 기본값 기술 70 / 가격 30
- 협상적격자: 입찰가격 <= 사업예산 그리고 기술점수 >= 기술 배점한도의 85%
- 가격 평점(추정가격 80% 이상 입찰): 배점한도 x 최저입찰가격 / 해당입찰가격
- SW 사업에서 추정가격 80% 미만 입찰: 배점한도의 30%
- 최저입찰가격: 유효한 입찰자 중 최저. 추정가격 70% 미만이면 70%로 계산
- 평점은 소수점 다섯째 자리에서 반올림
- 협상순서: 합산점수 고득점순, 같으면 기술점수 높은 순

금액 단위는 백만 원. 사업예산으로 평가하므로 비교 기준은 부가가치세 포함 추정가격이다.
"""
from decimal import ROUND_HALF_UP, Decimal

TECH_LIMIT = Decimal("70")
PRICE_LIMIT = Decimal("30")
BUDGET = Decimal("1100")          # 추정가격 1,000 + 부가가치세 100
QUALIFY_RATIO = Decimal("0.85")
SW_LOW_BID_RATIO = Decimal("0.80")
FLOOR_RATIO = Decimal("0.70")

BIDDERS = [
    # (이름, 기술능력평가 점수, 입찰가격)
    ("A", Decimal("64.1"), Decimal("1045")),
    ("B", Decimal("61.2"), Decimal("935")),
    ("C", Decimal("58.8"), Decimal("902")),
    ("D", Decimal("60.0"), Decimal("825")),
    ("E", Decimal("66.0"), Decimal("1155")),
]


def round4(value):
    return value.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def price_scores(bidders):
    valid = [b for b in bidders if b[2] <= BUDGET]
    lowest = max(min(b[2] for b in valid), BUDGET * FLOOR_RATIO)
    scores = {}
    for name, _, bid in valid:
        if bid < BUDGET * SW_LOW_BID_RATIO:
            scores[name] = round4(PRICE_LIMIT * Decimal("0.30"))
        else:
            scores[name] = round4(PRICE_LIMIT * lowest / bid)
    return lowest, scores


def evaluate(title, bidders):
    print(f"\n[{title}]")
    lowest, scores = price_scores(bidders)
    tech_cut = TECH_LIMIT * QUALIFY_RATIO
    print(f"    최저입찰가격 {lowest} · 기술 하한 {tech_cut} · 사업예산 {BUDGET} · 80% 선 {BUDGET * SW_LOW_BID_RATIO}")
    print("    입찰자  기술     입찰가   예산대비  가격평점   합산      판정")
    ranked = []
    for name, tech, bid in bidders:
        ratio = f"{bid / BUDGET * 100:6.1f}%"
        if bid > BUDGET:
            print(f"    {name:<6} {tech:>5} {bid:>9} {ratio}        -        -   예산 초과 — 제외")
            continue
        price = scores[name]
        total = tech + price
        if tech < tech_cut:
            verdict = "기술 85% 미달"
        else:
            verdict = "협상적격자"
            ranked.append((total, tech, name))
        print(f"    {name:<6} {tech:>5} {bid:>9} {ratio} {price:>9} {total:>8}   {verdict}")
    ranked.sort(reverse=True)
    order = " → ".join(f"{name}({total})" for total, _, name in ranked)
    print(f"    협상순서: {order}")


def main():
    evaluate("1. 다섯 입찰자 모두", BIDDERS)
    evaluate("2. 80% 미만으로 낸 D 가 없었다면", [b for b in BIDDERS if b[0] != "D"])


if __name__ == "__main__":
    main()
