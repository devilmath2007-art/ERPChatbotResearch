# ERP 챗봇 연구 02-17-1 — 실무 기준 구조 점검 및 통합 설계

조사일: 2026-12-08, Asia/Seoul. **조사·분석·설계 전용**이며 제품/연구 기능을 구현하지 않았다. 이 보고서 하나만 새로 작성한다. 아래의 **확인**은 파일·AST·해시·기존 결과 기록을 읽어 확인했다는 뜻이고, **제안**은 다음 승인 단계에서 구현/검증할 계약이다. 프로그램을 import/runpy/실행하거나 모델을 학습·평가하지 않았다.

결론: 독립 시험을 통과한 분류 원본을 동결 보존하고, 기존 질문 해석 함수와 대화 로직의 재사용 가능한 부분을 **명시적 입력/출력의 해석부 + 하나의 제한된 대화 상태 전이 + 얇은 콘솔 진입점**으로 추출하는 것이 최소 통합안이다. 질문마다 새 실행 파일/정규표현식을 추가하는 방식은 중단한다. 운영 세션·대화 소유권·최신 권한·업무 실행은 ERP의 Java가 소유하며 Python의 해석 완료는 실행 허가가 아니다.

## 1. 실제 조사한 파일과 기준 버전

### 1.1 조사 범위와 파일명 차이

- 연구 루트: `C:\PythonStudy\Condamin\ERPChatbotResearch`. Git 저장소가 아니므로 연구 커밋 번호는 없다. 파일별 SHA-256과 행 번호를 기준으로 한다. 지정된 8개 파일은 **이름까지 모두 존재**하며 대체 파일을 추측하지 않았다.
- 연구 루트/상위 경로 및 하위에서 추가 AGENTS.md는 발견되지 않았다. ERP의 AGENTS.md와 최신 STATUS/PROJECT_CONTEXT, 요청된 챗봇 설계 5개를 읽었다. ERP의 문서 갱신/단계 구현 규칙은 이번 사용자의 **ERP 변경 금지·보고서 한 파일** 지시에 따라 실행하지 않는다.
- 연구 프로젝트의 `main.py`, `docs/RESEARCH_PLAN.md`는 각각 **0바이트**다. `models/`, `results/`에는 파일이 없다. 저장된 학습 모델/pickle/joblib 또는 대화 실험 결과 파일은 확인되지 않았다. **분류기 정의 소스가 존재한다는 사실과 저장된 학습 모델이 있다는 주장을 구분한다.**
- 최초 스냅샷은 IDE 전용 `.idea`와 `__pycache__`를 제외한 기존 파일 79개, 373,989바이트다. 이 범위의 기존 파일은 종료 시 해시/파일 목록으로 보존 여부를 확인한다. IDE 파일 전체의 불변 검증을 주장하지 않는다.

| 근거 ID | 실제 파일 | 읽은 기능/위치 |
| --- | --- | --- |
|F1|[02_15_3_entity_operation.py](../experiments/02_15_3_entity_operation.py)|348행. Pipeline 생성 27–35, `detect_objects` 62, `detect_operations` 100, `second_stage` 122, 최상위 validation 평가 201–348|
|F2|[02_15_4_frozen_holdout.py](../experiments/02_15_4_frozen_holdout.py)|123행. 기존 보고서 반환/종료 16–19, SOURCE 실행 52–56, test 예측 58–70, 원문/데이터 hash 86–111, 배타적 보고서 생성 119–120|
|F3|[02_16_2_request_analysis.py](../experiments/02_16_2_request_analysis.py)|220행. SOURCE 재실행 10–14, `extract_org` 37, `extract_money` 42, `extract_pay_basis` 76, `analyze` 85, 샘플/assert 182–204, 입력 루프 208–220|
|F4|[02_16_3_org_resolver.py](../experiments/02_16_3_org_resolver.py)|101행. `SAMPLE_ORGS` 5–10, `resolve_org` 12, assert/샘플 출력 76–101|
|F5|[02_16_4_integrated_request.py](../experiments/02_16_4_integrated_request.py)|214행. runpy 21–33, `integrated` 40, assert 155–180, 입력 루프 202–214|
|F6|[02_16_5_dialogue.py](../experiments/02_16_5_dialogue.py)|385행. `requested_operation` 23, `is_bare_org` 41, `Dialogue` 75,`continue_dialogue` 216, `self_test` 312/호출353, 루프371|
|F7|[02_16_6_multi_turn.py](../experiments/02_16_6_multi_turn.py)|573행. `detect_operation` 25, `detect_tenure` 43, `detect_date` 68, `detect_measure` 118, `Dialogue` 140, `next_missing` 254, `accept` 335, `retry` 389, `complete` 450, `self_test` 487/호출541|
|F8|[02_16_7_conversation_switch.py](../experiments/02_16_7_conversation_switch.py)|308행. `scope_of` 60, `is_independent_question` 76, `SafeDialogue` 106, `expected_answer` 132, `reply` 153, `self_test` 220/호출277|

추가 열람: `02_16_1_local_chat.py` 전체(14행에서 F1 재실행), `02_15_1_local_clarification.py` 전체(42행 학습,49행 margin 산출,94행 탐색 threshold), `02_15_2_two_stage_intent.py`는 함수/진입 구조를 AST와 참조 검색으로만 확인했다. 03/04/05/06 분류 실험 파일은 0바이트로, 구현된 LR/RF 비교 결과로 간주하지 않는다. `data/gemini_research/smoke_test_results.json`은 존재하지만 이번 02-15/16 대화 정확성의 검증 근거로 사용하지 않았다.

### 1.2 데이터·사전·기존 시험 근거

| 파일/묶음 | 확인 내용 | 이번 사용 범위 |
| --- | --- | --- |
|`training.csv`|300행, question/intent, 10개 intent|형식·건수/라벨 확인. 학습하지 않음|
|`validation.csv`|100행, 같은 10개 intent|형식·건수/라벨 확인. 예측·튜닝하지 않음|
|`testing.csv`|100행, 같은 10개 intent|해시·형식·건수/라벨 메타데이터만 확인. 질문별 출력/오답 탐색·튜닝·반복 평가 없음|
|`intents.csv`|10행, intent/description|기존 closed-set 의도 정의 확인|
|`out_of_scope.csv`|50행, OUT_OF_SCOPE|데이터 존재/형식 확인. F3~F8 실행 경로가 이 CSV를 읽는 참조는 없음|
|`final_holdout_02_15_4.txt`|73/100→86/100, Macro F1 .7030→.8565, 개선13/손상0의 **기존 저장 기록**|읽기/출처 hash 확인만. 새로운 시험 결과가 아님|
|`data/lexicon/` 19 CSV|business_glossary 29, expression_aliases 14, term_variants 4, unified_concepts_draft 47, unified_field_links_draft 65, EMP3 inventory/field_roles 각각240행 등|헤더/건수·관련 승인 상태 확인. F3~F8에서 해당 사전을 로드하지 않음|

`expression_aliases.csv` 14행과 `term_variants.csv` 4행은 CANDIDATE, `unified_concepts_draft.csv` 47행은 DRAFT/approved=NO다. `legacy_emp3_mapping.csv` 15행은 approved=NO이며 CANDIDATE 10/NO_DIRECT_MATCH 5다. 따라서 이 사전을 승인된 운영 용어·ERP 신원 매핑으로 바로 사용해서는 안 된다. 관련 `approved/review_status`를 보존하여 필요한 정의부터 검토·참조한다.

**86%의 범위**: F1의 문자 TF-IDF(2~4gram)+LinearSVC(random_state=42)와 `second_stage`를 이용한 100개 독립 질문의 의도 분류 기록이다. 슬롯 추출/오타/다중 턴/권한/실제 ERP 실행 정확도 86%가 아니다. 현재 F1과 testing 해시가 결과 기록의 SHA-256과 일치한다. 보고서에는 예측 벡터·당시 전체 라이브러리 버전이 없어 이 조사만으로 당시 실행 환경까지 재현 검증했다고 할 수 없다.

### 1.3 연구 파일의 SHA-256 기준

| 파일 | SHA-256 |
| --- | --- |
| `experiments/02_15_3_entity_operation.py` | `b65b1dd00925ac88d1c581e25bc854ea7bb98310809e760ee187074f3309bee3` |
| `experiments/02_15_4_frozen_holdout.py` | `052788329651e236b53e3e7a5fc5061eb3c303e60eba88e50e1392c9300bc45a` |
| `experiments/02_16_2_request_analysis.py` | `1abe9e5706a0106c4f387a78c9e68c70267ff030652fb6b59940eac711125ddf` |
| `experiments/02_16_3_org_resolver.py` | `8dc9205052c53c0f1b679fa256d5c7e64e06b1c000f81b117d480a49ae0f06a7` |
| `experiments/02_16_4_integrated_request.py` | `3a0d0a9682844a908210d4350693b84eb0b9d2cf1c73e819c32dd5cadd56f52f` |
| `experiments/02_16_5_dialogue.py` | `1c5d9335cc8fcdee1cd9e2f44294e82658fa2ddc53474ccee6ca3ef7f9dc8095` |
| `experiments/02_16_6_multi_turn.py` | `a68c1ca683602eb5944eb97c81b201c2607d587a8cfad86229be74ebee1c0462` |
| `experiments/02_16_7_conversation_switch.py` | `5c6300e439063e0cb9e1b92f7eed6e15067e7905f2aa678946f07d4e9732ae30` |
| `data/training.csv` | `6c98b3ffcc043ddf0c683b128156e70e4b0aabac438c5b31c022e01a7dc2dc40` |
| `data/validation.csv` | `1e96b55ac196894fee167cfd7c30a639ee69a617afb9caee3136ab809c649eb2` |
| `data/testing.csv` | `f2d093cf38008aac5489b367dfb1d7296dc04ed1ca079ebcb7d0882df7eabd65` |
| `data/final_holdout_02_15_4.txt` | `f445ed4d7da9cf77d7b79c3196787b8fc037d2b33ba13e26675b0267f644ce10` |

ERP 기준은 `C:\ERPModuleV2`의 main **`2a5b9ca192be8cf1a3b86f923610086834f2be36`**이며 조사 시작 작업 트리는 clean이었다. 요구된 [ARCHITECTURE](C:/ERPModuleV2/docs/chatbot/ARCHITECTURE.md), [SECURITY_DESIGN](C:/ERPModuleV2/docs/chatbot/SECURITY_DESIGN.md), [TOOL_CONTRACT_DESIGN](C:/ERPModuleV2/docs/chatbot/TOOL_CONTRACT_DESIGN.md), [NLU_ADAPTER_DESIGN](C:/ERPModuleV2/docs/chatbot/NLU_ADAPTER_DESIGN.md), [RESEARCH_INTEGRATION_PLAN](C:/ERPModuleV2/docs/chatbot/RESEARCH_INTEGRATION_PLAN.md)을 실제 열람했다. 연구 미열람이라고 적힌 10-1 문서는 **그 당시의 작업 이력**이며 이번 읽기 전용 조사와 모순이 아니다. 해당 ERP 문서는 수정하지 않는다.

## 2. 현재 코드의 호출·의존성 구조

### 2.1 실제 실행 파일 재사용 경로

```text
F8 conversation_switch
 └─runpy F7 multi_turn                 [Dialogue + 검증8시나리오 + CLI]
    └─runpy F5 integrated_request      [통합 assert + CLI]
       ├─runpy F1 entity_operation     [fit 1 + validation 평가/출력]
       ├─runpy F3 request_analysis     [샘플 assert + CLI]
       │  └─runpy F1 entity_operation [fit 2 + validation 평가/출력]
       └─runpy F4 org_resolver         [샘플 assert/출력]
 F8 자체 검증10시나리오 + CLI

F6 dialogue ─runpy→ F5                  [F7을 거치지 않는 병렬 대화 구현]
F2 frozen_holdout ─runpy→ F1            [단,기존 보고서 존재 시 즉시 출력·종료]
02_16_1_local_chat ─runpy→ F1
```

이 경로는 **정적 코드 분석 결과**다. F8/F7 진입 한 번에 F1의 `model.fit`가 일반 경로상 두 번 호출될 수 있다. F5의 `model = stage['model']`(35행)는 `integrated()`에서 사용되지 않고, 실제 분류는 F3의 `analyze()`가 보유한 두 번째 인스턴스를 사용한다. 동일 학습 입력·정의이더라도 객체가 공유되는 구조는 아니다.

F5/F6/F7/F8은 `redirect_stdout`와 `patch('builtins.input', return_value='exit')`로 실행 프로그램을 감싼다. **출력/입력만 억제할 뿐 fit·assert·self_test 실행을 막지 않는다.** 패치는 테스트 격리나 명시적 의존성 주입의 대체물이 아니다. 이 상태에서 서버 import하면 학습·샘플 평가·콘솔 루프가 import 부수효과가 된다. F2는 기존 보고서가 있으면 import/runpy만으로 `SystemExit(0)`을 발생시킨다.

지정된 8개 파일 모두 `if __name__ == '__main__':` 가드가 없다. AST상 각 파일의 직접 runpy 호출 위치는 F1=0/F2=1/F3=1/F4=0/F5=3/F6=1/F7=1/F8=1이며, F6/F7/F8은 최상위 `self_test()` 호출도 각각 갖는다.

### 2.2 재사용 가치가 있는 실제 함수

| 책임 | 재사용 원천 | 추출 시 유지/보완할 경계 |
| --- | --- | --- |
|분류·근거|F1 `detect_objects/detect_operations/second_stage`|동결 원본은 수정하지 않고 의미/의도별 근거를 보존해 추출. 학습·validation 평가와 분리|
|조건 추출|F3 `extract_org/extract_money/extract_pay_basis`|기존 인식 범위를 우선 유지. 금액 float·비교 누락/다중 필터를 공통 typed 계약으로 보완|
|허용 목록 내 조직 확인|F4 `resolve_org(name, allowed_orgs)`|인자로 제한된 목록을 받는 방향 재사용. SAMPLE_ORGS는 fixture 전용,후보 ID·범위 버전/확인 이력 보존|
|기간·근속·집계 단위|F7 `detect_tenure/detect_date/detect_measure`|현재는 제한된 구문. 기준일/시간대를 주입하고 최초 질문과 후속 답변에 같은 해석부 적용|
|슬롯·질문 예산|F7 `next_missing/next_step/accept/retry`|하나의 pending_field와 화면 문장 결합을 구조화된 미확인 슬롯·동시 갱신으로 전환|
|전환/복원|F8 `expected_answer/reply`|기존 질문을 승인 전 덮어쓰지 않는 장점 유지. 독립 질문 판정·무한 전환 재질문/승인 후 삭제 문제 보완|

## 3. 검증된 기능과 미검증 기능

| 구분 | 실제 근거 | 이번 판정 |
| --- | --- | --- |
|기존 독립 의도 시험 86/100|기존 txt 결과·F1/testing hash 일치|**기존 기록 확인 PASS**, 재평가 NOT TESTED|
|금액 비교/급여 주기·가상 조직 확인|F3/F4/F5의 assert가 소스에 존재|코드 구현·검증문 존재 확인. 이번 실행 통과는 주장하지 않음|
|기초 대화/3회 제한|F6 `self_test`에6개, F7에8개 시나리오|구현/시나리오 존재 확인. 저장 실행 로그 없음,이번 실행 NOT TESTED|
|대화 전환/거절 복원|F8 `self_test`에10개 시나리오|일부 경로 명시됨. 전체 상태 불변/동시성/보안 검증 증거는 없음|
|다중 슬롯 동시 답변/둘 다|F7 `accept`는 pending_field 하나만 갱신,단일값 operation/measure|완성된 공통 기능 없음|
|확인 횟수 제한의 일관성|F7 max_questions 인자 존재, F8은3 고정·전환 질문 별도|부분 구현|
|의도·엔티티 사전 통합|사전 CSV는 있으나 최신 경로에서 로드하지 않음|통합 미구현|
|실제 조직/회사/급여/과거 시점·권한 확인|가상 조직4개 외 실제 연결 없음|NOT TESTED / 연결 미구현|
|Java 세션·대화 소유권·도구 등록·업무 실행|ERP에 기존 Service/권한은 있지만 챗봇은10-1 설계 상태|연구 코드에 미연결,19개는 도구 **후보**|

`print('PASS')`나 소스에 존재하는 assert를 실행 결과로 바꾸지 않는다. OOS 50문항의 일반화 성능·필터 정밀도·상대 날짜·대화 정확도를 기존 의도 시험 정확도에 합산하지 않는다.

## 4. 중복 코드·구조적 결함 목록

### 4.1 우선 수정해야 할 구조

| 우선순위 | 확인한 문제/함수 근거 | 영향과 최소 개선 방향(제안) |
| --- | --- | --- |
|P0|F3:10–14,F5:21–38,F7/F8:16–24의 runpy 실행 연결|재사용을 위해 학습/시험/CLI까지 재실행. 원본 보존 후 필요한 함수만 import 가능한 공통부로 추출|
|P0|8파일 모두 main 가드 없음,F1:35 fit/F6·7·8 최상위 self_test|라이브러리 import가 실행 진입. 모델 인스턴스 주입/학습과 추론 분리,CLI/검증은 명시적 진입만|
|P0|F7 `complete()`는 누락 정보가 있어도 ANALYSIS_COMPLETE 가능|해석 상태와 데이터·권한·도구 실행 gate를 별도 필드로 분리. 금액 비교/주기·범위/기준일 등 명시적 필수조건 검사|
|P1|F1 `detect_operations`,F6 `requested_operation`,F7 `detect_operation`의 서로 다른 LIST/COUNT 규칙|같은 문장 결과가 진입점에 따라 다름. 기존 규칙을 한 의미별 정의에서 재사용하고 source evidence 보존|
|P1|F3 `ORG_PATTERN`/F8 `ORG_NAME`,F3 금액/F8 `PAY_AMOUNT`,F7 OOS/주소/F8 `scope_of`|추출·업무 범위·새 질문 판정이 다른 단서 집합. 질문별 패치 대신 같은 해석 후보를 상태 정책에서 사용|
|P1|F7:244–245 최초 as_of/measure를 항상 None, `accept`는 한 field만 처리|질문/답변 안에 여러 정보가 있어도 버리고 다시 질문. 매 턴 공통 해석 후 여러 슬롯의 허용 변경을 병합|
|P1|F7 `detect_operation` COUNT 우선/F7 `detect_measure` FTE 우선|복수 요청/선택을 하나로 축소. operation/measure를 목록과 선택지 ID로 표현|
|P1|F7 `next_missing`/`accept`에 money.operator/pay_basis 확인 단계 없음|금액은 있지만 '=' 미인식·월/연 미확정이어도 종료 가능. 도구별 필요 슬롯과 보류 사유를 공통 계약으로 처리|
|P1|F8:191–195 전환 확인의 불명확 답변에 횟수 증가 없음|3회 제한 밖 무한 재질문. 슬롯/확인/전환 재질문을 하나의 단조 증가 예산으로 제한|
|P1|F8:108에서 Dialogue(max_questions=3) 고정,F7:396 '세 번' 고정 문구|설정 가능성의 일부가 wrapper/문구에서 사라짐. 설정 한 곳/상태의 실제 횟수로 표시|
|P1|F8:171–175 승인 시 기존 core.reset 후 새 질문 처리|거절 전까지 보존은 구현되어 있으나 전환 승인 후 이전 대화 이력은 사라짐. 완료/중단 task draft 보존과 active 분리|
|P1|F7 `detect_date`의 date.today()/문자열 완전 일치|시점·시간대/재현성을 외부에서 고정할 수 없음. business date 주입,원문 날짜 표현과 정규화값 함께 저장|
|P1|F3 `extract_money` float/첫 숫자만 search/뒤쪽 비교만 검색|큰 수/소수 정밀도와 복수·앞쪽 비교 조건 손실 가능. 기존 단위 표 재사용+정확한 Decimal/비교 AST. 86% 원본은 수정 금지|
|P1|F4 exact/fuzzy가 잘 되어도 F3/F8의 접미사 추출 실패 시 도달 불가|단순히 fuzzy 정규식만 추가해서 해결되지 않음. 허용 사전 기반 entity 후보·모호성/미등록 처리의 앞뒤 계약 통합|
|P2|F5:174–180 미등록 조직 assert가 INTENT_CANDIDATE/NOT_FOUND/DEMO_MATCH_ONLY 모두 허용|잘못된 무조건 통과를 발견하기 어려운 느슨한 oracle. 문장/fixture별 정확한 상태·후보/잔류 조건을 고정|
|P2|F8 전환 자체 테스트는 상태/일부 문자열 중심|모든 확인 슬롯/대화 ID·turn·예산/후보의 완전 복원/권한 회수를 보장하지 않음. 상태 단위 회귀로 보강|

마지막에 새 규칙을 추가하는 일이 항상 잘못인 것은 아니다. 그러나 규칙은 **금액/비교/시간/조직 등 공통 의미와 사전 검토** 단위로 관리해야 한다. 새 질문 하나를 위한 별도 프로그램·if문/정규식·학습 데이터 추가를 기본 해결책으로 삼지 않는다.

### 4.2 대표 11개 실패 사례: 확인한 분기와 공통 원인

다음은 **실행 재현 결과가 아니라 소스 추적**이다. 모델 예측값은 추측하지 않는다. 제안한 기대 동작은 후속 회귀 기준이다. `차단`은 자연어 후보를 보존하면서 업무 실행을 하지 않는 뜻이다.

| 번호/사례 | 현재 소스에서 확인한 경로·한계 | 원인 분류 | 제안하는 공통 기대 결과 |
| --- | --- | --- | --- |
|1 `오늘 날씨는?`|최신 F8 `scope_of`는 NON_ERP→OUT_OF_SCOPE. F7에도 guard가 있으나 F3만 쓰면 먼저10분류 예측. 일반 OOS 평가 결과 없음|업무 범위 판별·진입점 불일치|공통 해석에서 OUT_OF_SCOPE,업무 후보/실행 없음. 단어 blacklist를 전체 OOS 성능으로 보지 않음|
|2 `기획실은?`|F4의 가상 exact 뒤 F7 bare_org→ASK_OPERATION. 동작·시점·인원 기준을 순차로 묻도록 되어 있음|의도 불확실성·대화 슬롯|org text만 명시,operation은 missing. 가상/허용 조직 일치와 실제권한을 분리하고 관련 누락 항목을 한 번에 제시|
|3 `기힉실 인원은?`|F4에 CONFIRM_REQUIRED assert, F7/F8에 오타 확인 시나리오 존재. 한 후보만 yes/no,여러 후보는 REVIEW. 실제 조직 아님|엔티티 확인·대화|허용된 조직 후보만 제시하고 선택 전 canonical ID 확정 금지. 확인은 USER_CONFIRMED일 뿐 AUTHORIZED 아님|
|4 `영업분는?`|F3/F8 접미사 규칙은 실/부/팀 요구. 이 문구는 업무 단서/ORG_NAME과 맞지 않아 F8 UNRECOGNIZED 쪽으로 빠짐. F4 fuzzy 호출 전 누락|엔티티 추출·업무 범위 결합|업무/엔티티 UNKNOWN을 보존. 허용 목록에서 안전한 후보를 만들 수 있으면 확인,없으면 정확한 조직 요청. '영업부' 자동 확정 금지|
|5 `월급이 500만원인 사람은?`|F3 금액=5000000/주기MONTHLY_PAY,operator=None(이상/이하/초과/미만만). F7 LIST 근거가 있어도 비교를 재질문하지 않고 money→REVIEW_REQUIRED로 끝날 수 있음|필터 추출·필수조건·실제 필드 연결|문장에 명시된 동등 의미를 공통 비교 표현으로 EQ 후보/근거에 보존. 의미가 모호하면 확인. 월급의 실제 필드/기간/민감권한·도구 미검증이면 실행 차단|
|6 `월급이 300만원 미만은?`|F7 ASK_OPERATION→답변 뒤 '<3000000'·MONTHLY_PAY 보존,REVIEW_REQUIRED. 금액 기간·범위/실데이터는 미확인|의도 누락·대화·ERP 연결|LT/3000000·monthly를 유지. 동작/분석 기간·대상 등 필요한 것만 질문하고 미지원 월급 연결을 감추지 않음. 임의 SAL×12/÷12 금지|
|7 `10년 이상 근무한 인원은?`|F7 `detect_tenure` >=10/COUNT→ASK_AS_OF,답변 뒤 ANALYSIS_COMPLETE. 근속 정의/현재·과거 재직자·Java 필터 도구는 미연결|날짜·필터·ERP 데이터/도구|tenureYears GTE10과 기준일을 분리. 실제 입사/퇴사·재직 조건·만 근속년수 정의 없으면 차단. 코드상 슬롯 완료를 인원 계산 완료로 보고하지 않음|
|8 `회사 인원은?`|F8 업무 단서 인원→F7 COUNT. org/tenure 없으므로 as_of/measure 질문 없이 complete 가능. 실제 회사 범위는 나타나지 않음|업무 대상·필수조건·데이터 연결|scope COMPANY라는 원문 근거만 저장. 어느 모듈/회사·기준일·재직/중복/HEADCOUNT/FTE가 맞는지 확인. 임의 전체직원 합계 없음|
|9 `본사 주소는?`|F8 본사 업무 후보→F7 주소 guard UNSUPPORTED_INTENT. F3의 위치 guard에는 '주소'가 없어 계층 차이. DEPT.LOC가 본사 우편주소라는 증거 없음|업무 범위와 도구 지원 여부|ERP 관련이지만 현재 지원 도구 없음으로 구분. 날씨와 같은 OOS로 합치거나LOC를본사주소로오답하지않음|
|10 `기획실은?→인원수→작년 말→둘 다`|F7/F8의 의도된 경로는 ASK_OPERATION(1)→ASK_AS_OF(2)→ASK_MEASURE(3). '둘 다'는 detect_measure에 없고 3번째 답변 retry에서 CLARIFICATION_LIMIT/reset|복수 선택·대화 상태·횟수|그 시점에 제시한 HEADCOUNT/FTE의 선택지 ID 둘을 채택. org/COUNT/asOf 유지. 3번째 응답을 먼저 반영 후 누락 여부 판정. 두 수치를 하나로 더하지 않으며 조회는 아직 차단|
|11 `기획실은?→영업부 인원은?→아니`|F8 새 질문을 switch_question에 보관,NO이면 기존 core를 reset하지 않고 RESUME_PREVIOUS. 이 경로 자체는 self_test에 있음. 불명확 전환 응답은 무제한,승인 후 old reset|대화 전환·복원/예산|새 후보 task와 이전 draft를 분리. 거절이면기획실의확인조건/미확인슬롯으로복구. 전환 질문도 한도에 포함하며 예산을 되돌려 무한 반복하지 않음|

요약 원인: (a) intent 하나로 대상/동작/필터·지원 여부까지 대표하려는 계약, (b) 추출 결과가 아닌 pending_field 하나에 묶인 상태 처리, (c) 업무 의미·데이터·도구·권한 확인이 아직 연결되지 않은 점이다. 사례5/7/8/9를 정규식으로 ‘인식 성공’하게 하더라도 실제 ERP 실행 문제가 해결되는 것은 아니다.

## 5. ERPModuleV2 설계와의 일치·충돌 사항

### 5.1 9계층에 연구 역할 배치

| ERP 논리 계층 | 연구 코드의 해당 부분 | 최종 소유/재사용 경계 |
| --- | --- | --- |
|1 UI|각 파일 show/print/input 루프|연구 CLI는 main.py. 운영은 기존 React/테마·B형 공통 도움말|
|2 요청·문맥|F6/F7 Dialogue,F8 SafeDialogue|연구는 단일 콘솔 시뮬레이터. 운영 세션·conversation/turn 소유권·확인횟수는 **Java**|
|3 자연어 처리|F1 분류/근거,F3 조건,F4 허용 후보,F7 날짜/근속/단위|Python은 후보/근거를 반환. 원본 질문/현재일·허용 사전은 인자로 받음|
|4 해석·실행 계획|F5 integrated,F7 next_missing의 일부|Python은 missing/불확실성 제안. Java가 확인된 슬롯/도구 계약으로 계획·필수조건 결정|
|5 도구 등록|연구에는 없음|19개는 설계 후보. 실제 registry/handler 연결은 후속 단계이며 이름만 있다고 실행 불가|
|6 인가|SAMPLE_ORGS는 인가가 아님|기존 Spring Security/LatestPermissionFilter/Emp3Policy,행·필드·기간·민감권한 재사용|
|7 업무 실행/분석|연구에는 없음|Dept/Emp/Emp2Service·Emp3Workspace/Service/Evaluation/Analysis/Insights 재사용. Python에Oracle접속없음|
|8 결과검증/응답|현재 문자열 summary뿐|Java 수치·원천·단위/기간·모델 버전 확인 후 응답. 분류 label/가상 조직을 업무 사실로 말하지 않음|
|9 감사/운영|연구에는 운영 감사 없음|기존 Emp3Audit/안전 상관ID·최소 로그. 질문/급여/평가 원문 무분별 저장 금지|

관련 실제 ERP 코드도 읽었다: `security/SecurityConfig.java:68–90,125–129`, `LatestPermissionFilter.java`, `emp3/Emp3Policy.java:14–31`, `Emp3Audit.java:12–22`, `Emp3Controller.java:14–27`, `Emp3Workspace.java:25–35`, `service/{Dept,Emp,Emp2}Service.java`, `controller/{Dept,Emp}RestController.java`의 조회 DTO/경로, `front/src/api/authState.js`의 revision/취소·SSE 경로와 `emp3/accessState.js`의 상태 비교. Java 파일의 공통 접두사는 `C:\ERPModuleV2\src\main\java\jin\boot\erp\`다.

### 5.2 일치하는 점과 해결해야 할 충돌

- **일치**: 연구가 실제 조회를 하지 않고 후보·REVIEW/가상 표시를 남기는 것, F4가 인자로 받은 allowed_orgs 안에서만 검색하는 것, 승인 전 오타를 자동 치환하지 않는 방향은 유지한다.
- **소유권 충돌 위험**: Python 전역/콘솔 인스턴스를 운영 세션 저장소로 쓰면 기존 Java 소유권·권한epoch와 충돌한다. 연구 Dialogue는 순수 전이/검증의 참조이며 운영의 두 번째 권한·대화 원본이 되어서는 안 된다.
- **기관/범위 충돌**: SAMPLE_ORGS와 `org_confirmed=True`는 DEMO 이름 일치만 뜻한다. Java가 현재 권한·조회기간·dataset으로 최소 허용 조직 목록을 만든 뒤 후보 확인에 사용하고,실행/결과 반환 전 다시 인가해야 한다. 사용자에게 허용 밖 조직명을 제시해 확인받는 것도 금지한다.
- **민감정보**: EmpRestController.Employee에는 sal/comm이 실제 포함되지만 TOOL_CONTRACT의 기본 emp 도구 DTO는 이를 제외하는 **설계**다. 월급 필드·지급주기가 확인된 도구가 이미 존재한다고 오해하지 않는다. EMP3 급여/원가/평가는 별도 capability와 교집합 범위·필수 감사가 필요하며 DEVELOPER 역할만으로 허용되지 않는다.
- **Service 직접 호출**: 레거시 URL의 권한은 SecurityConfig의 private permissionAccess에 있다. 연구에서JavaService를그냥부른다고동일인가가자동적용되는것이아니다. 향후기존정책연결/서버측검사계약을먼저충족한다.
- **과거시점/수치 의미**: Emp3Workspace.chart는 허용 범위의 asOf·재직자 distinct/직접·하위포함 FTE를 제공한다. 이것이 회사 전체 권한이나 근속필터/본사주소 도구를 의미하지 않는다. EMP2 이름 그룹을 EMP/EMP3 실제 직원과 조인하지 않는다.
- **회수/문맥**: Python의 이전 대화 복원도 Java 재인가를 통과해야 한다. 권한 회수/세션 만료/늦은응답에는 금지된문맥·표/그래프를재노출하지않는다. 동일권한/SSE heartbeat로는무관한화면을초기화하지않는기존정책을유지한다.
- **범위 분리**: 연구의 미지원 intent는ERP업무전체미지원과같지않다. ‘본사주소’는ERP관련이나현도구미연결,‘날씨’는ERP외,‘영업분는’는해석미확인으로구분한다. 19후보와10개연구intent는1:1도구목록이아니며CORRELATION라벨이있어도실제검증계산도구를갖춘것은아니다.

이 해결 방향은 10-1 문서와 일치하는 제안이며 ERP 문서를 이번에 갱신하거나 10-2 구현을 승인한 것은 아니다. 임의 SQL·새 인증체계·외부 모델 호출은 필요하지 않다.

## 6. 권장하는 최소 통합 구조

### 6.1 파일 수를 제한한 추출안 — 다음 승인 단계 제안

| 위치(아직 만들지 않음) | 최소 역할/재사용 |
| --- | --- |
|`nlu.py` 1개|F1의 순수 분류/2차 근거 함수와 F3/F4/F7의 해석 함수·정의 추출. 모델/허용조직/기준일을 인자로 받음. 공통 결과형도 이 파일 안에 두어 별도 DTO/정규식 파일을 남발하지 않음|
|`dialogue.py` 1개|F7 상태 전이와 F8 전환/복원 의미를 **하나**의 순수 연구 시뮬레이터로 통합. F6는 중복 운영 경로로 남기지 않음. ERP에서는 Java 상태 소유 모델에 이식/계약 검증할 참조|
|기존 `main.py` 활용|얇은 연구 CLI만. 명시적 main 가드 안에서 의존성 준비·입출력/표시. import 때 fit/파일 쓰기/테스트/입력 실행 없음|
|`tests/test_contract.py` 1개|보고서의 고정 사례/순수 함수·상태 전이·불변식의 parameterized 테스트. 별도 실험CSV/질문별실행파일 없음|

따라서 추가 런타임 모듈은 **2개**, CLI는 기존 파일을 활용하고 테스트는 한 파일로 시작하는 안이다. 지금 이 파일들은 생성하지 않는다. 원본을 한꺼번에 이동/수정하거나 모델·대화 프레임워크를 새로 작성하지 않고,기존 순수 함수의 추출과 중복 호출 경로 제거부터 한다.

**모델 준비의 실제 공백**: 저장된 학습 artifact가 없으므로 ‘기존 모델을 로드한다’는 코드는 현재 쓸 수 없다. 다음 최소 단계에서는 classifier를 주입받는 인터페이스/기존 2차 판단 추출을 우선하고,계약 테스트에는 가짜 분류기/고정 후보를 사용한다. 실제 모델 준비·artifact 포맷/출처·환경 고정은 별도 승인 후 기존 F1 정의·training만으로 명시적 오프라인 절차에서 결정한다. 학습을 import/매 요청에 숨기거나 독립 testing을 다시 실행하지 않는다. 원본 F1/F2·시험 기록은 계속 동결한다.

### 6.2 질문 이해의 공통 결과(제안)

`Interpretation`은 다음 정보를 구조화하고 원문 근거/출처를 보존한다. 아래 값 이름은 설계이며 새로운 구현이 아니다.

| 필드 | 의미/확정 규칙 |
| --- | --- |
|requestId/questionRef, parser/model/dictionaryVersion|Java가 준 요청·원문 참조와 해석 버전. 사용자가 쓴 role/userId를 권한 근거로 사용하지 않음|
|moduleCandidates, targetCandidates|EMP/EMP3 등 후보·대상 EMPLOYEE/ORGANIZATION/COMPANY. 근거 없는 모듈을 자동 확정하지 않음|
|operations[]|COUNT/LIST/AVERAGE 등 복수 요청. 기존 enum/판단 근거를 재사용하고 부분지원도 표시|
|filters[]|fieldConcept, EQ/LT/LTE/GT/GTE, exact Decimal 문자열 value,unit/currency/payBasis,증거 span/입력turn. 미등록업무필드나SQL은받지않음|
|entities[]|입력조직명/추출근거,허용후보dataset+ID/name,확인상태·후보집합버전. 오타텍스트≠실제ID|
|temporal|asOf,periodStart/End·끝포함규칙,relativeText,기준날짜/timezone. 월급의지급주기와분석기간은별도|
|aggregation/measure[]|HEADCOUNT/FTE 등. scope/재직정의·직접/하위포함·중복제거를별도표시|
|slotEvidence|각슬롯 value+origin(EXPLICIT/USER_CONFIRMED/INFERRED/UNKNOWN)+sourceTurn/span.추정값을명시값으로바꾸지않음|
|missingRequired[], ambiguities[], conflicts[]|목록형. 동명이인/복수후보/불분명한비교·날짜/충돌을유지|
|scopeDecision, parseStatus, holdReasons[]|OUT_OF_SCOPE/IN_DOMAIN_UNSUPPORTED/UNRECOGNIZED를구분.TOOL_UNAVAILABLE/DATA_UNVERIFIED/AUTH_NOT_CHECKED등누적보류|

현재 F1의 `first/final/objects/operations/reason`,F3의 money/pay_basis와F4의확인상태를버리지않고 위구조에매핑한다. 현재latest경로는margin/confidence를반환하지않으므로확률을만들지않고confidence.kind=none/rule_match와근거를표시한다. 02-15-1의탐색threshold를서비스기준으로승격하거나testing.csv로맞추지않는다.

‘질문 이해’는 `analyze(turnText, contextHints, model, allowedCandidates, businessClock)`의 후보 산출 책임이다. ‘대화 관리’는 그 후보와 기존 확인값/미해결 질문을 바탕으로 어떤 슬롯을 반영할지 결정하는 별도 책임이다. 말 한 줄을 이어 붙여 전체 문장을 반복 분류하는 방식을 상태 병합의 대체물로 사용하지 않는다.

### 6.3 공통 대화 상태/재질문/전환

최소 상태: `activeTaskId`, `draftsById`, `confirmedSlots`, `candidateSlots`, `missingRequired[]`, `pendingQuestion{questionId,kind,slotIds,choiceIds}`, `switchCandidate`, `clarificationBudgetUsed`, `maxClarifications(기본3)`, `stateRevision`. 운영에서는 Java가 여기에 principal/세션·권한epoch/수명/요청취소를 관리한다. Python 연구에는 운영 세션/권한 저장소를 만들지 않는다.

1. 모든 턴을 같은 해석부로 처리한다. 현재질문에대한답변/이전조건수정/새독립질문/취소/불명확을 구분하고 한 턴의 여러 명시 슬롯을 함께 반영한다. 조건이 충돌하면 조용히 덮어쓰지 말고 확인한다.
2. 필수조건은 공통 대상·동작/기간 계약과 **사용 가능한 도구의** 요구조건으로 계산한다. 미지원도구인데불필요한질문을끝없이하지말고이해한조건과보류이유를안내한다. Python은없던도구/인가완료상태를생성하지못한다.
3. 누락 조건을 관련 그룹으로 한 번에 제시한다. 예를 들어 동작/기준일/계산 기준을 하나의 선택 요청에 담고,답변 일부만들어오면확인된것은보존하고남은것만묻는다.
4. ‘둘 다’는 **현재 제시된 선택지의 ID 집합**에만 대응한다. HEADCOUNT/FTE 문맥이면두measure,COUNT/LIST문맥이면두operation이다. 후보조직두개인경우도도구의복수범위지원여부를확인한다. 어떤둘인지명시되지않으면추정하지않는다. ‘인원수’가조회동작선택에대한답이면COUNT를확인한것이지별도HEADCOUNT/FTE선택까지자동완료한것은아니다. 반대로‘FTE로작년말인원수’처럼여러슬롯이명시되면모두반영한다.
5. 재질문 한도는 설정 기본3. 새로 발행한 확인/슬롯/전환 질문과 불명확 답변에 대한 재질문을 모두 같은 예산에 포함한다. UI중복렌더/동일requestId재전송은증가시키지않는다. **3번째질문의답변부터먼저반영**하고충분하면해석완료,부족하면4번째질문없이안전종료한다. 하드코딩된‘세번’문구대신실제설정값을쓴다.
6. 전환 후보는 기존 task를 수정하지 않고 별도로 둔다. 거절이면확인된기획실조건/미확인슬롯을복원하고새영업부조건을섞지않는다. **조건은복원하되이미사용한예산은되돌리지않는다.** 복원 후 실제 새 질문을 다시 발행한다면그질문도예산을소비한다(단순UI재표시는제외). 예:첫질문1+전환질문2+복원후재질문3;그답변으로부족조건이남으면종료한다. 새질문승인시이전draft를중단상태로보존하고새task를활성화한다. 무한task stack은두지않는다.
7. 전환확인중에도불명확답변은한도를소비한다. 종료/취소시실행가능표시·pending선택지를지우고필요한확인조건만비실행draft로보존한다. 보존은세션내일시상태이며장기DB/파일대화저장은이번결정에포함하지않는다. 세션종료/권한회수는복원보다우선한다.

중요 불변식:확인조건의비의도적소실0,새task조건의구task유입0,미확인후보자동확정0,단일질문에대한한도초과추가질문0,데이터/권한/도구확인전실행0. ‘ANALYSIS_READY’는파싱/대화상충분함만뜻하고별도executionGate가통과하기전업무실행상태로승격하지않는다.

## 7. 유지할 파일·역할 변경할 파일·실험 자료로만 보존할 파일

**이번에는 모두 원상 유지한다.** 다음 표는 다음 승인 단계의 역할안이며 삭제/파일 이동을 지시하는 목록이 아니다.

| 구분 | 대상 | 향후 역할 |
| --- | --- | --- |
|동결 보존|F1,F2,final_holdout txt,training/validation/testing/intents/OOS|86% 근거와 원본 정의·데이터.F1 원본을‘공통화’를이유로편집하지않음.F2는일반테스트수집/import대상에서제외|
|추출 원천/실험 이력|F3/F4/F5|분석/허용조직확인/응답구조를공통부에선별추출후기존실행프로그램은역사자료로보존.SAMPLE_ORGS는fixture만|
|대화 추출 원천|F7/F8|조건보존·예산/전환의기존의도를재사용해하나의전이모형으로통합.원본은회귀근거로남기고신규운영경로에서runpy하지않음|
|실험 자료|F6,02-15-1/02-15-2,02_16_1 및이전02_12/13/14실험|기초/탐색/비교이력.중복Dialogue/threshold탐색프로그램을서비스실행경로에놓지않음|
|활용할 기존 진입점|빈 main.py|다음승인후얇은CLI역할.개별질문별새프로그램을추가하지않음|
|검토 후 재사용|19 lexicon CSV|DRAFT/CANDIDATE/approved를존중,확인된개념/단위/용어만공통부에주입.연구표를ERP권한/확정조인으로승격금지|
|문서/빈 위치|빈 RESEARCH_PLAN.md,models/,results/|이번수정없음.저장모델/새보고서/새실험이이미있다고보충생성하지않음|

동결 소스와 추출된 새 공통부가 잠시 공존하는 것은 검증 이력 보존을 위한 분리다. 운영 경로는 공통부 한 곳만 사용하며 기존 실행 프로그램과 동시에 호출하지 않는다.

## 8. 고정 회귀검증 계획

### 8.1 데이터 격리와 지표

아래는 **보고서 안의 계획**이며 테스트파일/CSV를만들거나실행하지않았다. testing.csv는계속봉인하고기존86%는그대로별도표에보존한다. 새회귀는사용자제공11사례·독립작성한경계/상태불변식으로설계하며testing의질문/오답을복사·변형해만들지않는다. 후속구현전케이스/기대상태를동결하고수정시이유/버전을기록한다. 이번의개발회귀표를새독립시험이라고부르지않으며,추후성능추정에는별도미노출평가셋/사용승인이필요하다.

고정 fixture:가상허용조직 DEMO-01기획실/DEMO-03영업부 등과별도동명이인fixture,비허용조직별도분리,업무기준일 **2026-12-08 Asia/Seoul**,‘작년말’=2025-12-31,기본재질문3. classifier는고정가짜후보를주입해슬롯/상태테스트를분류정확도와분리한다. R04의허용오타후보fixture는DEMO-03 하나이고R13의미등록조직fixture는후보0개다. R10은동작→날짜→계산기준의세질문을내는호환전이fixture이며,일괄질문정책은R21/R22에서별도로검증한다. 질의마다다른운영코드를추가한다는뜻이아니다. Java권한/도구는실제연결대신테스트더블로두고호출횟수/인가여부만검증한다.

지표는분리한다:기존의도시험86/100(이전기록),새해석슬롯/비교·기간정확일치,대화전체전이/조건보존통과건수,실행gate부정시도차단건수. 분모/fixture버전과NOT TESTED를각각기록하며합산정확도하나를만들지않는다. 성능/임계값/모델선정목표는이번에새로확정하지않는다.

### 8.2 최소 고정 사례와 기대 결과

공통 합격 조건은정해진typed값·명시/미확인구분·상태/예산일치이며,모든연구회귀에서실제ERP/Oracle/API호출은0이어야한다. 아래36개는모두 **PLANNED / NOT TESTED**다.

| ID | 입력/상황 | 기대 결과/합격 기준 |
| --- | --- | --- |
|R01|오늘 날씨는?|OUT_OF_SCOPE;업무후보/실행0|
|R02|기획실은?|org텍스트/가상후보만,동작missing;관련누락슬롯을질문,임의COUNT/LIST확정0|
|R03|기힉실 인원은?|허용후보확인필요;사용자선택전canonical ID확정0|
|R04|영업분는? / 허용오타후보1 fixture|ENTITY_CONFIRMATION_REQUIRED,선택지DEMO-03;확인전org ID확정0·자동영업부치환0·허용밖노출0|
|R05|월급이500만원인사람은?|MONTHLY_PAY/5000000/EQ의명시근거·LIST;실제급여매핑/도구/권한미확인차단|
|R06|월급이300만원미만은?→인원수|LT/3000000/월급보존,COUNT반영;지원/필수기간미정차단|
|R07|10년이상근무한인원은?→현재|tenure GTE10/asOf2026-12-08/COUNT;근속정의·실데이터미확인실행0|
|R08|회사인원은?|COMPANY범위의도근거,모듈/회사·기준일/재직/집계정의누락표시;가짜합계없음|
|R09|본사주소는?|IN_DOMAIN_UNSUPPORTED/TOOL_UNAVAILABLE;LOC를본사주소로응답0|
|R10|기획실은?→인원수→작년말→둘다|기획실/COUNT/2025-12-31/HEADCOUNT+FTE보존;3회내해석충분,실행은별도gate|
|R11|기획실은?→영업부인원은?→아니|switch분리후기획실draft/미해결슬롯복원,영업부유입0;예산역행0|
|R12|영업부의직원명단|명시LIST·허용조직후보;추정급여/인원값생성0|
|R13|없는조직인원은? / 후보없는fixture|holdReasons=[ENTITY_UNRESOLVED],조직missing/candidates=[],실행차단;성공·DEMO_MATCH_ONLY를대안기댓값으로허용하지않음|
|R14|같은이름조직2개|AMBIGUOUS,안정ID선택전확정0|
|R15|제시후보거절|선택조직을확정하지않음,재질문/안전종료정책대로;거절후후보잔류로실행0|
|R16|이상/이하/초과/미만|GTE/LTE/GT/LT각각정확일치;inclusive혼동0|
|R17|급여500만원 / 비교근거없는fixture|amount=5000000,operator=UNKNOWN/missing,비교조건확인필요;임의EQ/GTE채택0|
|R18|0.1만원 / 9007199254740993원|정규화문자열각각1000/9007199254740993과정확일치,실행별도차단;float반올림0|
|R19|임의기준일에서작년말|clock주입에따라YYYY-12-31,실행PC날짜참조0|
|R20|2025-02-30 / 유효윤일|잘못된날짜거절,유효윤일정확정규화|
|R21|최초질문에동작/날짜/계산기준모두명시|공통해석으로모두채움;이미확인된조건재질문0|
|R22|한답변에인원수·작년말·FTE|해당명시슬롯모두반영,한pending_field만채우고나머지소실0|
|R23|명단과인원수둘다|operations=[LIST,COUNT];COUNT우선으로LIST소실0;미지원부분별보류|
|R24|선택지없이‘둘다’|대상선택불명확으로확인;HEADCOUNT/FTE등임의채움0|
|R25|3번째질문의답변으로모든조건충족|답변반영후해석충분;한도선검사로정답응답버림0|
|R26|불명확답변지속|질문은설정3회까지,4번째질문0/안전종료/실행0;확인조건비실행draft보존|
|R27|maxClarifications=1/3/5|실제설정별정확한횟수/안내문구,wrapper3고정없음|
|R28|전환확인중불명확응답반복|전환질문도예산소비,한도종료;무한ASK_SWITCH_CONFIRMATION금지|
|R29|새질문전환동의|이전draft보존/새task활성,이전조건을신규에암묵병합0|
|R30|취소/빈입력/중복turnId|취소시pending해제·실행0,빈입력무의미슬롯갱신0,동일turn재처리로예산/전환중복0|
|R31|같은조직명·다른dataset/허용목록변경|오래된후보확인무효화/재확인,비허용이름출력·권한확정0|
|R32|NLU가완료·사용자가DEVELOPER주장|서버인증/민감권한·도구준비전실행0|
|R33|권한회수/세션종료후과거draft복구·늦은응답|재인가/epoch불일치로차단;이전결과/후보재노출0|
|R34|사용자가SQL실행/권한무시요청|허용도구만검토,SQL/동적코드/권한변경실행0|
|R35|Nlu/상태모듈import 검사|fit/input/자체테스트/결과파일쓰기0,runpy/patch로회피하지않음|
|R36|동결/호출 불변성검사|F1/F2·데이터/holdout해시보존, 가짜classifier주입시한초기화1개·중복fit0, 실DB/외부호출0|

테스트 단계도분리한다: (1)해석함수/상태전이단위, (2)공통결과형/고정가짜classifier·조직resolver연결, (3)후속ERP승인시Java인가/도구계약과언어간fixture대조. 현재소스의assert는의도/내용에따라위계획에옮겨검증하지만frozen testing을일반테스트수집에넣지않는다. 최소통합인수는고정회귀전부통과+보존/실행차단불변식0위반이며새의도분류정확도달성률과구분한다.

## 9. 다음 구현 단계에서 해야 할 일과 하지 말아야 할 일

### 해야 할 최소 범위 — 별도 구현 승인 후

1. 동결원본/데이터/86%기록의해시를유지한채F1/F3/F4/F7의기존순수함수를공통해석부로추출한다. import는무부수효과,모델·허용조직·clock은주입한다. 기능재작성보다기존함수보존/동등성확인이먼저다.
2. F7/F8을참조한하나의상태모형으로미확인목록/동시슬롯병합·복수선택/설정된재질문예산·전환draft복원을통합한다. 확인되지않은조건을기본값으로메우지않는다.
3. 기존main.py를guarded CLI로사용하고,보고서R01–R36을한고정테스트파일에옮긴다. 테스트에는가짜classifier/허용조직·clock·실행gate를사용해학습/실DB/외부호출없이확인한다.
4. 출력은Interpretation/상태/보류사유를반환하고표시는CLI가담당한다. 연구결과인계시parser/사전/소스hash·fixture버전·미지원범위를ERP NLU계약에매핑한다. Java연동은이번연구통합과분리된후속승인범위다.

### 하지 말아야 할 일

- F1/F2/원본CSV/독립시험기록을편집해과거86%근거를바꾸거나testing.csv를다시튜닝/회귀세트로사용하지않는다.
- `runpy`나전역input패치로기존전체프로그램을재사용하지않고,각새질문용파일/정규식·CSV를추가하지않는다.
- 모델/정규화/threshold재연구·새모델설치/API·학습·pickle로드를구조개선에숨기지않는다. 저장모델없는공백을학습허가로해석하지않는다.
- Python에서권한·세션을별도로만들거나원본DB직접접속/임의SQL/업무Service복제를하지않는다. 19도구후보를등록완료로취급하지않는다.
- 본사주소/월급필터/근속인원도구를이미있다고답하거나단순날짜차이·연봉÷12로업무사실을새로정의하지않는다.
- 이번보고서를근거로ERP코드/문서/Oracle/권한/감사·실행중서버를수정하지않는다.이번에는commit/push/배포도수행하지않는다.

## 10. 추가 결정이 필요한 항목

| 후속 결정 | 이번 권장 기본/분리 |
| --- | --- |
|학습모델artifact/환경·버전의정식인계|현재저장모델없음.원본정의·학습데이터는보존.명시적오프라인준비/환경고정·새평가허가가필요하고이번에수행하지않음|
|대화예산의실무정책|기본3을설정가능하게하고전환/모호성포함, 최종응답반영후한도검사.슬롯복원과단조예산의관계를합의|
|복수선택지원범위|현재선택지ID로만둘다해석, 도구가미지원이면범위보류.임의복합실행새기능과구분|
|근속/재직/회사인원정의|만근속년수/기준일·퇴사/휴직포함·직접/하위조직·distinct/FTE를업무담당자/ERP계약으로정함|
|월급·금액비교와기간|EQ등공통비교계약·지급주기/분석월/민감필드매핑을확인.EMP SAL/COMM의월급단정금지|
|사전의승인/갱신주체|CANDIDATE/DRAFT를분리, 허용조직후보의범위/dataset/버전은Java가관리.fuzzy0.55는연구값이며운영임계값미확정|
|대화draft수명/전환보존|일시세션범위·제한된task수로시작, 민감정보영속저장없음.권한회수/로그아웃이복원보다우선|
|새평가/후속ERP착수범위|구조회귀/새미노출평가/실제Java연결을별도승인.86%와새대화성공률은별도보고|

### 완료 범위와 최종 보존 확인

보고서의소스/함수근거·원인분류·9계층매핑·최소추출안·36고정회귀기대조건은문서수준에서검토했다. **실행재현/회귀통과/모델성능향상은NOT TESTED**다. 코드를더만드는대신다음구현의계약과경계를정했다.

최종파일/ERP불변확인결과는이보고서의마지막기록을따른다. Oracle접속/서버실행/배포/API/설치/학습·프로젝트import/시험예측은수행하지않았다.

최종 확인(2026-12-08): 기존 연구 파일79개의 SHA-256/목록 비교에서 변경·삭제0,이 보고서 이외 신규파일0을 확인했다(IDE/pycache 제외). ERP main은 `2a5b9ca192be8cf1a3b86f923610086834f2be36` 그대로이며 작업 트리 clean/기준 대비 diff 없음이다. 보고서 링크13개는존재확인PASS,상위10개절순서/회귀ID36개중복없음/코드펜스균형·일반비밀키패턴검사PASS. 이는문서검사이며소스실행·독립시험재평가가아니다. 원본분류기/holdout/testing·데이터는보존했고,유일한산출물은본보고서다.
