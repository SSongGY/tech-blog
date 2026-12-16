"""가상 IT 서비스의 TAM-SAM-SOM 을 하향식·상향식으로 따로 추정하고 서로 검산한다.

모든 입력값은 계산 구조를 보이기 위한 가상 값이다. 실제 시장 통계가 아니다.
금액 단위는 억 원이다. 표준 라이브러리만 쓴다.
"""
import platform

ACV = 0.12  # 고객당 연간 계약 금액 1,200만 원 = 0.12억 원


def top_down():
    # 업계 보고서의 큰 숫자에서 출발해 비율 가정을 곱한다
    report_market = 6000.0        # 업계 보고서: 중소기업 업무용 SaaS 전체 (가상)
    serviceable_ratio = 0.30      # 제조업·클라우드형만 제공
    obtainable_ratio = 0.05       # 3년 안에 얻을 수 있다고 가정한 비율
    tam = report_market
    sam = tam * serviceable_ratio
    som = sam * obtainable_ratio
    print("[하향식] 업계 보고서 × 비율 가정")
    print(f"  TAM = 보고서 시장 {report_market:,.0f}")
    print(f"  SAM = TAM × {serviceable_ratio:.0%} = {sam:,.1f}")
    print(f"  SOM = SAM × {obtainable_ratio:.0%} = {som:,.1f}")
    return tam, sam, som


def bottom_up():
    # 고객 단위 숫자에서 출발해 곱해 올라간다. 값마다 나오는 시스템을 적는다
    target_firms = 15000          # 공공 통계: 대상 업종 사업체 수 (가상)
    cloud_ready_ratio = 0.60      # 설문·웹 로그: 클라우드형을 받아들이는 비율 (가상)
    leads_per_year = 3000         # 영업 파이프라인(CRM): 연간 리드 수 (가상)
    win_rate = 0.04               # CRM: 리드 → 계약 전환율 (가상)
    churn_rate = 0.10             # 과금 시스템: 연간 해지율 (가상)
    years = 3

    tam = target_firms * ACV
    sam_firms = target_firms * cloud_ready_ratio
    sam = sam_firms * ACV

    customers = 0.0
    print("[상향식] 고객 수 × 고객당 매출")
    print(f"  TAM = {target_firms:,}곳 × {ACV}억 = {tam:,.1f}")
    print(f"  SAM = {sam_firms:,.0f}곳 × {ACV}억 = {sam:,.1f}")
    for year in range(1, years + 1):
        # 해지를 먼저 빼고 신규를 더한다. 해지를 빼먹으면 SOM 이 부풀어 오른다
        customers = customers * (1 - churn_rate) + leads_per_year * win_rate
        print(f"    {year}년차 말 고객 = {customers:,.1f}곳")
    som = customers * ACV
    print(f"  SOM = {customers:,.1f}곳 × {ACV}억 = {som:,.1f}  (SAM 의 {som / sam:.1%})")
    return tam, sam, som


def last_year_share(sam_this_year):
    # HubSpot 이 제시하는 방식: 작년 점유율을 올해 SAM 에 곱한다
    revenue_last_year = 30.0      # 과금 시스템: 작년 매출 (가상)
    sam_last_year = 1000.0        # 작년에 같은 방식으로 추정한 SAM (가상)
    share = revenue_last_year / sam_last_year
    som = share * sam_this_year
    print("[작년 점유율 방식] 작년 매출 ÷ 작년 SAM × 올해 SAM")
    print(f"  점유율 = {revenue_last_year} ÷ {sam_last_year:,.0f} = {share:.1%}")
    print(f"  SOM = {share:.1%} × {sam_this_year:,.1f} = {som:,.1f}")
    return som


def main():
    print(f"Python {platform.python_version()}")
    print("단위: 억 원. 모든 입력은 가상 값")
    print()
    td = top_down()
    print()
    bu = bottom_up()
    print()
    ly = last_year_share(bu[1])
    print()
    print("[검산] 하향식 ÷ 상향식")
    for name, a, b in zip(["TAM", "SAM", "SOM"], td, bu):
        print(f"  {name}  하향식 {a:>8,.1f}  상향식 {b:>8,.1f}  배율 {a / b:.2f}")
    print(f"  SOM 의 SAM 대비 비율  하향식 {td[2] / td[1]:.1%}  상향식 {bu[2] / bu[1]:.1%}")
    print(f"  SOM 세 값  하향식 {td[2]:.1f}  상향식 {bu[2]:.1f}  작년 점유율 {ly:.1f}")


if __name__ == "__main__":
    main()
