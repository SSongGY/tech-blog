"""베이지안 지식 추적(BKT)의 갱신 식을 손으로 따라가 본다.

식은 Badrinath·Wang·Pardos(2021) pyBKT 논문 1절의 표준 BKT 를 그대로 옮겼다.
  관측이 정답이면  P(L|1) = P(L)(1-S) / [P(L)(1-S) + (1-P(L))G]
  관측이 오답이면  P(L|0) = P(L)S     / [P(L)S     + (1-P(L))(1-G)]
  다음 시점        P(L') = P(L|obs) + (1-P(L|obs))T      (망각 F = 0)
다음 문항의 정답 확률은 P(L)(1-S) + (1-P(L))G 로 계산했다(위 두 식의 분모).

1) 같은 응답열을 기본 모수로 따라간다
2) 추측 확률 G 만 키우면 정답 하나가 주는 근거가 약해진다
3) 숙달 판정 문턱을 넘기까지 연속 정답이 몇 번 필요한지 G 별로 센다
"""

PRIOR = 0.3   # P(L0) 처음부터 알고 있을 확률
LEARN = 0.2   # P(T)  한 번의 연습으로 모름 → 앎 으로 넘어갈 확률
GUESS = 0.2   # P(G)  모르는데 맞힐 확률
SLIP = 0.1    # P(S)  아는데 틀릴 확률
MASTERY_THRESHOLD = 0.95  # 이 글의 예시용 문턱

RESPONSES = [0, 1, 1, 0, 1, 1, 1]  # 1 = 정답, 0 = 오답


def predict_correct(p_know: float, guess: float, slip: float) -> float:
    return p_know * (1 - slip) + (1 - p_know) * guess


def posterior(p_know: float, correct: int, guess: float, slip: float) -> float:
    if correct:
        hit = p_know * (1 - slip)
        return hit / (hit + (1 - p_know) * guess)
    miss = p_know * slip
    return miss / (miss + (1 - p_know) * (1 - guess))


def transition(p_know_given_obs: float, learn: float) -> float:
    return p_know_given_obs + (1 - p_know_given_obs) * learn


def trace(responses: list[int], guess: float, slip: float) -> None:
    p_know = PRIOR
    print("    t | P(L) 앞 | 예측 P(정답) | 관측 | P(L|관측) | P(L) 다음")
    for step, correct in enumerate(responses, start=1):
        predicted = predict_correct(p_know, guess, slip)
        after_obs = posterior(p_know, correct, guess, slip)
        p_next = transition(after_obs, LEARN)
        print(f"    {step} | {p_know:7.4f} | {predicted:11.4f} | {correct:4d} |"
              f" {after_obs:9.4f} | {p_next:8.4f}")
        p_know = p_next
    print()


def streak_to_mastery(guess: float, slip: float) -> int:
    p_know = PRIOR
    for streak in range(1, 100):
        p_know = transition(posterior(p_know, 1, guess, slip), LEARN)
        if p_know >= MASTERY_THRESHOLD:
            return streak
    return -1


def main() -> None:
    print(f"모수: P(L0)={PRIOR}, P(T)={LEARN}, P(G)={GUESS}, P(S)={SLIP}")
    print(f"응답열: {RESPONSES}\n")

    print(f"[1] 기본 모수 G={GUESS}, S={SLIP}")
    trace(RESPONSES, GUESS, SLIP)

    print("[2] 같은 응답열, G=0.4 (찍어서 맞히기 쉬운 문항)")
    trace(RESPONSES, 0.4, SLIP)

    print(f"[3] 연속 정답만 받을 때 P(L) >= {MASTERY_THRESHOLD} 까지 필요한 횟수")
    for guess in (0.1, 0.2, 0.3, 0.4, 0.5):
        print(f"    G={guess:.1f} → {streak_to_mastery(guess, SLIP)}번")


if __name__ == "__main__":
    main()
