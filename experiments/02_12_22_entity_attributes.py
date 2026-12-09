from pathlib import Path
import csv
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[1]
LEX = ROOT / "data" / "lexicon"
OUTPUT = LEX / "entity_attribute_relations_draft.csv"

def read(name):
    with (LEX / name).open(
        encoding="utf-8-sig", newline=""
    ) as f:
        return list(csv.DictReader(f))

concepts = read("unified_concepts_draft.csv")
links = read("unified_field_links_draft.csv")

known = {r["concept_id"] for r in concepts}

by_field = defaultdict(set)

for row in links:
    by_field[(row["table"], row["column"])].add(
        row["concept_id"]
    )

# 실제 조사에서 발견된 업무 대상 ↔ 속성 관계
RELATIONS = [
    (
        "ORG_DEPARTMENT", "DEPT_NUMBER",
        "DEPT", "DEPTNO", "부서번호"
    ),
    (
        "HR_EMPLOYEE", "EMP_NUMBER",
        "EMP", "EMPNO", "사번"
    ),
    (
        "HR_EMPLOYEE", "EMP_NAME",
        "EMP", "ENAME", "사원명"
    ),
]

rows = []

for entity, attribute, table, column, name in RELATIONS:
    assert entity in known
    assert attribute in known
    assert entity != attribute

    actual = by_field[(table, column)]
    assert {entity, attribute}.issubset(actual), (
        f"기존 연결 근거 불일치: {table}.{column}"
    )

    rows.append({
        "entity_concept_id": entity,
        "relation_type": "HAS_ATTRIBUTE",
        "attribute_concept_id": attribute,
        "attribute_name": name,
        "evidence_table": table,
        "evidence_column": column,
        "review_status": "DRAFT",
        "approved": "NO",
    })

assert len(rows) == 3

if OUTPUT.exists():
    assert read(OUTPUT.name) == rows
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

    assert read(OUTPUT.name) == rows
    print("생성:", OUTPUT)

print("=" * 60)
print("02-12-22 업무 대상·속성 관계")
print("=" * 60)

for row in rows:
    print(
        row["entity_concept_id"],
        "HAS_ATTRIBUTE",
        row["attribute_concept_id"]
    )

print()
print("관계 초안:", len(rows))
print("실제 필드 근거 검사: PASS")
print("개념 자동 병합: 없음")
print("업무 승인: 없음")
print("기존 사전 변경: 없음")
print("ERPModuleV2·Oracle 변경: 없음")
print("최종 검증: PASS")
