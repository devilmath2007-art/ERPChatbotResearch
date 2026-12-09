import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

# 1. 실습용 질문
documents = [
    "직원 급여 조회",
    "직원 부서 조회",
    "직원 평가 조회"
]

# 2. 정규화하지 않은 TF-IDF
raw_vectorizer = TfidfVectorizer(norm=None)
raw = raw_vectorizer.fit_transform(documents).toarray()

words = raw_vectorizer.get_feature_names_out()

# 3. 벡터의 크기 계산
lengths = np.linalg.norm(raw, axis=1)

# 4. 직접 L2 정규화
manual = raw / lengths[:, np.newaxis]

# 5. Scikit-learn L2 정규화
vectorizer = TfidfVectorizer(norm="l2")
normalized = vectorizer.fit_transform(documents).toarray()

# 6. 정규화 전 행렬
print("=" * 60)
print("1. 정규화 전 TF-IDF")
print("=" * 60)

print(pd.DataFrame(
    raw, columns=words,
    index=["D1", "D2", "D3"]
).round(6))

# 7. 정규화 전 벡터 크기
print()
print("=" * 60)
print("2. 정규화 전 벡터 크기")
print("=" * 60)

for i, length in enumerate(lengths, start=1):
    print(f"D{i}: {length:.6f}")

# 8. 정규화 후 행렬
print()
print("=" * 60)
print("3. 정규화 후 TF-IDF")
print("=" * 60)

print(pd.DataFrame(
    normalized, columns=words,
    index=["D1", "D2", "D3"]
).round(6))

# 9. 정규화 후 벡터 크기
print()
print("=" * 60)
print("4. 정규화 후 벡터 크기")
print("=" * 60)

for i, length in enumerate(
    np.linalg.norm(normalized, axis=1), start=1
):
    print(f"D{i}: {length:.6f}")

# 10. 수학적 계산과 Python 결과 비교
print()
print("=" * 60)
print("5. 정규화 검증")
print("=" * 60)

print("직접 계산과 sklearn 일치:",
      np.allclose(manual, normalized))

print("모든 벡터의 크기가 1:",
      np.allclose(
          np.linalg.norm(normalized, axis=1), 1
      ))

# 11. 동일한 질문 반복 실험
print()
print("=" * 60)
print("6. 질문 반복 실험")
print("=" * 60)

questions = [
    "직원 급여 조회",
    "직원 급여 조회 직원 급여 조회"
]

raw_questions = raw_vectorizer.transform(
    questions
).toarray()

normalized_questions = vectorizer.transform(
    questions
).toarray()

print("정규화 전:")
print(raw_questions.round(6))

print("정규화 후:")
print(normalized_questions.round(6))

print("정규화 후 두 벡터 일치:",
      np.allclose(
          normalized_questions[0],
          normalized_questions[1]
      ))
