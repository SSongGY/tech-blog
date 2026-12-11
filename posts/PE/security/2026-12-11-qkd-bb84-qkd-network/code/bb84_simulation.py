"""BB84 의 기저 대조·도청 검출·키율 한계를 고전 확률 모델로 검산한다.

광자 하나를 (기저, 비트) 쌍으로 두고, 기저가 다르게 측정하면 결과가 0/1 반반이라는
BB84 원 논문의 규칙만 쓴다. 양자 상태를 계산하지 않으므로 '규칙이 맞으면 수치가 이렇게
나온다'를 확인하는 검산이다.

1) 도청 없음 — 기저가 일치해 남는 비율(약 1/2)과 오류율
2) 도청자가 모두 가로채 직교 기저로 재전송 — 오류율 1/4, 도청자가 아는 비트
3) 도청자가 무작위 기저로 가로채 재전송 — 오류율
4) 일부만 가로챌 때 오류율 = 가로챈 비율 / 4
5) 검사 비트 m 개를 공개 비교할 때 전부 가로챈 도청이 들키지 않을 확률 (3/4)^m
6) Shor-Preskill 키율 1 - 2H(Q) 와 0 이 되는 오류율
"""
import math
import random

RECTILINEAR = "R"   # 0도(0) / 90도(1)
DIAGONAL = "D"      # 45도(0) / 135도(1)
PHOTON_COUNT = 20_000
SEED = 20261211


def measure(prepared_basis: str, bit: int, measuring_basis: str, rng: random.Random) -> int:
    """같은 기저면 비트 그대로, 다른 기저면 0/1 이 반반(원 논문 II절의 켤레 기저 성질)."""
    if prepared_basis == measuring_basis:
        return bit
    return rng.randint(0, 1)


def run_bb84(rng: random.Random, intercept_ratio: float = 0.0, eve_strategy: str = "none") -> dict:
    sifted = errors = eve_correct = 0
    for _ in range(PHOTON_COUNT):
        alice_bit = rng.randint(0, 1)
        alice_basis = rng.choice((RECTILINEAR, DIAGONAL))
        photon_basis, photon_bit = alice_basis, alice_bit
        eve_bit = None
        if eve_strategy != "none" and rng.random() < intercept_ratio:
            eve_basis = RECTILINEAR if eve_strategy == "rectilinear" else rng.choice(
                (RECTILINEAR, DIAGONAL))
            eve_bit = measure(photon_basis, photon_bit, eve_basis, rng)
            photon_basis, photon_bit = eve_basis, eve_bit   # 측정한 결과로 새 광자를 보낸다
        bob_basis = rng.choice((RECTILINEAR, DIAGONAL))
        bob_bit = measure(photon_basis, photon_bit, bob_basis, rng)
        if bob_basis != alice_basis:
            continue                                        # 기저 대조에서 버린다
        sifted += 1
        errors += bob_bit != alice_bit
        if eve_bit is not None:
            eve_correct += eve_bit == alice_bit
    return {"sifted": sifted, "errors": errors, "eve_correct": eve_correct}


def binary_entropy(p: float) -> float:
    if p in (0.0, 1.0):
        return 0.0
    return -p * math.log2(p) - (1 - p) * math.log2(1 - p)


def shor_preskill_rate(qber: float) -> float:
    return 1 - 2 * binary_entropy(qber)


def find_zero_rate_qber() -> float:
    low, high = 0.0, 0.5
    for _ in range(60):
        mid = (low + high) / 2
        if shor_preskill_rate(mid) > 0:
            low = mid
        else:
            high = mid
    return low


def main() -> None:
    print(f"광자 {PHOTON_COUNT:,}개, 난수 시드 {SEED}")
    print()

    rng = random.Random(SEED)
    result = run_bb84(rng)
    print("[1] 도청 없음")
    print(f"    기저 일치로 남은 비트 {result['sifted']:,} / {PHOTON_COUNT:,}"
          f" = {result['sifted'] / PHOTON_COUNT:.4f}")
    print(f"    오류 {result['errors']}개, 오류율 {result['errors'] / result['sifted']:.4f}")
    print()

    for label, strategy in (("[2] 전부 가로채 직교 기저로 측정·재전송", "rectilinear"),
                            ("[3] 전부 가로채 무작위 기저로 측정·재전송", "random")):
        rng = random.Random(SEED)
        result = run_bb84(rng, intercept_ratio=1.0, eve_strategy=strategy)
        sifted = result["sifted"]
        print(label)
        print(f"    남은 비트 {sifted:,}, 오류 {result['errors']:,}, "
              f"오류율 {result['errors'] / sifted:.4f}")
        print(f"    도청자 비트가 Alice 와 같은 비율 {result['eve_correct'] / sifted:.4f}")
        print()

    print("[4] 가로챈 비율 f 별 오류율 (무작위 기저 도청) — 이론값 f/4")
    print("     f     오류율   f/4")
    for ratio in (0.1, 0.2, 0.4, 0.6, 0.8, 1.0):
        rng = random.Random(SEED)
        result = run_bb84(rng, intercept_ratio=ratio, eve_strategy="random")
        print(f"    {ratio:.1f}   {result['errors'] / result['sifted']:.4f}   {ratio / 4:.4f}")
    print()

    print("[5] 검사 비트 m 개를 공개 비교 — 전부 가로챈 도청이 들키지 않을 확률")
    print("     m    (3/4)^m       모의 실험(2만 회)")
    rng = random.Random(SEED)
    for checked in (1, 5, 10, 20, 50):
        trials = 20_000
        escaped = sum(all(rng.random() >= 0.25 for _ in range(checked)) for _ in range(trials))
        print(f"    {checked:3d}   {0.75 ** checked:.3e}    {escaped / trials:.3e}")
    needed = math.ceil(math.log(1e-6) / math.log(0.75))
    print(f"    들키지 않을 확률을 1e-6 아래로 내리는 최소 m = {needed}")
    print()

    print("[6] Shor-Preskill 키율 1 - 2H(Q) — 기저 대조 뒤 남은 비트 1개당 비밀키 비트")
    print("     Q      1-2H(Q)")
    for qber in (0.0, 0.01, 0.02, 0.05, 0.08, 0.10, 0.11, 0.12):
        print(f"    {qber:.2f}   {shor_preskill_rate(qber):+.4f}")
    print(f"    키율이 0 이 되는 Q = {find_zero_rate_qber():.6f}")


if __name__ == "__main__":
    main()
