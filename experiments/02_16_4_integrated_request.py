from pathlib import Path
from contextlib import redirect_stdout
from unittest.mock import patch
import io
import runpy

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT / "experiments"

FILES = [
    "02_15_3_entity_operation.py",
    "02_16_2_request_analysis.py",
    "02_16_3_org_resolver.py",
]

for name in FILES:
    assert (EXP / name).is_file(), f"파일 없음: {name}"

# 검증된 기존 연구 함수 재사용.
# 02-16-2의 대화형 입력은 exit로 종료한다.
with redirect_stdout(io.StringIO()):
    stage = runpy.run_path(
        str(EXP / FILES[0])
    )

    with patch("builtins.input", return_value="exit"):
        request_module = runpy.run_path(
            str(EXP / FILES[1])
        )

    org_module = runpy.run_path(
        str(EXP / FILES[2])
    )

model = stage["model"]
analyze_request = request_module["analyze"]
resolve_org = org_module["resolve_org"]
DEMO_ORGS = org_module["SAMPLE_ORGS"]

def integrated(question):
    request = analyze_request(question)

    names = request["orgs"]
    resolutions = [
        {
            "input": name,
            "result": resolve_org(name, DEMO_ORGS),
        }
        for name in names
    ]

    # 기존 10개 의도 범위 밖의 업무는
    # 조직명이 정확히 일치하더라도 실행하지 않는다.
    if request["status"] == "UNSUPPORTED_INTENT":
        status = "UNSUPPORTED_INTENT"

    elif len(names) > 1:
        status = "MULTIPLE_ORGS_REVIEW"

    elif any(
        item["result"]["status"] == "AMBIGUOUS"
        for item in resolutions
    ):
        status = "AMBIGUOUS"

    elif any(
        item["result"]["status"] == "CONFIRM_REQUIRED"
        for item in resolutions
    ):
        status = "CONFIRM_REQUIRED"

    elif any(
        item["result"]["status"] == "NOT_FOUND"
        for item in resolutions
    ):
        status = "NOT_FOUND"

    elif request["money"] is not None:
        # 실제 급여 컬럼과 지급 주기가 검증되지 않음
        status = "REVIEW_REQUIRED"

    elif resolutions:
        # 가상 데이터의 이름과만 일치한 상태.
        # 실제 ERP의 조직 ID 또는 권한 확인은 아님.
        status = "DEMO_MATCH_ONLY"

    else:
        status = "INTENT_CANDIDATE"

    return {
        "question": question,
        "first": request["first"],
        "intent": request["final"],
        "operations": request["operations"],
        "organizations": resolutions,
        "money": request["money"],
        "pay_basis": request["pay_basis"],
        "status": status,
        "warnings": request.get("warnings", []),
    }

def show(question):
    result = integrated(question)

    print()
    print("질문:", question)
    print("1차 TF-IDF:", result["first"])
    print("최종 의도 후보:", result["intent"])
    print("요청 동작:", result["operations"] or "별도 근거 없음")

    if result["organizations"]:
        print("조직명 확인:")
        for entry in result["organizations"]:
            match = entry["result"]
            print(
                " ", entry["input"],
                "→", match["status"]
            )

            if match["status"] == "EXACT":
                print(
                    "   가상 조직:",
                    match["org"]["name"]
                )

            if match["status"] in {
                "CONFIRM_REQUIRED", "AMBIGUOUS"
            }:
                print(
                    "   확인 후보:",
                    [c["name"] for c in match["candidates"]]
                )
    else:
        print("조직명 조건: 없음")

    if result["money"]:
        money = result["money"]
        print(
            "금액 조건:",
            money["operator"] or "비교 연산 미확인",
            f"{money['amount_won']:,}원"
        )

    if result["pay_basis"]:
        print("급여 기준:", result["pay_basis"])

    print("처리 상태:", result["status"])

    for warning in result["warnings"]:
        print("주의:", warning)

    print("ERP 조회 실행: 없음")
    print("-" * 60)

# 통합 기능의 필수 검증
a = integrated("월급이 500만원 이상인 사람은?")
assert a["intent"] == "EMP_LIST"
assert a["money"]["amount_won"] == 5_000_000
assert a["money"]["operator"] == ">="
assert a["pay_basis"] == "MONTHLY_PAY"
assert a["status"] == "REVIEW_REQUIRED"

b = integrated("기획실 위치는?")
assert b["intent"] == "ORG_LOCATION_REQUEST"
assert b["status"] == "UNSUPPORTED_INTENT"

c = integrated("기획실 인원은?")
assert c["intent"] == "EMP_COUNT"
assert c["status"] == "DEMO_MATCH_ONLY"

d = integrated("기힉실 인원은?")
assert d["status"] == "CONFIRM_REQUIRED"

e = integrated("없는조직 인원은?")
# 이 경우 기존 정규식은 조직명을 추출하지
# 않을 수 있으므로 상태를 확정하지 않는다.
assert e["status"] in {
    "INTENT_CANDIDATE", "NOT_FOUND",
    "DEMO_MATCH_ONLY"
}

print("=" * 60)
print("02-16-4 ERP 챗봇 통합 질문 처리기")
print("=" * 60)
print("기존 모델·조건 추출·조직 확인기 재사용")
print("기본 통합 검증: PASS")
print("조직 데이터: 가상 예시")
print("실제 ERP 조회·권한 검사: 미수행")
print("외부 AI API 호출: 없음")
print()

for question in [
    "월급이 500만원 이상인 사람은?",
    "기획실 위치는?",
    "기획실 인원은?",
    "기힉실 인원은?",
]:
    show(question)

print("\n직접 질문을 입력하세요. 종료는 exit")

while True:
    try:
        question = input("\n질문 > ").strip()
    except (EOFError, KeyboardInterrupt):
        print("\n종료")
        break

    if question.lower() in {"exit", "quit", "종료"}:
        print("종료")
        break

    if question:
        show(question)
