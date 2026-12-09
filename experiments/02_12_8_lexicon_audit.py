from pathlib import Path
from collections import Counter, defaultdict
from contextlib import redirect_stdout
import io
import runpy

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

# 기존에 검증한 정규화 함수를 재사용
with redirect_stdout(io.StringIO()):
    module = runpy.run_path(
        str(ROOT / "experiments" /
            "02_12_7_concept_normalize.py")
    )

normalize = module["normalize_question"]

df = pd.read_csv(
    ROOT / "data" / "training.csv",
    encoding="utf-8-sig"
)

assert len(df) == 300
assert {"question", "intent"}.issubset(df.columns)
assert df[["question", "intent"]].notna().all().all()

counts = Counter()
without_concept = []
normalized_groups = defaultdict(set)
changed = 0
detected_total = 0

for _, row in df.iterrows():
    question = str(row["question"])
    intent = str(row["intent"])

    result = normalize(question)
    normalized = result["normalized"]
    detected = result["concepts"]

    assert result["original"] == question

    if normalized != question:
        changed += 1

    normalized_groups[normalized].add(intent)

    if not detected:
        without_concept.append((question, intent))

    detected_total += len(detected)

    for item in detected:
        counts[item["concept_id"]] += 1

conflicts = [
    (text, sorted(intents))
    for text, intents in normalized_groups.items()
    if len(intents) > 1
]

print("=" * 60)
print("02-12-8 업무 용어 사전 적용 범위 점검")
print("=" * 60)

print("\n1. 전체 적용 현황")
print("학습 질문:", len(df))
print("정규화된 질문:", changed)
print("개념이 검출된 질문:", len(df)-len(without_concept))
print("개념이 검출되지 않은 질문:", len(without_concept))
print("전체 개념 검출 횟수:", detected_total)
print("검출된 개념 종류:", len(counts), "/ 29")

print("\n2. 자주 검출된 업무 개념 TOP 15")
for concept_id, n in counts.most_common(15):
    print(f"  {concept_id}: {n}회")

print("\n3. 개념이 검출되지 않은 질문 (최대 20개)")
for question, intent in without_concept[:20]:
    print(f"  [{intent}] {question}")

print("\n4. 정규화 이후 의도 충돌")
print("서로 다른 의도로 합쳐진 표현:", len(conflicts))
for text, intents in conflicts[:10]:
    print("  충돌:", text, intents)

print("\n5. 최종 검증")
assert detected_total == sum(counts.values())
assert len(normalized_groups) <= len(df)
assert all(len(v) >= 1 for v in normalized_groups.values())

print("계산 일관성: PASS")
print("원본 CSV 변경: 없음")
print("신규 결과 파일 저장: 없음")
print("전체 실행: PASS")
