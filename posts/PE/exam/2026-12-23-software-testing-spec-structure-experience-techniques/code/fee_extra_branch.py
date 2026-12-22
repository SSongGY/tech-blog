"""결함 M2 — 명세에 없는 고액 주문 할증 갈래가 남아 있다."""


def shipping_fee(amount, region):
    if amount >= 50000:
        fee = 0
    else:
        fee = 3000
    if region == "제주":
        fee = fee + 3000
    if amount > 300000:
        fee = fee + 2000
    return fee
