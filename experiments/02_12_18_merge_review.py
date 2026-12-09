from pathlib import Path
import csv

ROOT = Path(__file__).resolve().parents[1]
LEX = ROOT / "data" / "lexicon"

def read(name):
    with (LEX / name).open(
        encoding="utf-8-sig", newline=""
    ) as f:
        return list(csv.DictReader(f))

existing = read("business_glossary.csv")
core = read("core_business_concepts_draft.csv")
new = read("emp3_new_concepts_draft.csv")
links = read("emp3_semantic_links_draft.csv")

assert len(existing) == 29
assert len(core) == 10
assert len(new) == 12
assert len(links) == 21

all_concepts = {}

for source, records in [
    ("EXISTING", existing),
    ("CORE", core),
    ("NEW", new),
]:
    for row in records:
        cid = row["concept_id"]
        assert cid not in all_concepts
        all_concepts[cid] = {
            "term": row["standard_term"],
            "source": source,
        }

# (유지할 기존 ID, 통합 검토할 신규 ID, 근거)
PROPOSALS = [
    (
        "EMP2_POINT",
        "LEGACY_SCORE_VALUE",
        "같은 EMP2 점수 값을 지칭하는지 검토"
    ),
    (
        "EMP3_CAPACITY_MINUTES",
        "COST_CAPACITY",
        "동일 컬럼 E3_LABOR_COST.CAPACITY_MINUTES"
    ),
    (
        "EMP3_OUTCOME_VALUE",
        "OUTCOME_APPROVED_VALUE",
        "동일 컬럼 E3_OUTCOME.VALUE_AMOUNT"
    ),
    (
        "EMP3_RESPONSIBILITY_SHARE",
        "RESPONSIBILITY_SHARE",
        "동일 컬럼 E3_RESPONSIBILITY.SHARE"
    ),
]

assert len(PROPOSALS) == 4

existing_fields = {
    (
        row["source_table"],
        row["source_column"]
    ): row["concept_id"]
    for row in existing
    if row["source_table"] and row["source_column"]
}

new_fields = {
    row["concept_id"]: (
        row["table"], row["column"]
    )
    for row in links
    if row["source"] == "NEW_CANDIDATE"
}

rows = []

for keep_id, candidate_id, reason in PROPOSALS:
    assert keep_id in all_concepts
    assert candidate_id in all_concepts

    assert all_concepts[candidate_id]["source"] in {
        "NEW", "CORE"
    }

    if candidate_id in new_fields:
        field = new_fields[candidate_id]
        assert existing_fields.get(field) == keep_id, (
            f"동일 컬럼 검증 실패: {candidate_id}"
        )
        evidence = f"{field[0]}.{field[1]}"
    else:
        # EMP2 점수는 이름 일치에 따른 후보로만 유지
        evidence = "EMP2.POINT - 의미 재확인 필요"

    rows.append({
        "keep_concept_id": keep_id,
        "keep_term": all_concepts[keep_id]["term"],
        "candidate_concept_id": candidate_id,
        "candidate_term": all_concepts[candidate_id]["term"],
        "field_evidence": evidence,
        "reason": reason,
        "proposed_action": "MERGE_REVIEW",
        "review_status": "PENDING",
        "approved": "NO",
    })

# 서로 다른 의미이므로 병합 금지 후보를 명시한다.
distinct_pairs = [
    ("EMP3_CONTRIBUTION_SHARE",
     "EMP3_RESPONSIBILITY_SHARE",
     "기여 배분율과 책임 배분율"),
    ("EMP3_OUTCOME_VALUE",
     "EMP3_VALUE_BASIS",
     "성과 가치와 성과 가치 기준"),
    ("EMP3_JOB_CODE",
     "HR_TRACK",
     "직무 코드와 직무 경로"),
]

for left, right, reason in distinct_pairs:
    assert left in all_concepts
    assert right in all_concepts

    rows.append({
        "keep_concept_id": left,
        "keep_term": all_concepts[left]["term"],
        "candidate_concept_id": right,
        "candidate_term": all_concepts[right]["term"],
        "field_evidence": "",
        "reason": reason,
        "proposed_action": "KEEP_DISTINCT",
        "review_status": "PENDING",
        "approved": "NO",
    })

output = LEX / "concept_merge_review.csv"

if output.exists():
    saved = read("concept_merge_review.csv")
    assert saved == rows, (
        "기존 검토표가 현재 내용과 다릅니다."
    )
    print("기존 검토표 보존:", output)
else:
    with output.open(
        "x", encoding="utf-8-sig", newline=""
    ) as f:
        writer = csv.DictWriter(
            f, fieldnames=list(rows[0])
        )
        writer.writeheader()
        writer.writerows(rows)

    assert read("concept_merge_review.csv") == rows
    print("검토표 생성:", output)

print("=" * 65)
print("02-12-18 업무 개념 통합 검토")
print("=" * 65)

for row in rows:
    print()
    print("조치:", row["proposed_action"])
    print(
        "기존:", row["keep_term"],
        f"({row['keep_concept_id']})"
    )
    print(
        "비교:", row["candidate_term"],
        f"({row['candidate_concept_id']})"
    )
    print("근거:", row["reason"])

print()
print("통합 검토:", len(PROPOSALS), "건")
print("구분 유지:", len(distinct_pairs), "건")
print("현재 개념 기록:", len(all_concepts))
print(
    "4건 통합 승인 시 예상 개념 수:",
    len(all_concepts) - len(PROPOSALS)
)
print("자동 통합·승인: 없음")
print("기존 사전 변경: 없음")
print("ERPModuleV2·Oracle 변경: 없음")
print("최종 검증: PASS")
