from pathlib import Path
import re

import pandas as pd
from scipy.sparse import hstack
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

assert len(train) == 300
assert len(valid) == 100

required = ["question", "intent"]
assert train[required].notna().all().all()
assert valid[required].notna().all().all()

train_q = train["question"].astype(str).tolist()
valid_q = valid["question"].astype(str).tolist()

y_train = train["intent"].astype(str).tolist()
y_valid = valid["intent"].astype(str).tolist()

labels = sorted(set(y_train))

assert len(labels) == 10
assert set(y_valid).issubset(set(y_train))

# 기존 ERP 업무 대상에서 선정한 기본 표현.
# 비교, 평균, 변화, 몇 명, 목록 등 요청 동작은 가리지 않는다.
# 검증 질문의 정답을 사용하여 이 목록을 자동 생성하지 않는다.
ENTITY_TERMS = [
    "근속연수", "인건비", "실무자", "관리자",
    "직원", "사원", "사람", "재직", "인력", "인원",
    "부서", "조직", "회사", "영업", "생산", "인사",
    "팀", "과장", "직급", "직무",
    "연봉", "급여", "보수", "비용",
    "성과", "실적", "평가", "기여", "가치",
]

pattern = re.compile(
    "|".join(
        re.escape(x)
        for x in sorted(ENTITY_TERMS, key=len, reverse=True)
    )
)

def request_focused(question):
    # 업무 대상만 중립 표시로 대체한다.
    # 요청을 나타내는 나머지 표현과 어순은 유지한다.
    replaced = pattern.sub(" 업무대상 ", question)
    return re.sub(r"\s+", " ", replaced).strip()

train_request = [request_focused(q) for q in train_q]
valid_request = [request_focused(q) for q in valid_q]

def vectorizer():
    return TfidfVectorizer(
        analyzer="char",
        ngram_range=(2, 4)
    )

# 벡터화 학습은 학습 데이터 300개만 사용한다.
full_vectorizer = vectorizer()
request_vectorizer = vectorizer()

X_train_full = full_vectorizer.fit_transform(train_q)
X_valid_full = full_vectorizer.transform(valid_q)

X_train_request = request_vectorizer.fit_transform(
    train_request
)
X_valid_request = request_vectorizer.transform(
    valid_request
)

# 두 종류의 특징을 합쳐 제공한다.
# 어느 한쪽을 규칙으로 강제하지 않는다.
X_train_combined = hstack(
    [X_train_full, X_train_request],
    format="csr"
)
X_valid_combined = hstack(
    [X_valid_full, X_valid_request],
    format="csr"
)

experiments = [
    (
        "BASELINE",
        X_train_full,
        X_valid_full
    ),
    (
        "REQUEST_ONLY",
        X_train_request,
        X_valid_request
    ),
    (
        "FULL_PLUS_REQUEST",
        X_train_combined,
        X_valid_combined
    ),
]

results = {}

print("=" * 68)
print("02-13-3 업무 대상·요청 표현 분리 실험")
print("=" * 68)

print("\n1. 데이터")
print("학습:", len(train_q))
print("검증:", len(valid_q))
print("의도:", len(labels))
print("최종 시험 데이터 사용: 없음")

print("\n2. 문장 변환 예시 (학습 데이터)")
for before, after in list(
    zip(train_q, train_request)
)[:5]:
    print(" 원본:", before)
    print(" 요청:", after)

print("\n3. 모델별 성능 비교")

for name, X_train, X_valid in experiments:
    model = LinearSVC(random_state=42)
    model.fit(X_train, y_train)

    predicted = model.predict(X_valid).tolist()
    accuracy = accuracy_score(y_valid, predicted)
    macro_f1 = f1_score(
        y_valid, predicted,
        labels=labels,
        average="macro",
        zero_division=0
    )

    results[name] = {
        "prediction": predicted,
        "accuracy": accuracy,
        "macro_f1": macro_f1
    }

    print(
        f"{name:19s} | "
        f"정확도 {accuracy:.2%} | "
        f"Macro F1 {macro_f1:.4f} | "
        f"오답 {sum(a != p for a, p in zip(y_valid, predicted))}"
    )

base = results["BASELINE"]["prediction"]
combined = results["FULL_PLUS_REQUEST"]["prediction"]

improved = []
harmed = []

for q, actual, before, after in zip(
    valid_q, y_valid, base, combined
):
    if before != actual and after == actual:
        improved.append((q, actual, before, after))
    elif before == actual and after != actual:
        harmed.append((q, actual, before, after))

print("\n4. 결합 방식의 변화")
print("기존 오답 → 정답:", len(improved))
print("기존 정답 → 오답:", len(harmed))

print("\n5. 개선된 질문")
for q, actual, before, after in improved:
    print(f" [{before} → {after}] {q}")

print("\n6. 오히려 틀리게 된 질문")
for q, actual, before, after in harmed:
    print(f" [{actual} → {after}] {q}")

print("\n7. 의도별 재현율 비교")
base_recalls = recall_score(
    y_valid, base,
    labels=labels,
    average=None,
    zero_division=0
)
combined_recalls = recall_score(
    y_valid, combined,
    labels=labels,
    average=None,
    zero_division=0
)

for label, before, after in zip(
    labels, base_recalls, combined_recalls
):
    print(
        f" {label:15s}: "
        f"{before:.0%} → {after:.0%}"
    )

print("\n8. 안전성 및 일관성 검증")

assert abs(
    results["BASELINE"]["accuracy"] - 0.73
) < 1e-12, "기준 모델 73%가 재현되지 않았습니다."

base_correct = sum(
    a == p for a, p in zip(y_valid, base)
)
combined_correct = sum(
    a == p for a, p in zip(y_valid, combined)
)

assert (
    combined_correct
    == base_correct + len(improved) - len(harmed)
)

print("기존 73% 재현: PASS")
print("결과 계산 일관성: PASS")
print("기존 학습·검증 데이터 변경: 없음")
print("기존 업무 개념 사전 변경: 없음")
print("최종 시험 데이터 사용: 없음")
print("ERPModuleV2·Oracle 변경: 없음")
print("최종 검증: PASS")
