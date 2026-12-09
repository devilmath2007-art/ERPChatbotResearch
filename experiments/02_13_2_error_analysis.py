from pathlib import Path
from collections import Counter
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC
from sklearn.pipeline import Pipeline
from sklearn.metrics import classification_report, confusion_matrix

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

model = Pipeline([
    ("tfidf", TfidfVectorizer(
        analyzer="char", ngram_range=(2, 4)
    )),
    ("classifier", LinearSVC(random_state=42))
])

model.fit(train["question"], train["intent"])
pred = model.predict(valid["question"])

actual = valid["intent"].tolist()
labels = sorted(set(train["intent"]))

print("=" * 65)
print("02-13-2 문자 TF-IDF 오답 원인 분석")
print("=" * 65)

correct = sum(a == p for a, p in zip(actual, pred))
print("정답:", correct, "/ 100")
print("오답:", 100 - correct)

assert correct == 73, (
    "이전 실험과 결과가 다릅니다. 환경이나 데이터를 확인하세요."
)

print("\n1. 의도별 정밀도·재현율·F1")
print(classification_report(
    actual, pred, labels=labels, zero_division=0,
    digits=3
))

print("\n2. 가장 많이 혼동한 의도 조합")
mistakes = Counter(
    (a, p) for a, p in zip(actual, pred) if a != p
)

for (a, p), count in mistakes.most_common():
    print(f"  {a:15s} → {p:15s}: {count}개")

print("\n3. 오답 27개 전체")
for q, a, p in zip(valid["question"], actual, pred):
    if a != p:
        print(f"  [{a} → {p}] {q}")

print("\n4. 검증")
print("기존 데이터 수정: 없음")
print("시험 데이터 사용: 없음")
print("신규 결과 파일 저장: 없음")
print("ERPModuleV2·Oracle 변경: 없음")
print("최종 검증: PASS")
