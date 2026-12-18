"""해외사업장의 처분과 부분처분 — K-IFRS 제1021호 48·48A~48D·49.

가상 회사 가나전자가 미국 종속기업 가나USA 지분 80%와 베트남 관계기업
다라비나 지분 40%를 갖고 있다. 자본에 쌓인 해외사업환산차이 누계액이
처분 유형마다 어디로 가는지 계산한다. 금액 단위는 억원, 숫자는 예제용 가정이다.
"""

from fractions import Fraction

# 가나USA (종속기업, 지분 80%)
SUB_CTA_TOTAL = 100.0          # 가나USA 순자산 환산에서 생긴 누계 환산차이 총액
SUB_OWNERSHIP = Fraction(80, 100)

# 다라비나 (관계기업, 지분 40%) — 지분법으로 가나전자 몫만 자본에 쌓인다
ASSOC_CTA_SHARE = 40.0
ASSOC_OWNERSHIP = Fraction(40, 100)


def pct(fraction):
    return f"{float(fraction) * 100:.0f}%"


def print_start():
    parent_cta = SUB_CTA_TOTAL * float(SUB_OWNERSHIP)
    nci_cta = SUB_CTA_TOTAL - parent_cta
    print("[1] 처분 전 자본의 해외사업환산차이 누계액")
    print(f"  가나USA 지분 {pct(SUB_OWNERSHIP)}: 총 {SUB_CTA_TOTAL:.2f}억 = 지배기업 몫 {parent_cta:.2f}억 + 비지배지분 몫 {nci_cta:.2f}억")
    print(f"  다라비나 지분 {pct(ASSOC_OWNERSHIP)}: 지분법으로 잡힌 가나전자 몫 {ASSOC_CTA_SHARE:.2f}억")
    print()
    return parent_cta, nci_cta


def subsidiary_case(name, sold, keeps_control, parent_cta, nci_cta):
    """종속기업 지분을 sold 만큼 판다. 반환: (당기손익 재분류, 비지배지분으로 재귀속, 비지배지분 몫 제거)."""
    after = SUB_OWNERSHIP - sold
    if keeps_control:
        # 48C 첫 문장: 비례 몫을 비지배지분에 다시 귀속, 당기손익 없음
        moved = parent_cta * float(sold / SUB_OWNERSHIP)
        result = (0.0, moved, 0.0)
        rule = "48C — 지배력 유지, 비례 몫을 비지배지분에 다시 귀속"
    else:
        # 48·48A(1): 처분으로 보고 지배기업 몫 전부 재분류, 48B: 비지배지분 몫은 제거만
        result = (parent_cta, 0.0, nci_cta)
        rule = "48·48A(1)·48B — 처분으로 회계처리"
    print(f"  {name:<20}{pct(SUB_OWNERSHIP):>5} → {pct(after):>4}  "
          f"재분류 {result[0]:>6.2f}  비지배 재귀속 {result[1]:>6.2f}  비지배 몫 제거 {result[2]:>6.2f}  [{rule}]")
    return result


def associate_case(name, sold, keeps_influence):
    after = ASSOC_OWNERSHIP - sold
    if keeps_influence:
        # 48C 둘째 문장: 그 밖의 부분처분은 비례 몫만 재분류
        reclass = ASSOC_CTA_SHARE * float(sold / ASSOC_OWNERSHIP)
        rule = "48C·48D — 부분처분, 비례 몫만 재분류"
    else:
        # 48A(2): 남은 지분이 금융자산이면 처분으로 회계처리
        reclass = ASSOC_CTA_SHARE
        rule = "48A(2) — 남은 지분이 금융자산, 처분으로 회계처리"
    remaining = ASSOC_CTA_SHARE - reclass
    print(f"  {name:<20}{pct(ASSOC_OWNERSHIP):>5} → {pct(after):>4}  "
          f"재분류 {reclass:>6.2f}  자본에 남음 {remaining:>6.2f}  [{rule}]")
    return reclass


def impairment_case():
    print("[4] 손상 — 가나USA 장부금액을 30.00억 손상")
    print(f"  재분류 {0:.2f}억 — 손상차손 인식은 부분처분이 아니다 (문단 49)")
    print(f"  자본에 남은 누계액 {SUB_CTA_TOTAL:.2f}억 그대로")
    print()


def full_disposal_gain(parent_cta):
    """전부 처분 때 처분손익에 재분류액이 더해지는 모양."""
    net_assets = 500.0                             # 마감환율로 환산한 가나USA 순자산
    carrying_parent = net_assets * float(SUB_OWNERSHIP)
    proceeds = 450.0
    before = proceeds - carrying_parent
    print("[5] 전부 처분의 처분손익 — 재분류액이 더해진다 (문단 48)")
    print(f"  처분대가 {proceeds:.2f}억 − 지배기업 몫 순자산 {carrying_parent:.2f}억 = {before:.2f}억")
    print(f"  + 해외사업환산차이 재분류 {parent_cta:.2f}억 → 연결 당기손익 처분이익 {before + parent_cta:.2f}억")
    print("  (영업권·다른 기타포괄손익은 이 예제에 없다고 가정)")


def main():
    parent_cta, nci_cta = print_start()

    print("[2] 종속기업 가나USA 지분 처분")
    subsidiary_case("전부 처분", Fraction(80, 100), False, parent_cta, nci_cta)
    subsidiary_case("지배력 상실 (관계기업)", Fraction(50, 100), False, parent_cta, nci_cta)
    subsidiary_case("지배력 유지 부분처분", Fraction(20, 100), True, parent_cta, nci_cta)
    print()

    print("[3] 관계기업 다라비나 지분 처분")
    associate_case("유의적 영향력 유지", Fraction(10, 100), True)
    associate_case("금융자산으로 바뀜", Fraction(30, 100), False)
    print()

    impairment_case()
    full_disposal_gain(parent_cta)


if __name__ == "__main__":
    main()
