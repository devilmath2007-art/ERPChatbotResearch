from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

# 1. 학습 데이터 불러오기
root = Path(__file__).resolve().parents[1]

df = pd.read_csv(
    root / "data" / "training.csv",
    encoding="utf-8-sig"
)

assert len(df) == 300
assert {"question", "intent"}.issubset(df.columns)
assert df["question"].notna().all()
assert df["question"].str.strip().ne("").all()

questions = df["question"].tolist()

# 2. N-gram 비교 설정
configs = [
    ("Word(1,1)", "word", (1, 1)),
    ("Word(2,2)", "word", (2, 2)),
    ("Word(1,2)", "word", (1, 2)),
    ("Char(1,1)", "char", (1, 1)),
    ("Char(2,2)", "char", (2, 2)),
    ("Char(3,3)", "char", (3, 3)),
    ("Char(4,4)", "char", (4, 4)),
    ("Char(1,2)", "char", (1, 2)),
    ("Char(2,3)", "char", (2, 3)),
    ("Char(2,4)", "char", (2, 4)),
    ("Char(3,5)", "char", (3, 5))
]

models = {}
results = []

# 3. 설정별 TF-IDF 계산
for name, analyzer, ngram_range in configs:

    vectorizer = TfidfVectorizer(
        analyzer=analyzer,
        ngram_range=ngram_range,
        use_idf=True,
        smooth_idf=True,
        sublinear_tf=False,
        binary=False,
        norm="l2"
    )

    matrix = vectorizer.fit_transform(questions)

    rows, cols = matrix.shape
    total = rows * cols

    lengths = np.sqrt(
        np.asarray(
            matrix.multiply(matrix).sum(axis=1)
        ).ravel()
    )

    sparse_bytes = (
        matrix.data.nbytes
        + matrix.indices.nbytes
        + matrix.indptr.nbytes
    )

    document_frequency = np.asarray(
        (matrix != 0).sum(axis=0)
    ).ravel()

    manual_idf = (
        np.log(
            (1 + rows) / (1 + document_frequency)
        ) + 1
    )

    results.append({
        "설정": name,
        "특징수": cols,
        "비영원소": matrix.nnz,
        "희소율(%)": round(
            (1 - matrix.nnz / total) * 100, 4
        ),
        "평균특징": round(matrix.nnz / rows, 4),
        "메모리(B)": sparse_bytes,
        "영벡터": int(
            np.count_nonzero(lengths == 0)
        ),
        "L2": np.allclose(
            lengths[lengths > 0], 1
        ),
        "IDF": np.allclose(
            manual_idf, vectorizer.idf_
        )
    })

    models[name] = (vectorizer, matrix)

result_df = pd.DataFrame(results)

# 4. 전체 결과 출력
print("=" * 70)
print("1. N-gram 설정별 행렬 비교")
print("=" * 70)

print(result_df.to_string(index=False))

# 5. N-gram 특징 추출 비교
print()
print("=" * 70)
print("2. 실제 특징 추출 비교")
print("=" * 70)

examples = [
    "총인건비",
    "급여를",
    "부서 목록 알려줘",
    "부서목록 알려줘"
]

for text in examples:

    print()
    print("원본:", text)

    for name, _, _ in configs:

        vectorizer, _ = models[name]
        analyzer = vectorizer.build_analyzer()

        print(
            f"{name:12s}: {analyzer(text)}"
        )

# 6. 학습 사전에 등록된 특징 개수
print()
print("=" * 70)
print("3. 새로운 표현의 특징 인식 개수")
print("=" * 70)

probe_questions = [
    "급여를",
    "부서목록 알려줘",
    "직원명단 보여줘",
    "총인건비",
    "총 인건비",
    "연봉발생액",
    "직접기여도",
    "간접기여도"
]

recognition = pd.DataFrame({
    "질문": probe_questions
})

for name, _, _ in configs:

    vectorizer, _ = models[name]

    transformed = vectorizer.transform(
        probe_questions
    )

    recognition[name] = (
        transformed.getnnz(axis=1)
    )

print(
    recognition.set_index("질문").T.to_string()
)

# 7. 추출 특징의 사전 등록 비율
print()
print("=" * 70)
print("4. 예시 질문 특징 인식률")
print("=" * 70)

coverage_results = []

for name, _, _ in configs:

    vectorizer, _ = models[name]
    analyzer = vectorizer.build_analyzer()

    total_features = 0
    known_features = 0
    zero_vectors = 0

    for text in probe_questions:

        # 중복을 제외한 고유 특징
        features = set(analyzer(text))

        known = {
            feature for feature in features
            if feature in vectorizer.vocabulary_
        }

        total_features += len(features)
        known_features += len(known)

        if not known:
            zero_vectors += 1

    coverage = (
        known_features / total_features * 100
        if total_features else 0
    )

    coverage_results.append({
        "설정": name,
        "추출특징": total_features,
        "인식특징": known_features,
        "인식률(%)": round(coverage, 4),
        "영벡터": zero_vectors
    })

coverage_df = pd.DataFrame(coverage_results)

print(coverage_df.to_string(index=False))

# 8. 기존 실험 재현 및 최종 검증
print()
print("=" * 70)
print("5. 최종 검증")
print("=" * 70)

_, word_matrix = models["Word(1,1)"]
_, char_matrix = models["Char(2,2)"]

print(
    "Word 기존 결과 재현:",
    word_matrix.shape == (300, 98)
    and word_matrix.nnz == 1201
)

print(
    "Char 기존 결과 재현:",
    char_matrix.shape == (300, 226)
    and char_matrix.nnz == 3913
)

print(
    "전체 설정 학습 질문 300개:",
    all(
        matrix.shape[0] == 300
        for _, matrix in models.values()
    )
)

print(
    "전체 L2 검증:",
    bool(result_df["L2"].all())
)

print(
    "전체 IDF 검증:",
    bool(result_df["IDF"].all())
)

print(
    "학습 데이터 전체 영벡터 없음:",
    bool((result_df["영벡터"] == 0).all())
)

print("비교 설정 수:", len(models))
