from difflib import get_close_matches

# 테스트 전용 가상 데이터
# 실제 ERP 조직 목록이 아님
SAMPLE_ORGS = [
    {"id": "DEMO-01", "name": "기획실"},
    {"id": "DEMO-02", "name": "연구실"},
    {"id": "DEMO-03", "name": "영업부"},
    {"id": "DEMO-04", "name": "생산팀"},
]

def resolve_org(name, allowed_orgs):
    # 허용된 조직 목록 안에서만 검색
    exact = [
        o for o in allowed_orgs
        if o["name"] == name
    ]

    if len(exact) == 1:
        return {
            "status": "EXACT",
            "org": exact[0],
            "candidates": [],
        }

    if len(exact) > 1:
        return {
            "status": "AMBIGUOUS",
            "org": None,
            "candidates": exact,
        }

    names = list(dict.fromkeys(
        o["name"] for o in allowed_orgs
    ))

    similar_names = get_close_matches(
        name, names, n=3, cutoff=0.55
    )

    candidates = [
        o for o in allowed_orgs
        if o["name"] in similar_names
    ]

    return {
        "status": (
            "CONFIRM_REQUIRED"
            if candidates else "NOT_FOUND"
        ),
        "org": None,
        "candidates": candidates,
    }

def show(name):
    result = resolve_org(name, SAMPLE_ORGS)

    print("\n입력 조직명:", name)
    print("판단 상태:", result["status"])

    if result["status"] == "EXACT":
        print("정확히 일치:", result["org"]["name"])
        print("가상 조직 ID:", result["org"]["id"])

    elif result["status"] in {
        "CONFIRM_REQUIRED", "AMBIGUOUS"
    }:
        print("확인할 후보:")
        for org in result["candidates"]:
            print(" -", org["name"])
        print("자동 확정: 하지 않음")

    else:
        print("허용된 목록에 대응 후보 없음")

# 필수 동작 검증
assert resolve_org(
    "기획실", SAMPLE_ORGS
)["status"] == "EXACT"

assert resolve_org(
    "기힉실", SAMPLE_ORGS
)["status"] == "CONFIRM_REQUIRED"

assert resolve_org(
    "없는조직", SAMPLE_ORGS
)["status"] == "NOT_FOUND"

print("=" * 60)
print("02-16-3 조직명 확인기 — 가상 데이터 실험")
print("=" * 60)

for name in ["기획실", "기힉실", "연구실", "없는조직"]:
    show(name)

print("\n조직명 확인 기본 검증: PASS")
print("실제 ERP 조직 존재 확인: 미수행")
print("오타 자동 확정: 없음")
print("ERPModuleV2·Oracle 변경: 없음")
print("외부 AI API 호출: 없음")
print("최종 검증: PASS")
