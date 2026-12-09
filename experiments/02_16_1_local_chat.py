from pathlib import Path
from contextlib import redirect_stdout
import io
import runpy

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "experiments" / "02_15_3_entity_operation.py"

if not SOURCE.is_file():
    raise SystemExit("기존 2중 판단 실험 파일이 없습니다.")

# 기존 학습 모델과 2차 판단 함수를 변경 없이 재사용
with redirect_stdout(io.StringIO()):
    state = runpy.run_path(str(SOURCE))

model = state["model"]
second_stage = state["second_stage"]

NAMES = {
    "DEPT_LIST": "부서 목록 조회",
    "EMP_LIST": "직원 목록 조회",
    "EMP_COUNT": "직원 수 계산",
    "SALARY_AVG": "평균 연봉 계산",
    "PERFORMANCE": "성과 조회",
    "COMPARISON": "비교 분석",
    "CORRELATION": "상관관계 분석",
    "TREND": "추세 분석",
    "CONTRIBUTION": "기여도 분석",
    "LABOR_COST": "인건비 분석",
}

print("=" * 60)
print("ERP 챗봇 연구 - 로컬 질문 이해 시험")
print("=" * 60)
print("외부 API 없음 / Oracle 접속 없음")
print("실제 업무 데이터 조회 없음")
print("종료하려면 exit 입력")
print()

while True:
    try:
        question = input("질문 > ").strip()
    except (EOFError, KeyboardInterrupt):
        print("\n종료")
        break

    if question.lower() in {"exit", "quit", "종료"}:
        print("종료")
        break

    if not question:
        continue

    first = str(model.predict([question])[0])

    final, objects, operations, reason = second_stage(
        question, first
    )

    print()
    print("1차 TF-IDF:", first, "-", NAMES.get(first, ""))
    print("업무 대상:", ", ".join(sorted(objects)) or "미확인")

    if operations:
        print("요청 동작:")
        for operation, evidence in operations.items():
            print(" ", operation, ":", ", ".join(evidence))
    else:
        print("요청 동작: 명확한 근거 없음")

    print("2차 판단 근거:", reason)
    print("최종 의도:", final, "-", NAMES.get(final, ""))
    print()
    print("※ 연구용 의도 후보입니다.")
    print("※ 실제 ERP 조회·계산은 실행하지 않습니다.")
    print("※ 질문 내용과 조건의 정확성은 별도 검증이 필요합니다.")
    print("-" * 60)
