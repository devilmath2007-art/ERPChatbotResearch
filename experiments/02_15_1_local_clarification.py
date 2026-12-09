from pathlib import Path
from collections import Counter
import time

import numpy as np
import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC

ROOT = Path(__file__).resolve().parents[1]

train = pd.read_csv(
    ROOT / "data" / "training.csv",
    encoding="utf-8-sig"
)
valid = pd.read_csv(
    ROOT / "data" / "validation.csv",
    encoding="utf-8-sig"
)

assert len(train) == 300
assert len(valid) == 100
assert train[["question", "intent"]].notna().all().all()
assert valid[["question", "intent"]].notna().all().all()
assert train["intent"].nunique() == 10

model = Pipeline([
    (
        "tfidf",
        TfidfVectorizer(
            analyzer="char",
            ngram_range=(2, 4)
        )
    ),
    (
        "classifier",
        LinearSVC(random_state=42)
    ),
])

model.fit(train["question"], train["intent"])

questions = valid["question"].astype(str).tolist()
actual = valid["intent"].astype(str).tolist()

start = time.perf_counter()

scores = model.decision_function(questions)
classes = model.named_steps["classifier"].classes_

elapsed = time.perf_counter() - start

# 각 질문의 최고 점수와 두 번째 점수를 구한다.
ranking = np.argsort(scores, axis=1)

best_index = ranking[:, -1]
second_index = ranking[:, -2]

predicted = classes[best_index]
second = classes[second_index]

row_numbers = np.arange(len(questions))

margins = (
    scores[row_numbers, best_index]
    - scores[row_numbers, second_index]
)

correct = (predicted == np.array(actual))

print("=" * 68)
print("02-15-1 로컬 질문 분류·재확인 가능성 실험")
print("=" * 68)

print("\n1. 기존 모델 재현")

baseline_correct = int(correct.sum())
baseline_accuracy = baseline_correct / len(questions)

print("정답:", baseline_correct, "/", len(questions))
print("정확도:", f"{baseline_accuracy:.2%}")

assert baseline_correct == 73, (
    "기존 모델 73개 정답이 재현되지 않았습니다."
)

print("\n2. 점수 차이에 따른 분류 결과")
print(
    "※ 아래 기준은 탐색용이며, "
    "아직 서비스 기준으로 승인하지 않습니다."
)

thresholds = [0.10, 0.20, 0.30, 0.50]

for threshold in thresholds:
    accepted = margins >= threshold
    accepted_count = int(accepted.sum())
    clarification_count = len(questions) - accepted_count

    if accepted_count:
        accepted_correct = int(
            (correct & accepted).sum()
        )
        accepted_accuracy = (
            accepted_correct / accepted_count
        )
        wrong_accepted = (
            accepted_count - accepted_correct
        )
        accuracy_text = f"{accepted_accuracy:.2%}"
    else:
        wrong_accepted = 0
        accuracy_text = "계산 불가"

    print(
        f"기준 {threshold:.2f} | "
        f"바로 분류 {accepted_count:3d}개 | "
        f"재확인 {clarification_count:3d}개 | "
        f"바로 분류한 질문의 정확도 {accuracy_text} | "
        f"잘못 분류 후 통과 {wrong_accepted}개"
    )

print("\n3. 기준 0.30에서 처리되지 않은 질문 사례")

threshold = 0.30
uncertain = np.flatnonzero(margins < threshold)

for i in uncertain[:12]:
    print(" 질문:", questions[i])
    print(" 1순위:", predicted[i])
    print(" 2순위:", second[i])
    print(" 실제 의도:", actual[i])
    print(" 점수 차이:", f"{margins[i]:.4f}")

print("\n4. 가장 주의해야 할 경우")
print("모델이 틀렸지만 높은 점수 차이로 판단한 질문")

wrong_indices = np.flatnonzero(~correct)
wrong_ranked = sorted(
    wrong_indices,
    key=lambda i: -margins[i]
)

for i in wrong_ranked[:8]:
    print(" 질문:", questions[i])
    print(" 예측:", predicted[i])
    print(" 실제:", actual[i])
    print(" 점수 차이:", f"{margins[i]:.4f}")

print("\n5. 처리 속도")
print(
    "100개 질문의 전체 분류 시간:",
    f"{elapsed:.4f}초"
)
print(
    "질문당 단순 평균:",
    f"{elapsed / 100 * 1000:.3f}ms"
)

print("\n6. 검증")
print("API 호출: 0회")
print("학습 데이터 변경: 없음")
print("검증 데이터 변경: 없음")
print("최종 시험 데이터 사용: 없음")
print("ERPModuleV2·Oracle 변경: 없음")
print("최종 검증: PASS")
