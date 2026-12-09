from pathlib import Path
from collections import Counter, defaultdict
import csv

ROOT = Path(__file__).resolve().parents[1]
LEXICON = ROOT / "data" / "lexicon"

SOURCE = LEXICON / "emp3_concept_inventory.csv"
OUTPUT = LEXICON / "emp3_field_roles_draft.csv"

def read_csv(path):
    with path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as f:
        return list(csv.DictReader(f))

source = read_csv(SOURCE)
assert len(source) == 240

def classify(column):
    # 규칙은 물리 컬럼의 역할을 분류한다.
    # 업무 개념의 최종 의미를 결정하는 규칙은 아니다.

    if column in {
        "DATASET_ID", "ID",
        "SOURCE_KEY", "EVIDENCE_REF",
        "CONFIG_HASH", "INPUT_HASH"
    }:
        return "TECHNICAL_IDENTIFIER"

    if column in {
        "VALID_FROM", "VALID_TO",
        "START_ON", "END_ON",
        "RECORDED_AT", "WORK_ON",
        "START_MINUTE", "END_MINUTE"
    }:
        return "TEMPORAL_FIELD"

    if column in {
        "REVISION", "LOCK_VERSION",
        "GEN_VERSION", "VERSION"
    }:
        return "VERSION_CONTROL"

    if column.endswith("_ID"):
        return "REFERENCE_IDENTIFIER"

    if column in {
        "STATE", "STATUS", "KIND",
        "REASON", "MISSING_POLICY",
        "RECORD_KIND"
    }:
        return "BUSINESS_STATE"

    if column.endswith("_CODE") or column == "CODE":
        return "BUSINESS_CODE"

    return "BUSINESS_ATTRIBUTE"

rows = []

for field in source:
    role = classify(field["column"])

    rows.append({
        "table": field["table"],
        "column": field["column"],
        "oracle_type": field["oracle_type"],
        "meaning": field["meaning"],
        "sensitivity": field["sensitivity"],
        "field_role": role,
        "core_concept_id": field["core_concept_id"],
        "previous_review_status": field["review_status"],
        "semantic_review_status": "UNREVIEWED",
    })

assert len(rows) == 240
assert len({
    (r["table"], r["column"]) for r in rows
}) == 240

if OUTPUT.exists():
    saved = read_csv(OUTPUT)
    assert saved == rows, (
        "기존 출력 파일과 현재 분류 결과가 다릅니다."
    )
    print("기존 파일 보존:", OUTPUT)
else:
    with OUTPUT.open(
        "x", encoding="utf-8-sig", newline=""
    ) as f:
        writer = csv.DictWriter(
            f, fieldnames=list(rows[0])
        )
        writer.writeheader()
        writer.writerows(rows)

    assert read_csv(OUTPUT) == rows
    print("생성:", OUTPUT)

counts = Counter(
    row["field_role"] for row in rows
)

print("=" * 65)
print("02-12-15 EMP3 전체 컬럼 역할 분류")
print("=" * 65)

print("\n1. 전체 컬럼 역할")
for role, count in sorted(counts.items()):
    print(f"  {role}: {count}개")

print("\n2. 업무 속성 중 아직 공통 개념 연결이 없는 컬럼")

by_table = defaultdict(list)

for row in rows:
    if (
        row["field_role"] == "BUSINESS_ATTRIBUTE"
        and not row["core_concept_id"]
    ):
        by_table[row["table"]].append(row)

for table in sorted(by_table):
    print(f"\n[{table}]")
    for row in by_table[table]:
        print(
            f"  {row['column']}: "
            f"{row['meaning'][:75]}"
        )

print("\n3. 주요 예시 확인")
examples = {
    "ID": "TECHNICAL_IDENTIFIER",
    "EMPLOYEE_ID": "REFERENCE_IDENTIFIER",
    "VALID_FROM": "TEMPORAL_FIELD",
    "REVISION": "VERSION_CONTROL",
    "STATUS": "BUSINESS_STATE",
    "AMOUNT": "BUSINESS_ATTRIBUTE",
}

for column, expected in examples.items():
    actual = classify(column)
    assert actual == expected
    print(f"  {column}: {actual}")

print("\n4. 검증")
assert sum(counts.values()) == 240
assert all(
    r["semantic_review_status"] == "UNREVIEWED"
    for r in rows
)

print("전체 컬럼 보존: PASS")
print("역할 분류 일관성: PASS")
print("업무 의미 자동 승인: 없음")
print("기존 사전 및 학습 데이터 변경: 없음")
print("ERPModuleV2 및 Oracle 변경: 없음")
print("최종 검증: PASS")
