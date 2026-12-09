from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

# 1. 학습 데이터 불러오기
root = Path(__file__).resolve().parents[1]
data_path = root / "data" / "training.csv"

df = pd.read_csv(data_path, encoding="utf-8-sig")

assert {"question", "intent"}.issubset(df.columns)
assert len(df) == 300
assert df["question"].notna().all()
assert df["question"].str.strip().ne("").all()

questions = df["question"].tolist()

# 2. TF-IDF 벡터 변환
vectorizer = TfidfVectorizer(
    use_idf=True,
    smooth_idf=True,
    sublinear_tf=False,
    binary=False,
    norm="l2"
)

matrix = vectorizer.fit_transform(questions)
words = vectorizer.get_feature_names_out()

# 3. 기본 데이터 정보
print("=" * 60)
print("1. 학습 데이터 정보")
print("=" * 60)

print("전체 질문 수:", len(questions))
print("의도 종류 수:", df["intent"].nunique())
print("고유 단어 수:", len(words))
print("행렬 크기:", matrix.shape)
print("행렬 자료형:", type(matrix).__name__)

# 4. 희소행렬 분석
rows, cols = matrix.shape

total = rows * cols
nonzero = matrix.nnz
zeros = total - nonzero

sparsity = zeros / total * 100

print()
print("=" * 60)
print("2. 희소행렬 분석")
print("=" * 60)

print("전체 원소 수:", total)
print("0이 아닌 원소 수:", nonzero)
print("0인 원소 수:", zeros)
print(f"희소율: {sparsity:.4f}%")
print(f"질문당 평균 비영 원소: {nonzero / rows:.4f}")

# 5. 메모리 사용량 비교
dense_bytes = total * matrix.dtype.itemsize

sparse_bytes = (
    matrix.data.nbytes
    + matrix.indices.nbytes
    + matrix.indptr.nbytes
)

print()
print("=" * 60)
print("3. 메모리 사용량 비교")
print("=" * 60)

print(f"일반 행렬: {dense_bytes:,} bytes")
print(f"희소행렬: {sparse_bytes:,} bytes")

saving = (1 - sparse_bytes / dense_bytes) * 100

print(f"메모리 절감률: {saving:.4f}%")

# 6. 단어별 등장 문서 수
document_frequency = np.asarray(
    (matrix != 0).sum(axis=0)
).ravel()

word_stats = pd.DataFrame({
    "단어": words,
    "등장 문서 수": document_frequency,
    "IDF": vectorizer.idf_
})

print()
print("=" * 60)
print("4. 자주 등장하는 단어 TOP 15")
print("=" * 60)

print(
    word_stats.sort_values(
        "등장 문서 수",
        ascending=False
    ).head(15).to_string(index=False)
)

print()
print("=" * 60)
print("5. IDF가 높은 단어 TOP 15")
print("=" * 60)

print(
    word_stats.sort_values(
        "IDF",
        ascending=False
    ).head(15).to_string(index=False)
)

# 7. IDF 기술통계
print()
print("=" * 60)
print("6. IDF 기술통계")
print("=" * 60)

print(word_stats["IDF"].describe().round(6))

# 8. 첫 번째 질문의 단어별 가중치
print()
print("=" * 60)
print("7. 첫 번째 질문 분석")
print("=" * 60)

print("질문:", questions[0])
print("의도:", df.iloc[0]["intent"])

first = matrix.getrow(0)

for idx, value in zip(first.indices, first.data):
    print(f"{words[idx]}: {value:.6f}")

# 9. L2 정규화 및 영벡터 검증
lengths = np.sqrt(
    np.asarray(
        matrix.multiply(matrix).sum(axis=1)
    ).ravel()
)

zero_vectors = np.count_nonzero(lengths == 0)

# 10. IDF 공식 직접 계산
manual_idf = np.log(
    (1 + rows) / (1 + document_frequency)
) + 1

print()
print("=" * 60)
print("8. 최종 수학적 검증")
print("=" * 60)

print("영벡터 수:", zero_vectors)

print(
    "비영벡터의 크기가 모두 1:",
    np.allclose(lengths[lengths > 0], 1)
)

print(
    "직접 계산한 IDF와 sklearn 일치:",
    np.allclose(manual_idf, vectorizer.idf_)
)

print(
    "행렬 크기 일치:",
    matrix.shape == (300, len(words))
)
