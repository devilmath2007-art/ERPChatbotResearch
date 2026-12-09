from pathlib import Path
from collections import defaultdict
import csv

SOURCE = Path(
    r"C:\ERPModuleV2\db\design\emp3\data_dictionary.csv"
)

GROUPS = {
    "조직": [
        "E3_ORG", "E3_ORG_PARENT"
    ],
    "인사": [
        "E3_EMPLOYEE", "E3_EMPLOYMENT",
        "E3_ASSIGNMENT", "E3_REPORTING",
        "E3_JOB", "E3_SKILL_RECORD"
    ],
    "보수·원가": [
        "E3_COMPENSATION", "E3_LABOR_COST"
    ],
    "업무·성과·기여": [
        "E3_PROJECT", "E3_TIME_ENTRY",
        "E3_OUTCOME", "E3_CONTRIBUTION",
        "E3_RESPONSIBILITY"
    ],
    "평가·계산": [
        "E3_METRIC", "E3_MODEL", "E3_MODEL_ITEM",
        "E3_OBSERVATION", "E3_APPRAISAL",
        "E3_APPRAISAL_ITEM", "E3_CALC_RUN",
        "E3_CALC_RESULT"
    ],
    "공통·관리": [
        "E3_DATASET", "E3_PERIOD",
        "E3_WORKFLOW_EVENT", "E3_SOURCE_MAP",
        "E3_ACCESS_GRANT"
    ]
}

KEY_FIELDS = {
    "E3_ORG": [
        "ID", "CODE", "NAME", "KIND"
    ],
    "E3_EMPLOYEE": [
        "ID", "EMPLOYEE_CODE", "DISPLAY_NAME"
    ],
    "E3_ASSIGNMENT": [
        "EMPLOYEE_ID", "ORG_ID", "JOB_ID",
        "GRADE", "POSITION", "FTE"
    ],
    "E3_REPORTING": [
        "EMPLOYEE_ID", "MANAGER_ID"
    ],
    "E3_COMPENSATION": [
        "EMPLOYEE_ID", "COMPONENT",
        "AMOUNT", "FREQUENCY", "CURRENCY"
    ],
    "E3_LABOR_COST": [
        "EMPLOYEE_ID", "ORG_ID", "PERIOD_ID",
        "SALARY_ACCRUAL", "TOTAL_COST",
        "ALLOCATED_COST", "RESIDUAL_COST"
    ],
    "E3_OUTCOME": [
        "PROJECT_ID", "PERIOD_ID",
        "VALUE_AMOUNT", "VALUE_BASIS"
    ],
    "E3_CONTRIBUTION": [
        "OUTCOME_ID", "EMPLOYEE_ID",
        "KIND", "SHARE"
    ],
}

print("=" * 65)
print("02-12-11 EMP3 실제 테이블 구조 조사")
print("=" * 65)

if not SOURCE.is_file():
    raise SystemExit(
        "데이터 사전 파일을 찾을 수 없습니다:\n"
        + str(SOURCE)
    )

with SOURCE.open(
    "r", encoding="utf-8-sig", newline=""
) as f:
    reader = csv.DictReader(f)
    assert {
        "table", "column", "oracle_type",
        "sensitivity", "meaning"
    }.issubset(reader.fieldnames or [])
    rows = list(reader)

tables = defaultdict(list)

for row in rows:
    tables[row["table"]].append(row)

print("\n1. 실제 데이터 사전")
print("파일:", SOURCE)
print("테이블:", len(tables))
print("컬럼:", len(rows))

assert len(tables) == 28
assert len(rows) == 240

print("\n2. 업무 영역별 테이블")

assigned = set()

for group, names in GROUPS.items():
    print(f"\n[{group}]")
    for name in names:
        assert name in tables, f"테이블 누락: {name}"
        assigned.add(name)
        print(
            f"  {name:25s} "
            f"{len(tables[name]):3d}개 컬럼"
        )

assert set(tables) == assigned, (
    "업무 영역별 테이블 분류에 누락 또는 불일치 발생"
)

print("\n3. 통합에 중요한 실제 컬럼 정의")

for table, fields in KEY_FIELDS.items():
    by_column = {
        row["column"]: row
        for row in tables[table]
    }

    print(f"\n[{table}]")

    for field in fields:
        assert field in by_column, (
            f"컬럼 누락: {table}.{field}"
        )

        row = by_column[field]

        print(
            f"  {field}\n"
            f"    의미: {row['meaning']}\n"
            f"    자료형: {row['oracle_type']}\n"
            f"    민감도: {row['sensitivity']}"
        )

print("\n4. 기존 DEPT·EMP와 통합 시 주의할 후보 관계")

candidates = [
    (
        "DEPT",
        "E3_ORG",
        "부서와 조직의 업무 의미 비교"
    ),
    (
        "EMP",
        "E3_EMPLOYEE",
        "기존 직원과 EMP3 직원 신원 대응 검증"
    ),
    (
        "EMP.DEPTNO",
        "E3_ASSIGNMENT.ORG_ID",
        "기존 부서 소속과 기간별 조직 소속 비교"
    ),
    (
        "EMP.MGR",
        "E3_REPORTING.MANAGER_ID",
        "관리자 보고 관계 검증"
    ),
    (
        "EMP.SAL / EMP.COMM",
        "E3_COMPENSATION",
        "급여 구성·통화·지급 주기 확인"
    ),
]

for old, new, note in candidates:
    print(f"\n  {old} → {new}")
    print("  검토:", note)
    print("  상태: 미검증 대응 후보")

print("\n5. 보존·검증")
print("읽은 파일: EMP3 데이터 사전 1개")
print("원본 파일 변경: 없음")
print("신규 CSV 생성: 없음")
print("Oracle 접속: 없음")
print("ERPModuleV2 변경: 없음")
print("전체 검증: PASS")
