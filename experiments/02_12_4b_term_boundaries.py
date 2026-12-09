from pathlib import Path
import csv
import re

ROOT = Path(__file__).resolve().parents[1]
LEXICON = ROOT / "data" / "lexicon"

def read_csv(name):
    with (LEXICON / name).open(
        "r", encoding="utf-8-sig", newline=""
    ) as f:
        return list(csv.DictReader(f))

protected_rows = read_csv("protected_terms.csv")
alias_rows = read_csv("expression_aliases.csv")

protected_terms = {
    row["term"] for row in protected_rows
}

assert len(protected_rows) == 29
assert len(alias_rows) == 14

# 기존 ERP 용어 사전에 이미 등록된 용어만
# 표준 용어로 확정된 것으로 취급한다.
VERIFIED_VARIANTS = {
    "총 인건비": "총인건비",
    "연봉발생액": "연봉 발생액",
    "평가가중치": "평가 가중치",
    "기여배분율": "기여 배분율",
}

assert all(
    canonical in protected_terms
    for canonical in VERIFIED_VARIANTS.values()
)

# 직접/간접 기여도는 아직 29개 보호 사전에
# 등록되지 않았으므로 연구용 후보로만 사용한다.
RESEARCH_VARIANTS = {
    "직접 기여도": "직접기여도",
    "간접 기여도": "간접기여도",
}

variants = {
    **VERIFIED_VARIANTS,
    **RESEARCH_VARIANTS,
}

# 조사 앞에서 용어를 인식한다.
# 예: '총 인건비를'에서 '총 인건비'만 치환.
PARTICLES = (
    "은", "는", "이", "가", "을", "를",
    "의", "에", "와", "과", "도", "만", "별"
)

letter = r"가-힣A-Za-z0-9"
particle_rule = "|".join(
    re.escape(p) for p in sorted(PARTICLES, key=len, reverse=True)
)

# 용어 앞에는 다른 한글·영문·숫자가 없어야 한다.
# 뒤에는 문장 경계 또는 독립된 조사가 허용된다.
RIGHT_BOUNDARY = (
    rf"(?=$|[^{letter}]|(?:{particle_rule})(?=$|[^{letter}]))"
)

def term_pattern(term):
    return re.compile(
        rf"(?<![{letter}])"
        + re.escape(term)
        + RIGHT_BOUNDARY
    )

variant_rules = [
    (term_pattern(alias), alias, canonical)
    for alias, canonical in sorted(
        variants.items(),
        key=lambda item: len(item[0]),
        reverse=True
    )
]

# 이미 확인된 용어 + 연구 후보 용어
all_protected = (
    protected_terms
    | set(RESEARCH_VARIANTS.values())
)

protected_pattern = re.compile(
    "|".join(
        term_pattern(term).pattern
        for term in sorted(
            all_protected,
            key=len,
            reverse=True
        )
    )
)

aliases = sorted(
    alias_rows,
    key=lambda row: len(row["alias"]),
    reverse=True
)

EXPLANATION_HINTS = (
    "계산법", "의미", "뜻",
    "설명", "이유", "공식"
)

def normalize_general(text, explanation_request):
    result = text
    changes = []

    for row in aliases:
        alias = row["alias"]
        canonical = row["canonical"]

        if row["category"] == "REQUEST":
            if explanation_request:
                continue

            # 요청 표현은 문장 끝에서만 치환
            pattern = (
                re.escape(alias)
                + r"(?=\s*[?!.]?\s*$)"
            )
        else:
            pattern = (
                rf"(?<![{letter}])"
                + re.escape(alias)
                + rf"(?![{letter}])"
            )

        result, count = re.subn(
            pattern, canonical, result
        )

        if count:
            changes.append(
                (alias, canonical, count)
            )

    return result, changes

def normalize_question(question):
    normalized = question
    changes = []

    # 1. 업무 용어의 띄어쓰기 변형을 먼저 통일
    for pattern, alias, canonical in variant_rules:
        normalized, count = pattern.subn(
            lambda match: canonical,
            normalized
        )

        if count:
            changes.append(
                (alias, canonical, count)
            )

    # 2. 업무 용어 보호
    protected_found = []
    parts = []
    last = 0

    explanation_request = any(
        hint in question
        for hint in EXPLANATION_HINTS
    )

    for match in protected_pattern.finditer(normalized):
        before = normalized[last:match.start()]

        changed, applied = normalize_general(
            before, explanation_request
        )

        parts.append(changed)
        changes.extend(applied)

        parts.append(match.group())
        protected_found.append(match.group())

        last = match.end()

    tail, applied = normalize_general(
        normalized[last:],
        explanation_request
    )

    parts.append(tail)
    changes.extend(applied)

    return {
        "original": question,
        "normalized": "".join(parts),
        "protected": protected_found,
        "changes": changes,
    }

TESTS = [
    (
        "총 인건비 알려줘",
        "총인건비 조회요청"
    ),
    (
        "총 인건비를 보여 줘",
        "총인건비를 조회요청"
    ),
    (
        "연봉발생액 알려줘",
        "연봉 발생액 조회요청"
    ),
    (
        "직접 기여도 알려줘",
        "직접기여도 조회요청"
    ),
    (
        "간접 기여도 알려줘",
        "간접기여도 조회요청"
    ),
    (
        "총 인건비 수정",
        "총인건비 수정"
    ),
    (
        "총 인건비 삭제",
        "총인건비 삭제"
    ),
    (
        "평가 모델 계산법 알려줘",
        "평가 모델 계산법 알려줘"
    ),
    (
        "가짜총 인건비 알려줘",
        "가짜총 인건비 조회요청"
    ),
    (
        "총 인건비용 알려줘",
        "총 인건비용 조회요청"
    ),
]

print("=" * 60)
print("02-12-4b 업무 용어 경계·띄어쓰기 보완 실험")
print("=" * 60)

passed = 0

for i, (question, expected) in enumerate(TESTS, 1):
    result = normalize_question(question)
    actual = result["normalized"]
    ok = actual == expected

    print()
    print(f"[{i:02d}] {'PASS' if ok else 'FAIL'}")
    print("원본:", question)
    print("변환:", actual)
    print("보호:", result["protected"])

    if not ok:
        print("예상:", expected)

    assert result["original"] == question

    if ok:
        passed += 1

# 핵심 업무 행위 구분
assert normalize_question(
    "총 인건비 조회"
)["normalized"] == "총인건비 조회"

assert normalize_question(
    "총 인건비 수정"
)["normalized"] == "총인건비 수정"

assert normalize_question(
    "총 인건비 삭제"
)["normalized"] == "총인건비 삭제"

# 직접/간접 용어가 서로 동일해지지 않아야 한다.
assert normalize_question(
    "직접 기여도"
)["normalized"] != normalize_question(
    "간접 기여도"
)["normalized"]

print()
print("=" * 60)
print(f"통과: {passed}/{len(TESTS)}")
print("기존 보호 사전 변경: 없음")
print("기존 동의어 사전 변경: 없음")
print("학습 데이터 변경: 없음")
print("연구용 직접/간접 기여도: 사전 미등록 상태")
print(
    "최종 결과:",
    "PASS" if passed == len(TESTS) else "FAIL"
)
print("=" * 60)

assert passed == len(TESTS)
