from pathlib import Path
import csv

ROOT = Path(__file__).resolve().parents[1]
V2 = Path(r"C:\ERPModuleV2")
LEXICON = ROOT / "data" / "lexicon"
OUTPUT = LEXICON / "legacy_emp3_mapping.csv"

JAVA = V2 / "src/main/java/jin/boot/erp/entity"
DICTIONARY = V2 / "db/design/emp3/data_dictionary.csv"

# 실제 Java 엔티티 파일 존재 여부
for name in ("Dept.java", "Emp.java", "Emp2.java"):
    assert (JAVA / name).is_file(), name

with DICTIONARY.open(
    encoding="utf-8-sig", newline=""
) as f:
    dictionary = list(csv.DictReader(f))

valid_targets = {
    (r["table"], r["column"])
    for r in dictionary
}

# 원본 필드, 대상 테이블, 대상 컬럼, 검토 사유
mapping = [
    ("DEPT", "DEPTNO", "E3_ORG", "CODE",
     "부서번호와 조직 코드의 변환 필요"),
    ("DEPT", "DNAME", "E3_ORG", "NAME",
     "부서 이름 대응 후보"),
    ("DEPT", "LOC", "", "",
     "EMP3 조직에 직접 대응하는 위치 컬럼 없음"),

    ("EMP", "EMPNO", "E3_EMPLOYEE", "EMPLOYEE_CODE",
     "사번 형식과 직원 식별 매핑 필요"),
    ("EMP", "ENAME", "E3_EMPLOYEE", "DISPLAY_NAME",
     "이름은 표시용이며 식별 키 아님"),
    ("EMP", "JOB", "E3_JOB", "NAME",
     "기존 직무 표현과 직무 마스터 비교"),
    ("EMP", "MGR", "E3_REPORTING", "MANAGER_ID",
     "관리자의 기존 사번을 EMP3 직원 ID로 변환"),
    ("EMP", "HIREDATE", "E3_EMPLOYMENT", "VALID_FROM",
     "입사일과 고용 이력의 시작일 비교"),
    ("EMP", "SAL", "E3_COMPENSATION", "AMOUNT",
     "급여 단위·구성·주기 미확정"),
    ("EMP", "COMM", "E3_COMPENSATION", "AMOUNT",
     "수당 구성과 중복 합산 여부 검토"),
    ("EMP", "DEPTNO", "E3_ASSIGNMENT", "ORG_ID",
     "소속 조직 ID와 효력 기간 변환 필요"),

    ("EMP2", "NO", "", "",
     "점수 기록 ID이며 직원 ID가 아님"),
    ("EMP2", "NAME", "", "",
     "이름으로 직원 신원을 연결할 수 없음"),
    ("EMP2", "POINT", "", "",
     "EMP3 평가 점수와 의미·계산법 다를 수 있음"),
    ("EMP2", "SCORE_DATE", "", "",
     "기록일과 평가 기간을 자동 동일시하지 않음"),
]

# 실제 Java 매핑에 있는 물리 컬럼을 확인한다.
expected = {
    "DEPT": {"DEPTNO", "DNAME", "LOC"},
    "EMP": {
        "EMPNO", "ENAME", "JOB", "MGR",
        "HIREDATE", "SAL", "COMM", "DEPTNO"
    },
    "EMP2": {"NO", "NAME", "POINT", "SCORE_DATE"}
}

for table, columns in expected.items():
    source = (JAVA / {
        "DEPT": "Dept.java",
        "EMP": "Emp.java",
        "EMP2": "Emp2.java",
    }[table]).read_text(encoding="utf-8")

    for column in columns:
        assert (
            f'name = "{column}"' in source
        ), f"Java 매핑 확인 실패: {table}.{column}"

assert {
    table: {
        col for t, col, _, _, _ in mapping if t == table
    }
    for table in expected
} == expected

rows = []

for table, col, target_table, target_col, note in mapping:
    if target_table:
        assert (
            target_table, target_col
        ) in valid_targets

    rows.append({
        "legacy_table": table,
        "legacy_column": col,
        "target_table": target_table,
        "target_column": target_col,
        "review_note": note,
        "mapping_status": (
            "CANDIDATE" if target_table
            else "NO_DIRECT_MATCH"
        ),
        "approved": "NO",
    })

print("=" * 60)
print("02-12-12 기존 테이블 → EMP3 대응 관계 조사")
print("=" * 60)

if OUTPUT.exists():
    print("기존 파일 보존:", OUTPUT)
    with OUTPUT.open(
        encoding="utf-8-sig", newline=""
    ) as f:
        saved = list(csv.DictReader(f))
    assert saved == rows, (
        "기존 저장 내용이 현재 조사 결과와 다릅니다."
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

    print("생성:", OUTPUT)

print("기존 필드:", len(rows))
print(
    "대응 후보:",
    sum(bool(r["target_table"]) for r in rows)
)
print(
    "직접 대응 없음:",
    sum(not r["target_table"] for r in rows)
)

print("원본 Java 매핑 확인: PASS")
print("대상 EMP3 컬럼 존재 확인: PASS")
print("실제 직원·부서 데이터 매핑: 미수행")
print("데이터베이스 변경: 없음")
print("ERPModuleV2 변경: 없음")
print("최종 검증: PASS")
