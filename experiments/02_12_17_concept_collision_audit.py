from pathlib import Path
from collections import defaultdict
from difflib import SequenceMatcher
import csv

ROOT = Path(__file__).resolve().parents[1]
LEX = ROOT / "data" / "lexicon"


def read(name):
    with (LEX / name).open(
        encoding="utf-8-sig", newline=""
    ) as f:
        return list(csv.DictReader(f))


core = read("core_business_concepts_draft.csv")
existing = read("business_glossary.csv")
new = read("emp3_new_concepts_draft.csv")
links = read("emp3_semantic_links_draft.csv")

assert len(core) == 10
assert len(existing) == 29
assert len(new) == 12
assert len(links) == 21

groups = [
    ("CORE", core),
    ("EXISTING", existing),
    ("NEW", new),
]

concepts = []

for source, records in groups:
    for row in records:
        concepts.append({
            "source": source,
            "id": row["concept_id"],
            "term": row["standard_term"],
        })

assert len(concepts) == 51

by_id = defaultdict(list)
by_term = defaultdict(list)

for item in concepts:
    by_id[item["id"]].append(item)
    by_term[
        item["term"].replace(" ", "")
    ].append(item)

id_collisions = {
    key: value
    for key, value in by_id.items()
    if len(value) > 1
}

term_collisions = {
    key: value
    for key, value in by_term.items()
    if len(value) > 1
}

print("=" * 65)
print("02-12-17 업무 개념 중복·충돌 조사")
print("=" * 65)

print("\n1. 전체 개념")
print("공통 개념:", len(core))
print("기존 세부 개념:", len(existing))
print("신규 후보:", len(new))
print("전체 개념 기록:", len(concepts))

print("\n2. 중복 개념 ID:", len(id_collisions))

for key, items in id_collisions.items():
    print(
        " ", key,
        [(x["source"], x["term"]) for x in items]
    )

print("\n3. 공백 제거 후 동일 이름:", len(term_collisions))

for key, items in term_collisions.items():
    print(
        " ", key,
        [(x["source"], x["id"]) for x in items]
    )

print("\n4. 기존·신규 개념의 유사한 명칭 후보")

similar_pairs = []

for a in existing:
    for b in new:
        name_a = a["standard_term"].replace(" ", "")
        name_b = b["standard_term"].replace(" ", "")

        score = SequenceMatcher(
            None, name_a, name_b
        ).ratio()

        if score >= 0.50:
            similar_pairs.append((
                score,
                a["standard_term"],
                b["standard_term"]
            ))

for score, a, b in sorted(
    similar_pairs, reverse=True
)[:30]:
    print(f"  {score:.3f}  {a} / {b}")

print("\n5. 같은 EMP3 컬럼에 연결된 개념")

field_map = defaultdict(list)

for row in existing:
    table = row["source_table"].strip()
    column = row["source_column"].strip()

    if table and column:
        field_map[(table, column)].append((
            row["concept_id"], "EXISTING"
        ))

for row in links:
    field_map[
        (row["table"], row["column"])
    ].append((
        row["concept_id"], row["source"]
    ))

conflicting_fields = {}

for field, values in field_map.items():
    ids = {cid for cid, _ in values}

    if len(ids) > 1:
        conflicting_fields[field] = values

print(
    "서로 다른 개념 ID가 연결된 컬럼:",
    len(conflicting_fields)
)

for (table, column), values in sorted(
    conflicting_fields.items()
):
    print(f"\n  {table}.{column}")

    for cid, source in values:
        print(f"    {cid} ({source})")

print("\n6. 검증")

known = {item["id"] for item in concepts}

assert all(
    row["concept_id"] in known
    for row in links
)

print("개념 참조 검사: PASS")
print("중복 및 충돌 조사: 완료")
print("중복 자동 병합: 없음")
print("기존 파일 수정: 없음")
print("신규 결과 파일 저장: 없음")
print("ERPModuleV2 및 Oracle 변경: 없음")
print("최종 실행: PASS")
