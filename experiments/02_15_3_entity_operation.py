from pathlib import Path
from collections import Counter
import re

import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC
from sklearn.metrics import accuracy_score, f1_score, recall_score

ROOT = Path(__file__).resolve().parents[1]

train = pd.read_csv(
    ROOT / "data" / "training.csv",
    encoding="utf-8-sig"
)
valid = pd.read_csv(
    ROOT / "data" / "validation.csv",
    encoding="utf-8-sig"
)

assert len(train) == 300
assert len(valid) == 100
assert train[["question", "intent"]].notna().all().all()
assert valid[["question", "intent"]].notna().all().all()

model = Pipeline([
    ("tfidf", TfidfVectorizer(
        analyzer="char",
        ngram_range=(2, 4)
    )),
    ("classifier", LinearSVC(random_state=42))
])

model.fit(train["question"], train["intent"])

questions = valid["question"].astype(str).tolist()
actual = valid["intent"].astype(str).tolist()
baseline = model.predict(questions).tolist()

assert sum(
    a == b for a, b in zip(actual, baseline)
) == 73

# --------------------------------------------------
# 1. 업무 대상 인식
# 한 질문에 대상이 여러 개 있을 수 있다.
# --------------------------------------------------

OBJECT_PATTERNS = {
    "DEPARTMENT": r"부서|조직|팀",
    "EMPLOYEE": (
        r"직원|사원|사람|재직|인력|인원|"
        r"구성원|근무자"
    ),
    "SALARY": r"연봉|급여|보수",
    "LABOR_COST": r"인건비|노무비",
    "PERFORMANCE": r"성과|실적|평가|목표",
    "CONTRIBUTION": r"기여",
}

def detect_objects(question):
    return {
        name
        for name, pattern in OBJECT_PATTERNS.items()
        if re.search(pattern, question)
    }

# --------------------------------------------------
# 2. 요청 동작 인식
# '목록'과 '인원수'는 업무 대상과 결합해야 한다.
# '규모' 단독으로 직원 수를 확정하지 않는다.
# --------------------------------------------------

OPERATION_PATTERNS = {
    "CORRELATION": (
        r"상관|연관|선형\s*관계|함께\s*움직|"
        r"높을수록.{0,20}높"
    ),
    "TREND": (
        r"추세|추이|변동|흐름|시간에\s*따라|"
        r"장기적|늘어나|"
        r"(월별|연도별|분기별).{0,25}"
        r"(증가|감소|변화|상승|하락)"
    ),
    "COMPARISON": (
        r"비교|대조|어느\s*쪽|나란히|"
        r"(?<![가-힣])서로(?![가-힣])|"
        r"보다.{0,20}(높|낮|많|적)"
    ),
    "AVERAGE": r"평균|더.{0,25}나눠",
    "COUNT": (
        r"몇\s*명|몇\s*사람|총원|인원수|"
        r"사람의\s*숫자|인원\s*집계"
    ),
    "LIST": r"목록|명단|명부|나열|누가|누구",
    "SCALE": r"규모",
}

def detect_operations(question):
    found = {}

    for name, pattern in OPERATION_PATTERNS.items():
        matches = [
            m.group()
            for m in re.finditer(pattern, question)
        ]

        if matches:
            found[name] = matches

    return found

# --------------------------------------------------
# 3. 대상과 동작 결합
#
# 분석 의도가 명확하면 추세/비교/상관 우선.
# 목록/인원수는 대상이 확인될 때만 변경.
# 의미가 모호하면 1차 TF-IDF 유지.
# --------------------------------------------------

def second_stage(question, first):
    objects = detect_objects(question)
    operations = detect_operations(question)

    analysis = [
        name for name in
        ("CORRELATION", "TREND", "COMPARISON")
        if name in operations
    ]

    if len(analysis) > 1:
        return first, objects, operations, "AMBIGUOUS"

    if len(analysis) == 1:
        return analysis[0], objects, operations, "ANALYSIS"

    if "AVERAGE" in operations:
        if "SALARY" in objects:
            return (
                "SALARY_AVG", objects,
                operations, "AVERAGE_SALARY"
            )

        return first, objects, operations, "UNRESOLVED_AVERAGE"

    if "COUNT" in operations:
        if (
            "EMPLOYEE" in objects
            or re.search(r"몇\s*명|몇\s*사람|총원", question)
        ):
            return (
                "EMP_COUNT", objects,
                operations, "COUNT_EMPLOYEE"
            )

        return first, objects, operations, "UNRESOLVED_COUNT"

    if "LIST" in operations:
        # 기여도 순위/평가 대상자를 묻는 질문을
        # 직원 명단 조회로 덮어쓰지 않는다.
        if (
            "CONTRIBUTION" in objects
            or "PERFORMANCE" in objects
        ):
            return first, objects, operations, "CONTEXT_GUARD"

        if "EMPLOYEE" in objects or re.search(
            r"누가|누구", question
        ):
            return (
                "EMP_LIST", objects,
                operations, "LIST_EMPLOYEE"
            )

        if "DEPARTMENT" in objects:
            return (
                "DEPT_LIST", objects,
                operations, "LIST_DEPARTMENT"
            )

        return first, objects, operations, "UNRESOLVED_LIST"

    if "SCALE" in operations:
        if "LABOR_COST" in objects:
            return (
                "LABOR_COST", objects,
                operations, "SCALE_COST"
            )

        if "EMPLOYEE" in objects:
            return (
                "EMP_COUNT", objects,
                operations, "SCALE_EMPLOYEE"
            )

        return first, objects, operations, "UNRESOLVED_SCALE"

    return first, objects, operations, "NO_EVIDENCE"

records = []

for q, truth, first in zip(
    questions, actual, baseline
):
    final, objects, operations, reason = second_stage(
        q, first
    )

    records.append({
        "question": q,
        "actual": truth,
        "first": first,
        "final": final,
        "objects": sorted(objects),
        "operations": operations,
        "reason": reason,
    })

final_predictions = [r["final"] for r in records]

improved = [
    r for r in records
    if r["first"] != r["actual"]
    and r["final"] == r["actual"]
]

harmed = [
    r for r in records
    if r["first"] == r["actual"]
    and r["final"] != r["actual"]
]

changed = [
    r for r in records
    if r["first"] != r["final"]
]

print("=" * 68)
print("02-15-3 업무 대상 + 요청 동작 2중 판단")
print("=" * 68)

print("\n1. 정확도 비교")
print(
    "기존 TF-IDF:",
    f"{accuracy_score(actual, baseline):.2%}"
)
print(
    "대상·동작 결합:",
    f"{accuracy_score(actual, final_predictions):.2%}"
)
print(
    "기존 Macro F1:",
    f"{f1_score(actual, baseline, average='macro'):.4f}"
)
print(
    "결합 Macro F1:",
    f"{f1_score(actual, final_predictions, average='macro'):.4f}"
)

print("\n2. 2차 판단 변경")
print("1차 판단 변경:", len(changed))
print("오답 → 정답:", len(improved))
print("정답 → 오답:", len(harmed))

print("\n3. 기존에 문제였던 네 질문 확인")

CHECK_PHRASES = [
    "부서들을 나열해",
    "인건비 전체 규모",
    "기여가 큰 직원은 누구",
    "조직은 무슨 부서로 나뉘어",
]

for phrase in CHECK_PHRASES:
    matches = [
        r for r in records
        if phrase in r["question"]
    ]

    for r in matches:
        print(" 질문:", r["question"])
        print(" 1차:", r["first"])
        print(" 업무 대상:", ", ".join(r["objects"]))
        print(" 요청 동작:", list(r["operations"]))
        print(" 2차 처리:", r["reason"])
        print(" 최종:", r["final"])
        print(" 실제:", r["actual"])

print("\n4. 새롭게 수정한 오답")
for r in improved:
    print(
        f" [{r['first']} → {r['final']}] "
        f"{r['question']}"
    )

print("\n5. 기존 정답을 훼손한 질문")
if not harmed:
    print(" 없음")
else:
    for r in harmed:
        print(
            f" [{r['first']} → {r['final']}] "
            f"{r['question']}"
        )

print("\n6. 의도별 재현율")
labels = sorted(set(train["intent"]))

before = recall_score(
    actual, baseline, labels=labels,
    average=None, zero_division=0
)
after = recall_score(
    actual, final_predictions, labels=labels,
    average=None, zero_division=0
)

for intent, a, b in zip(labels, before, after):
    print(f" {intent:15s}: {a:.0%} → {b:.0%}")

print("\n7. 판단 근거별 처리 건수")
for reason, count in Counter(
    r["reason"] for r in records
).most_common():
    print(f" {reason}: {count}")

print("\n8. 검증")
before_correct = sum(
    r["first"] == r["actual"] for r in records
)
after_correct = sum(
    r["final"] == r["actual"] for r in records
)

assert before_correct == 73
assert after_correct == (
    before_correct + len(improved) - len(harmed)
)
assert len(records) == 100

print("기존 73% 모델 재현: PASS")
print("개선·손상 계산 검증: PASS")
print("외부 API 및 Ollama 호출: 없음")
print("기존 모델·학습 데이터·사전 변경: 없음")
print("최종 시험 데이터 사용: 없음")
print("ERPModuleV2·Oracle 변경: 없음")
print("실험 실행: PASS")
