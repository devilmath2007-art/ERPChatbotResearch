from pathlib import Path
from contextlib import redirect_stdout
from unittest.mock import patch
import io
import re
import runpy

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "experiments" / "02_16_4_integrated_request.py"

if not SOURCE.is_file():
    raise FileNotFoundError(f"기존 통합 프로그램 없음: {SOURCE}")

# 기존 02-16-4 프로그램의 기능을 그대로 재사용한다.
# 초기 출력과 기존 대화형 입력만 억제한다.
with redirect_stdout(io.StringIO()):
    with patch("builtins.input", return_value="exit"):
        previous = runpy.run_path(str(SOURCE))

integrated = previous["integrated"]


def requested_operation(text):
    """명시된 조회 동작만 식별한다."""
    if re.search(
        r"인원|몇\s*명|직원\s*수|사람\s*수|몇\s*사람",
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


def is_bare_org(text, name):
    """'기획실은?'처럼 조직명만 있는 질문인지 확인."""
    normalized = re.sub(
        r"[\s?!？！.。>]+$", "", text.strip()
    )
    return bool(
        re.fullmatch(
            re.escape(name) + r"(?:은|는|이|가)?",
            normalized
        )
    )


def describe_slots(result, intent):
    parts = [f"의도: {intent}"]

    orgs = result["organizations"]
    if orgs:
        names = [entry["input"] for entry in orgs]
        parts.append("조직명: " + ", ".join(names))

    if result["money"]:
        money = result["money"]
        operator = money["operator"] or "비교 조건 미확인"
        parts.append(
            f"금액: {operator} {money['amount_won']:,}원"
        )

    if result["pay_basis"]:
        parts.append("급여 기준: " + result["pay_basis"])

    return "\n".join(parts)


class Dialogue:
    def __init__(self):
        # 연구용 단일 콘솔 세션의 임시 맥락.
        # DB나 파일에는 저장하지 않는다.
        self.pending = None

    def reply(self, message):
        message = message.strip()

        if not message:
            return "EMPTY", "질문을 입력해 주세요."

        if message in {"취소", "새 질문", "처음부터"}:
            self.pending = None
            return "CANCELLED", "이전 질문을 취소했습니다."

        if self.pending:
            return self.continue_dialogue(message)

        return self.start_question(message)

    def start_question(self, question):
        result = integrated(question)
        status = result["status"]
        orgs = result["organizations"]

        # 지원 범위 밖의 요청을 억지로 실행하지 않는다.
        if status == "UNSUPPORTED_INTENT":
            return (
                "UNSUPPORTED_INTENT",
                "현재 연구용 챗봇의 지원 범위 밖입니다.\n"
                "실제 ERP 업무 도구가 연결되면 지원 여부를 "
                "다시 판단해야 합니다."
            )

        # 조직명 오타: 후보를 사용자에게 확인한다.
        if status == "CONFIRM_REQUIRED":
            if len(orgs) != 1:
                return (
                    "CLARIFICATION_REQUIRED",
                    "어느 조직을 말씀하시는지 "
                    "정확한 조직명을 알려주세요."
                )

            item = orgs[0]
            candidates = item["result"]["candidates"]

            if len(candidates) == 1:
                candidate = candidates[0]["name"]

                self.pending = {
                    "type": "CONFIRM_ORG",
                    "original": question,
                    "input_name": item["input"],
                    "candidate_name": candidate,
                }

                return (
                    "ASK_ORG_CONFIRMATION",
                    f"'{item['input']}'은 "
                    f"'{candidate}'을 말씀하시나요?\n"
                    "맞으면 '응', 아니면 '아니'라고 "
                    "답해주세요."
                )

            return (
                "CLARIFICATION_REQUIRED",
                "조직명이 불확실합니다. "
                "정확한 조직명으로 다시 질문해 주세요."
            )

        if status in {"NOT_FOUND", "AMBIGUOUS"}:
            return (
                status,
                "가상 조직 목록에서 해당 조직을 "
                "하나로 확인하지 못했습니다.\n"
                "실제 ERP 조직 존재 여부를 뜻하지는 않습니다."
            )

        if status == "MULTIPLE_ORGS_REVIEW":
            return (
                status,
                "여러 조직이 발견됐습니다. "
                "조회할 조직 범위를 명확히 알려주세요."
            )

        operation = requested_operation(question)

        # '기획실은?'은 동작을 물어본다.
        bare_org = (
            len(orgs) == 1
            and is_bare_org(question, orgs[0]["input"])
        )

        # '월급 300만원 미만은?'도 동작을 물어본다.
        incomplete_pay = (
            result["money"] is not None
            and operation is None
        )

        if bare_org or incomplete_pay:
            self.pending = {
                "type": "ASK_OPERATION",
                "original": question,
                "analysis": result,
            }

            if incomplete_pay:
                question_text = (
                    "이 급여 조건에 해당하는 직원의 "
                    "'인원수'와 '명단' 중 "
                    "무엇을 원하시나요?"
                )
            else:
                question_text = (
                    "해당 조직의 '인원수'와 '직원 명단' 중 "
                    "무엇을 원하시나요?\n"
                    "위치 조회는 현재 연구 범위 밖입니다."
                )

            return "ASK_OPERATION", question_text

        # 명시적 동작은 모델 결과와 비교한다.
        # 동작이 없다면 기존 분류를 확정된 사실로 취급하지 않는다.
        intent = operation or result["intent"]

        explanation = describe_slots(result, intent)

        if operation is None:
            explanation += (
                "\n주의: 동작이 명시되지 않은 경우 "
                "모델의 의도 후보일 뿐입니다."
            )

        explanation += (
            "\n상태: " + status +
            "\n실제 ERP 조회: 수행하지 않음"
        )

        return status, explanation

    def continue_dialogue(self, answer):
        pending = self.pending

        if pending["type"] == "CONFIRM_ORG":
            if answer.lower() in {
                "응", "네", "예", "맞아", "맞아요",
                "yes", "y"
            }:
                # 확인된 이름을 원래 질문에 반영.
                original = pending["original"]
                corrected = original.replace(
                    pending["input_name"],
                    pending["candidate_name"],
                    1
                )

                self.pending = None
                status, response = self.start_question(corrected)

                return (
                    status,
                    f"조직명 확인: "
                    f"{pending['candidate_name']}\n"
                    + response
                )

            if answer.lower() in {
                "아니", "아니요", "아니야", "no", "n"
            }:
                self.pending = None
                return (
                    "CANCELLED",
                    "해당 후보로 확정하지 않았습니다.\n"
                    "정확한 조직명으로 다시 질문해 주세요."
                )

            return (
                "ASK_ORG_CONFIRMATION",
                "아직 조직명을 확정하지 않았습니다.\n"
                "'응' 또는 '아니'로 답해주세요."
            )

        if pending["type"] == "ASK_OPERATION":
            operation = requested_operation(answer)

            if operation is None:
                # 짧은 답변에는 명시적인 표현도 허용한다.
                if answer in {"수", "몇명", "몇 명"}:
                    operation = "EMP_COUNT"
                elif answer in {"명단", "목록"}:
                    operation = "EMP_LIST"

            if operation is None:
                return (
                    "ASK_OPERATION",
                    "원하시는 조회 동작을 아직 "
                    "확인하지 못했습니다.\n"
                    "'인원수' 또는 '명단'이라고 답해주세요."
                )

            result = pending["analysis"]
            self.pending = None

            description = describe_slots(result, operation)

            # 오직 명시적인 후속 답변으로 동작을 확정.
            # 원래의 급여 조건·조직명은 그대로 유지.
            if result["money"] is not None:
                status = "REVIEW_REQUIRED"
                caution = (
                    "실제 급여 항목과 지급 주기, "
                    "권한 검증이 필요합니다."
                )
            elif result["organizations"]:
                status = "DEMO_MATCH_ONLY"
                caution = (
                    "가상 조직 목록과 일치한 상태입니다. "
                    "실제 조직·권한 확인은 미수행입니다."
                )
            else:
                status = "INTENT_CANDIDATE"
                caution = "실제 업무 연결과 권한 검증이 필요합니다."

            return (
                status,
                "앞선 질문과 답변을 결합했습니다.\n"
                + description
                + "\n상태: " + status
                + "\n주의: " + caution
                + "\n실제 ERP 조회: 수행하지 않음"
            )

        self.pending = None
        return "ERROR", "대화 상태가 올바르지 않아 초기화했습니다."


def self_test():
    # 조직명만 입력한 경우: 요청 동작 재질문
    chat = Dialogue()
    assert chat.reply("기획실은?")[0] == "ASK_OPERATION"
    state, output = chat.reply("인원수")
    assert state == "DEMO_MATCH_ONLY"
    assert "EMP_COUNT" in output
    assert "기획실" in output

    # 급여 조건만 입력한 경우: 금액과 비교 조건 유지
    chat = Dialogue()
    assert chat.reply("월급이 300만원 미만은?")[0] == "ASK_OPERATION"
    state, output = chat.reply("몇 명인지 알려줘")
    assert state == "REVIEW_REQUIRED"
    assert "EMP_COUNT" in output
    assert "< 3,000,000원" in output
    assert "MONTHLY_PAY" in output

    # 조직명 오타: 동의 확인 전에는 확정하지 않음
    chat = Dialogue()
    assert chat.reply("기힉실 인원은?")[0] == "ASK_ORG_CONFIRMATION"
    state, output = chat.reply("응")
    assert state == "DEMO_MATCH_ONLY"
    assert "기획실" in output

    # 불확실한 조직명 확인 거절
    chat = Dialogue()
    chat.reply("기힉실 인원은?")
    assert chat.reply("아니")[0] == "CANCELLED"

    # 지원 범위 밖의 질문
    chat = Dialogue()
    assert chat.reply("기획실 위치는?")[0] == "UNSUPPORTED_INTENT"

    # 재질문 후 미완성 응답에는 계속 재질문
    chat = Dialogue()
    chat.reply("기획실은?")
    assert chat.reply("글쎄")[0] == "ASK_OPERATION"
    assert chat.reply("취소")[0] == "CANCELLED"


self_test()

print("=" * 60)
print("02-16-5 재질문 + 대화 맥락 유지")
print("=" * 60)
print("기본 대화 검증: PASS")
print("기존 02-16-4 통합 기능 재사용")
print("가상 조직 목록 사용 / 실제 ERP 조회 없음")
print("대화 상태: 현재 Python 실행 중에만 유지")
print()
print("자유롭게 질문해 보세요.")
print("예: 기획실은?")
print("예: 월급이 300만원 미만은?")
print("예: 기힉실 인원은?")
print("종료: exit / 대화 취소: 취소")

chat = Dialogue()

while True:
    try:
        question = input("\n사용자 > ").strip()
    except (KeyboardInterrupt, EOFError):
        print("\n종료")
        break

    if question.lower() in {"exit", "quit", "종료"}:
        print("종료")
        break

    status, response = chat.reply(question)

    print("\n챗봇 >", response)
    print("[처리 상태:", status + "]")
