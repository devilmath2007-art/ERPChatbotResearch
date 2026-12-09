from pathlib import Path
import pandas as pd

# 프로젝트 기준 경로 설정
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

# 검증할 데이터 파일
files = [
    "intents.csv",
    "training.csv",
    "validation.csv",
    "testing.csv",
    "out_of_scope.csv"
]

for filename in files:

    df = pd.read_csv(DATA_DIR / filename, encoding="utf-8-sig")

    print("\n" + "=" * 60)
    print(f"파일명: {filename}")
    print(f"데이터 개수: {len(df)}")
    print(f"열 이름: {df.columns.tolist()}")
    print(f"결측값: {df.isna().sum().sum()}")
    print(f"중복 행: {df.duplicated().sum()}")

    # 질문 유형별 데이터 개수
    if "intent" in df.columns:
        print("\n질문 유형별 개수")
        print(df["intent"].value_counts())

    # 처음 3개 데이터 확인
    print("\n데이터 미리보기")
    print(df.head(3).to_string(index=False))

print("\n데이터 기본 검증 완료")