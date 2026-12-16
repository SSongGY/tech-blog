"""회귀 평가 지표 4가지(MAE·RMSE·R²·MAPE)가 서로 다른 모델을 고르는 경우를 계산한다.

식은 scikit-learn 1.10.0 문서의 Regression metrics 절을 따른다.
표준 라이브러리만 쓴다.
"""
import math
import platform
import statistics


def mae(y_true, y_pred):
    return sum(abs(p - t) for t, p in zip(y_true, y_pred)) / len(y_true)


def rmse(y_true, y_pred):
    return math.sqrt(sum((p - t) ** 2 for t, p in zip(y_true, y_pred)) / len(y_true))


def r2(y_true, y_pred):
    mean_true = statistics.fmean(y_true)
    ss_res = sum((t - p) ** 2 for t, p in zip(y_true, y_pred))
    ss_tot = sum((t - mean_true) ** 2 for t in y_true)
    return 1 - ss_res / ss_tot


def mape(y_true, y_pred):
    # scikit-learn 은 분모를 max(eps, |y|)로 막는다. 여기서는 0 이 없는 데이터만 쓴다
    return sum(abs(p - t) / abs(t) for t, p in zip(y_true, y_pred)) / len(y_true)


METRICS = [
    ("MAE", mae, False),
    ("RMSE", rmse, False),
    ("R2", r2, True),     # 클수록 좋다
    ("MAPE", mape, False),
]


def format_row(name, y_true, y_pred):
    errors = [round(p - t, 2) for t, p in zip(y_true, y_pred)]
    return (f"  {name:<8} 오차={errors}  MAE={mae(y_true, y_pred):.3f}  "
            f"RMSE={rmse(y_true, y_pred):.3f}  R2={r2(y_true, y_pred):.3f}  "
            f"MAPE={mape(y_true, y_pred) * 100:.1f}%")


def rank_models(y_true, models):
    print("  지표별 1위")
    for metric_name, func, higher_is_better in METRICS:
        scores = {name: func(y_true, pred) for name, pred in models.items()}
        best_score = (max if higher_is_better else min)(scores.values())
        # 동점이면 모두 적는다. 하나만 고르면 dict 순서가 1위를 정해 버린다
        best = [name for name, s in scores.items() if math.isclose(s, best_score)]
        print(f"    {metric_name:<5} → {', '.join(best)}")


def section_same_mae():
    print("[1] MAE 가 같은 세 모델 — 지표마다 1위가 바뀐다")
    y_true = [10, 20, 40, 60, 80, 100]
    print(f"  실제값 {y_true}")
    models = {
        "균등오차": [12, 18, 42, 58, 82, 98],   # 모든 점에서 2씩 틀린다
        "한점큰오차": [10, 20, 40, 60, 80, 112],  # 한 점에서만 12를 틀린다
        "작은값오차": [22, 20, 40, 60, 80, 100],  # 가장 작은 실제값에서 12를 틀린다
    }
    for name, pred in models.items():
        print(format_row(name, y_true, pred))
    mean_pred = [statistics.fmean(y_true)] * len(y_true)
    print(format_row("평균예측", y_true, mean_pred))
    rank_models(y_true, models)
    print("  RMSE/MAE 비율 (1 이상 √n 이하, n=6 → √6=2.449)")
    for name, pred in models.items():
        print(f"    {name:<8} {rmse(y_true, pred) / mae(y_true, pred):.3f}")
    print()


def best_constant(y_true, func, candidates):
    return min(candidates, key=lambda c: func(y_true, [c] * len(y_true)))


def section_best_constant():
    print("[2] 상수 하나로 예측할 때 각 지표를 최소로 만드는 값")
    y_true = [10, 12, 15, 20, 60]
    print(f"  실제값 {y_true}  평균={statistics.fmean(y_true):.1f}  "
          f"중앙값={statistics.median(y_true)}")
    # 0.1 간격으로 0~70 을 훑는다. MAE·MAPE 는 구간별 일차식이라 최소가 데이터 점에 온다
    candidates = [i / 10 for i in range(0, 701)]
    for metric_name, func in [("MSE(=RMSE)", rmse), ("MAE", mae), ("MAPE", mape)]:
        c = best_constant(y_true, func, candidates)
        print(f"    {metric_name:<10} 최소 상수={c:.1f}  "
              f"MAE={mae(y_true, [c] * 5):.2f}  RMSE={rmse(y_true, [c] * 5):.2f}  "
              f"MAPE={mape(y_true, [c] * 5) * 100:.1f}%")
    print()


def section_r2_negative():
    print("[3] R² — 평균 예측이 0, 그보다 못하면 음수")
    y_true = [10, 20, 40, 60, 80, 100]
    mean_true = statistics.fmean(y_true)
    cases = {
        "평균예측": [mean_true] * 6,
        "추세맞음+편향30": [t + 30 for t in y_true],
        "추세맞음+편향40": [t + 40 for t in y_true],
        "추세반대": [110 - t for t in y_true],
    }
    for name, pred in cases.items():
        print(f"  {name:<14} R2={r2(y_true, pred):.3f}  MAE={mae(y_true, pred):.3f}")
    print()


def section_mape_asymmetry():
    print("[4] MAPE — 실제값과 예측값을 맞바꾸면 값이 달라진다")
    pairs = [(100, 150), (150, 100), (100, 0), (100, 300)]
    for t, p in pairs:
        print(f"  실제={t:<4} 예측={p:<4} 절대오차={abs(p - t):<4} 백분율오차={abs(p - t) / t * 100:.1f}%")
    print("  실제값이 0 에 가까울 때")
    y_true = [0.5, 20, 25, 30]
    y_pred = [1.5, 21, 26, 31]
    per_point = [abs(p - t) / t * 100 for t, p in zip(y_true, y_pred)]
    print(f"    실제값 {y_true}  예측값 {y_pred}")
    print(f"    점별 백분율 오차 {[round(v, 1) for v in per_point]}  "
          f"MAE={mae(y_true, y_pred):.3f}  MAPE={mape(y_true, y_pred) * 100:.1f}%")


def main():
    print(f"Python {platform.python_version()}")
    print()
    section_same_mae()
    section_best_constant()
    section_r2_negative()
    section_mape_asymmetry()


if __name__ == "__main__":
    main()
