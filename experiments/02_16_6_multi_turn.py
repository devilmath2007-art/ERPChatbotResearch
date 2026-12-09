from pathlib import Path
from contextlib import redirect_stdout
from unittest.mock import patch
from datetime import date
import io
import re
import runpy

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "experiments" / "02_16_4_integrated_request.py"

if not SOURCE.is_file():
    raise FileNotFoundError(f"기존 파일 없음: {SOURCE}")

# 검증된 모델·조건 추출·조직명 확인 기능을 재사용한다.
with redirect_stdout(io.StringIO()):
    with patch("builtins.input", return_value="exit"):
        old = runpy.run_path(str(SOURCE))

integrated = old["integrated"]

MAX_CLARIFICATIONS = 3


def detect_operation(text):
    if re.search(
        r"인원|몇\s*명|직원\s*수|사람\s*수|"
        r"몇\s*사람|몇명|인원수|명수",
        text
    ):
        return "EMP_COUNT"

    if re.search(
        r"명단|목록|리스트|누구|어떤\s*사람|"
        r"사람들은|사람은|직원들은|직원은",
        text
    ):
        return "EMP_LIST"

    return None


def detect_tenure(text):
    # "10년 이상 근무한", "10년 이상 근문한"을
    # 제한적으로 인식한다. 일반 오타 교정기는 아니다.
    match = re.search(
        r"(\d+)\s*년\s*(이상|이하|초과|미만)"
        r"\s*(?:근무|근문|근속)",
        text
    )

    if not match:
        return None

    operators = {
        "이상": ">=",
        "이하": "<=",
        "초과": ">",
        "미만": "<",
    }

    return {
        "years": int(match.group(1)),
        "operator": operators[match.group(2)],
    }


def detect_date(text):
    today = date.today()
    value = text.strip()

    if value in {"현재", "오늘", "지금", "현재 기준"}:
        return today.isoformat()

    if value in {"작년 말", "지난해 말", "작년말"}:
        return f"{today.year - 1}-12-31"

    if value in {"올해 말", "금년 말"}:
        return f"{today.year}-12-31"

    match = re.fullmatch(
        r"(\d{4})-(\d{1,2})-(\d{1,2})",
        value
    )

    if match:
        try:
            return date(
                int(match.group(1)),
                int(match.group(2)),
                int(match.group(3))
            ).isoformat()
        except ValueError:
            return None

    match = re.fullmatch(
        r"(\d{4})년\s*(\d{1,2})월\s*(\d{1,2})일",
        value
    )

    if match:
        try:
            return date(
                int(match.group(1)),
                int(match.group(2)),
                int(match.group(3))
            ).isoformat()
        except ValueError:
            return None

    match = re.fullmatch(r"(\d{4})년\s*말", value)
    if match:
        return f"{match.group(1)}-12-31"

    return None


def detect_measure(text):
    if re.search(r"\bFTE\b|환산\s*인원|근무\s*비율", text, re.I):
        return "FTE"

    if re.search(
        r"직원\s*수|실제\s*인원|사람\s*수|"
        r"인원수|몇\s*명|머릿수|명수",
        text
    ):
        return "HEADCOUNT"

    return None


def bare_org_question(text, org_name):
    cleaned = re.sub(r"[\s?!？！.。>]+$", "", text.strip())
    return bool(re.fullmatch(
        re.escape(org_name) + r"(?:은|는|이|가)?",
        cleaned
    ))


class Dialogue:
    def __init__(self, max_questions=MAX_CLARIFICATIONS):
        self.max_questions = max_questions
        self.reset()

    def reset(self):
        self.slots = None
        self.pending_field = None
        self.questions_asked = 0

    def start(self, question):
        # 명백하게 업무 영역 밖인 질문은
        # 10개 의도 중 하나로 강제 분류하지 않는다.
        if re.search(r"날씨|기온|미세먼지|강수확률", question):
            return (
                "OUT_OF_SCOPE",
                "현재 ERP 업무 질문으로 처리하지 않습니다."
            )

        # 주소·위치 요청은 현재 연구 도구에서 미지원.
        if re.search(r"위치|주소|소재지|어디에", question):
            return (
                "UNSUPPORTED_INTENT",
                "조직 위치·주소 조회는 현재 연구용 "
                "도구에 연결되지 않았습니다."
            )

        result = integrated(question)
        orgs = result["organizations"]

        if result["status"] == "UNSUPPORTED_INTENT":
            return (
                "UNSUPPORTED_INTENT",
                "현재 연구용 도구의 지원 범위 밖입니다."
            )

        if len(orgs) > 1:
            return (
                "REVIEW_REQUIRED",
                "여러 조직이 발견됐습니다. "
                "하나의 조직으로 다시 질문해 주세요."
            )

        if result["status"] in {
            "NOT_FOUND", "AMBIGUOUS", "MULTIPLE_ORGS_REVIEW"
        }:
            return (
                "REVIEW_REQUIRED",
                "가상 조직 목록에서 조직을 하나로 "
                "확인하지 못했습니다. 실제 DB의 "
                "조직 존재 여부는 확인하지 않았습니다."
            )

        operation = detect_operation(question)

        org_name = None
        org_confirmed = False
        org_suggestion = None

        if len(orgs) == 1:
            entry = orgs[0]
            org_name = entry["input"]
            resolution = entry["result"]

            if resolution["status"] == "EXACT":
                org_confirmed = True

            elif resolution["status"] == "CONFIRM_REQUIRED":
                candidates = resolution["candidates"]

                if len(candidates) == 1:
                    org_suggestion = candidates[0]["name"]
                else:
                    return (
                        "REVIEW_REQUIRED",
                        "조직명 후보가 여러 개입니다. "
                        "정확한 이름으로 다시 질문해 주세요."
                    )

        # 동작이 없는 조직 단독 질문을 추측하지 않는다.
        if org_name and bare_org_question(question, org_name):
            operation = None

        # 동작이 없는 급여 조건도 추측하지 않는다.
        if result["money"] and operation is None:
            operation = None

        # 근속기간 조건이 추출되지 않았는데
        # '근무 기간'에 해당하는 표현이 있으면 조회 보류.
        tenure = detect_tenure(question)
        if re.search(r"\d+\s*년.*(?:근무|근문|근속)", question):
            if tenure is None:
                return (
                    "REVIEW_REQUIRED",
                    "근속기간 조건을 정확히 해석하지 못했습니다. "
                    "예: 10년 이상 근무한 인원은?"
                )

        self.slots = {
            "original": question,
            "operation": operation,
            "org_name": org_name,
            "org_confirmed": org_confirmed,
            "org_suggestion": org_suggestion,
            "as_of": None,
            "measure": None,
            "money": result["money"],
            "pay_basis": result["pay_basis"],
            "tenure": tenure,
        }

        # 이미 완성된 질문은 바로 요약한다.
        return self.next_step()

    def next_missing(self):
        s = self.slots

        if s["org_suggestion"] and not s["org_confirmed"]:
            return "org_confirmation"

        if s["operation"] is None:
            return "operation"

        # 날짜는 조직별 직원 수 또는 근속기간 집계에 필요하다.
        if (
            s["operation"] == "EMP_COUNT"
            and (s["org_name"] or s["tenure"])
            and s["as_of"] is None
        ):
            return "as_of"

        # 조직의 인원수는 순수 직원 수와 FTE를 구별한다.
        if (
            s["operation"] == "EMP_COUNT"
            and s["org_name"]
            and s["measure"] is None
        ):
            return "measure"

        return None

    def question_for(self, field):
        if field == "org_confirmation":
            return (
                f"'{self.slots['org_suggestion']}'을 "
                "말씀하시나요? (응 / 아니)"
            )

        if field == "operation":
            return (
                "직원 '인원수'와 '명단' 중 "
                "무엇을 알고 싶으신가요?"
            )

        if field == "as_of":
            return (
                "어느 날짜 기준인가요? "
                "예: 현재, 작년 말, 2025-12-31"
            )

        if field == "measure":
            return (
                "실제 직원 수(중복 없는 인원수)와 "
                "FTE(근무 비율 반영 인원) 중 "
                "어느 기준을 원하시나요?"
            )

        return "추가 확인이 필요합니다."

    def next_step(self):
        missing = self.next_missing()

        if missing is None:
            return self.complete()

        if self.questions_asked >= self.max_questions:
            summary = self.summary()
            self.reset()
            return (
                "CLARIFICATION_LIMIT",
                "최대 재질문 횟수에 도달했습니다.\n"
                "확인된 내용:\n"
                + summary
                + "\n부족한 항목: " + missing
                + "\n조회는 실행하지 않았습니다."
            )

        self.pending_field = missing
        self.questions_asked += 1

        return (
            "ASK_" + missing.upper(),
            self.question_for(missing)
        )

    def accept(self, answer):
        field = self.pending_field
        s = self.slots

        if field == "org_confirmation":
            if answer.lower() in {
                "응", "네", "예", "맞아", "맞아요", "yes", "y"
            }:
                s["org_name"] = s["org_suggestion"]
                s["org_confirmed"] = True

            elif answer.lower() in {
                "아니", "아니요", "아니야", "no", "n"
            }:
                self.reset()
                return (
                    "CANCELLED",
                    "조직명을 확정하지 않았습니다. "
                    "정확한 이름으로 다시 질문해 주세요."
                )
            else:
                return self.retry(field)

        elif field == "operation":
            operation = detect_operation(answer)

            if operation is None:
                return self.retry(field)

            s["operation"] = operation

        elif field == "as_of":
            as_of = detect_date(answer)

            if as_of is None:
                return self.retry(field)

            s["as_of"] = as_of

        elif field == "measure":
            measure = detect_measure(answer)

            if measure is None:
                return self.retry(field)

            s["measure"] = measure

        else:
            self.reset()
            return "ERROR", "대화 상태를 초기화했습니다."

        self.pending_field = None
        return self.next_step()

    def retry(self, field):
        # 이해하지 못한 답변도 재질문 횟수에 포함한다.
        if self.questions_asked >= self.max_questions:
            summary = self.summary()
            self.reset()
            return (
                "CLARIFICATION_LIMIT",
                "세 번의 재질문으로도 정보를 "
                "확인하지 못했습니다.\n"
                + summary
                + "\n조회는 실행하지 않았습니다."
            )

        self.questions_asked += 1
        return (
            "ASK_" + field.upper(),
            "답변을 정확히 이해하지 못했습니다.\n"
            + self.question_for(field)
        )

    def summary(self):
        s = self.slots
        lines = [
            f"요청 동작: {s['operation'] or '미확인'}"
        ]

        if s["org_name"]:
            state = (
                "가상 목록 확인"
                if s["org_confirmed"]
                else "확인 필요"
            )
            lines.append(
                f"조직: {s['org_name']} ({state})"
            )

        if s["as_of"]:
            lines.append(f"기준일: {s['as_of']}")

        if s["measure"]:
            lines.append(f"인원 계산 기준: {s['measure']}")

        if s["tenure"]:
            t = s["tenure"]
            lines.append(
                f"근속기간: {t['operator']} {t['years']}년"
            )

        if s["money"]:
            m = s["money"]
            lines.append(
                "금액: "
                + str(m["operator"] or "비교 조건 미확인")
                + f" {m['amount_won']:,}원"
            )

        if s["pay_basis"]:
            lines.append(f"급여 기준: {s['pay_basis']}")

        return "\n".join(lines)

    def complete(self):
        summary = self.summary()
        s = self.slots

        # 연구용 슬롯 분석 완료와 ERP 조회 가능을 구분한다.
        status = "ANALYSIS_COMPLETE"

        if s["money"]:
            status = "REVIEW_REQUIRED"

        response = (
            "앞선 대화 내용을 결합했습니다.\n"
            + summary
            + "\n처리 상태: " + status
            + "\n실제 ERP 조직·필드·기간·권한 검증: 미수행"
            + "\nERP 조회 실행: 없음"
        )

        self.reset()
        return status, response

    def reply(self, message):
        message = message.strip()

        if not message:
            return "EMPTY", "질문을 입력해 주세요."

        if message in {"취소", "새 질문", "처음부터"}:
            self.reset()
            return "CANCELLED", "이전 질문을 취소했습니다."

        if self.pending_field is not None:
            return self.accept(message)

        return self.start(message)


def self_test():
    # 1. 오타 확인 + 날짜 확인 + 인원 기준 확인: 3회
    chat = Dialogue()
    assert chat.reply("기힉실 인원은?")[0] == "ASK_ORG_CONFIRMATION"
    assert chat.reply("응")[0] == "ASK_AS_OF"
    assert chat.reply("작년 말")[0] == "ASK_MEASURE"
    state, output = chat.reply("직원 수")
    assert state == "ANALYSIS_COMPLETE"
    assert "기획실" in output
    assert "HEADCOUNT" in output
    assert f"{date.today().year - 1}-12-31" in output

    # 2. 조직만 입력: 동작 + 날짜 + 인원 기준
    chat = Dialogue()
    assert chat.reply("기획실은?")[0] == "ASK_OPERATION"
    assert chat.reply("인원수")[0] == "ASK_AS_OF"
    assert chat.reply("현재")[0] == "ASK_MEASURE"
    assert chat.reply("직원 수")[0] == "ANALYSIS_COMPLETE"

    # 3. 급여 조건 + 후속 동작
    chat = Dialogue()
    assert chat.reply("월급이 300만원 미만은?")[0] == "ASK_OPERATION"
    state, output = chat.reply("몇 명")
    assert state == "REVIEW_REQUIRED"
    assert "< 3,000,000원" in output

    # 4. 근속기간 조건 보존
    chat = Dialogue()
    assert chat.reply("10년 이상 근무한 인원은?")[0] == "ASK_AS_OF"
    state, output = chat.reply("현재")
    assert state == "ANALYSIS_COMPLETE"
    assert ">= 10년" in output

    # 5. 업무와 무관한 질문
    chat = Dialogue()
    assert chat.reply("오늘 날씨는?")[0] == "OUT_OF_SCOPE"

    # 6. 이해하지 못하는 답변은 최대 세 번
    chat = Dialogue()
    assert chat.reply("기획실은?")[0] == "ASK_OPERATION"
    assert chat.reply("모르겠어")[0] == "ASK_OPERATION"
    assert chat.reply("글쎄")[0] == "ASK_OPERATION"
    assert chat.reply("그냥")[0] == "CLARIFICATION_LIMIT"

    # 7. 대화 취소
    chat = Dialogue()
    chat.reply("기획실은?")
    assert chat.reply("취소")[0] == "CANCELLED"

    # 8. 주소는 지원되지 않는 범위
    chat = Dialogue()
    assert chat.reply("본사 주소는?")[0] == "UNSUPPORTED_INTENT"


self_test()

print("=" * 60)
print("02-16-6 최대 3회 재질문 + 대화 상태 관리")
print("=" * 60)
print("기본 검증 8개 시나리오: PASS")
print("기존 모델·통합 처리기 재사용")
print("실제 ERP·Oracle 접근: 없음")
print("대화 상태는 실행 중 메모리에만 유지")
print()
print("예: 기힉실 인원은?")
print("예: 기획실은?")
print("예: 월급이 300만원 미만은?")
print("예: 10년 이상 근무한 인원은?")
print("종료: exit / 취소: 취소")

chat = Dialogue()

while True:
    try:
        message = input("\n사용자 > ").strip()
    except (EOFError, KeyboardInterrupt):
        print("\n종료")
        break

    if message.lower() in {"exit", "quit", "종료"}:
        print("종료")
        break

    status, response = chat.reply(message)

    print("\n챗봇 >", response)
    print("[처리 상태:", status + "]")
