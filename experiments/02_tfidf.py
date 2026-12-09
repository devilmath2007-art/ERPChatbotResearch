import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

# 1. 실습용 질문
documents = [
    "직원 급여 조회",
    "직원 부서 조회",
    "직원 평가 조회"
]

# 2. TF-IDF 계산기 생성
# 수학적 계산과 비교하기 위해 정규화 제외
vectorizer = TfidfVectorizer(norm=None)

# 3. 단어 학습 및 벡터 변환
matrix = vectorizer.fit_transform(documents)

# 4. 단어 목록 추출
words = vectorizer.get_feature_names_out()

# 5. IDF 값 확인
print("=" * 60)
print("1. 단어별 IDF")
print("=" * 60)

for word, idf in zip(words, vectorizer.idf_):
    print(f"{word}: {idf:.6f}")

# 6. TF-IDF 행렬 생성
df = pd.DataFrame(
    matrix.toarray(),
    columns=words,
    index=["D1", "D2", "D3"]
)

print()
print("=" * 60)
print("2. TF-IDF 행렬")
print("=" * 60)

print(df.round(6))

# 7. 수학적 계산과 비교
print()
print("=" * 60)
print("3. 수학적 계산 검증")
print("=" * 60)

expected = np.log(4 / 2) + 1

actual = vectorizer.idf_[
    vectorizer.vocabulary_["급여"]
]

print(f"직접 계산: {expected:.6f}")
print(f"Python 계산: {actual:.6f}")
print(f"일치 여부: {np.isclose(expected, actual)}")