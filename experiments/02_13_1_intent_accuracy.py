from pathlib import Path
from contextlib import redirect_stdout
from collections import Counter
import io
import runpy

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC
from sklearn.pipeline import Pipeline
from sklearn.metrics import accuracy_score, f1_score

ROOT = Path(__file__).resolve().parents[1]

TRAIN = ROOT / "data" / "training.csv"
VALID = ROOT / "data" / "validation.csv"

# 앞서 7/7 검증한 업무 개념 정규화 함수를 그대로 사용한다.
with redirect_stdout(io.StringIO()):
    module = runpy.run_path(
        str(
            ROOT / "experiments" /
            "02_12_7_concept_normalize.py"
        )
    )

normalize = module["normalize_question"]

train = pd.read_csv(TRAIN, encoding="utf-8-sig")
valid = pd.read_csv(VALID, encoding="utf-8-sig")

required = {"question", "intent"}

assert required.issubset(train.columns)
assert required.issubset(valid.columns)
assert len(train) == 300
assert len(valid) == 100
assert train[list(required)].notna().all().all()
assert valid[list(required)].notna().all().all()

train_raw = train["question"].astype(str).tolist()
valid_raw = valid["question"].astype(str).tolist()

train_norm = [
    normalize(q)["normalized"] for q in train_raw
]
valid_norm = [
    normalize(q)["normalized"] for q in valid_raw
]

y_train = train["intent"].astype(str).tolist()
y_valid = valid["intent"].astype(str).tolist()

labels = sorted(set(y_train))
assert len(labels) == 10
assert set(y_valid).issubset(set(y_train))

print("=" * 65)
print("02-13-1 원본 vs 정규화 의도 분류 성능")
print("=" * 65)

print("\n1. 데이터")
print("학습 질문:", len(train_raw))
print("검증 질문:", len(valid_raw))
print("의도 종류:", len(labels))

print("\n2. 정규화 적용 현황")
print(
    "학습 질문 변경:",
    sum(a != b for a, b in zip(train_raw, train_norm))
)
print(
    "검증 질문 변경:",
    sum(a != b for a, b in zip(valid_raw, valid_norm))
)
print("학습 고유 표현:", len(set(train_raw)),
      "→", len(set(train_norm)))
print("검증 고유 표현:", len(set(valid_raw)),
      "→", len(set(valid_norm)))

# 검증 문장이 학습 문장과 정확히 같거나,
# 정규화 후 같은 문장이 되는 경우를 따로 확인한다.
raw_train_set = set(train_raw)
norm_train_set = set(train_norm)

raw_overlap = [
    q in raw_train_set for q in valid_raw
]
norm_overlap = [
    q in norm_train_set for q in valid_norm
]

print("\n3. 학습·검증 표현 중복 점검")
print("원본 문자열 일치:", sum(raw_overlap))
print("정규화 후 문자열 일치:", sum(norm_overlap))
print(
    "정규화 후 새로운 표현:",
    len(valid_norm) - sum(norm_overlap)
)

# 정규화 결과가 동일한데 의도가 다른 경우 탐지
normalized_intents = {}

for text, intent in zip(train_norm, y_train):
    normalized_intents.setdefault(text, set()).add(intent)

conflicts = {
    text: intents
    for text, intents in normalized_intents.items()
    if len(intents) > 1
}

print("학습 내 다른 의도 충돌:", len(conflicts))

for text, intents in list(conflicts.items())[:5]:
    print(" 충돌:", text, sorted(intents))

print("\n4. TF-IDF 및 분류 모델 비교")

configs = [
    (
        "Word(1,1)",
        {"analyzer": "word", "ngram_range": (1, 1)}
    ),
    (
        "Word(1,2)",
        {"analyzer": "word", "ngram_range": (1, 2)}
    ),
    (
        "Char(2,4)",
        {"analyzer": "char", "ngram_range": (2, 4)}
    ),
]

results = []

for method, vector_args in configs:
    for preprocessing, X_train, X_valid, overlap in [
        (
            "원본", train_raw, valid_raw, raw_overlap
        ),
        (
            "정규화", train_norm, valid_norm, norm_overlap
        ),
    ]:
        model = Pipeline([
            (
                "tfidf",
                TfidfVectorizer(**vector_args)
            ),
            (
                "classifier",
                LinearSVC(random_state=42)
            ),
        ])

        model.fit(X_train, y_train)
        predicted = model.predict(X_valid)

        acc = accuracy_score(y_valid, predicted)
        macro = f1_score(
            y_valid, predicted,
            labels=labels, average="macro",
            zero_division=0
        )

        errors = [
            (q, correct, prediction, seen)
            for q, correct, prediction, seen in zip(
                valid_raw, y_valid, predicted, overlap
            )
            if correct != prediction
        ]

        results.append({
            "method": method,
            "preprocessing": preprocessing,
            "accuracy": acc,
            "macro_f1": macro,
            "errors": errors,
            "seen_count": sum(overlap),
        })

        print(
            f"{method:12s} {preprocessing:4s} | "
            f"정확도 {acc:.2%} | "
            f"Macro F1 {macro:.4f} | "
            f"오류 {len(errors):3d}개"
        )

print("\n5. 학습에서 보지 못한 표현의 성능")

for method, vector_args in configs:
    for preprocessing, X_train, X_valid, overlap in [
        ("원본", train_raw, valid_raw, raw_overlap),
        ("정규화", train_norm, valid_norm, norm_overlap),
    ]:
        unseen_indices = [
            i for i, seen in enumerate(overlap)
            if not seen
        ]

        if not unseen_indices:
            print(
                method, preprocessing,
                ": 새로운 표현 없음 — 일반화 성능 판단 보류"
            )
            continue

        model = Pipeline([
            (
                "tfidf",
                TfidfVectorizer(**vector_args)
            ),
            (
                "classifier",
                LinearSVC(random_state=42)
            ),
        ])

        model.fit(X_train, y_train)
        prediction = model.predict([
            X_valid[i] for i in unseen_indices
        ])
        actual = [y_valid[i] for i in unseen_indices]

        print(
            f"{method:12s} {preprocessing:4s} | "
            f"새 표현 {len(unseen_indices):3d}개 | "
            f"정확도 {accuracy_score(actual, prediction):.2%}"
        )

print("\n6. 가장 높은 전체 정확도 모델의 오류 사례")

best = max(
    results,
    key=lambda r: (
        r["accuracy"], r["macro_f1"]
    )
)

print(
    "모델:",
    best["method"], "/", best["preprocessing"]
)
print("전체 정확도:", f"{best['accuracy']:.2%}")

if not best["errors"]:
    print("검증 질문 100개 중 분류 오류 없음")
else:
    for q, correct, predicted, seen in best["errors"][:15]:
        print(" 질문:", q)
        print(" 실제 의도:", correct)
        print(" 예측 의도:", predicted)
        print(" 학습 표현 중복:", seen)

print("\n7. 최종 확인")
print("시험 데이터 사용: 없음")
print("범위 밖 질문 데이터 사용: 없음")
print("새로운 결과 파일 저장: 없음")
print("기존 사전·학습 데이터 변경: 없음")
print("ERPModuleV2·Oracle 변경: 없음")
print("실험 실행: PASS")
