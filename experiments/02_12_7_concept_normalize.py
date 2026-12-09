from pathlib import Path
import csv
import re

ROOT = Path(__file__).resolve().parents[1]
LEXICON = ROOT / "data" / "lexicon"

def load_csv(name):
    with (LEXICON / name).open(
        "r", encoding="utf-8-sig", newline=""
    ) as f:
        return list(csv.DictReader(f))

glossary = load_csv("business_glossary.csv")
variants = load_csv("term_variants.csv")
relations = load_csv("term_relations.csv")
aliases = load_csv("expression_aliases.csv")

# 개념 ID를 기준으로 업무 용어를 관리한다.
concepts = {
    row["concept_id"]: row
    for row in glossary
}

assert len(concepts) == len(glossary) == 29

# 표준 명칭과 다른 표기를 동일 개념으로 연결
forms = {}

for row in glossary:
    forms[row["standard_term"]] = row["concept_id"]

for row in variants:
    form = row["variant"]
    cid = row["concept_id"]
    assert cid in concepts
    assert form not in forms or forms[form] == cid
    forms[form] = cid

# 긴 표현 먼저 인식
ordered = sorted(forms, key=len, reverse=True)

letters = r"가-힣A-Za-z0-9"
particles = [
    "은", "는", "이", "가", "을", "를",
    "의", "에", "와", "과", "도", "만", "별"
]
particle_rule = "|".join(particles)

right_boundary = (
    rf"(?=$|[^{letters}]|"
    rf"(?:{particle_rule})(?=$|[^{letters}]))"
)

term_regex = re.compile(
    rf"(?<![{letters}])(?:"
    + "|".join(re.escape(x) for x in ordered)
    + ")"
    + right_boundary
)

REQUEST_HINTS = (
    "계산법", "설명", "의미", "뜻", "이유", "공식"
)

def normalize_general(text, explanation):
    result = text

    for row in sorted(
        aliases,
        key=lambda r: len(r["alias"]),
        reverse=True
    ):
        alias = row["alias"]
        replacement = row["canonical"]

        if row["category"] == "REQUEST":
            if explanation:
                continue
            pattern = re.escape(alias) + r"(?=\s*[?!.]?\s*$)"
        else:
            pattern = (
                rf"(?<![{letters}])"
                + re.escape(alias)
                + rf"(?![{letters}])"
            )

        result = re.sub(pattern, replacement, result)

    return result

def normalize_question(question):
    explanation = any(
        hint in question for hint in REQUEST_HINTS
    )

    parts = []
    detected = []
    last = 0

    for match in term_regex.finditer(question):
        # 보호 용어 밖의 일반 표현만 변환
        before = question[last:match.start()]
        parts.append(
            normalize_general(before, explanation)
        )

        original_term = match.group()
        concept_id = forms[original_term]
        concept = concepts[concept_id]
        standard = concept["standard_term"]

        parts.append(standard)

        detected.append({
            "original_term": original_term,
            "standard_term": standard,
            "concept_id": concept_id,
            "module": concept["module"],
            "source_table": concept["source_table"],
            "source_column": concept["source_column"],
        })

        last = match.end()

    parts.append(
        normalize_general(question[last:], explanation)
    )

    return {
        "original": question,
        "normalized": "".join(parts),
        "concepts": detected,
    }

# 업무 관계는 서로 다른 개념을 확인하는 용도
distinct_pairs = {
    frozenset((
        row["source_concept_id"],
        row["target_concept_id"]
    ))
    for row in relations
    if row["relation_type"] == "DISTINCT_FROM"
}

def explicitly_distinct(a, b):
    return frozenset((a, b)) in distinct_pairs

tests = [
    (
        "총 인건비 알려줘",
        "총인건비 조회요청",
        ["EMP3_TOTAL_LABOR_COST"]
    ),
    (
        "총 인건비를 보여 줘",
        "총인건비를 조회요청",
        ["EMP3_TOTAL_LABOR_COST"]
    ),
    (
        "연봉발생액과 총 인건비 비교 보여줘",
        "연봉 발생액과 총인건비 비교 조회요청",
        [
            "EMP3_SALARY_ACCRUAL",
            "EMP3_TOTAL_LABOR_COST"
        ]
    ),
    (
        "평가 항목과 평가 모델 설명",
        "평가 항목과 평가 모델 설명",
        ["EMP3_METRIC", "EMP3_APPRAISAL_MODEL"]
    ),
    (
        "총 인건비 삭제",
        "총인건비 삭제",
        ["EMP3_TOTAL_LABOR_COST"]
    ),
    (
        "가짜총 인건비 알려줘",
        "가짜총 인건비 조회요청",
        []
    ),
    (
        "총 인건비용 알려줘",
        "총 인건비용 조회요청",
        []
    ),
]

print("=" * 60)
print("02-12-7 ERP 개념 ID 기반 정규화")
print("=" * 60)

passed = 0

for i, (question, expected_text, expected_ids) in enumerate(
    tests, 1
):
    result = normalize_question(question)

    actual_ids = [
        x["concept_id"] for x in result["concepts"]
    ]

    ok = (
        result["original"] == question
        and result["normalized"] == expected_text
        and actual_ids == expected_ids
    )

    print()
    print(f"[{i:02d}] {'PASS' if ok else 'FAIL'}")
    print("원본:", question)
    print("정규화:", result["normalized"])
    print("개념 ID:", actual_ids)

    if not ok:
        print("예상 문장:", expected_text)
        print("예상 개념:", expected_ids)

    if ok:
        passed += 1

# 등록된 서로 다른 업무 개념을 동일시하면 안 된다.
assert explicitly_distinct(
    "EMP3_SALARY_ACCRUAL",
    "EMP3_TOTAL_LABOR_COST"
)

assert explicitly_distinct(
    "EMP3_METRIC",
    "EMP3_APPRAISAL_MODEL"
)

print()
print("=" * 60)
print(f"테스트 통과: {passed}/{len(tests)}")
print("업무 개념:", len(concepts))
print("다른 표기:", len(variants))
print("원본 CSV 변경: 없음")
print("DB 조회/권한 판단: 없음")
print("최종 결과:",
      "PASS" if passed == len(tests) else "FAIL")
print("=" * 60)

assert passed == len(tests)
