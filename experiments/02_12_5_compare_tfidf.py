from pathlib import Path
from contextlib import redirect_stdout
import io
import runpy

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

ROOT = Path(__file__).resolve().parents[1]

# 앞 단계에서 검증한 함수를 수정 없이 재사용한다.
# 기존 스크립트의 자체 테스트 출력만 숨긴다.
with redirect_stdout(io.StringIO()):
    module = runpy.run_path(
        str(ROOT / "experiments" /
            "02_12_4b_term_boundaries.py")
    )

normalize_question = module["normalize_question"]

df = pd.read_csv(
    ROOT / "data" / "training.csv",
    encoding="utf-8-sig"
)

assert len(df) == 300
assert {"question", "intent"}.issubset(df.columns)
assert df["question"].notna().all()
assert df["intent"].notna().all()

original = df["question"].tolist()
normalized = [
    normalize_question(q)["normalized"]
    for q in original
]

changed = sum(
    a != b
    for a, b in zip(original, normalized)
)

print("=" * 60)
print("1. 질문 정규화 결과")
print("=" * 60)

print("학습 질문 수:", len(original))
print("변환된 질문 수:", changed)
print("변경되지 않은 질문 수:", len(original)-changed)
print("원본 고유 질문 수:", len(set(original)))
print("정규화 후 고유 질문 수:", len(set(normalized)))

print()
print("변환 사례 (최대 10개)")
shown = 0

for a, b in zip(original, normalized):
    if a != b:
        print(f"  {a} => {b}")
        shown += 1
        if shown == 10:
            break

print()
print("=" * 60)
print("2. 서로 다른 의도의 질문 충돌 검사")
print("=" * 60)

# 정규화 결과가 같은데 intent가 다른 사례를 검사
groups = {}

for question, intent in zip(normalized, df["intent"]):
    groups.setdefault(question, set()).add(intent)

conflicts = [
    (question, sorted(intents))
    for question, intents in groups.items()
    if len(intents) > 1
]

print("서로 다른 의도로 합쳐진 질문:", len(conflicts))

for question, intents in conflicts[:10]:
    print("충돌:", question, intents)

print()
print("=" * 60)
print("3. TF-IDF 행렬 비교")
print("=" * 60)

configs = [
    ("Word(1,1)", "word", (1, 1)),
    ("Char(2,2)", "char", (2, 2)),
    ("Char(2,4)", "char", (2, 4)),
]

results = []

for name, analyzer, ngram in configs:
    for data_name, questions in [
        ("원본", original),
        ("정규화", normalized),
    ]:
        vectorizer = TfidfVectorizer(
            analyzer=analyzer,
            ngram_range=ngram,
            norm="l2"
        )

        matrix = vectorizer.fit_transform(questions)
        rows, cols = matrix.shape

        memory = (
            matrix.data.nbytes
            + matrix.indices.nbytes
            + matrix.indptr.nbytes
        )

        results.append({
            "방식": name,
            "데이터": data_name,
            "특징수": cols,
            "비영원소": matrix.nnz,
            "희소율(%)": round(
                (1-matrix.nnz/(rows*cols))*100, 4
            ),
            "메모리(B)": memory,
        })

print(pd.DataFrame(results).to_string(index=False))

print()
print("=" * 60)
print("4. 질문 간 코사인 유사도 비교")
print("=" * 60)

pairs = [
    ("부서 목록 알려줘", "부서 목록 보여 줘"),
    ("직원 명단 알려주세요", "직원 리스트 조회해 주세요"),
    ("총 인건비 알려줘", "총인건비 보여줘"),
]

for name, analyzer, ngram in configs:
    vectorizer = TfidfVectorizer(
        analyzer=analyzer,
        ngram_range=ngram,
        norm="l2"
    )

    # 학습 질문으로만 단어 사전과 IDF를 만든다.
    vectorizer.fit(original)

    print()
    print(name)

    for a, b in pairs:
        raw = vectorizer.transform([a, b])
        raw_similarity = float(
            (raw[0] @ raw[1].T).toarray()[0, 0]
        )

        na = normalize_question(a)["normalized"]
        nb = normalize_question(b)["normalized"]

        # 동일한 벡터화 기준을 사용하여 입력 전처리만 비교
        processed = vectorizer.transform([na, nb])
        new_similarity = float(
            (processed[0] @ processed[1].T).toarray()[0, 0]
        )

        print(f"  {a} / {b}")
        print(f"  원본: {raw_similarity:.6f}")
        print(f"  정규화: {new_similarity:.6f}")

print()
print("=" * 60)
print("5. 검증")
print("=" * 60)

assert len(original) == len(normalized) == 300
assert all(isinstance(q, str) for q in normalized)
assert not df["question"].isna().any()

# 이전 실험 결과가 재현되는지 검사
baseline = {
    row["방식"]: row["특징수"]
    for row in results
    if row["데이터"] == "원본"
}

assert baseline["Word(1,1)"] == 98
assert baseline["Char(2,2)"] == 226
assert baseline["Char(2,4)"] == 1203

print("기존 TF-IDF 특징 수 재현: PASS")
print("질문 수 및 자료형 검증: PASS")
print("원본 CSV 수정: 없음")
print("신규 결과 파일 저장: 없음")
print("최종 검증: PASS")
