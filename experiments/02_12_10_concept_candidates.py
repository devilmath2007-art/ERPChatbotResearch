from pathlib import Path
from collections import Counter
import csv
import re
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data" / "training.csv"
OUTPUT = ROOT / "data" / "lexicon" / "concept_candidates.csv"

df = pd.read_csv(SOURCE, encoding="utf-8-sig")

assert len(df) == 300
assert {"question", "intent"}.issubset(df.columns)
assert df[["question", "intent"]].notna().all().all()

# (용어, 분류, 의미)
# 실제 질문에서 확인한 연구 후보이며 공식 업무 정의가 아님
CANDIDATES = [
    ("부서", "BUSINESS", "조직상의 부서"),
    ("직원", "BUSINESS", "직원 또는 사원"),
    ("사원", "BUSINESS", "직원을 가리키는 표현"),
    ("재직자", "BUSINESS", "기준 기간 또는 시점에 재직 중인 사람"),
    ("연봉", "BUSINESS", "연간 보수 관련 개념, 기준 확인 필요"),
    ("급여", "BUSINESS", "급여 관련 개념, 지급 주기 확인 필요"),
    ("인건비", "BUSINESS", "인력 관련 비용, 범위 확인 필요"),
    ("성과", "BUSINESS", "업무 성과, 측정 지표 확인 필요"),
    ("실적", "BUSINESS", "관측된 업무 실적"),
    ("기여도", "BUSINESS", "성과에 대한 기여, 평가 기준 확인 필요"),
    ("인원수", "MEASURE", "사람 수를 세는 지표"),
    ("점수", "MEASURE", "점수, 평가 체계 확인 필요"),
    ("합계", "ANALYSIS", "수치를 더한 결과"),
    ("평균", "ANALYSIS", "수치의 평균"),
    ("비교", "ANALYSIS", "두 대상 이상의 비교"),
    ("상관관계", "ANALYSIS", "두 변수 사이의 관련성"),
    ("상관계수", "ANALYSIS", "상관관계를 수치로 표현한 지표"),
    ("상관분석", "ANALYSIS", "변수 사이 관련성 분석"),
    ("추세", "ANALYSIS", "시간에 따른 변화 양상"),
    ("추이", "ANALYSIS", "시간에 따른 변화 양상"),
]

# 공백이나 일반적인 조사가 붙은 용어를 조사한다.
# 조사 결과는 근사치이며 완전한 형태소 분석이 아니다.
FOLLOWING = (
    r"(?=$|[^가-힣A-Za-z0-9]|"
    r"(?:은|는|이|가|을|를|의|와|과|도|만|별)"
    r"(?=$|[^가-힣A-Za-z0-9]))"
)

rows = []

for term, category, meaning in CANDIDATES:
    pattern = re.compile(
        r"(?<![가-힣A-Za-z0-9])"
        + re.escape(term)
        + FOLLOWING
    )

    matched = df["question"].astype(str).map(
        lambda question: bool(pattern.search(question))
    )

    matching_rows = df.loc[matched]
    by_intent = Counter(matching_rows["intent"])

    rows.append({
        "term": term,
        "category": category,
        "meaning": meaning,
        "matched_questions": len(matching_rows),
        "matched_intents": len(by_intent),
        "intent_names": "|".join(sorted(by_intent)),
        "review_status": "CANDIDATE",
        "source": "training.csv",
    })

print("=" * 65)
print("02-12-10 업무 개념 후보 조사")
print("=" * 65)

print("학습 질문:", len(df))
print("후보 용어:", len(rows))
print()

result = pd.DataFrame(rows)

print(
    result[
        ["term", "category",
         "matched_questions", "matched_intents"]
    ].to_string(index=False)
)

print()
print("여러 의도에서 사용된 용어:")
for row in rows:
    if row["matched_intents"] > 1:
        print(
            f"  {row['term']}: "
            f"{row['matched_intents']}개 의도 "
            f"({row['intent_names']})"
        )

# 검증
assert len(rows) == len(CANDIDATES)
assert len({r["term"] for r in rows}) == len(rows)
assert all(r["review_status"] == "CANDIDATE" for r in rows)
assert all(0 <= r["matched_questions"] <= 300 for r in rows)

# 기존 출력 파일은 보존한다.
if OUTPUT.exists():
    print("\n기존 후보 파일을 보존합니다:", OUTPUT)
else:
    with OUTPUT.open(
        "x", encoding="utf-8-sig", newline=""
    ) as f:
        writer = csv.DictWriter(
            f, fieldnames=list(rows[0].keys())
        )
        writer.writeheader()
        writer.writerows(rows)

    print("\n후보 CSV 생성:", OUTPUT)

# 저장 파일의 기본 형식 검증
with OUTPUT.open(
    "r", encoding="utf-8-sig", newline=""
) as f:
    saved = list(csv.DictReader(f))

assert len(saved) == len(rows)
assert [r["term"] for r in saved] == [
    r["term"] for r in rows
]

print("기존 업무 용어 사전 변경: 없음")
print("학습 데이터 변경: 없음")
print("전체 검증: PASS")
