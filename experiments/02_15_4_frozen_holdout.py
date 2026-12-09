from pathlib import Path
from contextlib import redirect_stdout
from collections import Counter
import hashlib
import io
import runpy

import pandas as pd
from sklearn.metrics import accuracy_score, f1_score

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SOURCE = ROOT / "experiments" / "02_15_3_entity_operation.py"
REPORT = DATA / "final_holdout_02_15_4.txt"

if REPORT.exists():
    print("이미 저장된 독립 시험 결과입니다.")
    print(REPORT.read_text(encoding="utf-8"))
    raise SystemExit(0)

assert SOURCE.is_file(), "고정된 2중 판단 프로그램 없음"

names = {
    "test.csv",
    "testing.csv",
    "test_questions.csv",
    "test_set.csv",
    "intent_test.csv",
}

candidates = sorted(
    p for p in DATA.rglob("*.csv")
    if p.name.lower() in names
)

if len(candidates) != 1:
    print("시험 파일을 하나로 확정하지 못했습니다.")
    print("확인된 후보:")
    for p in candidates:
        print(" ", p)
    print("시험을 실행하지 않았습니다.")
    raise SystemExit(1)

test_path = candidates[0]
test = pd.read_csv(test_path, encoding="utf-8-sig")

assert len(test) == 100, "시험 문항 수 확인 필요"
assert {"question", "intent"}.issubset(test.columns)
assert test[["question", "intent"]].notna().all().all()

# 기존 프로그램을 수정하지 않고 그대로 재사용.
with redirect_stdout(io.StringIO()):
    state = runpy.run_path(str(SOURCE))

model = state["model"]
second_stage = state["second_stage"]

questions = test["question"].astype(str).tolist()
actual = test["intent"].astype(str).tolist()
baseline = model.predict(questions).tolist()

final = []
reasons = Counter()

for q, first in zip(questions, baseline):
    result, objects, operations, reason = second_stage(
        q, first
    )
    final.append(result)
    reasons[reason] += 1

before = sum(a == b for a, b in zip(actual, baseline))
after = sum(a == b for a, b in zip(actual, final))

improved = sum(
    a != b and a == f
    for a, b, f in zip(actual, baseline, final)
)
harmed = sum(
    a == b and a != f
    for a, b, f in zip(actual, baseline, final)
)

assert after == before + improved - harmed

source_hash = hashlib.sha256(
    SOURCE.read_bytes()
).hexdigest()
test_hash = hashlib.sha256(
    test_path.read_bytes()
).hexdigest()

lines = [
    "=" * 60,
    "02-15-4 최초 독립 시험 결과",
    "=" * 60,
    f"시험 데이터: {test_path.relative_to(ROOT)}",
    f"시험 질문: {len(test)}개",
    f"기존 TF-IDF 정답: {before}/100",
    f"기존 정확도: {before}%",
    f"2중 판단 정답: {after}/100",
    f"2중 판단 정확도: {after}%",
    f"기존 Macro F1: "
    f"{f1_score(actual, baseline, average='macro'):.4f}",
    f"2중 판단 Macro F1: "
    f"{f1_score(actual, final, average='macro'):.4f}",
    f"오답 → 정답: {improved}개",
    f"정답 → 오답: {harmed}개",
    f"판단 근거별 건수: {dict(reasons)}",
    f"프로그램 SHA256: {source_hash}",
    f"시험 데이터 SHA256: {test_hash}",
    "외부 API/Ollama 호출: 없음",
    "ERPModuleV2·Oracle 변경: 없음",
    "기존 연구 데이터 변경: 없음",
]

report = "\n".join(lines) + "\n"

with REPORT.open("x", encoding="utf-8") as f:
    f.write(report)

print(report)
print("최초 독립 시험 완료: 결과 저장")
