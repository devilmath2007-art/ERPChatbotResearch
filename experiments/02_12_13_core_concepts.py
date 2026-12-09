from pathlib import Path
import csv
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
LEXICON = ROOT / "data" / "lexicon"
SOURCE = LEXICON / "legacy_emp3_mapping.csv"

def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def save_csv(path, rows):
    with path.open("x", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

# 기존 물리 필드를 바탕으로 제안하는 공통 업무 개념
# 개념 ID는 연구용이며 DB 컬럼이나 승인된 표준 코드가 아니다.
CONCEPTS = [
    ("ORG_DEPARTMENT", "부서", "조직의 부서 단위"),
    ("ORG_LOCATION", "부서 위치", "기존 부서에 기록된 위치 정보"),
    ("HR_EMPLOYEE", "직원", "인사 관리의 대상이 되는 사람"),
    ("HR_JOB", "직무", "직원이 수행하는 직무"),
    ("HR_REPORTING", "관리자 관계", "직원과 관리자 사이의 보고 관계"),
    ("HR_HIRE_DATE", "입사일", "직원의 최초 입사일 관련 정보"),
    ("PAY_COMPENSATION", "보수", "직원에게 지급하는 보수 구성"),
    ("LEGACY_SCORE_RECORD", "EMP2 점수 기록", "기존 EMP2 기록 자체"),
    ("LEGACY_SCORE_NAME", "EMP2 기록 이름", "EMP2 기록에 저장된 이름 문자열"),
    ("LEGACY_SCORE_VALUE", "EMP2 점수", "기존 EMP2의 점수 값"),
]

# 기존 필드마다 공통 업무 개념과 구체적 역할 지정
FIELD_ROLES = {
    ("DEPT", "DEPTNO"): ("ORG_DEPARTMENT", "부서 식별번호"),
    ("DEPT", "DNAME"): ("ORG_DEPARTMENT", "부서 표시 이름"),
    ("DEPT", "LOC"): ("ORG_LOCATION", "부서 위치"),

    ("EMP", "EMPNO"): ("HR_EMPLOYEE", "기존 사원번호"),
    ("EMP", "ENAME"): ("HR_EMPLOYEE", "직원 표시 이름"),
    ("EMP", "JOB"): ("HR_JOB", "직무 표시 값"),
    ("EMP", "MGR"): ("HR_REPORTING", "기존 관리자 사원번호"),
    ("EMP", "HIREDATE"): ("HR_HIRE_DATE", "기존 입사일"),
    ("EMP", "SAL"): ("PAY_COMPENSATION", "급여 금액"),
    ("EMP", "COMM"): ("PAY_COMPENSATION", "수당 금액"),
    ("EMP", "DEPTNO"): ("ORG_DEPARTMENT", "직원 소속 부서번호"),

    ("EMP2", "NO"): ("LEGACY_SCORE_RECORD", "점수 기록번호"),
    ("EMP2", "NAME"): ("LEGACY_SCORE_NAME", "기록된 이름"),
    ("EMP2", "POINT"): ("LEGACY_SCORE_VALUE", "점수"),
    ("EMP2", "SCORE_DATE"): (
        "LEGACY_SCORE_RECORD", "점수 기록일"
    ),
}

source = read_csv(SOURCE)
assert len(source) == 15

source_keys = {
    (row["legacy_table"], row["legacy_column"])
    for row in source
}
assert source_keys == set(FIELD_ROLES)

concept_rows = [
    {
        "concept_id": cid,
        "standard_term": term,
        "definition": definition,
        "review_status": "DRAFT",
        "approved": "NO",
    }
    for cid, term, definition in CONCEPTS
]

known_ids = {r["concept_id"] for r in concept_rows}
assert len(known_ids) == len(CONCEPTS)

link_rows = []

for row in source:
    key = (row["legacy_table"], row["legacy_column"])
    cid, role = FIELD_ROLES[key]
    assert cid in known_ids

    link_rows.append({
        "concept_id": cid,
        "legacy_table": row["legacy_table"],
        "legacy_column": row["legacy_column"],
        "field_role": role,
        "emp3_table_candidate": row["target_table"],
        "emp3_column_candidate": row["target_column"],
        "review_note": row["review_note"],
        "mapping_verified": "NO",
        "review_status": "DRAFT",
    })

output1 = LEXICON / "core_business_concepts_draft.csv"
output2 = LEXICON / "legacy_concept_links_draft.csv"

# 기존 파일이 있으면 두 파일 모두 새로 쓰지 않는다.
if output1.exists() or output2.exists():
    print("기존 출력 파일이 있어 생성하지 않습니다.")
    for p in (output1, output2):
        if p.exists():
            print("보존:", p)
    raise SystemExit(1)

save_csv(output1, concept_rows)
save_csv(output2, link_rows)

assert read_csv(output1) == concept_rows
assert read_csv(output2) == link_rows

counts = Counter(r["concept_id"] for r in link_rows)

print("=" * 60)
print("02-12-13 공통 업무 개념 사전 초안")
print("=" * 60)

for row in concept_rows:
    cid = row["concept_id"]
    print(
        f"{row['standard_term']}: "
        f"{cid} / 연결 필드 {counts[cid]}개"
    )

print()
print("공통 개념:", len(concept_rows))
print("기존 필드 연결:", len(link_rows))
print("생성:", output1.name)
print("생성:", output2.name)
print("자동 승인: 없음")
print("실제 데이터 매핑 검증: 미수행")
print("기존 사전·학습 데이터 변경: 없음")
print("Oracle 및 ERPModuleV2 변경: 없음")
print("최종 검증: PASS")
