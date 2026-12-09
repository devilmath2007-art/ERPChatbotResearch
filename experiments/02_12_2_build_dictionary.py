from pathlib import Path
import csv

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "lexicon" / "protected_terms.csv"

DDL = "db/migrations/011_emp3.sql"
DESIGN = "docs/AI_CHATBOT_DESIGN.md"

# 각 항목:
# (보호 용어, 모듈, 테이블, 컬럼, 의미, 근거 문서)
TERMS = [
    ("부서번호", "DEPT", "DEPT", "DEPTNO",
     "기존 DEPT 모듈의 부서 식별번호", DESIGN),

    ("사번", "EMP", "EMP", "EMPNO",
     "기존 EMP 모듈의 사원번호", DESIGN),

    ("사원명", "EMP", "EMP", "ENAME",
     "기존 EMP 모듈의 사원 이름", DESIGN),

    ("EMP2 점수", "EMP2", "EMP2", "POINT",
     "EMP2 모듈에서 기록한 점수", DESIGN),

    ("직원 코드", "EMP3", "E3_EMPLOYEE", "EMPLOYEE_CODE",
     "EMP3 직원의 업무용 코드", DDL),

    ("직원 내부 식별번호", "EMP3", "E3_EMPLOYEE", "ID",
     "EMP3 직원의 내부 식별자", DDL),

    ("직원 표시 이름", "EMP3", "E3_EMPLOYEE", "DISPLAY_NAME",
     "EMP3 직원의 표시 이름", DDL),

    ("조직 코드", "EMP3", "E3_ORG", "CODE",
     "EMP3 조직의 업무용 코드", DDL),

    ("조직 유형", "EMP3", "E3_ORG", "KIND",
     "회사·본부·부서·팀 구분", DDL),

    ("직무 코드", "EMP3", "E3_JOB", "CODE",
     "EMP3 직무의 업무용 코드", DDL),

    ("근무 비율", "EMP3", "E3_ASSIGNMENT", "FTE",
     "직원 소속 기록의 FTE 비율", DDL),

    ("책임 분담율", "EMP3", "E3_RESPONSIBILITY", "SHARE",
     "조직 책임의 분담 비율", DDL),

    ("보수 구성 금액", "EMP3", "E3_COMPENSATION", "AMOUNT",
     "보수 구성 항목의 금액", DDL),

    ("보수 지급 주기", "EMP3", "E3_COMPENSATION", "FREQUENCY",
     "보수의 연간·월간 주기", DDL),

    ("연봉 발생액", "EMP3", "E3_LABOR_COST", "SALARY_ACCRUAL",
     "해당 기간에 귀속된 급여 금액", DDL),

    ("총인건비", "EMP3", "E3_LABOR_COST", "TOTAL_COST",
     "해당 기간의 총 인건비", DDL),

    ("가용 시간", "EMP3", "E3_LABOR_COST", "CAPACITY_MINUTES",
     "원가 계산에서 사용하는 가용 시간(분)", DDL),

    ("배부 원가", "EMP3", "E3_LABOR_COST", "ALLOCATED_COST",
     "배부된 인건비", DDL),

    ("잔여 원가", "EMP3", "E3_LABOR_COST", "RESIDUAL_COST",
     "아직 배부되지 않은 인건비", DDL),

    ("성과 가치", "EMP3", "E3_OUTCOME", "VALUE_AMOUNT",
     "프로젝트 성과의 기록된 금액", DDL),

    ("성과 가치 기준", "EMP3", "E3_OUTCOME", "VALUE_BASIS",
     "인건비 차감 전후의 가치 기준", DDL),

    ("기여 배분율", "EMP3", "E3_CONTRIBUTION", "SHARE",
     "성과 가치에 대한 개인의 배분 비율", DDL),

    ("기여 유형", "EMP3", "E3_CONTRIBUTION", "KIND",
     "직접·간접·전략 기여의 구분", DDL),

    ("평가 항목", "EMP3", "E3_METRIC", "NAME",
     "평가 지표의 명칭", DDL),

    ("평가 계산 유형", "EMP3", "E3_METRIC", "CALC_TYPE",
     "평가 지표의 계산 방식", DDL),

    ("평가 모델", "EMP3", "E3_MODEL", "CODE",
     "평가 항목과 계산 설정을 연결하는 모델", DDL),

    ("평가 가중치", "EMP3", "E3_MODEL_ITEM", "WEIGHT",
     "평가 모델에서 항목의 반영 비중", DDL),

    ("평활화 상수", "EMP3", "E3_MODEL_ITEM", "SMOOTHING_C",
     "평가 계산에 사용되는 비음수 상수", DDL),

    ("평가 점수", "EMP3", "E3_CALC_RESULT", "SCORE",
     "평가 계산 결과 점수", DDL),
]

COLUMNS = [
    "term",
    "module",
    "source_table",
    "source_column",
    "meaning",
    "source_document",
]

print("=" * 60)
print("02-12-2 ERP 고유 업무 용어 사전")
print("=" * 60)

# 1. 용어 자체의 중복 검사
names = [row[0] for row in TERMS]
assert len(names) == len(set(names)), "용어 중복 발견"

# 2. 필수 항목 누락 검사
assert all(
    len(row) == len(COLUMNS)
    and all(str(value).strip() for value in row)
    for row in TERMS
), "필수 정보 누락"

# 3. 중요 용어가 별도로 등록되었는지 검사
protected = set(names)

distinct_pairs = [
    ("사번", "직원 내부 식별번호"),
    ("연봉 발생액", "총인건비"),
    ("총인건비", "배부 원가"),
    ("책임 분담율", "기여 배분율"),
    ("평가 항목", "평가 모델"),
    ("평가 가중치", "기여 배분율"),
    ("성과 가치", "평가 점수"),
]

assert all(
    a in protected and b in protected and a != b
    for a, b in distinct_pairs
), "업무 용어 구분 오류"

# 4. 기존 파일은 덮어쓰지 않음
if OUTPUT.exists():
    print("기존 CSV가 존재합니다. 변경하지 않습니다.")
else:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT.open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.writer(file)
        writer.writerow(COLUMNS)
        writer.writerows(TERMS)

    print("신규 CSV 생성:", OUTPUT)

# 5. 저장 결과를 다시 읽어 검증
with OUTPUT.open(
    "r", encoding="utf-8-sig", newline=""
) as file:
    reader = csv.DictReader(file)
    saved_rows = list(reader)
    saved_columns = reader.fieldnames

assert saved_columns == COLUMNS
assert len(saved_rows) == len(TERMS), (
    "저장된 용어 수가 예상과 다릅니다."
)
assert saved_rows == [
    dict(zip(COLUMNS, row)) for row in TERMS
], "저장된 용어 내용이 예상과 다릅니다."

print()
print("등록 용어 수:", len(saved_rows))

module_counts = {}
for row in saved_rows:
    module = row["module"]
    module_counts[module] = module_counts.get(module, 0) + 1

print("모듈별 용어 수:")
for module, count in sorted(module_counts.items()):
    print(f"  {module}: {count}개")

print()
print("중요 업무 용어 구분:")
for a, b in distinct_pairs:
    print(f"  {a} != {b}")

print()
print("전체 검증: PASS")
