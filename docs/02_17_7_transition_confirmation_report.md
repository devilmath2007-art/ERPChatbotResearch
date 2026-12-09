# 02-17-7 — 질문 전환 후보 안내 및 대화 전환 계약 정리(F03)

기준일: 2026-12-09 (Asia/Seoul). **F03 해결 완료. 기존76 + 신규9 = 85 PASS / 0 FAIL / 0 ERROR / 0 SKIP, 1.318초, 종료0.** 기존 NLU·조직 확정·F04 예산 정책/실제 모델·ERP 연결은 변경하지 않았다.

## 1. 작업 목적 및 시작 기준

대상: C:\PythonStudy\Condamin\ERPChatbotResearch. 02-17-6 완료/76 PASS·0.734초를 기준으로 현재 활성 질문·실제 전환 후보·미확정 입력을 구분하여 안내하는 작업만 승인됐다. 런타임 허용 파일 dialogue.py, 테스트 tests/test_contract.py, 관리 docs/STATUS.md, 신규 이 보고서 하나다. AGENTS/nlu/main/RESEARCH_PLAN/과거 보고서·데이터·모델·실험은 읽기 전용이다.

시작 시 실제 기존 파일 **93개 전체** SHA-256 확보(IDE/cache 포함, 제외 없음). 이전 파일 개수를 그대로 재인용하지 않았다. Python 실행 경로 C:\Users\User\.conda\envs\condamin\python.exe / **3.12.16**, Anaconda Windows AMD64를 실제 확인했다. 환경 설치·변경은 없었다.

## 2. AGENTS.md 및 STATUS.md 적용 결과

연구 AGENTS/STATUS를 먼저 읽고 02-17-1의 상태/전환 불변식, 02-17-5 F03/F04 관찰, 02-17-6 완료/미해결/권고를 대조했다. 기존 STATUS의 02-17-7 미승인은 최신 사용자 명시 승인으로 갱신하고 그 결정을 기록했다.

STATUS에 다음 단위마다 즉시 체크포인트를 저장했다: ①선행 문서·93파일 지문·환경 ②원본 계측·W01 실패 ③최소 전환 계약 확정 ④소스 저장 ⑤신규9 검증 ⑥전체85·CLI5유형 ⑦보존/보고서. 완료·진행·미완료와 첫 재개 동작을 구분했다. AGENTS 자체는 수정하지 않았다.

## 3. F03 수정 전 실제 재현 결과

신규 W01을 먼저 작성해 기존 소스로 실행: **1 FAIL / 0 PASS / 0 ERROR / 0 SKIP**, 0.014초, 종료코드1. 실패 이유는 안내에 “현재 진행 중인 질문: 연구실은?”이 없고 오직 “새로운 질문으로 전환할까요? (응/아니)”만 있었기 때문이다.

원본 합성 fixture는 연구실 ID1/기획실 ID2, candidateVersion=F03-synthetic-v1, 업무 기준일 2026-12-09다. 실제 계측 값:

| 마지막 입력 | 활성 질문 | 실제 후보 원문 | 상태 | qAsked / budget / Task.budget | revision | gate |
| --- | --- | --- | --- | --- | ---: | --- |
| 연구실은? | 연구실은? | 없음 | CLARIFICATION_REQUIRED | 1 / 1 / 1 | 1 | False |
| 기획실은? | 연구실은? | 기획실은? | ASK_SWITCH_CONFIRMATION | 2 / 2 / 2 | 2 | False |
| 월급은? | 연구실은? | 기획실은? | ASK_SWITCH_CONFIRMATION | 3 / 3 / 3 | 3 | False |
| 응 | 기획실은? | 없음 | CLARIFICATION_LIMIT | 0 / 3 / 3 | 4 | False |

기존 활성 task는 첫 3턴 동안 같고, 후보는 2턴 기획실 입력(turn-2)으로 유지됐다. 3턴 월급은?은 pay_basis를 해석할 수 있어도 기존 독립 질문 조건을 충족하지 않아 양 초안에 반영되지 않았다. **실제 후보가 무엇인지 안내하지 않은 것이 결함**이며, 짧은 입력을 월급 후보로 자동 교체하는 것이 이번 해결책은 아니다.

계측된 task/question 및 선택지 소속·버전(합성 실행의 UUID 예시, 고정 기대값 아님):

- 입력 연구실은?: task=8a91010d-857c-43e9-8539-a3248b37ab86, question=831c6cd2-ed89-4be1-8f51-ab20fc0e6d32, stateRevision=1, candidateVersion=F03-synthetic-v1.
  - 인원수: choiceId=e7a9260d-70a5-40a5-ae41-949f6f2bf38e, taskId=8a91010d-857c-43e9-8539-a3248b37ab86, questionId=831c6cd2-ed89-4be1-8f51-ab20fc0e6d32, stateRevision=1, candidateVersion=F03-synthetic-v1, enabled=True.
  - 직원 명단: choiceId=6cd24130-377f-4157-b9c9-832be6edf684, taskId=8a91010d-857c-43e9-8539-a3248b37ab86, questionId=831c6cd2-ed89-4be1-8f51-ab20fc0e6d32, stateRevision=1, candidateVersion=F03-synthetic-v1, enabled=True.
  - 둘 다 (조회 동작): choiceId=29f95cae-c183-4a9f-adf9-a9fbcba54edc, taskId=8a91010d-857c-43e9-8539-a3248b37ab86, questionId=831c6cd2-ed89-4be1-8f51-ab20fc0e6d32, stateRevision=1, candidateVersion=F03-synthetic-v1, enabled=True.
  - 취소: choiceId=4b990eee-f8c6-438c-b0a0-b16ed6a69200, taskId=8a91010d-857c-43e9-8539-a3248b37ab86, questionId=831c6cd2-ed89-4be1-8f51-ab20fc0e6d32, stateRevision=1, candidateVersion=F03-synthetic-v1, enabled=True.

- 입력 기획실은?: task=8a91010d-857c-43e9-8539-a3248b37ab86, question=452533a4-0dcb-42e7-bb40-a77146ff4d85, stateRevision=2, candidateVersion=F03-synthetic-v1.
  - 새 질문으로 전환: choiceId=6f6dcc9c-a9b5-4ffa-a08b-630b2926e184, taskId=8a91010d-857c-43e9-8539-a3248b37ab86, questionId=452533a4-0dcb-42e7-bb40-a77146ff4d85, stateRevision=2, candidateVersion=F03-synthetic-v1, enabled=True.
  - 이전 질문 계속: choiceId=a472d4fa-d0c7-4dcf-81fc-fd54018f64ea, taskId=8a91010d-857c-43e9-8539-a3248b37ab86, questionId=452533a4-0dcb-42e7-bb40-a77146ff4d85, stateRevision=2, candidateVersion=F03-synthetic-v1, enabled=True.
  - 취소: choiceId=fe792a70-d038-43a6-bfdc-f1fbeeb38972, taskId=8a91010d-857c-43e9-8539-a3248b37ab86, questionId=452533a4-0dcb-42e7-bb40-a77146ff4d85, stateRevision=2, candidateVersion=F03-synthetic-v1, enabled=True.

- 입력 월급은?: task=8a91010d-857c-43e9-8539-a3248b37ab86, question=9b1d1a9a-6e18-4fd3-8eb1-d140960554b2, stateRevision=3, candidateVersion=F03-synthetic-v1.
  - 새 질문으로 전환: choiceId=46fda8e8-da6f-43a8-bd42-5b89219ed133, taskId=8a91010d-857c-43e9-8539-a3248b37ab86, questionId=9b1d1a9a-6e18-4fd3-8eb1-d140960554b2, stateRevision=3, candidateVersion=F03-synthetic-v1, enabled=True.
  - 이전 질문 계속: choiceId=e2209821-c6a8-4fbd-8f47-790ec3989268, taskId=8a91010d-857c-43e9-8539-a3248b37ab86, questionId=9b1d1a9a-6e18-4fd3-8eb1-d140960554b2, stateRevision=3, candidateVersion=F03-synthetic-v1, enabled=True.
  - 취소: choiceId=618c63ec-1455-42ee-b7d5-56b427462f64, taskId=8a91010d-857c-43e9-8539-a3248b37ab86, questionId=9b1d1a9a-6e18-4fd3-8eb1-d140960554b2, stateRevision=3, candidateVersion=F03-synthetic-v1, enabled=True.

- 입력 응: task=91dd8a7c-079d-4160-80fd-6cb6cf3d1547, question=None, stateRevision=4, candidateVersion=F03-synthetic-v1.
  - 새로 시작: choiceId=05360162-026e-49fa-89bb-1160f736a9eb, taskId=91dd8a7c-079d-4160-80fd-6cb6cf3d1547, questionId=f17608f2-c3f5-41b8-93de-3b6a3d7c38ec/4, stateRevision=4, candidateVersion=F03-synthetic-v1, enabled=True.

추가 응 입력도 예산을 완화하지 않고 관찰했다. 기획실 후보에 대한 승인 자체는 처리되어 새 task가 만들어지지만, 후보의 operations가 누락되어 네 번째 확인 질문을 요구할 수 없으므로 즉시 CLARIFICATION_LIMIT였다. 새 task의 questions_asked=0 / budget=3, gate=false. 원본 사례를 억지로 ANALYSIS_READY로 만들지 않았다.

## 4. 실제 결함 원인 및 관련 함수

SOURCE REVIEW: _independent는 기존 보수적 독립 질문 기준을 사용하며 월급은?에 대해 false다. SWITCH 분기는 후보를 유지한 채 _ask_switch를 다시 부른다. 이전 _ask_switch의 고정 문구는 활성 질문/실제 후보/미확정 입력을 전혀 식별하지 않는다. 승인 분기는 마지막 입력이 아니라 self.switch_candidate를 사용하므로 사람이 생각하는 대상과 실제 대상이 어긋날 수 있었다.

주요 읽기 소스: dialogue.py의 _independent/_ask_switch/_process/_start/choose, Reply/PendingQuestion/Choice, nlu.py의 analyze/슬롯 구조, main.py의 render_reply/main, 기존 테스트. 함수명을 추측하여 바꾸지 않았다.

## 5. 확정된 전환 후보 안내 계약

- 활성 질문은 current.interpretation.text, 보류·승인 대상은 switch_candidate.text라는 **기존 단일 상태**를 참조한다.
- 전환 안내에는 현재 진행 질문, 전환 대기 질문, 동의할 경우 전환할 동일 질문을 표시한다.
- 독립 질문으로 확인되지 않은 입력은 지역 인자로만 안내에 넘겨 미확정/미반영임을 알린다. 기존 active나 candidate에 병합하거나 별도 중복 상태로 저장하지 않는다.
- 명확한 독립 질문은 기존 정책대로 후보를 교체하고 그 교체된 후보로 안내를 생성한다. 새 분류 규칙을 추가하지 않는다.
- 입력별 revision/새 questionId와 기존 Choice 소속·버전·enabled 검사를 유지한다. 정상 흐름에서 후보 교체/재확인 시 이전 선택지는 사용할 수 없다.
- 직접 응/예 승인도 현재 안내한 self.switch_candidate만 사용한다. 승인 가능 여부와 이후 필수조건·한도는 기존 상태 전이가 결정한다.

## 6. 실제 수정 내용과 변경 이유

런타임 변경 함수는 **_ask_switch와 _process 두 개뿐**이다.

- _ask_switch에 선택적 unconfirmed_input 인자를 추가하고 실제 active/candidate로 한국어 안내를 생성했다. 이 인자는 상태 저장이 아니라 이번 Reply에만 쓰는 설명이다.
- SWITCH의 모호한 입력 분기에서 _ask_switch(unconfirmed_input=text)를 호출한다. 명확한 새 후보 교체 분기는 기존 candidate 대입 후 동일 안내 함수를 사용한다.
- Reply/Choice 구조·버튼 label·승인/거절/취소·예산·조직 확정·NLU는 변경하지 않았다. main.py를 수정하지 않아도 SWITCH 메시지가 그대로 출력되는 기존 CLI 계약으로 충분했다.
- 별도 framework/클래스·새 실험 파일/새 Python 모듈을 추가하지 않았다.

## 7. 수정 전후 대화 사례 비교

수정 전 2턴/3턴 안내는 모두 “새로운 질문으로 전환할까요? (응/아니)”였다. 수정 후 3턴 실제 기본 CLI 안내:

> '월급은?' 입력의 의미를 아직 확정하지 못했습니다. 현재 질문이나 전환 후보에 반영하지 않았습니다.
> 현재 진행 중인 질문: 연구실은?
> 전환 대기 질문: 기획실은?
> '기획실은?' 질문으로 전환하시겠습니까? (응/아니)

일반 출력에 task/choice UUID나 버전 진단 정보를 추가하지 않았다. --debug에는 기존 Reply JSON/metadata와 이 안내가 포함된다. 미확정 입력을 “전환 대기 질문”으로 표시하지 않는다.

## 8. 승인·거절·모호한 입력 처리 결과

- W01: 원본 3턴의 활성 초안·후보는 deep equality로 보존, 안내만 정확해졌다.
- W06: 연구실은? → 기획실 현재 인원수 FTE는? → 월급은? → 응/예/현재 승인 버튼. 세 경로 모두 안내된 기획실의 동일 해석 후보로만 전환하고 ANALYSIS_READY다. 세 번째 질문의 답변을 먼저 처리하며 추가 슬롯 질문이 없어 예산3에서 완료한다.
- W09: 금액·기간·계산 기준·누락 조건을 가진 원래 연구실 task에서 다른 후보를 거절하면 원 task/전체 interpretation이 그대로 복원된다. 예산은3으로 유지한다.
- W10/W11: 새 명확한 영업부 질문으로 후보가 교체되면 안내도 교체된다. 이전 승인 choiceId, 다른 소속/질문/상태·후보 버전/disabled/다른 Dialogue는 거절하며 스냅샷을 바꾸지 않는다.
- 승인/거절은 ERP 실행이 아니다. 모든 연구 게이트는 false다.

## 9. 기존 task 및 조회 조건 보존 결과

W01/W06은 미확정 월급 입력 전후 active/candidate 전체를 비교하여 조직/동작/날짜/기간/금액·필터에 유입이 없음을 검증했다. 새 task로 원래 연구실 조건이 유입되지 않고 원 task는 기존 정책대로 보존된다. W09는 기간과 금액이 있는 원 초안을 비교했다. F01/F02 관련 V10개 전체가 통과했고 조직 확정 함수 지문도 불변이다.

## 10. 기존 확인 예산 및 종료 정책 보존 결과

_question/_limit/_start/_independent/choose 및 예산 property·조직 확정 함수는 작업 전후 함수 SHA가 동일하다. _process의 변경은 모호한 입력을 안내 생성에 전달하는 SWITCH 분기에 국한된다. 기존 R29와 S04 기대값을 변경하지 않았다.

W14에서 마지막 응은 미완료 후보에 대한 새 task를 만들고 즉시 한도 종료(0/3), 아니/모르겠어요는 원 task를 한도 종료(3/3)한다. 네 번째 확인 질문은 없다. W15에서 취소·빈 task 새로 시작과, 한도 종료 후 새 독립 질문이 새 ID·예산1로 시작하는 기존 계약을 검증했다. F04의 두 예산 표현 차이는 해결한 것이 아니라 그대로 보존했다.

## 11. 기존 및 신규 테스트 결과

실제 환경: C:\Users\User\.conda\envs\condamin\python.exe, Python 3.12.16. 명령:

    $env:PYTHONIOENCODING='utf-8'
    $env:PYTHONDONTWRITEBYTECODE='1'
    & 'C:\Users\User\.conda\envs\condamin\python.exe' -B -m unittest discover -s tests -p test_contract.py -v

| 구분 | PASS | FAIL | ERROR | SKIP |
| --- | ---: | ---: | ---: | ---: |
| 기존 R/S/T/V | 76 | 0 | 0 | 0 |
| 신규 TransitionConfirmationTests | 9 | 0 | 0 | 0 |
| 합계 | 85 | 0 | 0 | 0 |

최종 실제 출력: Ran 85 tests in **1.318s**, OK, 종료코드0. 신규9개의 앞선 검증은 0.352초, 종료0이었다. 기존 76개 테스트 함수의 소스 SHA는 모두 동일해 삭제/기대값 완화가 없다. subTest/assert를 별도 개수로 세지 않았다. 수정 전에는 W01만 실행했고 수정 후 전체 검증은 한 번 수행했다.

신규 테스트(실제 함수 이름):
- test_W01_original_ambiguity_message_matches_candidate (현재 1202행): PASS
- test_W06_text_and_button_approve_the_displayed_candidate (현재 1234행): PASS
- test_W09_rejection_preserves_all_original_conditions (현재 1255행): PASS
- test_W10_replacement_message_and_old_approval_rejected (현재 1271행): PASS
- test_W11_switch_choices_require_owner_question_versions_and_enabled (현재 1295행): PASS
- test_W13_replay_does_not_repeat_confirmation_or_transition (현재 1317행): PASS
- test_W14_original_last_answer_and_limit_policy_preserved (현재 1339행): PASS
- test_W15_cancel_restart_and_closed_task_new_question (현재 1362행): PASS
- test_W03_existing_cli_human_and_debug_display_actual_candidate (현재 1385행): PASS

## 12. W01~W16 검증 근거

| 요구사항 | 근거 |
| --- | --- |
| W01 | 신규 W01: 수정 전 실제 FAIL → 수정 후 PASS |
| W02 | W01/W06: current vs candidate 별도 비교·안내 |
| W03 | W01/W03/W10: 실제 후보 원문과 안내, 일반/디버그 CLI |
| W04 | W01: 월급 입력 후 후보 deep equality 유지 |
| W05 | W01/W06: active/candidate 해석에 미확정 입력 유입 없음 |
| W06 | W06 응/예 직접 승인 |
| W07 | W06 현재 승인 버튼 |
| W08 | W06 세 경로의 의미상 결과 비교 |
| W09 | W09 + 기존 R11/S03: 거절 복원·조건 보존 |
| W10 | W10 + 기존 S01/S02: 명확한 새 후보 교체 |
| W11 | W11: task/question/revision/candidateVersion/enabled/인스턴스 검사 |
| W12 | W10: 후보 교체 뒤 이전 승인 choice 거절 |
| W13 | W13 + 기존 S20: 재전송·재표시 중복 전환/예산 없음 |
| W14 | W06/W14 + 기존 R25/R29/S04/S05: 마지막 응답·한도·계승 정책 |
| W15 | W15 + 기존 T01~T06/S06: 취소/새로 시작/한도 후 독립 질문 |
| W16 | 신규 상태 테스트의 gate=false 및 CLI debug assert, 기존 R31~R34/S24 |

## 13. 실제 CLI 출력 및 확인 결과

기존 main.py를 수정하지 않고 condamin Python -B main.py --demo --as-of 2026-12-09로 5유형을 각각 일반/--debug 모드에서 실행했다(총10회). stdin으로 질문과 exit를 전달했다. 전부 종료코드0이고 내부 디버그 상태/표시한 한국어가 일치했다.

| 유형/입력 | 실제 최종 결과 |
| --- | --- |
| 연구실→기획실→월급 | ASK_SWITCH_CONFIRMATION, active=연구실, 실제 후보=기획실로 안내, 예산3 |
| 연구실→기획실 현재 인원수 FTE→월급→응 | ANALYSIS_READY, 안내한 기획실 후보만 새 task로 전환, 예산3 |
| 연구실→기획실→아니 | RESUME_PREVIOUS, 원 연구실 task, 예산3 |
| 원본3턴→모르겠어요 | CLARIFICATION_LIMIT, pending 없음, 예산3 |
| 한도 종료→영업부 인원은? | 새 task, CLARIFICATION_REQUIRED, 예산1, 이전 급여/연구실 조건 없음 |

기존 render_reply는 SLOTS 상태에서 확인할 항목/조직을 표시하므로 거절 후 일반 출력은 복원된 연구실과 누락 동작을 보여주고, 디버그는 RESUME_PREVIOUS를 확인했다. SWITCH 안내는 message가 그대로 표시돼 main 수정이 필요 없었다.

## 14. 변경 파일 목록

수정:
- C:\PythonStudy\Condamin\ERPChatbotResearch\dialogue.py — F03 안내/미확정 입력 설명.
- C:\PythonStudy\Condamin\ERPChatbotResearch\tests\test_contract.py — 기존76 유지, 신규9 추가.
- C:\PythonStudy\Condamin\ERPChatbotResearch\docs\STATUS.md — 승인·7개 작업 단위 체크포인트·최종 상태/재개 지점.

신규:
- C:\PythonStudy\Condamin\ERPChatbotResearch\docs\02_17_7_transition_confirmation_report.md — 지정 상세 보고서.

## 15. 기존 파일 해시 보존 결과

작업 전후 실제 목록/해시 및 함수 지문 비교: 기준93개 중 허용된 dialogue.py/tests/STATUS 3개만 변경, 나머지90개 동일, 삭제0. 신규는 지정 보고서 하나만 허용한다. IDE/cache도 포함하여 제외 범위 없음. AGENTS/nlu/main/RESEARCH_PLAN/과거 보고서/모든 기존 CSV·동결 원본·73/100 및86/100 시험 기록은 보존했다.

기존86/100은 별도 독립 의도 분류 기록이며 이번85개 계약 테스트나 통합 챗봇 정확도가 아니다. testing.csv는 SHA 확인 외 재평가·오답 탐색·튜닝에 사용하지 않았다.

## 16. 실제 검증과 모의 검증의 구분

PASS: Python 실제 상태 전이·선택지/예산/캐시·CLI subprocess 실행·SHA/함수 비교. SOURCE REVIEW: 안내와 승인 분기가 같은 switch_candidate를 참조하는 코드 확인. 합성/모의: 조직 fixture와 가짜 분류기·ExecutionGate/invalidate hook. 실제 Java 인증/권한·감사·업무 실행을 통과한 것이 아니다.

## 17. F04 및 기타 미해결 사항

F04는 미해결로 유지한다. task questions_asked와 전환 episode의 budget_used 계승 차이를 변경하지 않았다. M01 실제 분류 모델/artifact 미연결, I01 ERP 운영 계약/registry/도구·인가·감사 연결 미착수, U02 버전 운영 계약·F03 범위 밖 U01 개선은 보류한다. F01/F02는 해결 상태로 보존했다.

## 18. 실제 ERP 연동 및 보안 미검증 사항

실제 ERP 인증·세션 소유권·행/필드/기간·권한 회수·감사·업무 실행은 **NOT TESTED**. ERPModuleV2/V1·Oracle·실계정/권한·서버·배포·외부 API·학습 모델에는 접근/변경/연결하지 않았다. 연구 gate=false 유지. Java/FastAPI/React 운영 연결과 commit/push도 수행하지 않았다.

## 19. 다음 단계 최소 권장 작업 하나

**F04 확인 예산 계약의 조사·설계 정리**를 별도 승인 후 권고한다. 기존 R29/S04 및 이번 W14의 실제 계승/종료 동작을 근거로 task 질문 수와 episode 예산의 의미·표시·불변식을 문서로 먼저 합의하는 최소 범위다. 임의로 예산 초기화/상한을 바꾸거나 모델/ERP 연결을 함께 시작하지 않는다. 후속 단계 번호/구현 범위는 아직 승인되지 않았다.

## 20. 최종 체크포인트 및 정확한 재개 지점

1~6단위는 실제 완료/저장됐고 이 보고서와 최종 STATUS에 7단위 보존/보고 결과를 반영한다. 코드 검증85 PASS 및 CLI5유형을 다시 반복할 필요는 없다(소스/입력 지문이 같을 때). 중단 후 첫 동작은 AGENTS→STATUS→이 보고서와 실제 파일 지문 대조다.

최종 재개 지점: **현재 승인된 02-17-7에는 남은 구현 없음. 후속 F04 조사·설계 범위의 명시적 사용자 승인 여부 확인.** 02-17-8/모델/ERP10-2를 자동 시작하지 않는다. 저장/검증 완료, Git commit/push 미수행.
