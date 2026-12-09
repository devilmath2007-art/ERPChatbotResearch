from pathlib import Path
import csv
import re

ROOT = Path(__file__).resolve().parents[1]
LEXICON = ROOT / "data" / "lexicon"

def read_csv(filename):
    with (LEXICON / filename).open(
        "r", encoding="utf-8-sig", newline=""
    ) as f:
        return list(csv.DictReader(f))

protected_rows = read_csv("protected_terms.csv")
alias_rows = read_csv("expression_aliases.csv")

protected_terms = {
    row["term"] for row in protected_rows
}

# 긴 보호 용어를 먼저 찾는다.
protected_pattern = re.compile(
    "|".join(
        re.escape(term)
        for term in sorted(
            protected_terms,
            key=len,
            reverse=True
        )
    )
)

# 긴 별칭을 먼저 처리한다.
aliases = sorted(
    alias_rows,
    key=lambda row: len(row["alias"]),
    reverse=True
)

# 설명 요청을 단순 조회라고 확정하지 않기 위한 임시 규칙
EXPLANATION_HINTS = (
    "계산법", "의미", "뜻", "설명",
    "방법", "이유", "공식"
)

def normalize_unprotected(text, explanation_request):
    changes = []
    result = text

    for row in aliases:
        alias = row["alias"]
        canonical = row["canonical"]

        if row["category"] == "REQUEST":
            if explanation_request:
                continue

            # 문장의 끝에 있는 요청 표현만 변환
            pattern = (
                re.escape(alias)
                + r"(?=\s*[?!.]?\s*$)"
            )
        else:
            # 독립된 목록 표현만 변환
            pattern = (
                r"(?<![가-힣A-Za-z0-9])"
                + re.escape(alias)
                + r"(?![가-힣A-Za-z0-9])"
            )

        result, count = re.subn(
            pattern, canonical, result
        )

        if count:
            changes.append((alias, canonical, count))

    return result, changes

def normalize_question(question):
    explanation_request = any(
        hint in question
        for hint in EXPLANATION_HINTS
    )

    segments = []
    changes = []
    found_protected = []
    last = 0

    for match in protected_pattern.finditer(question):
        before = question[last:match.start()]

        changed, applied = normalize_unprotected(
            before, explanation_request
        )

        segments.append(changed)
        changes.extend(applied)

        # 보호 용어는 변경하지 않고 그대로 보존
        segments.append(match.group())
        found_protected.append(match.group())

        last = match.end()

    tail, applied = normalize_unprotected(
        question[last:], explanation_request
    )

    segments.append(tail)
    changes.extend(applied)

    return {
        "original": question,
        "normalized": "".join(segments),
        "protected": found_protected,
        "changes": changes,
        "needs_review": explanation_request,
    }

# 실제 연구용 예시
examples = [
    "직원의 총인건비 명단 보여 줘",
    "직원 연봉 발생액 알려줘",
    "평가 모델 계산법 알려줘",
    "직원 명단 알려주세요",
    "직원 리스트 조회해 주세요",
    "평가 가중치 수정",
    "기여 배분율 보여줘",
    "총 인건비 알려줘",
]

print("=" * 60)
print("02-12-4 ERP 업무 용어 보호 및 표현 통일")
print("=" * 60)

print("보호 용어:", len(protected_rows))
print("일반 표현 후보:", len(alias_rows))

for question in examples:
    result = normalize_question(question)

    print()
    print("원본:", result["original"])
    print("변환:", result["normalized"])
    print("보호:", result["protected"])
    print("변경:", result["changes"])

    if result["needs_review"]:
        print("주의: 설명 요청 가능성 — 별도 의도 확인 필요")

# 자동 검증
assert normalize_question(
    "직원의 총인건비 명단 보여 줘"
)["normalized"] == (
    "직원의 총인건비 목록 조회요청"
)

assert normalize_question(
    "직원 연봉 발생액 알려줘"
)["normalized"] == (
    "직원 연봉 발생액 조회요청"
)

assert normalize_question(
    "평가 모델 계산법 알려줘"
)["normalized"] == (
    "평가 모델 계산법 알려줘"
)

assert normalize_question(
    "평가 가중치 수정"
)["normalized"] == (
    "평가 가중치 수정"
)

assert normalize_question(
    "기여 배분율 보여줘"
)["normalized"] == (
    "기여 배분율 조회요청"
)

# 원본은 항상 그대로 보존해야 한다.
for question in examples:
    assert normalize_question(question)["original"] == question

print()
print("=" * 60)
print("최종 검증: PASS")
print("원본 데이터 변경: 없음")
print("파일 저장: 없음")
print("표현 규칙 상태: 연구용 후보")
print("=" * 60)
