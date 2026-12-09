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

# 2. 단어 기반 TF-IDF
word_vectorizer = TfidfVectorizer(
    analyzer="word",
    ngram_range=(1, 1),
    norm="l2"
)

word_matrix = word_vectorizer.fit_transform(questions)

# 3. 문자 기반 TF-IDF
char_vectorizer = TfidfVectorizer(
    analyzer="char",
    ngram_range=(2, 2),
    norm="l2"
)

char_matrix = char_vectorizer.fit_transform(questions)

# 4. 행렬 분석 함수
def analyze_matrix(name, matrix):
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

    return {
        "분석 방식": name,
        "질문 수": rows,
        "특징 수": cols,
        "전체 원소": total,
        "비영 원소": matrix.nnz,
        "희소율(%)": round(
            (1 - matrix.nnz / total) * 100, 4
        ),
        "질문당 평균 특징": round(
            matrix.nnz / rows, 4
        ),
        "메모리(bytes)": sparse_bytes,
        "영벡터 수": int(
            np.count_nonzero(lengths == 0)
        ),
        "L2 검증": np.allclose(
            lengths[lengths > 0], 1
        )
    }

# 5. 행렬 비교
print("=" * 60)
print("1. 단어 기반과 문자 기반 행렬 비교")
print("=" * 60)

results = pd.DataFrame([
    analyze_matrix("Word", word_matrix),
    analyze_matrix("Char", char_matrix)
])

print(results.set_index("분석 방식").T)

# 6. 특징 추출 비교
print()
print("=" * 60)
print("2. 특징 추출 방식 비교")
print("=" * 60)

word_analyzer = word_vectorizer.build_analyzer()
char_analyzer = char_vectorizer.build_analyzer()

examples = [
    "급여",
    "급여와",
    "급여를",
    "부서",
    "부서별",
    "부서 목록 알려줘",
    "부서 목록 보여 줘",
    "부서목록 알려줘",
    "총인건비"
]

for text in examples:
    print()
    print("원본:", text)
    print("Word:", word_analyzer(text))
    print("Char:", char_analyzer(text))

# 7. 실제 학습 데이터에 등록된 특징 확인
print()
print("=" * 60)
print("3. 주요 업무 용어의 등록 여부")
print("=" * 60)

terms = [
    "급여",
    "급여와",
    "급여를",
    "부서",
    "부서별",
    "연봉",
    "인건비",
    "총인건비",
    "기여도"
]

for term in terms:
    print()
    print("용어:", term)
    print(
        "Word 등록:",
        term in word_vectorizer.vocabulary_
    )

    char_features = char_analyzer(term)

    registered = [
        feature for feature in char_features
        if feature in char_vectorizer.vocabulary_
    ]

    print("Char 추출:", char_features)
    print("Char 등록:", registered)

# 8. 학습 데이터 첫 번째 질문 비교
print()
print("=" * 60)
print("4. 첫 번째 질문의 TF-IDF 비교")
print("=" * 60)

print("질문:", questions[0])
print("의도:", df.iloc[0]["intent"])

def print_weights(name, vectorizer, matrix):
    words = vectorizer.get_feature_names_out()
    row = matrix.getrow(0)

    pairs = sorted(
        zip(row.indices, row.data),
        key=lambda pair: pair[1],
        reverse=True
    )

    print()
    print(name)

    for idx, value in pairs:
        print(f"{words[idx]!r}: {value:.6f}")

print_weights(
    "Word", word_vectorizer, word_matrix
)

print_weights(
    "Char", char_vectorizer, char_matrix
)

# 9. 새로운 예시 표현의 영벡터 확인
print()
print("=" * 60)
print("5. 새로운 예시 표현의 특징 인식")
print("=" * 60)

word_examples = word_vectorizer.transform(examples)
char_examples = char_vectorizer.transform(examples)

for i, text in enumerate(examples):
    print(
        f"{text}: "
        f"Word={word_examples.getrow(i).nnz}, "
        f"Char={char_examples.getrow(i).nnz}"
    )

# 10. 최종 검증
print()
print("=" * 60)
print("6. 최종 검증")
print("=" * 60)

print(
    "동일한 학습 질문 수:",
    word_matrix.shape[0]
    == char_matrix.shape[0]
    == 300
)

print(
    "기존 Word 특징 수 98개 재현:",
    word_matrix.shape[1] == 98
)

print(
    "Word L2 검증:",
    results.iloc[0]["L2 검증"]
)

print(
    "Char L2 검증:",
    results.iloc[1]["L2 검증"]
)
