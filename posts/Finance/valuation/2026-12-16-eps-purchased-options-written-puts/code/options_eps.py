"""매입옵션과 매도풋옵션의 희석주당이익 — K-IFRS 제1033호 문단 45~47·62·63, 적용지침 A10.

가상 회사 사아물산이 자기 보통주에 대한 옵션 네 가지를 가지고 있다.
  - 매도콜: 임직원에게 부여한 주식매입권 (문단 45~47, 자기주식법)
  - 매도풋: 기업이 정해진 가격에 자기주식을 사 줘야 하는 계약 (문단 63)
  - 매입콜·매입풋: 기업이 사 둔 옵션 (문단 62, 반희석이라 제외)
순이익과 기본 유통보통주식수는 3년 동안 같게 두고 평균시장가격만 바꾼다.
"""

EOK = 100_000_000

NET_INCOME = 50 * EOK
BASIC_SHARES = 5_000_000

WRITTEN_CALL = {"shares": 300_000, "strike": 9_000}
WRITTEN_PUT = {"shares": 400_000, "strike": 12_000}
PURCHASED_CALL = {"shares": 200_000, "strike": 8_000}
PURCHASED_PUT = {"shares": 200_000, "strike": 13_000}

AVG_PRICES = [("20X1", 10_000), ("20X2", 14_000), ("20X3", 8_000)]


def written_call_increment(n, strike, avg):
    # 문단 45~46: 행사대금으로 평균시장가격에 살 수 있는 주식을 뺀 나머지가 무상 발행분
    if avg <= strike:
        return 0.0  # 문단 47: 내가격일 때만 희석
    return n - n * strike / avg


def written_put_increment(n, strike, avg):
    # 문단 63: 풋 이행자금을 마련하려고 평균시장가격에 발행하는 주식 - 되사들이는 주식
    if strike <= avg:
        return 0.0  # 내가격(행사가격 > 평균시장가격)일 때만
    return n * strike / avg - n


def purchased_call_effect(n, strike, avg):
    # 설명용: 넣는다고 가정하면 기업이 주식을 사들이므로 분모가 줄어든다 (문단 62가 제외하는 이유)
    if avg <= strike:
        return 0.0
    return -(n - n * strike / avg)


def purchased_put_effect(n, strike, avg):
    # 설명용: 기업이 주식을 팔아 받은 돈으로 평균시장가격에 되사면 분모가 줄어든다
    if strike <= avg:
        return 0.0
    return -(n * strike / avg - n)


def main():
    print("[1] 사아물산의 옵션 (예제 가정) — 순이익 50억원, 기본 유통보통주식수 5,000,000주")
    for name, c, rule in [
        ("매도콜(부여한 주식매입권)", WRITTEN_CALL, "평균주가 > 행사가격이면 포함 (문단 45~47)"),
        ("매도풋", WRITTEN_PUT, "행사가격 > 평균주가이면 포함 (문단 63)"),
        ("매입콜", PURCHASED_CALL, "포함하지 않음 (문단 62)"),
        ("매입풋", PURCHASED_PUT, "포함하지 않음 (문단 62)"),
    ]:
        print(f"  {name:<16}{c['shares']:>10,}주  행사가격 {c['strike']:>7,}원  {rule}")
    print()

    print("[2] 적용지침 A10 숫자로 매도풋 계산 확인")
    n, k, avg = 120, 35, 28
    issued = n * k / avg
    print(f"  풋 {n}단위, 행사가격 {k}원, 평균시장가격 {avg}원")
    print(f"  풋 의무 {n * k:,}원을 마련하려고 발행한다고 보는 주식 {issued:,.0f}주")
    print(f"  되사들이는 주식 {n}주 → 증분주식 {issued - n:,.0f}주")
    print()

    print("[3] 연도별 증분주식 — 평균시장가격만 바뀐다")
    print(f"  {'연도':<6}{'평균주가':>10}{'매도콜 증분':>14}{'매도풋 증분':>14}{'증분 합계':>14}")
    rows = []
    for year, avg in AVG_PRICES:
        call = written_call_increment(WRITTEN_CALL["shares"], WRITTEN_CALL["strike"], avg)
        put = written_put_increment(WRITTEN_PUT["shares"], WRITTEN_PUT["strike"], avg)
        rows.append((year, avg, call, put))
        print(f"  {year:<6}{avg:>10,}{call:>14,.0f}{put:>14,.0f}{call + put:>14,.0f}")
    print()

    print("[4] 연도별 기본 EPS와 희석 EPS")
    basic = NET_INCOME / BASIC_SHARES
    print(f"  {'연도':<6}{'기본 EPS':>10}{'희석 분모':>14}{'희석 EPS':>12}{'희석률':>9}  들어간 옵션")
    for year, avg, call, put in rows:
        den = BASIC_SHARES + call + put
        dil = NET_INCOME / den
        parts = [p for p, v in (("매도콜", call), ("매도풋", put)) if v > 0]
        print(f"  {year:<6}{basic:>10,.2f}{den:>14,.0f}{dil:>12,.2f}{(basic - dil) / basic:>9.2%}  "
              f"{', '.join(parts) if parts else '없음'}")
    print()

    print("[5] 매입옵션을 넣는다고 가정하면 — 분모가 줄어 EPS가 오른다 (그래서 문단 62가 뺀다)")
    print(f"  {'연도':<6}{'평균주가':>10}{'매입콜 효과':>14}{'매입풋 효과':>14}{'가정한 EPS':>12}")
    for year, avg, _, _ in rows:
        pc = purchased_call_effect(PURCHASED_CALL["shares"], PURCHASED_CALL["strike"], avg)
        pp = purchased_put_effect(PURCHASED_PUT["shares"], PURCHASED_PUT["strike"], avg)
        eps_if = NET_INCOME / (BASIC_SHARES + pc + pp)
        print(f"  {year:<6}{avg:>10,}{pc:>14,.0f}{pp:>14,.0f}{eps_if:>12,.2f}")
    print(f"  기본 EPS {basic:,.2f}원보다 낮아지는 해가 없다 → 반희석")


if __name__ == "__main__":
    main()
