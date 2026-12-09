from pathlib import Path
from collections import Counter
import csv

ROOT = Path(__file__).resolve().parents[1]
LEX = ROOT / "data" / "lexicon"

def read(name):
    with (LEX / name).open(
        encoding="utf-8-sig", newline=""
    ) as f:
        return list(csv.DictReader(f))

unified = read("unified_concepts_draft.csv")
redirects = read("concept_id_redirects_draft.csv")
legacy = read("legacy_concept_links_draft.csv")
semantic = read("emp3_semantic_links_draft.csv")
original = read("business_glossary.csv")
core = read("core_business_concepts_draft.csv")
new = read("emp3_new_concepts_draft.csv")
review = read("concept_merge_review.csv")

assert len(unified) == 47
assert len(redirects) == 4
assert len(legacy) == 15
assert len(semantic) == 21

ids = [r["concept_id"] for r in unified]
known = set(ids)

assert len(ids) == len(known)

source_definitions = {}
for row in original + core + new:
    cid = row["concept_id"]
    assert cid not in source_definitions
    source_definitions[cid] = row.get(
        "definition", ""
    ).strip()

print("=" * 65)
print("02-12-20 통합 업무 개념 사전 무결성 검사")
print("=" * 65)

print("\n1. 개념 설명 확인")

empty = [
    r["concept_id"]
    for r in unified
    if not r["definition"].strip()
]

changed = [
    r["concept_id"]
    for r in unified
    if r["definition"].strip()
    != source_definitions[r["concept_id"]]
]

print("전체 개념:", len(unified))
print("설명이 비어 있는 개념:", len(empty))
print("원본과 설명이 다른 개념:", len(changed))

for cid in empty:
    print("  설명 없음:", cid)

for cid in changed:
    print("  설명 불일치:", cid)

print("\n2. 통합 ID 연결 확인")

redirect_map = {}

for row in redirects:
    old_id = row["candidate_concept_id"]
    keep_id = row["keep_concept_id"]

    assert old_id not in redirect_map
    assert old_id not in known
    assert keep_id in known

    redirect_map[old_id] = keep_id

    print(f"  {old_id} → {keep_id}")

def resolve(cid):
    return redirect_map.get(cid, cid)

print("\n3. 실제 컬럼 연결 참조 확인")

for row in legacy:
    resolved = resolve(row["concept_id"])
    assert resolved in known

for row in semantic:
    resolved = resolve(row["concept_id"])
    assert resolved in known

print("기존 DEPT·EMP·EMP2 연결:", len(legacy))
print("EMP3 연결:", len(semantic))
print("통합 ID로 해석 불가능한 연결: 0")

print("\n4. 별도 유지할 개념 검사")

distinct = [
    r for r in review
    if r["proposed_action"] == "KEEP_DISTINCT"
]

assert len(distinct) == 3

for row in distinct:
    left = resolve(row["keep_concept_id"])
    right = resolve(row["candidate_concept_id"])
    assert left != right
    print(f"  구분 유지: {left} / {right}")

print("\n5. 초안 상태 확인")

assert all(
    row["approved"] == "NO"
    for row in unified
)

assert all(
    row["approved"] == "NO"
    for row in redirects
)

assert not empty, "설명이 비어 있는 개념 존재"
assert not changed, "원본과 다른 설명 존재"

print("개념 ID 및 설명: PASS")
print("참조 ID 연결: PASS")
print("구분 유지 관계: PASS")
print("업무 개념 자동 승인: 없음")
print("원본 및 출력 파일 변경: 없음")
print("ERPModuleV2·Oracle 변경: 없음")
print("최종 검증: PASS")

