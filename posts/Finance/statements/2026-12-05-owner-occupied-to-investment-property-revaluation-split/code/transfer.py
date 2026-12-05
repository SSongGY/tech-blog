"""자가사용부동산을 공정가치모형 투자부동산으로 대체할 때의 차액 배분.

가상 회사 파하산업이 사옥·물류센터로 쓰던 건물 네 동을 임대용으로 돌린다.
기업회계기준서 제1040호 문단 61·62에 따라 대체 시점의 장부금액과 공정가치의
차액을 제1016호 재평가처럼 당기손익(PL)과 기타포괄손익(OCI)으로 나눈다.
단위: 억원.
"""

from dataclasses import dataclass

TRANSFER_YEAR = 10          # 취득 후 10년째 말에 자가사용을 끝낸다 (문단 57 ⑶)
USEFUL_LIFE = 30


@dataclass
class Building:
    name: str
    cost: float
    fair_value: float               # 용도 변경 시점 공정가치
    impairment_year: int = 0        # 손상을 인식한 연도 말 (0이면 없음)
    impairment_loss: float = 0.0
    revalued_carrying: float = 0.0  # 제1016호 재평가모형이면 대체 직전 장부금액
    surplus: float = 0.0            # 그때의 재평가잉여금 잔액


def carrying_amounts(b: Building) -> tuple[float, float]:
    """대체 시점까지 감가상각·손상을 반영한 장부금액과, 손상이 없었을 때의 장부금액.

    문단 62는 대체 시점까지 감가상각하고 손상차손을 인식한 뒤에 차액을 재라고 한다.
    """
    if b.revalued_carrying:
        return b.revalued_carrying, b.revalued_carrying
    annual = b.cost / USEFUL_LIFE
    without = b.cost - annual * TRANSFER_YEAR
    if not b.impairment_year:
        return without, without
    at_impairment = b.cost - annual * b.impairment_year - b.impairment_loss
    remaining = USEFUL_LIFE - b.impairment_year
    # 손상 뒤에는 줄어든 장부금액을 남은 내용연수로 나눠 상각한다
    after = at_impairment - at_impairment / remaining * (TRANSFER_YEAR - b.impairment_year)
    return after, without


def split_difference(carrying, without_impairment, fair_value, surplus):
    """문단 62 ⑴·⑵ — 차액을 당기손익과 기타포괄손익으로 나눈다."""
    diff = fair_value - carrying
    if diff < 0:
        to_oci = -min(-diff, surplus)          # ⑴ 재평가잉여금 한도까지 먼저 OCI
        return diff - to_oci, to_oci + 0.0     # + 0.0 은 -0.0 표시를 막는다
    reversal_room = max(0.0, without_impairment - carrying)
    to_pl = min(diff, reversal_room)           # ⑵(가) 손상차손 환입 한도까지 PL
    return to_pl, diff - to_pl                 # ⑵(나) 나머지는 재평가잉여금


BUILDINGS = [
    Building("가동 사옥", cost=300, fair_value=260),
    Building("나동 물류센터", cost=300, fair_value=260, impairment_year=6, impairment_loss=30),
    Building("다동 연구소", cost=300, fair_value=180, revalued_carrying=230, surplus=40),
    Building("라동 창고", cost=300, fair_value=170),
]


def main():
    print(f"[1] 대체 시점 장부금액 — 취득 원가 300, 내용연수 {USEFUL_LIFE}년, "
          f"{TRANSFER_YEAR}년째 말 대체 (단위: 억원)")
    print(f"{'건물':>14}{'측정 모형':>12}{'손상 이력':>12}{'장부금액':>10}{'손상 없었다면':>14}")
    print("-" * 66)
    rows = []
    for b in BUILDINGS:
        carrying, without = carrying_amounts(b)
        model = "재평가모형" if b.revalued_carrying else "원가모형"
        history = f"{b.impairment_year}년째 {b.impairment_loss:.0f}" if b.impairment_year else "없음"
        print(f"{b.name:>14}{model:>12}{history:>12}{carrying:>10.1f}{without:>14.1f}")
        rows.append((b, carrying, without))

    print()
    print("[2] 공정가치와의 차액 배분 — 문단 62 (단위: 억원)")
    print(f"{'건물':>14}{'공정가치':>10}{'차액':>9}{'잉여금 잔액':>12}{'당기손익':>10}{'기타포괄손익':>13}")
    print("-" * 72)
    total_pl = total_oci = 0.0
    for b, carrying, without in rows:
        pl, oci = split_difference(carrying, without, b.fair_value, b.surplus)
        total_pl += pl
        total_oci += oci
        print(f"{b.name:>14}{b.fair_value:>10.1f}{b.fair_value - carrying:>+9.1f}"
              f"{b.surplus:>12.1f}{pl:>+10.1f}{oci:>+13.1f}")
    print(f"{'합계':>14}{'':>10}{'':>9}{'':>12}{total_pl:>+10.1f}{total_oci:>+13.1f}")

    # 가동의 대체 뒤 — 공정가치 변동은 당기손익 (문단 35), 처분 시 잉여금은 이익잉여금으로 직접
    gana = BUILDINGS[0]
    carrying, without = carrying_amounts(gana)
    _, surplus_created = split_difference(carrying, without, gana.fair_value, 0.0)
    next_fv, sale_price = 240.0, 250.0
    print()
    print("[3] 가동 사옥 — 대체 뒤 공정가치 변동과 처분 (단위: 억원)")
    print(f"{'시점':>18}{'장부금액':>10}{'당기손익':>10}{'기타포괄손익':>13}{'잉여금 잔액':>12}")
    print("-" * 63)
    print(f"{'대체일':>18}{gana.fair_value:>10.1f}{0.0:>+10.1f}{surplus_created:>+13.1f}"
          f"{surplus_created:>12.1f}")
    print(f"{'1년 뒤 공정가치 평가':>18}{next_fv:>10.1f}{next_fv - gana.fair_value:>+10.1f}"
          f"{0.0:>+13.1f}{surplus_created:>12.1f}")
    print(f"{'2년째 매각':>18}{0.0:>10.1f}{sale_price - next_fv:>+10.1f}{0.0:>+13.1f}{0.0:>12.1f}")
    print(f"  매각 때 재평가잉여금 {surplus_created:.1f}은 당기손익을 거치지 않고 이익잉여금으로 대체할 수 있다")
    print(f"  가동 관련 당기손익 누계: {next_fv - gana.fair_value + sale_price - next_fv:+.1f}, "
          f"매각가 - 대체 직전 장부금액: {sale_price - carrying:+.1f}")


if __name__ == "__main__":
    main()
