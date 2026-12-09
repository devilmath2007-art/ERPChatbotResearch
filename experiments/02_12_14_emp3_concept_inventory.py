from pathlib import Path
from collections import Counter
import csv

ROOT = Path(__file__).resolve().parents[1]
LEXICON = ROOT / "data" / "lexicon"

SOURCE = Path(
    r"C:\ERPModuleV2\db\design\emp3\data_dictionary.csv"
)
CORE = LEXICON / "core_business_concepts_draft.csv"
OUTPUT = LEXICON / "emp3_concept_inventory.csv"


def read_csv(path):
    with path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as f:
        return list(csv.DictReader(f))


def write_csv(path, rows):
    with path.open(
        "x", encoding="utf-8-sig", newline=""
    ) as f:
        writer = csv.DictWriter(
            f, fieldnames=list(rows[0])
        )
        writer.writeheader()
        writer.writerows(rows)


dictionary = read_csv(SOURCE)
core = read_csv(CORE)

assert len(dictionary) == 240
assert len(core) == 10

known_ids = {r["concept_id"] for r in core}

# (테이블, 컬럼):
# (공통 개념 ID, 후보 상태, 검토 사유)
#
# CANDIDATE: 업무 개념 연결 후보
# CONDITIONAL: 추가 조건을 확인해야 하는 후보
#
# 실제 데이터의 직원·부서 ID가 연결되었다는 뜻은 아님

CANDIDATES = {
    ("E3_ORG", "ID"): (
        "ORG_DEPARTMENT", "CONDITIONAL",
        "조직 유형이 부서인지 확인 필요"
    ),
    ("E3_ORG", "CODE"): (
        "ORG_DEPARTMENT", "CONDITIONAL",
        "부서에 해당하는 조직 코드만 연결"
    ),
    ("E3_ORG", "NAME"): (
        "ORG_DEPARTMENT", "CONDITIONAL",
        "부서 유형의 조직 이름인지 확인"
    ),

    ("E3_EMPLOYEE", "ID"): (
        "HR_EMPLOYEE", "CANDIDATE",
        "EMP3 직원 내부 ID, 기존 EMPNO와 다름"
    ),
    ("E3_EMPLOYEE", "EMPLOYEE_CODE"): (
        "HR_EMPLOYEE", "CANDIDATE",
        "표시 사번, 기존 EMPNO와 대응 검증 필요"
    ),
    ("E3_EMPLOYEE", "DISPLAY_NAME"): (
        "HR_EMPLOYEE", "CANDIDATE",
        "표시 이름이며 직원 연결 키가 아님"
    ),
    ("E3_ASSIGNMENT", "EMPLOYEE_ID"): (
        "HR_EMPLOYEE", "CANDIDATE",
        "소속 이력에서 참조하는 직원 ID"
    ),

    ("E3_JOB", "ID"): (
        "HR_JOB", "CANDIDATE",
        "직무 내부 ID"
    ),
    ("E3_JOB", "NAME"): (
        "HR_JOB", "CANDIDATE",
        "직무 표시 명칭"
    ),
    ("E3_ASSIGNMENT", "JOB_ID"): (
        "HR_JOB", "CANDIDATE",
        "소속 이력에서 참조하는 직무 ID"
    ),

    ("E3_REPORTING", "EMPLOYEE_ID"): (
        "HR_REPORTING", "CANDIDATE",
        "보고 관계의 대상 직원"
    ),
    ("E3_REPORTING", "MANAGER_ID"): (
        "HR_REPORTING", "CANDIDATE",
        "보고 관계의 직속 관리자"
    ),

    ("E3_EMPLOYMENT", "VALID_FROM"): (
        "HR_HIRE_DATE", "CONDITIONAL",
        "고용 이력 시작일이 최초 입사일인지 확인"
    ),

    ("E3_COMPENSATION", "COMPONENT"): (
        "PAY_COMPENSATION", "CANDIDATE",
        "보수 구성 종류"
    ),
    ("E3_COMPENSATION", "AMOUNT"): (
        "PAY_COMPENSATION", "CANDIDATE",
        "보수 금액, 주기와 구성 구분 필요"
    ),
    ("E3_COMPENSATION", "FREQUENCY"): (
        "PAY_COMPENSATION", "CANDIDATE",
        "연간·월간 지급 기준"
    ),
    ("E3_COMPENSATION", "CURRENCY"): (
        "PAY_COMPENSATION", "CANDIDATE",
        "보수 통화 코드"
    ),
}

actual_fields = {
    (row["table"], row["column"])
    for row in dictionary
}

assert len(actual_fields) == len(dictionary)
assert set(CANDIDATES).issubset(actual_fields)

for cid, _, _ in CANDIDATES.values():
    assert cid in known_ids

rows = []

for field in dictionary:
    key = (field["table"], field["column"])
    candidate = CANDIDATES.get(key)

    if candidate is None:
        cid = ""
        status = "UNREVIEWED"
        note = "후속 업무 개념 분류 필요"
    else:
        cid, status, note = candidate

    rows.append({
        "table": field["table"],
        "column": field["column"],
        "oracle_type": field["oracle_type"],
        "nullable": field["nullable"],
        "sensitivity": field["sensitivity"],
        "meaning": field["meaning"],
        "core_concept_id": cid,
        "review_status": status,
        "review_note": note,
        "approved": "NO",
    })

print("=" * 65)
print("02-12-14 EMP3 전체 컬럼·공통 개념 조사")
print("=" * 65)

if OUTPUT.exists():
    print("기존 출력 파일 보존:", OUTPUT)
    saved = read_csv(OUTPUT)
    assert saved == rows, (
        "기존 파일과 현재 조사 결과가 다릅니다."
    )
else:
    write_csv(OUTPUT, rows)
    saved = read_csv(OUTPUT)
    assert saved == rows
    print("생성:", OUTPUT)

counts = Counter(
    row["review_status"] for row in rows
)

print()
print("전체 컬럼:", len(rows))
print("공통 개념:", len(core))
print("연결 후보:", counts["CANDIDATE"])
print("조건부 후보:", counts["CONDITIONAL"])
print("미검토:", counts["UNREVIEWED"])

print("\n업무 개념별 연결 후보:")

for concept in core:
    cid = concept["concept_id"]

    linked = [
        r for r in rows
        if r["core_concept_id"] == cid
    ]

    print(
        f"  {concept['standard_term']}: "
        f"{len(linked)}개"
    )

assert len(rows) == 240
assert len(CANDIDATES) == 17
assert (
    counts["CANDIDATE"]
    + counts["CONDITIONAL"]
    + counts["UNREVIEWED"]
) == 240

assert all(r["approved"] == "NO" for r in rows)

print()
print("240개 컬럼 누락 검사: PASS")
print("공통 개념 ID 참조 검사: PASS")
print("CSV 저장·재읽기 검사: PASS")
print("기존 사전 변경: 없음")
print("ERPModuleV2 변경: 없음")
print("Oracle 접속: 없음")
print("최종 검증: PASS")
