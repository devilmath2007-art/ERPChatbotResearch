from pathlib import Path
import re
from collections import Counter

import numpy as np
import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC
from sklearn.metrics import accuracy_score, f1_score, recall_score

ROOT = Path(__file__).resolve().parents[1]

train = pd.read_csv(
    ROOT / "data" / "training.csv",
    encoding="utf-8-sig"
)
valid = pd.read_csv(
    ROOT / "data" / "validation.csv",
    encoding="utf-8-sig"
)

required = ["question", "intent"]

assert len(train) == 300
assert len(valid) == 100
assert train[required].notna().all().all()
assert valid[required].notna().all().all()

train_q = train["question"].astype(str).tolist()
valid_q = valid["question"].astype(str).tolist()
y_train = train["intent"].astype(str).tolist()
y_valid = valid["intent"].astype(str).tolist()

assert len(set(y_train)) == 10
assert set(y_valid).issubset(set(y_train))

# -----------------------------------------------------
# 1차: 기존 TF-IDF 모델을 변경 없이 재현
# -----------------------------------------------------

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
    )
])

model.fit(train_q, y_train)

baseline = model.predict(valid_q).tolist()

assert accuracy_score(y_valid, baseline) == 0.73

scores = model.decision_function(valid_q)
classes = model.named_steps["classifier"].classes_

rankings = np.argsort(scores, axis=1)[:, ::-1]

# -----------------------------------------------------
# 2차: 업무 대상과 구별되는 요청 동작의 근거
#
# 규칙이 모든 질문을 해결한다고 가정하지 않는다.
# 패턴이 명확하지 않으면 1차 결과를 유지한다.
#
# 앞서 공개된 검증 오답을 참고한 탐색용 설계이므로
# 이번 검증 점수를 독립적인 최종 성능으로 보지 않는다.
# -----------------------------------------------------

OPERATION_PATTERNS = {
    "CORRELATION": [
        r"상관",
        r"연관",
        r"선형\s*관계",
        r"함께\s*움직",
        r"높을수록.{0,20}높",
    ],
    "TREND": [
        r"추세",
        r"추이",
        r"변동",
        r"흐름",
        r"시간에\s*따라",
        r"장기적",
        r"늘어나",
        r"월별.{0,25}(상승|하락|변화)",
        r"연도별.{0,25}(증가|감소|변화)",
    ],
    "COMPARISON": [
        r"비교",
        r"대조",
        r"어느\s*쪽",
        r"서로",
        r"나란히",
        r"보다.{0,20}(높|낮|많|적)",
    ],
    "SALARY_AVG": [
        r"평균",
        r"더.{0,25}나눠",
    ],
    "EMP_COUNT": [
        r"몇\s*명",
        r"몇\s*사람",
        r"총원",
        r"인원수",
        r"숫자",
        r"규모",
    ],
    "EMP_LIST": [
        r"누가",
        r"누구",
        r"구성원",
        r"명부",
        r"명단",
        r"나열",
    ],
}

# 요청 동작이 복합적으로 등장할 때 사용하는
# 연구용 '최종 분석 목적' 우선순위.
#
# 예: 직원 수 + 시간에 따라 -> TREND
#     평균 연봉 + 비교 -> COMPARISON
#
# 이 우선순위는 정답 보장이 아니며,
# 실제 ERP 계산 계획은 별도로 검증해야 한다.

PRIORITY = [
    "CORRELATION",
    "TREND",
    "COMPARISON",
    "SALARY_AVG",
    "EMP_COUNT",
    "EMP_LIST",
]

def detect_operations(question):
    found = {}

    for intent, patterns in OPERATION_PATTERNS.items():
        matches = []

        for pattern in patterns:
            for match in re.finditer(pattern, question):
                matches.append({
                    "text": match.group(),
                    "start": match.start(),
                    "end": match.end(),
                })

        if matches:
            # 같은 표현이 중복 검출되어도 하나만 남긴다.
            distinct = {
                (m["start"], m["end"], m["text"]): m
                for m in matches
            }
            found[intent] = list(distinct.values())

    return found

def second_stage(question):
    operations = detect_operations(question)

    if not operations:
        return None, operations, "NO_EVIDENCE"

    if len(operations) == 1:
        intent = next(iter(operations))
        return intent, operations, "SINGLE_OPERATION"

    # 복합 요청:
    # 계산 지표(인원수·평균·목록)와
    # 분석 목적(추세·비교·상관)을 구분한다.
    analysis_intents = [
        x for x in PRIORITY[:3]
        if x in operations
    ]

    if len(analysis_intents) == 1:
        return (
            analysis_intents[0],
            operations,
            "ANALYSIS_OVER_METRIC"
        )

    # 복수의 분석 목적이 존재하면 강제 변경하지 않는다.
    return None, operations, "AMBIGUOUS_OPERATIONS"

hybrid = []
records = []

for i, question in enumerate(valid_q):
    first = baseline[i]
    top3 = [
        str(classes[j])
        for j in rankings[i, :3]
    ]

    second, evidence, status = second_stage(question)

    # 규칙의 근거가 명확할 때만 2차 결과 사용.
    # 그 외에는 1차 결과를 보존한다.
    final = second if second is not None else first

    hybrid.append(final)

    records.append({
        "question": question,
        "actual": y_valid[i],
        "first": first,
        "top3": top3,
        "second": second,
        "evidence": evidence,
        "status": status,
        "final": final,
    })

# -----------------------------------------------------
# 성능 및 오답 보존 검사
# -----------------------------------------------------

improved = [
    r for r in records
    if r["first"] != r["actual"]
    and r["final"] == r["actual"]
]

harmed = [
    r for r in records
    if r["first"] == r["actual"]
    and r["final"] != r["actual"]
]

changed = [
    r for r in records
    if r["first"] != r["final"]
]

print("=" * 68)
print("02-15-2 TF-IDF + 요청 동작 2차 판단")
print("=" * 68)

print("\n1. 모델 성능")
print(
    "기존 정확도:",
    f"{accuracy_score(y_valid, baseline):.2%}"
)
print(
    "2중 판단 정확도:",
    f"{accuracy_score(y_valid, hybrid):.2%}"
)
print(
    "기존 Macro F1:",
    f"{f1_score(y_valid, baseline, average='macro'):.4f}"
)
print(
    "2중 판단 Macro F1:",
    f"{f1_score(y_valid, hybrid, average='macro'):.4f}"
)

print("\n2. 2차 판단 현황")

status_counts = Counter(r["status"] for r in records)

for status, count in status_counts.items():
    print(f" {status}: {count}개")

print("1차 결과 변경:", len(changed))
print("오답 → 정답:", len(improved))
print("정답 → 오답:", len(harmed))

print("\n3. 오답을 수정한 질문")

for r in improved:
    print(" 질문:", r["question"])
    print(" 1차:", r["first"])
    print(" 1차 상위 3개:", ", ".join(r["top3"]))
    print(" 2차:", r["second"])
    print(" 근거:", {
        k: [m["text"] for m in v]
        for k, v in r["evidence"].items()
    })

print("\n4. 기존 정답을 잘못 바꾼 질문")

for r in harmed:
    print(" 질문:", r["question"])
    print(" 실제:", r["actual"])
    print(" 1차:", r["first"])
    print(" 2차:", r["second"])
    print(" 근거:", {
        k: [m["text"] for m in v]
        for k, v in r["evidence"].items()
    })

print("\n5. 의도별 재현율 변화")

labels = sorted(set(y_train))

before_recall = recall_score(
    y_valid, baseline,
    labels=labels,
    average=None,
    zero_division=0
)

after_recall = recall_score(
    y_valid, hybrid,
    labels=labels,
    average=None,
    zero_division=0
)

for intent, before, after in zip(
    labels, before_recall, after_recall
):
    print(
        f" {intent:15s}: {before:.0%} → {after:.0%}"
    )

print("\n6. 계산 검증")

before_correct = sum(
    a == p for a, p in zip(y_valid, baseline)
)

after_correct = sum(
    a == p for a, p in zip(y_valid, hybrid)
)

assert before_correct == 73
assert after_correct == (
    before_correct + len(improved) - len(harmed)
)
assert len(records) == 100

print("73% 기준 모델 재현: PASS")
print("개선·손상 계산 일관성: PASS")
print("외부 AI API 호출: 없음")
print("Ollama 호출: 없음")
print("기존 사전 및 데이터 변경: 없음")
print("최종 시험 데이터 사용: 없음")
print("ERPModuleV2·Oracle 변경: 없음")
print("실험 실행: PASS")
