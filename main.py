"""Thin research CLI. Optional trusted saved model; no training or ERP operation executes."""
import argparse
from dataclasses import asdict
from datetime import datetime, timezone, timedelta
from decimal import Decimal
import json

from nlu import Nlu, Organization
from dialogue import Dialogue, LABELS


def render_reply(response):
    """Human view; structured research diagnostics remain available with --debug."""
    names = {"COUNT": "인원수", "LIST": "직원 명단", "HEADCOUNT": "실제 직원 수", "FTE": "FTE"}
    lines = [response.message]
    if response.pending and response.pending.kind == "SLOTS":
        lines = ["확인할 항목: " + " / ".join(LABELS.get(k, k) for k in response.pending.fields),
                 "여러 조건을 한 번에 입력하거나 아래 번호를 선택하세요."]
    value = response.interpretation
    if value:
        selected = [e.selected.name if e.selected else e.text + "(미확인)" for e in value.organizations]
        if selected:
            lines.append("조직: " + ", ".join(selected))
        if value.operations:
            lines.append("조회: " + ", ".join(names.get(v, v) for v in value.operations))
        if value.as_of:
            lines.append("기준일: " + value.as_of)
        if value.period:
            lines.append("기간: " + str(value.period))
        if value.measures:
            lines.append("계산 기준: " + ", ".join(names.get(v, v) for v in value.measures))
        for condition in value.filters:
            lines.append(f"비교 조건: {condition.field} {condition.operator} {condition.value} {condition.unit}")
    choices = response.suggested_questions + response.quick_replies
    for index, choice in enumerate(choices, 1):
        group = "추천" if choice.kind == "SUGGESTED_QUESTION" else "빠른 선택"
        lines.append(f"{index}. [{group}] {choice.label}")
    if response.choice_counts.get('hasMore'):
        lines.append("허용 후보 일부만 표시합니다. 추가 보기·검색 UI는 향후 연동 대상입니다.")
    lines.append(f"공통 확인 예산: {response.clarification_budget_used}/{response.max_clarifications} · 실제 ERP 조회 없음")
    return "\n".join(lines)


def main(argv=None, *, input_fn=input, output_fn=print):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--as-of', help='업무 기준일 YYYY-MM-DD; 기본 Asia/Seoul 현재 날짜')
    parser.add_argument('--max-clarifications', type=int, default=3)
    parser.add_argument('--debug', action='store_true', help='구조화된 연구 진단 JSON 출력')
    parser.add_argument('--model', action='store_true', help='검증된 로컬 intent-v1 저장 모델 사용; 재학습 없음')
    parser.add_argument('--demo', action='store_true', help='명시적으로 합성 조직 네 개 사용')
    parser.add_argument('--sequential', action='store_true', help='한 항목씩 질문하는 호환 모드')
    args = parser.parse_args(argv)
    business_date = datetime.strptime(args.as_of, '%Y-%m-%d').date() if args.as_of else datetime.now(timezone(timedelta(hours=9))).date()
    organizations = [Organization('DEMO-01', '기획실'), Organization('DEMO-02', '연구실'),
                     Organization('DEMO-03', '영업부'), Organization('DEMO-04', '생산팀')] if args.demo else []
    model = None
    if args.model:
        from model_store import load_model, ModelError
        try:
            model = load_model()
        except ModelError:
            output_fn('MODEL_ERROR: 승인된 로컬 모델을 불러오지 못했습니다. 모델 파일·해시·의존성을 확인하세요. 질문 처리를 시작하지 않습니다.')
            return 2
    chat = Dialogue(Nlu(business_date=business_date, allowed_orgs=organizations, model=model),
                    max_clarifications=args.max_clarifications, batch_questions=not args.sequential)
    output_fn('연구용 질문 해석 · 실제 ERP 실행 없음 · ' + ('저장 TF-IDF + LinearSVC intent-v1 사용' if args.model else 'TF-IDF 모델 미주입(학습/저장 안 함)'))
    output_fn('조직: 합성 fixture' if args.demo else '허용 조직 목록 미주입; 실제 조직을 확인하지 않음')
    response = chat.view()

    def display(value):
        if args.debug:
            output_fn(json.dumps(asdict(value), ensure_ascii=False,
                                 default=lambda v: format(v, 'f') if isinstance(v, Decimal) else str(v)))
        else:
            output_fn(render_reply(value))

    display(response)
    while True:
        try:
            text = input_fn('사용자 > ')
        except (EOFError, KeyboardInterrupt):
            break
        choices = response.suggested_questions + response.quick_replies
        if text.strip().isdigit():
            number = int(text.strip())
            if not 1 <= number <= len(choices):
                output_fn('표시된 선택 번호 또는 질문을 입력해 주세요.')
                continue
            selected = choices[number - 1]
            response = chat.choose(selected.choiceId, task_id=selected.taskId,
                                   question_id=selected.questionId, state_revision=selected.stateRevision,
                                   candidate_version=selected.candidateVersion)
        else:
            response = chat.reply(text)
        if response.status == 'EXIT':
            break
        display(response)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
