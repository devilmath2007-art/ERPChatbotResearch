from pathlib import Path
import os
import json
import time
import hashlib
import urllib.request
import urllib.error

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "data" / "gemini_research"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT = OUTPUT_DIR / "smoke_test_results.json"
MODEL = "gemini-3.5-flash-lite"

# 환경변수의 키만 사용하며 키를 출력하거나 저장하지 않는다.
key_name = next(
    (
        name for name in ("AIBOARD_GEMINI_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY")
        if os.environ.get(name, "").strip()
    ),
    None
)

if key_name is None:
    raise SystemExit(
        "Gemini API 키 환경변수를 찾지 못했습니다.\n"
        "현재 IntelliJ Terminal에서 GEMINI_API_KEY 또는 "
        "GOOGLE_API_KEY가 보이는지 확인하세요.\n"
        "키 자체를 화면이나 채팅에 출력하지 마세요."
    )

api_key = os.environ[key_name].strip()

INTENTS = [
    "DEPT_LIST", "EMP_LIST", "EMP_COUNT",
    "SALARY_AVG", "PERFORMANCE", "COMPARISON",
    "CORRELATION", "TREND", "CONTRIBUTION",
    "LABOR_COST"
]

SYSTEM_RULES = """
당신은 ERP 업무 질문의 의도를 분석하는 분류기입니다.

다음 10개 의도 중 하나를 선택하세요.

DEPT_LIST: 부서 목록 조회
EMP_LIST: 직원 목록 조회
EMP_COUNT: 직원 인원수 집계
SALARY_AVG: 평균 연봉 계산
PERFORMANCE: 성과 및 실적 조회
COMPARISON: 둘 이상의 대상 비교
CORRELATION: 변수 사이 상관관계 분석
TREND: 시간에 따른 변화 및 추세 분석
CONTRIBUTION: 기여도 조회 및 분석
LABOR_COST: 인건비 및 비용 집계

규칙:
1. 직원, 부서 같은 업무 대상만 보고 판단하지 마세요.
2. 사용자가 최종적으로 요구하는 동작을 분석하세요.
3. 여러 동작이 있으면 최종 분석 목적을 우선하세요.
4. 질문에 없는 조건을 만들어내지 마세요.
5. JSON 객체만 반환하세요.
6. 실제 데이터 조회나 계산은 수행하지 마세요.

JSON 필드:
intent: 10개 의도 중 하나
target: 질문의 업무 대상
operation: 사용자가 요구하는 작업
condition: 질문에 명시된 조건, 없으면 빈 문자열
"""

QUESTIONS = [
    {
        "question": "직원이 몇 명이지?",
        "expected": "EMP_COUNT"
    },
    {
        "question": "생산팀과 영업팀 중 어느 쪽 실적이 좋아?",
        "expected": "COMPARISON"
    },
    {
        "question": "직원 수가 시간에 따라 어떻게 달라졌지?",
        "expected": "TREND"
    }
]

def cache_id(question):
    raw = json.dumps(
        {
            "model": MODEL,
            "rules": SYSTEM_RULES,
            "question": question
        },
        ensure_ascii=False,
        sort_keys=True
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()

if OUTPUT.exists():
    with OUTPUT.open("r", encoding="utf-8") as f:
        results = json.load(f)
    if not isinstance(results, dict):
        raise SystemExit("기존 결과 파일의 형식이 다릅니다.")
else:
    results = {}

def save_results():
    temp = OUTPUT.with_suffix(".json.tmp")
    with temp.open("w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    temp.replace(OUTPUT)

def ask_gemini(question):
    url = (
        "https://generativelanguage.googleapis.com/"
        f"v1beta/models/{MODEL}:generateContent"
    )

    payload = {
        "systemInstruction": {
            "parts": [{"text": SYSTEM_RULES}]
        },
        "contents": [
            {
                "role": "user",
                "parts": [{"text": question}]
            }
        ],
        "generationConfig": {
            "temperature": 0,
            "maxOutputTokens": 512,
            "responseMimeType": "application/json"
        }
    }

    request = urllib.request.Request(
        url,
        data=json.dumps(
            payload, ensure_ascii=False
        ).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": api_key
        },
        method="POST"
    )

    start = time.perf_counter()

    try:
        with urllib.request.urlopen(
            request, timeout=45
        ) as response:
            body = json.loads(
                response.read().decode("utf-8")
            )

    except urllib.error.HTTPError as e:
        if e.code == 429:
            raise RuntimeError(
                "무료 API 사용 한도에 도달했습니다. "
                "자동 재시도하지 않습니다."
            ) from None

        raise RuntimeError(
            f"Gemini HTTP 오류: {e.code}. "
            "키 권한, 모델 접근 가능 여부, "
            "API 결제 설정을 확인하세요."
        ) from None

    except urllib.error.URLError:
        raise RuntimeError(
            "네트워크 연결 오류가 발생했습니다."
        ) from None

    elapsed = time.perf_counter() - start

    try:
        parts = body["candidates"][0]["content"]["parts"]
        response_text = "".join(
            p.get("text", "") for p in parts
        )
        parsed = json.loads(response_text)
    except (KeyError, IndexError, TypeError, ValueError):
        raise RuntimeError(
            "정상적인 JSON 응답을 해석하지 못했습니다."
        ) from None

    if not isinstance(parsed, dict):
        raise RuntimeError("JSON 객체가 반환되지 않았습니다.")

    return {
        "parsed": parsed,
        "elapsed_seconds": round(elapsed, 3),
        "usage": body.get("usageMetadata", {})
    }

print("=" * 65)
print("02-14-1 Gemini API 질문 이해 기본 시험")
print("=" * 65)
print("모델:", MODEL)
print("환경변수 확인:", key_name)
print("최대 신규 API 호출: 3회")
print("자동 재시도: 없음")
print("ERPModuleV2 및 Oracle 접근: 없음")

new_calls = 0

for index, item in enumerate(QUESTIONS, start=1):
    question = item["question"]
    expected = item["expected"]
    identifier = cache_id(question)

    print(f"\n[{index}/3] 질문: {question}")

    if identifier in results:
        result = results[identifier]
        print("기존 저장 결과 재사용 (API 호출 없음)")
    else:
        try:
            result = ask_gemini(question)
        except RuntimeError as exc:
            print("실험 중단:", exc)
            break

        new_calls += 1
        results[identifier] = result
        save_results()

    parsed = result["parsed"]
    predicted = parsed.get("intent", "")

    valid_intent = predicted in INTENTS

    print("기대 의도:", expected)
    print("Gemini 의도:", predicted)
    print(
        "판정:",
        "정답" if valid_intent and predicted == expected
        else "불일치 또는 형식 오류"
    )
    print("업무 대상:", parsed.get("target", ""))
    print("요청 동작:", parsed.get("operation", ""))
    print("조건:", parsed.get("condition", ""))
    print("처리 시간:", result["elapsed_seconds"], "초")

print("\n" + "=" * 65)
print("이번 실행의 신규 API 호출:", new_calls)
print("결과 저장:", OUTPUT)
print("기존 학습·검증 데이터 변경: 없음")
print("ERPModuleV2·Oracle 변경: 없음")
print("실험 종료")




