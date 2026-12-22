"""결함 M3 — 배송 지역이 비어 들어오는 경우를 생각하지 않았다."""


def shipping_fee(amount, region):
    if amount >= 50000:
        fee = 0
    else:
        fee = 3000
    if region.strip() == "제주":
        fee = fee + 3000
    return fee
