from pathlib import Path
from itertools import combinations
import unicodedata
import re
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

# 등록된 질문 유형
intents = pd.read_csv(
    DATA_DIR / "intents.csv",
    encoding="utf-8-sig"
)

valid_intents = set(intents["intent"])

files = {
    "training": 300,
    "validation": 100,
    "testing": 100,
    "out_of_scope": 50
}

datasets = {}
errors = 0


# 비교를 위한 문장 정규화
def normalize(text):
    text = unicodedata.normalize("NFKC", str(text))
    text = text.lower()
    return re.sub(r"[\W_]+", "", text)


print("=" * 60)
print("1. 데이터 개별 검증")
print("=" * 60)

for name, expected in files.items():

    df = pd.read_csv(
        DATA_DIR / f"{name}.csv",
        encoding="utf-8-sig"
    )

    df["normalized"] = df["question"].map(normalize)
    datasets[name] = df

    allowed = (
        {"OUT_OF_SCOPE"}
        if name == "out_of_scope"
        else valid_intents
    )

    invalid = (~df["intent"].isin(allowed)).sum()
    empty = (
        df["question"].isna()
        | df["normalized"].eq("")
    ).sum()

    duplicate = df["normalized"].duplicated().sum()
    missing = df[["question", "intent"]].isna().sum().sum()
    count_error = int(len(df) != expected)

    errors += (
        invalid + empty + duplicate
        + missing + count_error
    )

    print(f"\n{name}")
    print(f"  데이터 수: {len(df)} / {expected}")
    print(f"  잘못된 분류명: {invalid}")
    print(f"  빈 질문: {empty}")
    print(f"  결측값: {missing}")
    print(f"  정규화 후 중복: {duplicate}")


print("\n" + "=" * 60)
print("2. 파일 간 중복 검증")
print("=" * 60)

for a, b in combinations(datasets, 2):

    questions_a = set(datasets[a]["normalized"])
    questions_b = set(datasets[b]["normalized"])

    overlap = questions_a & questions_b
    errors += len(overlap)

    print(f"{a} / {b}: {len(overlap)}개")

    for question in sorted(overlap):
        print(f"  중복: {question}")


print("\n" + "=" * 60)
print("3. 최종 검증 결과")
print("=" * 60)

print(f"전체 질문: {sum(len(df) for df in datasets.values())}")
print(f"전체 오류 건수: {errors}")

if errors == 0:
    print("데이터 교차 검증 PASS")
else:
    print("데이터 교차 검증 FAIL")
    raise SystemExit(1)
