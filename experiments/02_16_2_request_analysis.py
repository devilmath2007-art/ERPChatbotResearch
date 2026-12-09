from pathlib import Path
from contextlib import redirect_stdout
import io
import re
import runpy

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "experiments" / "02_15_3_entity_operation.py"

with redirect_stdout(io.StringIO()):
    state = runpy.run_path(str(SOURCE))

model = state["model"]
second_stage = state["second_stage"]

# 조직명은 이름의 형태로만 추출한다.
# 실제 ERP에 등록된 조직인지는 확인하지 않는다.
ORG_PATTERN = re.compile(
    r"([가-힣]{2,12}(?:실|부|팀))"
    r"(?=은|는|이|가|의|에|에서|마다|별|와|과|\s|$)"
)

# 이번 단계는 명시적인 숫자+원 단위만 처리한다.
MONEY_PATTERN = re.compile(
    r"(\d[\d,]*(?:\.\d+)?)\s*(억|천만|백만|만|천)?\s*원"
)

UNIT_MULTIPLIER = {
    "억": 100_000_000,
    "천만": 10_000_000,
    "백만": 1_000_000,
    "만": 10_000,
    "천": 1_000,
    None: 1,
}

def extract_org(question):
    return list(dict.fromkeys(
        m.group(1) for m in ORG_PATTERN.finditer(question)
    ))

def extract_money(question):
    match = MONEY_PATTERN.search(question)

    if not match:
        return None

    amount = float(match.group(1).replace(",", ""))
    unit = match.group(2)
    won = amount * UNIT_MULTIPLIER[unit]

    if not won.is_integer():
        return None

    # 숫자 뒤에 붙은 조건을 우선 확인한다.
    suffix = question[match.end():]
    condition = re.search(
        r"이상|이하|초과|미만", suffix
    )

    operators = {
        "이상": ">=",
        "이하": "<=",
        "초과": ">",
        "미만": "<",
    }

    return {
        "amount_won": int(won),
        "operator": (
            operators[condition.group()]
            if condition else None
        ),
    }

def extract_pay_basis(question):
    if re.search(r"월급|월\s*급여|월\s*보수", question):
        return "MONTHLY_PAY"

    if re.search(r"연봉|연간\s*급여", question):
        return "ANNUAL_PAY"

    return None

def analyze(question):
    first = str(model.predict([question])[0])

    final, objects, operations, reason = second_stage(
        question, first
    )

    orgs = extract_org(question)
    money = extract_money(question)
    pay_basis = extract_pay_basis(question)

    # 현재 10개 의도 밖의 조직 위치 질문.
    # 1차 모델이 직원 목록으로 오분류해도 덮어쓴다.
    location_request = bool(
        re.search(r"위치|소재지|어디에", question)
    )

    if location_request:
        return {
            "first": first,
            "final": "ORG_LOCATION_REQUEST",
            "objects": sorted(objects),
            "operations": operations,
            "orgs": orgs,
            "money": money,
            "pay_basis": pay_basis,
            "reason": "현재 연구의 10개 의도 밖",
            "status": "UNSUPPORTED_INTENT",
        }

    warnings = []

    if orgs:
        warnings.append(
            "조직명은 후보이며 실제 DB 존재 여부 미확인"
        )

    if money:
        if money["operator"] is None:
            warnings.append(
                "금액은 확인했으나 비교 조건 미확인"
            )

        if pay_basis is None:
            warnings.append(
                "월급/연봉 구분 미확인"
            )

        warnings.append(
            "실제 ERP 급여 항목과의 연결 미검증"
        )

    return {
        "first": first,
        "final": final,
        "objects": sorted(objects),
        "operations": operations,
        "orgs": orgs,
        "money": money,
        "pay_basis": pay_basis,
        "reason": reason,
        "status": (
            "REVIEW_REQUIRED"
            if warnings else "INTENT_CANDIDATE"
        ),
        "warnings": warnings,
    }

def show(question):
    result = analyze(question)

    print("\n질문:", question)
    print("1차 TF-IDF:", result["first"])
    print("업무 대상:", result["objects"])
    print("요청 동작:", result["operations"])
    print("조직명 후보:", result["orgs"])

    money = result["money"]
    if money:
        print(
            "금액 조건:",
            money["operator"] or "조건 미확인",
            f"{money['amount_won']:,}원"
        )
    else:
        print("금액 조건: 없음")

    print("급여 기준:", result["pay_basis"] or "미확인")
    print("최종 의도 후보:", result["final"])
    print("판단 상태:", result["status"])
    print("판단 근거:", result["reason"])

    for warning in result.get("warnings", []):
        print("주의:", warning)

    print("-" * 60)

# 사용자가 직접 입력했던 사례로 기본 검증
samples = [
    "월급이 500만원 이상인 사람은?",
    "기획실 위치는?",
    "기획실 인원은?",
]

assert extract_money(samples[0]) == {
    "amount_won": 5_000_000,
    "operator": ">=",
}
assert extract_org(samples[1]) == ["기획실"]
assert extract_org(samples[2]) == ["기획실"]
assert analyze(samples[1])["status"] == "UNSUPPORTED_INTENT"

print("=" * 60)
print("02-16-2 업무 조건 및 지원 범위 분석")
print("=" * 60)
print("기존 모델 그대로 사용 / 외부 API 없음 / DB 접속 없음")
print("기본 검증: PASS\n")

for question in samples:
    show(question)

print("\n직접 질문을 입력하세요. 종료는 exit")

while True:
    try:
        question = input("\n질문 > ").strip()
    except (KeyboardInterrupt, EOFError):
        print("\n종료")
        break

    if question.lower() in {"exit", "quit", "종료"}:
        print("종료")
        break

    if question:
        show(question)
