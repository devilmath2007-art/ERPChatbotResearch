# 02-17-8 — F04 질문 확인 예산 계약

기준일: 2026-12-10 (Asia/Seoul). F04 완료. 기준 commit: 9801c7e7fd88b40d4b64ef10df492efadc95099e.

## 1. 목적·승인

최신 사용자 지시에 따라 F04 검증·필요한 최소 수정·commit/push만 승인됐다. STATUS의 과거 F04 미승인 문구는 이번 승인으로 대체한다. M01·I01·UI·Oracle·ERP 변경은 제외한다. 시작 작업트리는 깨끗했고 원격 main은 기준 commit과 일치했다. 관련 근거는 02-17-1 설계 5~6항, 02-17-5 F04, 02-17-7 예산 보존 부분 및 실제 R29/S04/T/W 테스트로 한정했다.

## 2. 확정 계약

- 상한은 기존 설정 `max_clarifications`, 기본 3이다. 같은 확인 과정(episode)의 슬롯·조직·충돌·전환 확인 및 불명확 답변 재질문은 발행할 때마다 공통 예산 1을 쓴다. 단순 표시·빈 입력·같은 turn 재전송은 추가 소비하지 않는다.
- `Task.questions_asked`/`Reply.questions_asked`는 해당 task가 발행한 질문 수다. `Task.budget_used`는 활성 task가 보유하는 episode 누적 사용량이고 `Reply.clarification_budget_used`가 이를 표시한다. CLI도 공통 예산을 표시한다. 두 수는 전환 승인 후 달라도 정상이다.
- pending 중 `_independent`가 판정한 별도 조직/범위/독립 필터 요청은 후보로 분리한다. 후보 교체도 예산을 소비한다. 승인하면 새 task ID와 task 질문 수 0에서 시작하지만 누적 예산은 계승한다. 이어서 질문을 발행하면 task 수와 누적량이 각각 1 증가한다. 전환 자체로 한도를 초기화하지 않는다.
- 거절(`아니`/이전 질문 계속)은 원 task의 조직·조회 조건을 보존한다. 복원 후 새 확인 질문을 발행하면 1을 소비하고 사용량을 되돌리지 않는다. `취소`는 후보와 pending을 제거해 task를 종료한다.
- 마지막 허용 질문의 답변을 먼저 반영한다. 충분하면 ANALYSIS_READY, 부족하면 추가 질문 없이 CLARIFICATION_LIMIT/LIMIT_REACHED다. 승인 자체를 한도 때문에 무조건 차단하지 않는다.
- 전환 승인 후 과거 질문 문장을 다시 제시해도 pending 중이면 새 전환 후보이며 같은 episode 예산이다. 보존된 SUSPENDED task를 자동 재활성화하거나 예산을 복원하는 API는 없다. 보존 draft는 최대 2개다. 거절로 돌아오는 경우만 원 task를 그대로 유지한다.
- pending 없는 완료/취소/차단 후 새 요청, 명시적 새로 시작은 기존 구현대로 새 task/새 episode다. 한도 종료 후에는 operations와 조직/필터/회사 범위를 갖춘 명시적 요청 또는 지원 밖 요청만 새 task로 처리하고, FTE·응 등 단편 답변은 이전 초안에 병합하지 않는다. 새로 시작은 조건을 모두 버린다. 명시적 새 요청은 원문이 같아도 새 task로 취급하며 세션 전체 평생 한도는 두지 않는다. 이 경계는 기존 T01~T05 정책이며 새 정책을 추가하지 않았다.
- 오래된 choice/task/question/revision/candidate version 및 지난 turn 재사용은 기존 STALE_CHOICE/STALE_TURN 계약으로 거절한다. 새 turn의 revision 없는 자유 입력은 현재 입력이며 과거 응답 여부를 추정하지 않는다. Java 운영 신원·세션 검증을 대신하지 않는다.

## 3. 변경·결함

동작 결함은 확인되지 않았다. F04는 task 단위 표현과 episode 누적 예산의 의미 불일치를 정리해 해결했다. 로직·상한·기존 기대값은 변경하지 않았다.

변경 절대경로:
- C:/PythonStudy/Condamin/ERPChatbotResearch/dialogue.py: 두 카운터와 계승 의미 주석 보완.
- C:/PythonStudy/Condamin/ERPChatbotResearch/tests/test_contract.py: X01 반복 승인/이전 질문 재등장, X02 반복 거절/조건 보존, X03 오래된 응답/선택지 거절 3개 추가.
- C:/PythonStudy/Condamin/ERPChatbotResearch/docs/02_17_8_question_budget_report.md: 이 계약·검증 근거.
- C:/PythonStudy/Condamin/ERPChatbotResearch/docs/STATUS.md: 승인·완료·다음 시작점 갱신.

## 4. 검증

Python: C:/Users/User/.conda/envs/condamin/python.exe, -B 사용.
- F04 기존 선택 실행: unittest discover -s tests -p test_contract.py -k budget -q → 3 PASS / 0 FAIL / 0 ERROR / 0 SKIP, 0.021초.
- 신규 경계 실행: 같은 명령 -k BudgetContractTests -q → 3 PASS / 0 FAIL / 0 ERROR / 0 SKIP, 0.025초.
- 전체 연구 회귀: unittest discover -s tests -p test_contract.py -q → 기존 85 + 신규 3 = 88 PASS / 0 FAIL / 0 ERROR / 0 SKIP, 2.046초. 기존 F01~F03, 정상/소진/최종 답변/전환 승인·거절·취소/새 task/조직·조회조건/재전송·재표시 검증 포함.
- 합성 조직·모의 분류기·연구 상태 계약 검증이며 ERP 보안/운영 통합 검증이 아니다. gate=false 유지. 모델 학습/평가·연결, ERP/Oracle 실행은 NOT TESTED(범위 제외).
- 소스 변경은 주석뿐. 기존 CRLF를 보존하고 diff 검사는 cr-at-eol을 일회성 적용한다(설정 변경 없음). 원본·학습/시험자료 변경 없음. 변경 4개 diff/합성 출처 검토 PASS, 비밀정보 패턴 검출 0. dialogue.py 실행 AST가 기준 commit과 동일함을 확인(PASS). 승인된 4개만 명시 stage한다.

## 5. 보존·다음 시작점

파일 저장·검증 완료. 이 보고서를 포함한 단일 commit/push 대상으로 준비했다. 최종 전송 SHA/원격 일치는 실제 Git 이력과 완료 보고로 확인하며 SHA 기록용 반복 commit은 하지 않는다. 다음 작업은 별도 승인된 M01 범위/선행조건 확인이다. M01·I01 자동 착수하지 않는다. 실제 모델·ERP 미연결, U01 잔여/U02 보류는 그대로다.
