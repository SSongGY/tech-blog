"""결함 M1 — 제주 추가 요금 요구사항을 구현하지 않았다."""


def shipping_fee(amount, region):
    if amount >= 50000:
        fee = 0
    else:
        fee = 3000
    return fee
