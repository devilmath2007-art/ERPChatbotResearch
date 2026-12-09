from pathlib import Path
import csv

ROOT = Path(__file__).resolve().parents[1]
LEX = ROOT / "data" / "lexicon"


def read(name):
    with (LEX / name).open(
        encoding="utf-8-sig", newline=""
    ) as f:
        return list(csv.DictReader(f))


def write(path, rows):
    with path.open(
        "x", encoding="utf-8-sig", newline=""
    ) as f:
        writer = csv.DictWriter(
            f, fieldnames=list(rows[0])
        )
        writer.writeheader()
        writer.writerows(rows)


existing = read("business_glossary.csv")
core = read("core_business_concepts_draft.csv")
new = read("emp3_new_concepts_draft.csv")
review = read("concept_merge_review.csv")

assert len(existing) == 29
assert len(core) == 10
assert len(new) == 12
assert len(review) == 7

sources = [
    ("EXISTING", existing),
    ("CORE", core),
    ("NEW", new),
]

all_concepts = {}

for source, records in sources:
    for item in records:
        cid = item["concept_id"]
        assert cid not in all_concepts

        all_concepts[cid] = {
            "concept_id": cid,
            "standard_term": item["standard_term"],
            "definition": item.get(
                "definition", ""
            ),
            "source_group": source,
            "review_status": "DRAFT",
            "approved": "NO",
        }

assert len(all_concepts) == 51

merge_rows = [
    r for r in review
    if r["proposed_action"] == "MERGE_REVIEW"
]

distinct_rows = [
    r for r in review
    if r["proposed_action"] == "KEEP_DISTINCT"
]

assert len(merge_rows) == 4
assert len(distinct_rows) == 3

# 검토표에 기록된 4건만 통합 후보로 취급
redirects = {}

for r in merge_rows:
    old_id = r["candidate_concept_id"]
    keep_id = r["keep_concept_id"]

    assert old_id in all_concepts
    assert keep_id in all_concepts
    assert old_id != keep_id
    assert old_id not in redirects

    redirects[old_id] = keep_id

# 현재 연구에서 검토한 관계가 정확히
# 예상한 네 쌍인지 추가로 확인한다.
EXPECTED = {
    "LEGACY_SCORE_VALUE": "EMP2_POINT",
    "COST_CAPACITY": "EMP3_CAPACITY_MINUTES",
    "OUTCOME_APPROVED_VALUE": "EMP3_OUTCOME_VALUE",
    "RESPONSIBILITY_SHARE":
        "EMP3_RESPONSIBILITY_SHARE",
}

assert redirects == EXPECTED

# 통합 후에도 반드시 별도 개념으로 유지할 관계
for r in distinct_rows:
    left = r["keep_concept_id"]
    right = r["candidate_concept_id"]

    assert left in all_concepts
    assert right in all_concepts

    resolved_left = redirects.get(left, left)
    resolved_right = redirects.get(right, right)

    assert resolved_left != resolved_right, (
        f"구분해야 할 개념이 합쳐짐: {left}, {right}"
    )

# 원본 51개 기록 중 후보 ID 4개를 제외하고
# 기존 ID를 유지한 47개 개념 목록 생성
unified = [
    item
    for cid, item in all_concepts.items()
    if cid not in redirects
]

assert len(unified) == 47

redirect_rows = []

for old_id, keep_id in redirects.items():
    original = all_concepts[old_id]
    target = all_concepts[keep_id]

    redirect_rows.append({
        "candidate_concept_id": old_id,
        "candidate_term": original["standard_term"],
        "keep_concept_id": keep_id,
        "keep_term": target["standard_term"],
        "review_status": "DRAFT",
        "approved": "NO",
    })

outputs = [
    (
        LEX / "unified_concepts_draft.csv",
        unified
    ),
    (
        LEX / "concept_id_redirects_draft.csv",
        redirect_rows
    ),
]

# 기존 결과가 하나라도 있으면 덮어쓰지 않는다.
if any(path.exists() for path, _ in outputs):
    print("기존 출력 파일이 있어 생성을 중단합니다.")
    for path, _ in outputs:
        if path.exists():
            print("보존:", path)
    raise SystemExit(1)

for path, rows in outputs:
    write(path, rows)
    assert read(path.name) == rows
    print("생성:", path.name, len(rows), "행")

print("=" * 65)
print("02-12-19 통합 업무 개념 사전 초안")
print("=" * 65)

print("원본 개념 기록:", len(all_concepts))
print("중복 통합 후보:", len(redirects))
print("통합 후 개념 기록:", len(unified))
print("구분 유지 관계:", len(distinct_rows))

print("\n기존 ID 연결:")
for row in redirect_rows:
    print(
        f"  {row['candidate_concept_id']}"
        f" → {row['keep_concept_id']}"
    )

print("\n검증")
print("개념 ID 중복 없음: PASS")
print("구분 유지 관계: PASS")
print("기존 사전 파일 변경: 없음")
print("실제 업무 승인: 없음")
print("ERPModuleV2 및 Oracle 변경: 없음")
print("최종 검증: PASS")
