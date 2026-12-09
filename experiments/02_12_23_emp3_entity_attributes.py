from pathlib import Path
import csv

ROOT = Path(__file__).resolve().parents[1]
LEX = ROOT / "data" / "lexicon"

OUTPUT = LEX / "emp3_entity_attribute_relations_draft.csv"

def read(name):
    with (LEX / name).open(
        "r", encoding="utf-8-sig", newline=""
    ) as f:
        return list(csv.DictReader(f))

concepts = read("unified_concepts_draft.csv")
field_links = read("unified_field_links_draft.csv")
inventory = read("emp3_concept_inventory.csv")

known_ids = {r["concept_id"] for r in concepts}

assert len(concepts) == 47
assert len(inventory) == 240

known_fields = {
    (r["table"], r["column"])
    for r in inventory
}

known_links = {
    (
        r["concept_id"],
        r["table"],
        r["column"]
    )
    for r in field_links
}

# 업무 대상 ID, 속성 ID, 테이블, 컬럼, 검토 사항
RELATIONS = [
    (
        "HR_EMPLOYEE",
        "EMP3_EMPLOYEE_ID",
        "E3_EMPLOYEE", "ID",
        "EMP3 내부 직원 ID이며 기존 EMPNO와 다름"
    ),
    (
        "HR_EMPLOYEE",
        "EMP3_EMPLOYEE_CODE",
        "E3_EMPLOYEE", "EMPLOYEE_CODE",
        "EMP3 표시 사번; 기존 EMPNO 대응 미검증"
    ),
    (
        "HR_EMPLOYEE",
        "EMP3_EMPLOYEE_NAME",
        "E3_EMPLOYEE", "DISPLAY_NAME",
        "직원 표시 이름; 신원 연결 키 아님"
    ),
    (
        "HR_JOB",
        "EMP3_JOB_CODE",
        "E3_JOB", "CODE",
        "직무 코드; 기존 EMP.JOB 변환 미검증"
    ),
    (
        "PAY_COMPENSATION",
        "EMP3_COMP_AMOUNT",
        "E3_COMPENSATION", "AMOUNT",
        "보수 구성·지급 주기·통화 확인 필요"
    ),
]

rows = []

for entity, attribute, table, column, note in RELATIONS:
    assert entity in known_ids, entity
    assert attribute in known_ids, attribute
    assert entity != attribute

    assert (table, column) in known_fields, (
        f"EMP3 실제 컬럼 누락: {table}.{column}"
    )

    assert (attribute, table, column) in known_links, (
        f"기존 필드 연결 근거 누락: "
        f"{attribute} / {table}.{column}"
    )

    rows.append({
        "entity_concept_id": entity,
        "relation_type": "HAS_ATTRIBUTE",
        "attribute_concept_id": attribute,
        "evidence_table": table,
        "evidence_column": column,
        "review_note": note,
        "review_status": "DRAFT",
        "approved": "NO",
        "identity_mapping_verified": "NO",
    })

assert len(rows) == 5
assert len({
    (r["entity_concept_id"], r["attribute_concept_id"])
    for r in rows
}) == 5

if OUTPUT.exists():
    assert read(OUTPUT.name) == rows, (
        "기존 출력 파일 내용이 현재 조사와 다릅니다."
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

    assert read(OUTPUT.name) == rows
    print("생성:", OUTPUT)

print("=" * 65)
print("02-12-23 EMP3 업무 대상·속성 관계")
print("=" * 65)

for r in rows:
    print()
    print(
        r["entity_concept_id"],
        "HAS_ATTRIBUTE",
        r["attribute_concept_id"]
    )
    print(
        "  근거:",
        f"{r['evidence_table']}.{r['evidence_column']}"
    )

print()
print("업무 대상·속성 관계:", len(rows))
print("통합 개념 ID 확인: PASS")
print("EMP3 실제 컬럼 확인: PASS")
print("기존 필드 연결 근거 확인: PASS")
print("업무 관계 자동 승인: 없음")
print("실제 직원 식별값 매핑: 미검증")
print("기존 사전 및 학습 데이터 변경: 없음")
print("ERPModuleV2·Oracle 변경: 없음")
print("최종 검증: PASS")
