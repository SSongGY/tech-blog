"""투자부동산의 처분과 제3자 보상.

K-IFRS 제1040호 문단 66~73 을 가상 회사 마바개발로 계산한다.
- 처분손익 = 순처분금액 - 장부금액 (문단 69)
- 처분대가는 제1115호 거래가격 규정으로 산정한다 (문단 70)
- 손상, 보험금, 대체 건물은 별개의 경제적 사건이다 (문단 72·73)
금액 단위는 백만원이다.
"""


def print_title(title):
    print()
    print(title)


def print_dataset():
    print("[0] 가상 회사 마바개발 — 원가모형을 쓰는 투자부동산 두 건")
    print("    A 상가  원가 2,500 · 감가상각누계액 500 · 장부금액 2,000")
    print("            20X1-12-31 매각. 통제 이전 시점에 1,000 수령")
    print("            나머지 1,800 은 2년 뒤 20X3-12-31 수령")
    print("            매수자에게 2년 신용을 줄 때 쓰는 할인율 8%")
    print("            중개수수료 등 처분부대원가 50")
    print("    B 창고  장부금액 1,200")
    print("            20X1-11 화재로 회수가능액 200 으로 떨어짐")
    print("            보험사가 20X2-03 에 보험금 900 지급을 확정")
    print("            20X2 중 같은 자리에 새 창고를 1,500 에 신축")


def disposal_case():
    print_title("[1] A 상가 처분 — 대가를 제1115호로 산정한다 (문단 69·70)")
    carrying = 2500.0 - 500.0
    upfront = 1000.0
    deferred = 1800.0
    rate = 0.08
    years = 2
    selling_cost = 50.0

    # 대가 중 2년 뒤 받는 몫에는 매수자에게 빌려준 돈의 이자가 섞여 있다
    deferred_pv = deferred / (1 + rate) ** years
    consideration = upfront + deferred_pv
    net_proceeds = consideration - selling_cost
    gain = net_proceeds - carrying
    print(f"    즉시 수령                          {upfront:10,.2f}")
    print(f"    2년 뒤 1,800 의 현재가치 (8%)        {deferred_pv:10,.2f}")
    print(f"    처분대가 (거래가격)                  {consideration:10,.2f}")
    print(f"    (-) 처분부대원가                     {selling_cost:10,.2f}")
    print(f"    순처분금액                          {net_proceeds:10,.2f}")
    print(f"    (-) 장부금액                         {carrying:10,.2f}")
    print(f"    처분이익 (20X1 당기손익)             {gain:10,.2f}")

    nominal_gain = upfront + deferred - selling_cost - carrying
    print_title("[2] 명목 금액을 그대로 대가로 쓰면")
    print(f"    명목 대가 합계                      {upfront + deferred:10,.2f}")
    print(f"    처분이익                            {nominal_gain:10,.2f}")
    print(f"    차이 (뒤 2년의 이자수익이 처분이익으로 당겨진 몫)  {nominal_gain - gain:,.2f}")

    print_title("[3] 미수금에서 나오는 이자수익 — 처분이익과 다른 줄")
    balance = deferred_pv
    print("    연차   기초 미수금     이자수익     수령액    기말 미수금")
    total_interest = 0.0
    for year in range(2, 2 + years):
        interest = balance * rate
        received = deferred if year == 1 + years else 0.0
        closing = balance + interest - received
        if abs(closing) < 0.005:
            closing = 0.0
        total_interest += interest
        print(f"    20X{year}  {balance:12,.2f} {interest:12,.2f} {received:10,.2f} {closing:12,.2f}")
        balance = closing
    print(f"    이자수익 합계                      {total_interest:,.2f}")
    print(f"    처분이익 {gain:,.2f} + 이자수익 {total_interest:,.2f} = {gain + total_interest:,.2f}"
          f"  (명목 처분이익 {nominal_gain:,.2f} 과 같다)")


def fire_case():
    print_title("[4] B 창고 화재 — 세 사건을 따로 적는다 (문단 72·73)")
    carrying = 1200.0
    recoverable = 200.0
    insurance = 900.0
    rebuild = 1500.0
    impairment = carrying - recoverable
    print("    사건                    기준서         시점      당기손익     재무상태표")
    print(f"    손상                    제1036호       20X1   {-impairment:10,.2f}   B 창고 {recoverable:,.0f}")
    print(f"    보험금                  문단 72        20X2   {insurance:10,.2f}   미수금 {insurance:,.0f}")
    print(f"    새 창고 신축            문단 20~29     20X2   {0:10,.2f}   새 창고 {rebuild:,.0f}")

    print_title("[5] 상계하면 무엇이 사라지는가")
    print("                          분리해 적음      손상과 보험금을 상계")
    netted = -(impairment - insurance)
    print(f"    20X1 당기손익           {-impairment:10,.2f}      {netted:10,.2f}")
    print(f"    20X2 당기손익           {insurance:10,.2f}      {0:10,.2f}")
    print(f"    2년 합계                {insurance - impairment:10,.2f}      {netted:10,.2f}")
    print("    상계하면 20X1 에 아직 확정되지 않은 보험금 900 이 미리 들어온다.")
    print("    새 창고 원가 1,500 에서 보험금을 빼도 안 된다. 원가는 문단 20~29 로 따로 정한다.")


def main():
    print_dataset()
    disposal_case()
    fire_case()


if __name__ == "__main__":
    main()
