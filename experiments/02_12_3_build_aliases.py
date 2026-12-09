from pathlib import Path
import csv

ROOT = Path(__file__).resolve().parents[1]
LEXICON = ROOT / "data" / "lexicon"
PROTECTED = LEXICON / "protected_terms.csv"
OUTPUT = LEXICON / "expression_aliases.csv"

# 일반 표현 후보.
# 아직 질문에 자동 적용하거나 의미가 같다고 확정하지 않는다.
ALIASES = [
    ("알려줘", "조회요청", "REQUEST", "설명 요청일 수도 있음"),
    ("알려 줘", "조회요청", "REQUEST", "띄어쓰기 변형"),
    ("알려주세요", "조회요청", "REQUEST", "설명 요청일 수도 있음"),
    ("알려 주세요", "조회요청", "REQUEST", "띄어쓰기 변형"),
    ("보여줘", "조회요청", "REQUEST", "화면 표시 요청"),
    ("보여 줘", "조회요청", "REQUEST", "띄어쓰기 변형"),
    ("보여주세요", "조회요청", "REQUEST", "화면 표시 요청"),
    ("보여 주세요", "조회요청", "REQUEST", "띄어쓰기 변형"),
    ("조회해줘", "조회요청", "REQUEST", "조회 요청"),
    ("조회해 줘", "조회요청", "REQUEST", "띄어쓰기 변형"),
    ("조회해주세요", "조회요청", "REQUEST", "조회 요청"),
    ("조회해 주세요", "조회요청", "REQUEST", "띄어쓰기 변형"),
    ("명단", "목록", "LIST", "문맥에 따라 차이 검토"),
    ("리스트", "목록", "LIST", "일반적인 목록 표현"),
]

COLUMNS = [
    "alias", "canonical", "category",
    "review_status", "note"
]

print("=" * 60)
print("02-12-3 일반 표현 및 동의어 사전")
print("=" * 60)

# 1. 이전 단계의 보호 용어 읽기
assert PROTECTED.is_file(), (
    "02-12-2 보호 용어 사전이 없습니다."
)

with PROTECTED.open(
    "r", encoding="utf-8-sig", newline=""
) as f:
    protected_rows = list(csv.DictReader(f))

protected_terms = {
    row["term"] for row in protected_rows
}

assert len(protected_rows) == 29
print("기존 보호 용어 수:", len(protected_rows))

# 2. 후보 사전 구성
rows = [
    {
        "alias": alias,
        "canonical": canonical,
        "category": category,
        "review_status": "CANDIDATE",
        "note": note,
    }
    for alias, canonical, category, note in ALIASES
]

# 3. 중복 및 보호 용어 충돌 검증
alias_names = [row["alias"] for row in rows]

assert len(alias_names) == len(set(alias_names)), (
    "동일 표현이 중복 등록되었습니다."
)

assert not (
    set(alias_names) & protected_terms
), "ERP 보호 용어가 일반 표현에 등록되었습니다."

assert all(
    row["alias"] != row["canonical"]
    for row in rows
), "자기 자신으로 치환하는 후보가 있습니다."

assert all(
    row["review_status"] == "CANDIDATE"
    for row in rows
)

# 4. 기존 파일 덮어쓰기 금지
if OUTPUT.exists():
    print("기존 CSV 보존:", OUTPUT)
else:
    LEXICON.mkdir(parents=True, exist_ok=True)

    with OUTPUT.open(
        "w", encoding="utf-8-sig", newline=""
    ) as f:
        writer = csv.DictWriter(
            f, fieldnames=COLUMNS
        )
        writer.writeheader()
        writer.writerows(rows)

    print("신규 CSV 생성:", OUTPUT)

# 5. 실제 저장 내용 검증
with OUTPUT.open(
    "r", encoding="utf-8-sig", newline=""
) as f:
    reader = csv.DictReader(f)
    saved_columns = reader.fieldnames
    saved_rows = list(reader)

assert saved_columns == COLUMNS
assert saved_rows == rows, (
    "저장된 후보 사전이 예상 내용과 다릅니다."
)

print()
print("후보 표현 수:", len(saved_rows))

for category in sorted({
    row["category"] for row in saved_rows
}):
    count = sum(
        row["category"] == category
        for row in saved_rows
    )
    print(f"  {category}: {count}개")

print()
print("보호 용어 충돌: 없음")
print("자동 치환 적용: 안 함")
print("학습 데이터 변경: 안 함")
print("전체 검증: PASS")
