from pathlib import Path
from contextlib import redirect_stdout
from unittest.mock import patch
import io
import re
import runpy

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "experiments" / "02_16_6_multi_turn.py"

if not SOURCE.is_file():
    raise FileNotFoundError(f"기존 파일 없음: {SOURCE}")

# 기존 대화 관리 기능을 재사용한다.
# 기존 프로그램의 테스트 출력과 입력 루프만 억제한다.
with redirect_stdout(io.StringIO()):
    with patch("builtins.input", return_value="exit"):
        previous = runpy.run_path(str(SOURCE))

Dialogue = previous["Dialogue"]
detect_operation = previous["detect_operation"]
detect_date = previous["detect_date"]
detect_measure = previous["detect_measure"]
detect_tenure = previous["detect_tenure"]

YES = {"응", "네", "예", "맞아", "맞아요", "yes", "y"}
NO = {"아니", "아니요", "아니야", "no", "n"}

# ERP 업무 단서. 업무 범위의 완전한 판별기는 아니다.
BUSINESS_TERMS = re.compile(
    r"직원|사원|인원|근무|근문|근속|입사|퇴사|"
    r"부서|조직|팀|연봉|월급|급여|보수|"
    r"인건비|노무비|성과|실적|평가|기여|"
    r"점수|직급|근태|사번|"
    r"본사|경영|관리|회계|재무|"
    r"명단|목록|인력|평균|추세|상관"
)

ORG_NAME = re.compile(
    r"[가-힣]{2,12}(?:실|부|팀)"
    r"(?=은|는|이|가|의|에|에서|마다|별|와|과|\s|$)"
)

PAY_AMOUNT = re.compile(
    r"(?:월급|급여|연봉|보수).{0,25}"
    r"\d[\d,]*(?:\.\d+)?\s*(?:억|천만|백만|만|천)?원"
)

NON_ERP = re.compile(
    r"날씨|기온|강수확률|미세먼지|"
    r"영화\s*추천|오늘\s*운세|"
    r"요리\s*방법"
)

YES_NO_QUESTION = re.compile(
    r"(?:맞나요|맞습니까|맞아|아닌가요)"
)


def scope_of(text):
    """명백한 범위 밖, 업무 단서 있음, 미확인을 구분."""
    if NON_ERP.search(text):
        return "OUT_OF_SCOPE"

    if (
        BUSINESS_TERMS.search(text)
        or ORG_NAME.search(text)
    ):
        return "ERP_CANDIDATE"

    # 영어 자체가 문제가 아니라,
    # 업무 단서가 없는 입력을 추측하지 않기 위함.
    return "UNRECOGNIZED"


def is_independent_question(text):
    """새로운 질문임이 비교적 분명한 경우만 감지."""
    if NON_ERP.search(text):
        return True

    org = bool(ORG_NAME.search(text))
    operation = detect_operation(text)

    if org and operation:
        return True

    # '영업부는?'처럼 조직만 명시한 새로운 질문
    if org and re.search(r"[은는이가]\s*[?？]?\s*$", text):
        return True

    if PAY_AMOUNT.search(text):
        return True

    if detect_tenure(text):
        return True

    if (
        re.search(r"주소|위치|소재지", text)
        and (org or "본사" in text)
    ):
        return True

    return False


class SafeDialogue:
    def __init__(self):
        self.core = Dialogue(max_questions=3)
        self.switch_question = None

    def start_checked(self, message):
        scope = scope_of(message)

        if scope == "OUT_OF_SCOPE":
            return (
                "OUT_OF_SCOPE",
                "현재 ERP 연구용 챗봇의 업무 범위 밖입니다.\n"
                "ERP 관련 질문을 입력해 주세요."
            )

        if scope == "UNRECOGNIZED":
            return (
                "UNRECOGNIZED",
                "질문의 업무 대상을 확인하지 못했습니다.\n"
                "예: 영업부 인원은?, "
                "월급 300만원 미만인 직원 수는?\n"
                "확인되지 않은 의도를 추측하지 않겠습니다."
            )

        return self.core.reply(message)

    def expected_answer(self, message):
        """현재 재질문에 대한 정상적인 짧은 답변인지 확인."""
        field = self.core.pending_field

        if field == "org_confirmation":
            return message.lower() in YES | NO

        if field == "operation":
            return (
                detect_operation(message) is not None
                and not is_independent_question(message)
            )

        if field == "as_of":
            return detect_date(message) is not None

        if field == "measure":
            return detect_measure(message) is not None

        return False

    def reply(self, message):
        message = message.strip()

        if not message:
            return "EMPTY", "질문을 입력해 주세요."

        if message.lower() in {"exit", "quit", "종료"}:
            return "EXIT", "종료"

        if message in {"취소", "새 질문", "처음부터"}:
            self.switch_question = None
            self.core.reset()
            return "CANCELLED", "이전 질문을 취소했습니다."

        # 새로운 질문으로 전환할지 확인 중
        if self.switch_question is not None:
            answer = message.lower()

            if answer in YES:
                new_question = self.switch_question
                self.switch_question = None
                self.core.reset()
                return self.start_checked(new_question)

            if answer in NO:
                self.switch_question = None

                if self.core.pending_field is None:
                    return "CANCELLED", "질문 전환을 취소했습니다."

                return (
                    "RESUME_PREVIOUS",
                    "이전 질문을 계속하겠습니다.\n"
                    + self.core.question_for(
                        self.core.pending_field
                    )
                )

            return (
                "ASK_SWITCH_CONFIRMATION",
                "새 질문으로 전환할까요?\n"
                "'응' 또는 '아니'로 답해주세요."
            )

        # 현재 챗봇이 답변을 기다리는 중
        if self.core.pending_field is not None:
            if self.expected_answer(message):
                return self.core.reply(message)

            if is_independent_question(message):
                # 현재 대화는 삭제하지 않고 임시 보관한다.
                self.switch_question = message
                return (
                    "ASK_SWITCH_CONFIRMATION",
                    "새로운 질문으로 보입니다.\n"
                    f"새 질문: {message}\n"
                    "이전 질문을 취소하고 전환할까요?\n"
                    "(응 / 아니)"
                )

            # 새 질문이라는 확실한 단서가 없으면
            # 기존 Dialogue의 재질문 한도를 유지한다.
            return self.core.reply(message)

        return self.start_checked(message)


def self_test():
    # 1. 알아볼 수 없는 입력을 강제 분류하지 않음
    chat = SafeDialogue()
    assert chat.reply("dhsmf skfTlsms?")[0] == "UNRECOGNIZED"

    # 2. ERP 외 질문 차단
    chat = SafeDialogue()
    assert chat.reply("오늘 날씨는?")[0] == "OUT_OF_SCOPE"

    # 3. 정상적인 후속 답변은 새 질문으로 처리하지 않음
    chat = SafeDialogue()
    assert chat.reply("영업부는?")[0] == "ASK_OPERATION"
    assert chat.reply("명단")[0] == "ANALYSIS_COMPLETE"

    # 4. 재질문 중 새 질문 감지
    chat = SafeDialogue()
    assert chat.reply("기획실은?")[0] == "ASK_OPERATION"
    assert chat.reply("영업부 인원은?")[0] == "ASK_SWITCH_CONFIRMATION"

    # 5. 전환 거절 시 원래 질문 유지
    assert chat.reply("아니")[0] == "RESUME_PREVIOUS"
    assert chat.reply("인원수")[0] == "ASK_AS_OF"

    # 6. 전환 동의 시 새로운 질문 시작
    chat = SafeDialogue()
    chat.reply("기획실은?")
    chat.reply("영업부 인원은?")
    assert chat.reply("응")[0] == "ASK_AS_OF"

    # 7. 재질문 중 날씨 질문도 전환 확인
    chat = SafeDialogue()
    chat.reply("기획실은?")
    assert chat.reply("오늘 날씨는?")[0] == "ASK_SWITCH_CONFIRMATION"
    assert chat.reply("응")[0] == "OUT_OF_SCOPE"

    # 8. 급여 조건과 후속 답변 유지
    chat = SafeDialogue()
    assert chat.reply("월급이 200만원 미만은?")[0] == "ASK_OPERATION"
    state, output = chat.reply("인원수")
    assert state == "REVIEW_REQUIRED"
    assert "< 2,000,000원" in output

    # 9. 오타 확인과 날짜/인원 기준 연속 질문
    chat = SafeDialogue()
    assert chat.reply("기힉실 인원은?")[0] == "ASK_ORG_CONFIRMATION"
    assert chat.reply("응")[0] == "ASK_AS_OF"
    assert chat.reply("작년 말")[0] == "ASK_MEASURE"
    assert chat.reply("직원 수")[0] == "ANALYSIS_COMPLETE"

    # 10. 재질문 최대 3회 유지
    chat = SafeDialogue()
    assert chat.reply("기획실은?")[0] == "ASK_OPERATION"
    chat.reply("모르겠어")
    chat.reply("글쎄")
    assert chat.reply("그냥")[0] == "CLARIFICATION_LIMIT"


self_test()

print("=" * 60)
print("02-16-7 ERP 챗봇 질문 범위 및 대화 전환")
print("=" * 60)
print("기본 검증 10개 시나리오: PASS")
print("02-16-6 기존 재질문 기능 재사용")
print("기존 분류 모델 변경 없음")
print("실제 ERP·Oracle 접근 없음")
print()
print("예: dhsmf skfTlsms?")
print("예: 기획실은? → 오늘 날씨는? → 아니")
print("예: 기획실은? → 영업부 인원은? → 응")
print("종료: exit / 취소: 취소")

chat = SafeDialogue()

while True:
    try:
        message = input("\n사용자 > ").strip()
    except (KeyboardInterrupt, EOFError):
        print("\n종료")
        break

    status, response = chat.reply(message)

    if status == "EXIT":
        print("종료")
        break

    print("\n챗봇 >", response)
    print("[처리 상태:", status + "]")
