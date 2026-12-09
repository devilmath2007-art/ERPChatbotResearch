from pathlib import Path
from collections import Counter, defaultdict
import csv

ROOT = Path(__file__).resolve().parents[1]
LEX = ROOT / "data" / "lexicon"
OUTPUT = LEX / "unified_field_links_draft.csv"

def read(name):
    with (LEX / name).open(
        "r", encoding="utf-8-sig", newline=""
    ) as f:
        return list(csv.DictReader(f))

unified = read("unified_concepts_draft.csv")
redirects = read("concept_id_redirects_draft.csv")
legacy = read("legacy_concept_links_draft.csv")
semantic = read("emp3_semantic_links_draft.csv")
glossary = read("business_glossary.csv")
inventory = read("emp3_concept_inventory.csv")

assert len(unified) == 47
assert len(redirects) == 4
assert len(legacy) == 15
assert len(semantic) == 21
assert len(glossary) == 29
assert len(inventory) == 240

known_ids = {r["concept_id"] for r in unified}
redirect_map = {
    r["candidate_concept_id"]: r["keep_concept_id"]
    for r in redirects
}

assert len(known_ids) == 47
assert len(redirect_map) == 4

valid_emp3_fields = {
    (r["table"], r["column"])
    for r in inventory
}

def resolve(cid):
    return redirect_map.get(cid, cid)

rows = []

def add(source, cid, table, column, role, note):
    resolved = resolve(cid)
    assert resolved in known_ids

    table = table.strip()
    column = column.strip()

    # EMP3는 240개 컬럼 목록과 정확히 대조한다.
    # 복합 표기나 미확인 경로는 자동 승인하지 않는다.
    if table.startswith("E3_"):
        if (table, column) in valid_emp3_fields:
            field_status = "FIELD_EXISTS"
        else:
            field_status = "REVIEW_FIELD_REFERENCE"
    else:
        field_status = "LEGACY_OR_OTHER"

    rows.append({
        "concept_id": resolved,
        "original_concept_id": cid,
        "table": table,
        "column": column,
        "field_role": role,
        "source": source,
        "field_status": field_status,
        "relation_verified": "NO",
        "review_note": note,
    })

for r in legacy:
    add(
        "LEGACY_LINK",
        r["concept_id"],
        r["legacy_table"],
        r["legacy_column"],
        r["field_role"],
        r["review_note"],
    )

for r in semantic:
    add(
        "EMP3_SEMANTIC",
        r["concept_id"],
        r["table"],
        r["column"],
        "업무 의미별 연결 후보",
        "02-12-16 연구 초안",
    )

for r in glossary:
    if r["source_table"] and r["source_column"]:
        add(
            "ORIGINAL_GLOSSARY",
            r["concept_id"],
            r["source_table"],
            r["source_column"],
            "기존 업무 사전의 원천 필드",
            "기존 용어 정의 출처, 관계 미승인",
        )

assert len(rows) >= 36
assert all(r["relation_verified"] == "NO" for r in rows)

if OUTPUT.exists():
    print("기존 출력 파일 보존:", OUTPUT)
    assert read(OUTPUT.name) == rows, (
        "기존 관계표와 현재 조사 결과가 다릅니다."
    )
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

counts = Counter(r["source"] for r in rows)
statuses = Counter(r["field_status"] for r in rows)

by_field = defaultdict(set)

for r in rows:
    key = (r["table"], r["column"])
    by_field[key].add(r["concept_id"])

multi_concept_fields = {
    k: v for k, v in by_field.items()
    if len(v) > 1
}

print("=" * 65)
print("02-12-21 통합 업무 개념·필드 연결표")
print("=" * 65)

print("\n1. 개념 연결 현황")
print("통합 개념:", len(unified))
print("전체 연결 기록:", len(rows))
print("기존 테이블 연결:", counts["LEGACY_LINK"])
print("EMP3 의미 연결:", counts["EMP3_SEMANTIC"])
print("기존 업무 사전 출처:", counts["ORIGINAL_GLOSSARY"])

print("\n2. EMP3 필드 존재 확인")
print("정확히 확인된 필드:", statuses["FIELD_EXISTS"])
print("참조 형식 재검토:", statuses["REVIEW_FIELD_REFERENCE"])
print("기존/기타 테이블:", statuses["LEGACY_OR_OTHER"])

print("\n3. 여러 개념과 연결된 필드")
print("검토 대상:", len(multi_concept_fields))

for (table, column), ids in sorted(
    multi_concept_fields.items()
):
    print(f"  {table}.{column}")
    for cid in sorted(ids):
        print("   -", cid)

print("\n4. 필드 참조 재검토 대상")
for r in rows:
    if r["field_status"] == "REVIEW_FIELD_REFERENCE":
        print(
            f"  {r['table']}.{r['column']}"
            f" / {r['concept_id']}"
        )

print("\n5. 검증")
assert all(r["concept_id"] in known_ids for r in rows)
assert len({(r["table"], r["column"])
            for r in inventory}) == 240

print("통합 개념 ID 참조: PASS")
print("기존 사전 변경: 없음")
print("실제 테이블 관계 자동 승인: 없음")
print("ERPModuleV2·Oracle 변경: 없음")
print("최종 검증: PASS")
