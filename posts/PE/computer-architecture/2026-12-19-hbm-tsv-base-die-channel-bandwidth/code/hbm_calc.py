"""HBM 개념 글의 수치를 1차 자료 값만 넣어 다시 계산한다.

출처는 두 가지뿐이다.
- SK hynix, Hot Chips 26 발표(2014-08) — 쪽 번호를 주석에 적는다
- JEDEC HBM3(2022-01-27)·HBM4(2025-04-16) 표준 발표문

자료에 적힌 값(stated)과 이 스크립트가 계산한 값(calc)을 나란히 찍어,
대역폭·접근 단위·채널 폭·용량이 어떤 곱셈에서 나오는지 보인다.
"""

import platform

# (이름, 데이터 핀 수, 핀당 속도 Gbps, 자료에 적힌 대역폭 GB/s, 근거)
# 핀당 속도가 자료에 없으면 None 으로 두고 대역폭에서 역산한다
INTERFACES = [
    ("DDR3 64비트 채널", 64, 1.6, 12.8, "SK hynix 5쪽"),
    ("DDR3 x8 칩", 8, None, 2, "SK hynix 14쪽"),
    ("GDDR5 x32 칩", 32, None, 28, "SK hynix 14쪽"),
    ("HBM 1세대", 1024, 1.0, 128, "SK hynix 12쪽"),
    ("HBM 2세대(2014 계획)", 1024, 2.0, 256, "SK hynix 12쪽"),
    ("HBM3", 1024, 6.4, 819, "JEDEC HBM3 발표"),
    ("HBM4", 2048, 8.0, 2000, "JEDEC HBM4 발표(2TB/s)"),
]

# (이름, I/O 폭, 프리페치) — SK hynix 14쪽 표
GRANULARITY = [
    ("DDR3 (x8)", 8, 8, 8),
    ("GDDR5 (x32)", 32, 8, 32),
    ("4단 HBM (x1024)", 1024, 2, 256),
]

# (이름, 인터페이스 폭, 독립 채널 수, 채널당 의사 채널 수, 근거)
CHANNELS = [
    ("HBM 1세대", 1024, 8, None, "SK hynix 9쪽"),
    ("HBM3", 1024, 16, 2, "JEDEC HBM3 발표"),
    ("HBM4", 2048, 32, 2, "JEDEC HBM4 발표"),
]

# (이름, 다이 밀도 Gb, 적층 높이, 자료에 적힌 용량 GB)
CAPACITY = [
    ("HBM 1세대", 2, 4, 1),
    ("HBM 2세대(2014 계획) 4단", 8, 4, 4),
    ("HBM 2세대(2014 계획) 8단", 8, 8, 8),
    ("HBM3 최소", 8, 4, 4),
    ("HBM3·HBM4 최대", 32, 16, 64),
]


def bandwidth_gbytes(pins, gbps):
    # 비트를 바이트로 바꾸려고 8로 나눈다. 대역폭 공식의 전부다
    return pins * gbps / 8


def main():
    print(f"Python {platform.python_version()}")

    print("\n== 1. 대역폭 = 핀 수 × 핀당 속도 ÷ 8")
    for name, pins, gbps, stated, src in INTERFACES:
        if gbps is None:
            gbps = stated * 8 / pins
            print(f"  {name:<22} 핀 {pins:>5} × {gbps:>4.1f} Gbps(역산) ÷ 8 = {stated:>7.1f} GB/s  [{src}]")
            continue
        calc = bandwidth_gbytes(pins, gbps)
        print(f"  {name:<22} 핀 {pins:>5} × {gbps:>4.1f} Gbps ÷ 8 = {calc:>7.1f} GB/s  자료 {stated} GB/s  [{src}]")

    print("\n== 2. 128GB/s를 얻는 두 가지 길")
    target = 128
    print(f"  핀 64개로 얻으려면 핀당 {target * 8 / 64:.0f} Gbps 가 필요하다")
    print(f"  핀당 1Gbps 로 얻으려면 핀 {target * 8 / 1:.0f}개가 필요하다")
    print(f"  DDR3 64비트 채널(12.8GB/s)로는 {target / 12.8:.0f}개 채널이 필요하다")

    print("\n== 3. 접근 단위 = I/O 폭 × 프리페치 ÷ 8  [SK hynix 14쪽]")
    for name, width, prefetch, stated in GRANULARITY:
        calc = width * prefetch // 8
        print(f"  {name:<16} {width:>5} × {prefetch} ÷ 8 = {calc:>4} 바이트  자료 {stated} 바이트")

    print("\n== 4. 채널 하나의 폭 = 인터페이스 폭 ÷ 독립 채널 수")
    for name, width, ch, pc, src in CHANNELS:
        line = f"  {name:<10} {width:>5} ÷ {ch:>2} = 채널당 {width // ch:>3}비트"
        if pc:
            line += f", 의사 채널 {ch} × {pc} = {ch * pc}개"
        print(line + f"  [{src}]")

    print("\n== 5. 스택 용량 = 다이 밀도 × 적층 높이 ÷ 8")
    for name, gbit, high, stated in CAPACITY:
        calc = gbit * high / 8
        print(f"  {name:<26} {gbit:>2}Gb × {high:>2}단 ÷ 8 = {calc:>4.0f} GB  자료 {stated} GB")

    print("\n== 6. I/O 전력 효율 (DDR3 x16 = 1.0 기준 비율)  [SK hynix 8쪽]")
    ratio = {"DDR3 x16": 1.0, "DDR4 x16": 0.63, "GDDR5 x32": 0.55, "HBM": 0.32}
    for name, value in ratio.items():
        print(f"  {name:<10} {value:.2f}")
    print(f"  HBM ÷ GDDR5 = {ratio['HBM'] / ratio['GDDR5 x32']:.3f} → {1 - ratio['HBM'] / ratio['GDDR5 x32']:.0%} 감소 (자료 42%)")

    print("\n== 7. 128GB/s 기준 DDR3 대비 HBM  [SK hynix 7쪽]")
    print(f"  패키지 크기(다이 기준)  42 ÷ 117  = {42 / 117:.1%}  (자료 36%)")
    print(f"  128GB/s당 면적         42 ÷ 3744 = {42 / 3744:.1%}  (자료 11%)")
    print(f"  128GB/s당 전력         3.3 ÷ 6.4 = {3.3 / 6.4:.1%}  (자료 51%)")


if __name__ == "__main__":
    main()
