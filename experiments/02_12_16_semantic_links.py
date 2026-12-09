from pathlib import Path
import csv
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
LEX = ROOT / "data" / "lexicon"

def read_csv(path):
    with path.open(
        encoding="utf-8-sig", newline=""
    ) as f:
        return list(csv.DictReader(f))

def save_csv(path, rows):
    with path.open(
        "x", encoding="utf-8-sig", newline=""
    ) as f:
        writer = csv.DictWriter(
            f, fieldnames=list(rows[0])
        )
        writer.writeheader()
        writer.writerows(rows)

fields = read_csv(
    LEX / "emp3_field_roles_draft.csv"
)
glossary = read_csv(
    LEX / "business_glossary.csv"
)

assert len(fields) == 240
assert len(glossary) == 29

known_fields = {
    (r["table"], r["column"])
    for r in fields
}
known_concepts = {
    r["concept_id"] for r in glossary
}

# 기존 업무 용어 사전의 개념 ID를 재사용한다.
EXISTING = [
    ("E3_LABOR_COST", "SALARY_ACCRUAL",
     "EMP3_SALARY_ACCRUAL"),
    ("E3_LABOR_COST", "TOTAL_COST",
     "EMP3_TOTAL_LABOR_COST"),
    ("E3_LABOR_COST", "ALLOCATED_COST",
     "EMP3_ALLOCATED_COST"),
    ("E3_LABOR_COST", "RESIDUAL_COST",
     "EMP3_RESIDUAL_COST"),
    ("E3_CONTRIBUTION", "SHARE",
     "EMP3_CONTRIBUTION_SHARE"),
    ("E3_MODEL_ITEM", "WEIGHT",
     "EMP3_MODEL_WEIGHT"),
    ("E3_MODEL_ITEM", "SMOOTHING_C",
     "EMP3_SMOOTHING_C"),
    ("E3_CALC_RESULT", "SCORE",
     "EMP3_APPRAISAL_SCORE"),
    ("E3_ASSIGNMENT", "FTE",
     "EMP3_FTE"),
]

# 기존 사전에 없는 개념만 별도의 초안으로 작성
# ID는 연구용 제안이며 승인된 표준 코드가 아니다.
NEW = [
    (
        "HR_GRADE", "직급 수준",
        "직원 소속 이력의 직급 수준",
        "E3_ASSIGNMENT", "GRADE"
    ),
    (
        "HR_POSITION", "보직",
        "직원에게 부여된 보직",
        "E3_ASSIGNMENT", "POSITION"
    ),
    (
        "HR_TRACK", "직무 경로",
        "실무·관리·전문 경로",
        "E3_ASSIGNMENT", "TRACK"
    ),
    (
        "COST_CAPACITY", "유급 가용시간",
        "해당 기간의 유급 가용시간(분)",
        "E3_LABOR_COST", "CAPACITY_MINUTES"
    ),
    (
        "RESPONSIBILITY_SHARE", "책임 배분율",
        "조직 책임을 배분한 비율",
        "E3_RESPONSIBILITY", "SHARE"
    ),
    (
        "OUTCOME_APPROVED_VALUE", "승인 성과 가치",
        "승인된 성과 가치이며 매출이나 이익과 동일하지 않음",
        "E3_OUTCOME", "VALUE_AMOUNT"
    ),
    (
        "OBSERVATION_ACTUAL", "관측 실적",
        "평가 항목의 실제 관측값",
        "E3_OBSERVATION", "ACTUAL"
    ),
    (
        "OBSERVATION_TARGET", "사전 합의 목표",
        "평가 전에 합의한 목표값",
        "E3_OBSERVATION", "TARGET"
    ),
    (
        "CALC_ACTUAL_SHARE", "실제 관측 비중",
        "원가중치 중 실제 완료 비중",
        "E3_CALC_RESULT", "ACTUAL_SHARE"
    ),
    (
        "CALC_DEFAULT_SHARE", "기본값 적용 비중",
        "원가중치 중 기본값 적용 비중",
        "E3_CALC_RESULT", "DEFAULT_SHARE"
    ),
    (
        "CALC_ESTIMATED_SHARE", "추정값 적용 비중",
        "원가중치 중 허용 추정 비중",
        "E3_CALC_RESULT", "ESTIMATED_SHARE"
    ),
    (
        "CALC_MISSING_SHARE", "자료 부족 비중",
        "원가중치 중 제외 또는 필수 누락 비중",
        "E3_CALC_RESULT", "MISSING_SHARE"
    ),
]

assert all(
    cid in known_concepts
    for _, _, cid in EXISTING
)

new_ids = {item[0] for item in NEW}
assert len(new_ids) == len(NEW)
assert not new_ids & known_concepts

links = []

for table, column, cid in EXISTING:
    links.append({
        "table": table,
        "column": column,
        "concept_id": cid,
        "source": "EXISTING_GLOSSARY",
        "review_status": "DRAFT",
        "approved": "NO",
    })

for cid, term, definition, table, column in NEW:
    links.append({
        "table": table,
        "column": column,
        "concept_id": cid,
        "source": "NEW_CANDIDATE",
        "review_status": "DRAFT",
        "approved": "NO",
    })

assert all(
    (r["table"], r["column"]) in known_fields
    for r in links
)

assert len({
    (r["table"], r["column"]) for r in links
}) == len(links)

new_rows = [
    {
        "concept_id": cid,
        "standard_term": term,
        "definition": definition,
        "review_status": "DRAFT",
        "approved": "NO",
    }
    for cid, term, definition, _, _ in NEW
]

outputs = [
    (
        LEX / "emp3_semantic_links_draft.csv",
        links
    ),
    (
        LEX / "emp3_new_concepts_draft.csv",
        new_rows
    ),
]

# 기존 파일이 있으면 모두 보존한다.
if any(path.exists() for path, _ in outputs):
    raise SystemExit(
        "출력 파일이 이미 존재하여 생성을 중단합니다."
    )

for path, rows in outputs:
    save_csv(path, rows)
    assert read_csv(path) == rows
    print("생성:", path.name, len(rows), "행")

counts = Counter(r["source"] for r in links)

print("=" * 60)
print("02-12-16 업무 의미별 개념 연결 초안")
print("=" * 60)
print("기존 개념 재사용:", counts["EXISTING_GLOSSARY"])
print("신규 개념 후보:", counts["NEW_CANDIDATE"])
print("전체 필드 연결 초안:", len(links))
print("기존 29개 사전 수정: 없음")
print("원본 240개 컬럼 목록 수정: 없음")
print("업무 개념 자동 승인: 없음")
print("Oracle 및 ERPModuleV2 변경: 없음")
print("최종 검증: PASS")
