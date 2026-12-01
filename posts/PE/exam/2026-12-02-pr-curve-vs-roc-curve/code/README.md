# ROC 곡선과 PR 곡선 비교 검산

양성 10건·음성 10건의 모델 점수로 임계값마다 TPR·FPR·정밀도를 계산하고,
ROC-AUC(사다리꼴)와 AP(계단 합)를 구한다. 이어서 같은 점수의 음성을 10배로
늘려 ROC-AUC는 그대로이고 AP만 떨어지는 것을 확인한다.
분수(`fractions.Fraction`)로 면적을 계산한다.

의존성 없음. 표준 라이브러리만 쓴다.

## 실행

```bash
python curves.py
```
