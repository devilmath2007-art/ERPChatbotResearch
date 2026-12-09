from pathlib import Path
import csv

ROOT = Path(__file__).resolve().parents[1]
LEXICON = ROOT / "data" / "lexicon"

SOURCE = LEXICON / "protected_terms.csv"

OUTPUTS = {
    "glossary": LEXICON / "business_glossary.csv",
    "variants": LEXICON / "term_variants.csv",
    "relations": LEXICON / "term_relations.csv",
}

# 개념 ID는 이번 연구에서 제안한 이름이다.
# 원본 Oracle 컬럼명이나 공식 기업 표준 코드는 아니다.
IDS = {
    "부서번호": "DEPT_NUMBER",
    "사번": "EMP_NUMBER",
    "사원명": "EMP_NAME",
    "EMP2 점수": "EMP2_POINT",
    "직원 코드": "EMP3_EMPLOYEE_CODE",
    "직원 내부 식별번호": "EMP3_EMPLOYEE_ID",
    "직원 표시 이름": "EMP3_EMPLOYEE_NAME",
    "조직 코드": "EMP3_ORG_CODE",
    "조직 유형": "EMP3_ORG_KIND",
    "직무 코드": "EMP3_JOB_CODE",
    "근무 비율": "EMP3_FTE",
    "책임 분담율": "EMP3_RESPONSIBILITY_SHARE",
    "보수 구성 금액": "EMP3_COMP_AMOUNT",
    "보수 지급 주기": "EMP3_COMP_FREQUENCY",
    "연봉 발생액": "EMP3_SALARY_ACCRUAL",
    "총인건비": "EMP3_TOTAL_LABOR_COST",
    "가용 시간": "EMP3_CAPACITY_MINUTES",
    "배부 원가": "EMP3_ALLOCATED_COST",
    "잔여 원가": "EMP3_RESIDUAL_COST",
    "성과 가치": "EMP3_OUTCOME_VALUE",
    "성과 가치 기준": "EMP3_VALUE_BASIS",
    "기여 배분율": "EMP3_CONTRIBUTION_SHARE",
    "기여 유형": "EMP3_CONTRIBUTION_KIND",
    "평가 항목": "EMP3_METRIC",
    "평가 계산 유형": "EMP3_CALC_TYPE",
    "평가 모델": "EMP3_APPRAISAL_MODEL",
    "평가 가중치": "EMP3_MODEL_WEIGHT",
    "평활화 상수": "EMP3_SMOOTHING_C",
    "평가 점수": "EMP3_APPRAISAL_SCORE",
}

# 실제 보호 사전에 있는 표준 용어의 표기 변형만 연결.
# 아직 자동 치환을 실행하지 않는다.
VARIANTS = [
    ("총 인건비", "총인건비"),
    ("연봉발생액", "연봉 발생액"),
    ("평가가중치", "평가 가중치"),
    ("기여배분율", "기여 배분율"),
]

# DISTINCT_FROM은 서로 다른 개념이라는 뜻.
# 계산상 관련이 있어도 동의어로 합치면 안 된다.
RELATIONS = [
    ("사번", "직원 내부 식별번호"),
    ("연봉 발생액", "총인건비"),
    ("총인건비", "배부 원가"),
    ("책임 분담율", "기여 배분율"),
    ("평가 항목", "평가 모델"),
    ("평가 가중치", "기여 배분율"),
    ("성과 가치", "평가 점수"),
]

def read_csv(path):
    with path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as f:
        return list(csv.DictReader(f))

def write_csv(path, columns, rows):
    # x 모드: 이미 존재하면 덮어쓰지 않음
    with path.open(
        "x", encoding="utf-8-sig", newline=""
    ) as f:
        writer = csv.DictWriter(
            f, fieldnames=columns
        )
        writer.writeheader()
        writer.writerows(rows)

print("=" * 60)
print("02-12-6 ERP Business Glossary")
print("=" * 60)

source_rows = read_csv(SOURCE)
source_terms = {r["term"] for r in source_rows}

assert len(source_rows) == 29
assert source_terms == set(IDS), (
    "원본 용어와 개념 ID 목록이 일치하지 않습니다."
)
assert len(set(IDS.values())) == len(IDS), (
    "개념 ID가 중복되었습니다."
)

glossary = [
    {
        "concept_id": IDS[r["term"]],
        "standard_term": r["term"],
        "module": r["module"],
        "definition": r["meaning"],
        "source_table": r["source_table"],
        "source_column": r["source_column"],
        "source_document": r["source_document"],
        "review_status": "DRAFT",
    }
    for r in source_rows
]

variants = [
    {
        "variant": variant,
        "concept_id": IDS[standard],
        "standard_term": standard,
        "review_status": "CANDIDATE",
    }
    for variant, standard in VARIANTS
]

relations = [
    {
        "source_concept_id": IDS[a],
        "relation_type": "DISTINCT_FROM",
        "target_concept_id": IDS[b],
        "review_status": "DRAFT",
    }
    for a, b in RELATIONS
]

# 기본 무결성 검증
known_ids = set(IDS.values())

assert all(
    r["concept_id"] in known_ids
    for r in variants
)
assert all(
    r["source_concept_id"] in known_ids
    and r["target_concept_id"] in known_ids
    and r["source_concept_id"] != r["target_concept_id"]
    for r in relations
)
assert len({
    r["variant"] for r in variants
}) == len(variants)

# 한 파일이라도 있으면 아무것도 덮어쓰지 않는다.
existing = [
    str(path)
    for path in OUTPUTS.values()
    if path.exists()
]

if existing:
    print("기존 출력 파일이 있어 생성을 중단합니다.")
    for name in existing:
        print("보존:", name)
    raise SystemExit(1)

tables = [
    (
        OUTPUTS["glossary"],
        list(glossary[0].keys()),
        glossary,
    ),
    (
        OUTPUTS["variants"],
        list(variants[0].keys()),
        variants,
    ),
    (
        OUTPUTS["relations"],
        list(relations[0].keys()),
        relations,
    ),
]

for path, columns, rows in tables:
    write_csv(path, columns, rows)
    saved = read_csv(path)
    assert saved == rows
    print(f"생성: {path.name} / {len(rows)}행")

print()
print("업무 개념:", len(glossary))
print("표기 변형 후보:", len(variants))
print("서로 다른 개념 관계:", len(relations))
print("모든 개념 ID 참조 검증: PASS")
print("CSV 저장·재읽기 검증: PASS")
print("기존 학습 데이터 및 기존 사전 변경: 없음")
print("전체 검증: PASS")
