from pathlib import Path
from collections import Counter
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

df = pd.read_csv(
    ROOT / "data" / "training.csv",
    encoding="utf-8-sig"
)

assert len(df) == 300
assert {"question", "intent"}.issubset(df.columns)
assert df[["question", "intent"]].notna().all().all()

print("=" * 60)
print("02-12-9 의도별 실제 업무 표현 조사")
print("=" * 60)

print("\n1. 의도별 질문 수")
print(
    df["intent"].value_counts()
    .sort_index()
    .to_string()
)

print("\n2. 의도별 질문 사례와 반복 표현")

request_words = {
    "알려줘", "알려", "주세요", "보여",
    "보여줘", "조회해", "조회", "줘",
    "해", "좀", "수", "있는"
}

for intent, group in df.groupby("intent", sort=True):
    print("\n" + "-" * 60)
    print(f"의도: {intent} / 질문 {len(group)}개")

    print("질문 사례:")
    for q in group["question"].head(5):
        print("  -", q)

    words = Counter()

    for question in group["question"]:
        for word in str(question).split():
            word = word.strip(".,?! ")
            if word and word not in request_words:
                words[word] += 1

    print("반복 표현 TOP 12:")
    for word, count in words.most_common(12):
        print(f"  {word}: {count}")

print("\n" + "=" * 60)
print("전체 질문:", len(df))
print("전체 의도:", df["intent"].nunique())
print("원본 데이터 변경: 없음")
print("신규 결과 파일 저장: 없음")
print("검증: PASS")
