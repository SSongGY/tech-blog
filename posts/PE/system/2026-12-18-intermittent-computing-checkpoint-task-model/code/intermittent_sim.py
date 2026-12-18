"""인터미턴트 실행 모의실험.

Alpaca 논문(Maeng·Colin·Lucia) 그림 1의 '자리별 곱셈'을 본떠, 비휘발성(NV) 변수
d·carry·prod[] 를 직접 고치는 루프를 네 가지 실행 모델로 돌린다.
정전은 '연산 하나가 끝난 직후'에만 일어난다고 두고, 그 위치를 전수로 바꿔 본다.
"""

import random

IN1 = [1, 2, 3, 4, 5, 6, 7, 8, 9]  # 987654321 의 자리를 아래 자리부터
MULTIPLIER = 7
EXPECTED = 987654321 * MULTIPLIER
OP_LIMIT = 20_000  # 이만큼 돌고도 안 끝나면 진행이 멈춘 것으로 본다


class PowerFail(Exception):
    pass


class Clock:
    """연산 수를 세고, 정해진 연산 직후에 정전을 일으킨다."""

    def __init__(self, fail_after=(), period=None):
        self.ops = 0
        self.fail_after = set(fail_after)
        self.period = period
        self.since_boot = 0
        self.failures = 0
        self.nv_writes = 0

    def tick(self, nv_write=False):
        self.ops += 1
        self.since_boot += 1
        if nv_write:
            self.nv_writes += 1
        if self.ops > OP_LIMIT:
            raise RuntimeError("no-progress")
        if self.ops in self.fail_after or (
            self.period and self.since_boot >= self.period
        ):
            self.since_boot = 0
            self.failures += 1
            raise PowerFail


def fresh_nv():
    return {"d": 0, "carry": 0, "prod": [0] * (len(IN1) + 1)}


def to_number(prod):
    return int("".join(str(x) for x in reversed(prod)))


def iteration_body(clock, nv, read_d, read_carry, write_carry, write_d):
    """한 자리를 처리한다. 읽기·쓰기 대상을 바꿔 끼워 모델마다 재사용한다."""
    d = read_d()
    clock.tick()
    a = IN1[d]
    c = read_carry()
    clock.tick()
    t = a * MULTIPLIER + c
    clock.tick()
    write_carry(t // 10)
    clock.tick(nv_write=True)
    nv["prod"][d] = t % 10  # prod 는 쓰기만 하므로 W-A-R 가 아니다
    clock.tick(nv_write=True)
    write_d(d + 1)
    clock.tick(nv_write=True)


def finish(clock, nv):
    nv["prod"][len(IN1)] = nv["carry"]
    clock.tick(nv_write=True)


def run_no_support(clock):
    """① 지원 없음 — 켜질 때마다 main() 처음부터. NV 도 처음부터 초기화한다."""
    while True:
        try:
            nv = fresh_nv()
            clock.tick(nv_write=True)
            while nv["d"] < len(IN1):
                iteration_body(
                    clock, nv,
                    lambda: nv["d"], lambda: nv["carry"],
                    lambda v: nv.__setitem__("carry", v),
                    lambda v: nv.__setitem__("d", v),
                )
            finish(clock, nv)
            return nv
        except PowerFail:
            continue


def run_checkpoint_volatile_only(clock):
    """② 체크포인트 — 루프 머리에서 휘발성 상태(PC)만 저장, NV 는 그대로 둔다."""
    nv = fresh_nv()
    while True:
        try:
            while nv["d"] < len(IN1):
                # 체크포인트: 재개 지점 = 이 루프 머리. NV 는 저장하지 않는다
                clock.tick(nv_write=True)
                iteration_body(
                    clock, nv,
                    lambda: nv["d"], lambda: nv["carry"],
                    lambda v: nv.__setitem__("carry", v),
                    lambda v: nv.__setitem__("d", v),
                )
            finish(clock, nv)
            return nv
        except PowerFail:
            continue


def run_checkpoint_versioned(clock):
    """③ 체크포인트 + 다중 버전 — W-A-R 인 NV 변수(d, carry)도 함께 저장·복원한다."""
    nv = fresh_nv()
    saved = {"d": 0, "carry": 0}
    while True:
        try:
            nv["d"], nv["carry"] = saved["d"], saved["carry"]
            clock.tick()
            while nv["d"] < len(IN1):
                saved = {"d": nv["d"], "carry": nv["carry"]}
                clock.tick(nv_write=True)
                clock.tick(nv_write=True)
                iteration_body(
                    clock, nv,
                    lambda: nv["d"], lambda: nv["carry"],
                    lambda v: nv.__setitem__("carry", v),
                    lambda v: nv.__setitem__("d", v),
                )
            finish(clock, nv)
            return nv
        except PowerFail:
            continue


def run_task_privatized(clock):
    """④ 태스크 + 사유화·2단계 커밋(Alpaca 4.2·4.3절의 순서를 따른다)."""
    nv = fresh_nv()
    buf = {"d": 0, "carry": 0}  # 사유화 버퍼(NV)
    commit_list = []  # (변수 이름) — 버퍼에서 원래 자리로 옮길 목록
    commit_ready = False

    def commit():
        nonlocal commit_ready, commit_list
        for name in commit_list:
            nv[name] = buf[name]
            clock.tick(nv_write=True)
        commit_list = []
        clock.tick(nv_write=True)  # end-index = 0
        commit_ready = False
        clock.tick(nv_write=True)

    while True:
        try:
            if commit_ready:  # 부팅 때 commit_ready 가 서 있으면 커밋부터 끝낸다
                commit()
            while nv["d"] < len(IN1):
                # 태스크 시작: W-A-R 변수만 버퍼로 복사
                buf["d"] = nv["d"]
                clock.tick(nv_write=True)
                buf["carry"] = nv["carry"]
                clock.tick(nv_write=True)
                iteration_body(
                    clock, nv,
                    lambda: buf["d"], lambda: buf["carry"],
                    lambda v: buf.__setitem__("carry", v),
                    lambda v: buf.__setitem__("d", v),
                )
                # 1단계 pre_commit: 목록을 채우고 commit_ready 를 세운다
                commit_list = ["d", "carry"]
                clock.tick(nv_write=True)
                commit_ready = True
                clock.tick(nv_write=True)
                commit()  # 2단계
            finish(clock, nv)
            return nv
        except PowerFail:
            commit_list = commit_list if commit_ready else []
            continue


MODELS = [
    ("① 지원 없음(main 재시작)", run_no_support),
    ("② 체크포인트(휘발성만)", run_checkpoint_volatile_only),
    ("③ 체크포인트+다중 버전", run_checkpoint_versioned),
    ("④ 태스크+사유화·커밋", run_task_privatized),
]


def main():
    print(f"계산: 987654321 x {MULTIPLIER} = {EXPECTED}")

    print("\n[1] 정전 없이 한 번 — 연산 수와 NV 쓰기 수")
    baseline = {}
    for name, run in MODELS:
        clock = Clock()
        result = to_number(run(clock)["prod"])
        baseline[name] = clock.ops
        print(f"  {name:<20} 결과 {result}  연산 {clock.ops:>3}  NV 쓰기 {clock.nv_writes:>3}")

    print("\n[2] 정전 1회 — 위치를 연산 1번부터 끝까지 전부 바꿔 본다")
    for name, run in MODELS:
        wrong = []
        for k in range(1, baseline[name] + 1):
            got = to_number(run(Clock(fail_after=[k]))["prod"])
            if got != EXPECTED:
                wrong.append((k, got))
        print(f"  {name:<20} 위치 {baseline[name]:>3}곳 중 틀린 결과 {len(wrong):>2}곳")
        for k, got in wrong[:3]:
            print(f"      연산 {k:>3} 직후 정전 -> {got}")

    print("\n[3] 정전 여러 번 — 무작위 위치 3~8회, 2,000번 (seed=7)")
    rng = random.Random(7)
    for name, run in MODELS:
        bad = 0
        for _ in range(2000):
            count = rng.randint(3, 8)
            points = rng.sample(range(1, baseline[name] * 2), count)
            if to_number(run(Clock(fail_after=points))["prod"]) != EXPECTED:
                bad += 1
        print(f"  {name:<20} 틀린 결과 {bad:>4} / 2000")

    print("\n[4] 한 번 켜질 때 쓸 수 있는 연산 수(에너지)를 줄여 가며 — 끝나는가")
    for name, run in MODELS:
        row = []
        for budget in (120, 60, 20, 12, 8):
            try:
                clock = Clock(period=budget)
                ok = to_number(run(clock)["prod"]) == EXPECTED
                row.append(f"{budget:>3}: {'완료' if ok else '틀림'}({clock.failures:>2}회 정전)")
            except RuntimeError:
                row.append(f"{budget:>3}: 진행 없음")
        print(f"  {name:<20} " + " | ".join(row))


if __name__ == "__main__":
    main()
