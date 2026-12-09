# ERP 챗봇 연구 02-17-5 — 실무형 통합 인수 점검 및 연결 준비도

점검일: 2026-12-09 (Asia/Seoul). 점검·검증·보고 전용. **회귀검증 66 PASS / 0 FAIL / 0 SKIP이나, 추가 인수 점검에서 조직 확인 계약 결함을 재현했으므로 실제 ERP 연결 인수는 미완료다.** 이번에는 결함을 수정하지 않았다. 연구 결과와 운영 보안 검증을 분리한다.

## 1. 조사한 파일과 기준 상태

- 연구 루트: `C:\PythonStudy\Condamin\ERPChatbotResearch`. Git 버전 대신 현재 파일 SHA-256을 기준으로 한다. 신규 보고서 전 기존 파일 83개를 기준 목록으로 확보했다. `.idea`, `__pycache__`, `.git`은 무결성 집계 대상에서 제외했다.
- Python 3.12.10 / Windows AMD64. 모든 연구 실행은 `python -B`, 테스트 하위 프로세스는 `PYTHONDONTWRITEBYTECODE=1`을 사용했다. 추가 의존성 설치 없음.
- 실제 확인: `nlu.py`, `dialogue.py`, `main.py`, `tests/test_contract.py`의 계약·상태 분기, `docs/02_17_1_architecture_review.md`의 조사/통합안/불변식, 동결 분류기·독립시험 프로그램의 모델 정의/실행 경로, 기존 독립시험 TXT. 옛 실험은 텍스트로만 읽었으며 import/runpy하지 않았다.
- ERP 기준: `C:\ERPModuleV2`, HEAD `2a5b9ca192be8cf1a3b86f923610086834f2be36`, 시작 시 `git status --porcelain=v1` 출력 없음. ERP AGENTS/STATUS/PROJECT_CONTEXT/MODULE_CATALOG와 아래 설계·코드의 관련 분기를 읽기 전용으로 조사했다. ERP 빌드·테스트·서버·DB 호출 없음.
- 설계 5개: `docs/chatbot/ARCHITECTURE.md`, `NLU_ADAPTER_DESIGN.md`, `SECURITY_DESIGN.md`, `TOOL_CONTRACT_DESIGN.md`, `RESEARCH_INTEGRATION_PLAN.md`.
- 실제 ERP 코드: `src/main/java/jin/boot/erp/` 아래 `security/{SecurityConfig,LatestPermissionFilter}.java`, `service/{DeptService,EmpService,Emp2Service}.java`, `controller/EmpRestController.java`, `emp3/{Emp3Policy,Emp3Audit,Emp3Service,Emp3Workspace,Emp3Controller,Emp3EvaluationService,Emp3Analysis,Emp3Insights}.java`의 정의·읽기 진입점·인가/감사 관련 코드. 컨트롤러/analytics 경로 목록과 Java/React/Python의 챗봇 식별자도 검색했다. 전체 Java 코드의 보안 감사를 수행했다는 뜻은 아니다.
- 요구된 주요 파일 5개와 ERP 기준 문서 5개는 모두 존재했다. `models/`, `results/`는 존재하지만 내부 파일 0개. 저장 모델 artifact는 확인되지 않았다.

### 연구 기준 SHA-256

| 파일 | SHA-256 |
| --- | --- |
| `nlu.py` | `4070f25560ebe76615765e00eaa9658c9ebfa5991c3506e06a49b41965666287` |
| `dialogue.py` | `f841b877834308e28a86ef1906454c3c37bce8a74558b9ed325aa87ccb4c0563` |
| `main.py` | `3fe9d42c216d9284cdaee88a6462a4b102b45194831d83906a7f88537ff3e188` |
| `tests/test_contract.py` | `30d5f43f27f3aeff1b717e135bb16e0c9c6c6b264aa9195294fe3a215afb4970` |
| `docs/02_17_1_architecture_review.md` | `5def562ad2e3965ca2ebdabeec2e9bc76a02e54a9fb5b782a6077035dac914ae` |
| `experiments/02_15_3_entity_operation.py` | `b65b1dd00925ac88d1c581e25bc854ea7bb98310809e760ee187074f3309bee3` |
| `experiments/02_15_4_frozen_holdout.py` | `052788329651e236b53e3e7a5fc5061eb3c303e60eba88e50e1392c9300bc45a` |
| `data/training.csv` | `6c98b3ffcc043ddf0c683b128156e70e4b0aabac438c5b31c022e01a7dc2dc40` |
| `data/validation.csv` | `1e96b55ac196894fee167cfd7c30a639ee69a617afb9caee3136ab809c649eb2` |
| `data/testing.csv` | `f2d093cf38008aac5489b367dfb1d7296dc04ed1ca079ebcb7d0882df7eabd65` |
| `data/final_holdout_02_15_4.txt` | `f445ed4d7da9cf77d7b79c3196787b8fc037d2b33ba13e26675b0267f644ce10` |

`testing.csv`는 무결성 해시에만 사용했다. 분류 예측·오답 탐색·튜닝·반복 평가는 수행하지 않았다. 02-17-1 보고서의 “당시 main.py가 비어 있음” 등은 과거 상태이며 현재 구현과 혼동하지 않았다.

## 2. 코드 구조 점검 결과

| 책임 | 실제 근거 | 판정·한계 |
| --- | --- | --- |
| 질문 해석 | `nlu.py:Nlu.analyze` 399–465, `extract_money` 262, `extract_dates` 296, `resolve_org` 316, `required_slots` 347, `refresh` 372 | PASS: 대상/동작/금액/기간/후보/누락 조건 분리, Decimal 비교값. `model`, `allowed_orgs`, `business_date`, `candidate_version` 주입. 세션·DB·업무 executor 없음 |
| 의도 2차 판단 | `nlu.py:second_stage` 77–154, `Classifier.predict` 156–157 | PASS: 원본 순수 정의 재사용. 모델 미주입이면 규칙/슬롯 경로일 뿐 실제 TF-IDF 성능 검증 아님 |
| 대화 관리 | `dialogue.py:_set/_merge` 210–238, `_process` 273–367, `_start` 173–191 | 부분 충족: 업무 조건·전환 후보 분리. 단, 조직 확인의 클릭/텍스트 구현 차이는 아래 F01/F02 |
| 예산/종료 | `Task` 33–38, 예산 property 101–109, `_question/_limit` 128–140, 종료 분기 338 부근 | PASS(현재 66개 범위): 마지막 답변 처리 후 추가 질문 차단, `LIMIT_REACHED`는 비실행 종료 상태, 새 독립 질문은 새 task |
| 추천/빠른 선택 | `Choice` 42–53, `_decorate` 415–477, `choose` 484–539 | PASS(합성 기본 경로): ID/소속/상태·후보 버전 확인, 서버 보유 typed 값 사용. 운영 인증이나 권한 보장은 아님 |
| CLI | `main.py:render_reply` 12–41, `main` 44–89 | PASS: 입력·번호 매핑·출력만 담당. 슬롯 필수성/재질문/인가 정책을 CLI에 중복 구현하지 않음. 기본 한국어/`--debug` JSON 분리 |
| import/실행 부수효과 | R35/R36/S23/S24, CLI main 가드 | PASS: 현재 공통 모듈에 runpy/fit/모델 로더/자동 테스트·입력·파일 저장 경로 없음. 실행 감사 hook도 지정 합성 경로의 네트워크·쓰기·외부 의존성 사용을 차단한 상태로 통과 |

호출 흐름: CLI → `Dialogue.reply`(자유 입력) 또는 `choose`(번호 선택) → 공통 상태 관리 → 필요한 경우 `Nlu.analyze` → `refresh` → Reply. 업무 실행 호출은 존재하지 않는다. 단순 표시 `view`/`render_reply`는 재질문 예산을 소비하지 않는다.

중복/구조 문제:

- **실제 의미 중복:** `_organization_answer`는 기존 selected 조직들을 보존한 뒤 선택한 후보를 추가하지만, `_confirm_organization`은 조직 배열 전체를 1개로 대체한다. 버튼은 후자를 호출한다. 결과가 달라지는 F01을 재현했다.
- `reply`와 `choose`에 턴 캐시/버전 처리 일부가 각각 구현되어 있다. 현재 중복 요청 검증은 통과하지만 향후 수정 시 같은 불변식을 유지해야 한다. 이번에 새 추상화/통합 리팩터링을 제안하지 않는다.
- NLU의 동결 `OPERATION_PATTERNS`와 현재 `OPERATION_RULES`는 목적상 공존한다(원본 2차 판단 호환 vs 공통 슬롯). 이를 모두 잘못된 중복으로 취급하여 원본을 수정하면 안 된다. 예를 들어 현재 COUNT 슬롯과 legacy 의도 후보가 항상 같은 근거를 갖는 것은 아니다.
- 선택지 값/조직을 코드가 신뢰할 수 있는 주입값으로 가정한다. 현재 CLI에서는 합성 fixture라 적절하지만 운영 권한 검증으로 승격할 수 없다.

## 3. 66개 회귀검증 재실행 결과

실행 위치: 연구 루트. 실제 명령:

```powershell
$env:PYTHONIOENCODING='utf-8'
$env:PYTHONDONTWRITEBYTECODE='1'
python -B -m unittest discover -s tests -p test_contract.py -v
```

실제 결과: **Ran 66 tests in 0.574s / OK / 종료 코드 0. PASS 66, FAIL 0, ERROR 0, SKIP 0.** R01–R36 36개 + S01–S24 24개 + T01–T06 6개. subTest/한 메서드의 여러 assert를 별도 테스트 개수로 부풀리지 않았다. 테스트 코드/기대값 변경 없음.

아래 C1–C7은 주목적 기준의 상호 배타적 분류다. 한 테스트의 보조 검증은 설명에 포함하되 개수를 중복 계산하지 않았다.

| 범주 | 수 | 의미 |
| --- | ---: | --- |
| C1 | 16 | 질문 해석 계약 |
| C2 | 11 | 대화 상태 전이 |
| C3 | 17 | 재질문 횟수·종료·새 질문 시작 |
| C4 | 6 | Suggested Questions |
| C5 | 8 | Quick Replies·그 입력/표시 경로 |
| C6 | 5 | 실행 차단·권한 관련 모의 계약 |
| C7 | 3 | import 안전성·기존 파일 보존 |
| 합계 | 66 | 독립시험 정확도 지표가 아님 |

### 실제 테스트 이름·위치·주분류·결과

파일은 모두 `tests/test_contract.py`. 메서드명은 실제 수집된 이름과 동일하며 클래스도 함께 표시했다.

| 테스트 | 행 | 범주 | 결과 |
| --- | ---: | --- | --- |
| `ContractTests.test_R01_outside` | 61 | C1 | PASS |
| `ContractTests.test_R02_bare_organization` | 70 | C1 | PASS |
| `ContractTests.test_R03_typo_is_not_identity` | 81 | C1 | PASS |
| `ContractTests.test_R04_suffix_typo_candidate` | 99 | C1 | PASS |
| `ContractTests.test_R05_explicit_equality` | 107 | C1 | PASS |
| `ContractTests.test_R06_filter_preserved` | 118 | C1 | PASS |
| `ContractTests.test_R07_tenure_clock` | 129 | C1 | PASS |
| `ContractTests.test_R08_company_needs_date` | 141 | C1 | PASS |
| `ContractTests.test_R09_address_not_department_location` | 150 | C1 | PASS |
| `ContractTests.test_R10_three_question_choice_context` | 157 | C3 | PASS |
| `ContractTests.test_R11_declined_switch_restores_draft` | 172 | C2 | PASS |
| `ContractTests.test_R12_explicit_employee_list` | 188 | C1 | PASS |
| `ContractTests.test_R13_unknown_organization_is_not_success` | 195 | C1 | PASS |
| `ContractTests.test_R14_duplicate_name_requires_id` | 203 | C2 | PASS |
| `ContractTests.test_R15_rejected_entity_stays_unresolved` | 215 | C2 | PASS |
| `ContractTests.test_R16_comparison_boundaries` | 225 | C1 | PASS |
| `ContractTests.test_R17_missing_operator_is_not_equality` | 232 | C1 | PASS |
| `ContractTests.test_R18_decimal_exactness` | 243 | C1 | PASS |
| `ContractTests.test_R19_relative_date_is_injected` | 250 | C1 | PASS |
| `ContractTests.test_R20_calendar_validation` | 255 | C1 | PASS |
| `ContractTests.test_R21_initial_complete_slots_not_reasked` | 264 | C2 | PASS |
| `ContractTests.test_R22_one_answer_merges_multiple_slots` | 273 | C2 | PASS |
| `ContractTests.test_R23_multiple_operations_retained` | 290 | C2 | PASS |
| `ContractTests.test_R24_both_without_offered_choices` | 296 | C5 | PASS |
| `ContractTests.test_R25_third_answer_is_processed_before_limit` | 304 | C3 | PASS |
| `ContractTests.test_R26_unclear_answers_are_bounded` | 315 | C3 | PASS |
| `ContractTests.test_R27_configurable_budget` | 328 | C3 | PASS |
| `ContractTests.test_R28_switch_confirmations_share_budget` | 341 | C3 | PASS |
| `ContractTests.test_R29_accepted_switch_preserves_old_task` | 354 | C3 | PASS |
| `ContractTests.test_R30_cancel_empty_and_idempotency` | 366 | C3 | PASS |
| `ContractTests.test_R31_candidate_version_mock_contract` | 388 | C6 | PASS |
| `ContractTests.test_R32_nlu_completion_is_not_permission_mock_contract` | 405 | C6 | PASS |
| `ContractTests.test_R33_stale_context_mock_contract` | 416 | C6 | PASS |
| `ContractTests.test_R34_unsafe_request_never_executes` | 431 | C6 | PASS |
| `ContractTests.test_R35_import_has_no_side_effects` | 440 | C7 | PASS |
| `ContractTests.test_R36_frozen_files_and_injected_classifier` | 477 | C7 | PASS |
| `GuidanceTests.test_S01_reported_switch_replacement` | 511 | C2 | PASS |
| `GuidanceTests.test_S02_replacement_approval` | 544 | C2 | PASS |
| `GuidanceTests.test_S03_replacement_rejection` | 554 | C2 | PASS |
| `GuidanceTests.test_S04_no_fourth_confirmation_after_approval` | 563 | C3 | PASS |
| `GuidanceTests.test_S05_last_answer_processed_before_limit` | 580 | C3 | PASS |
| `GuidanceTests.test_S06_switch_cancel` | 592 | C2 | PASS |
| `GuidanceTests.test_S07_old_slots_not_mixed_into_new_task` | 603 | C2 | PASS |
| `GuidanceTests.test_S08_unclear_switch_terminates` | 614 | C3 | PASS |
| `GuidanceTests.test_S09_welcome_research_examples_only` | 626 | C4 | PASS |
| `GuidanceTests.test_S10_missing_organization_allowed_recovery` | 644 | C4 | PASS |
| `GuidanceTests.test_S11_org_selection_preserves_conditions` | 656 | C4 | PASS |
| `GuidanceTests.test_S12_allowlist_bounded_and_versioned` | 682 | C4 | PASS |
| `GuidanceTests.test_S13_duplicate_organizations_not_auto_selected` | 697 | C4 | PASS |
| `GuidanceTests.test_S14_no_candidates_requires_reentry` | 711 | C4 | PASS |
| `GuidanceTests.test_S15_operation_click_bypasses_classifier` | 721 | C5 | PASS |
| `GuidanceTests.test_S16_measure_and_date_choices` | 749 | C5 | PASS |
| `GuidanceTests.test_S17_both_bound_to_displayed_group` | 772 | C5 | PASS |
| `GuidanceTests.test_S18_stale_choice_after_revision_and_invalidation` | 784 | C5 | PASS |
| `GuidanceTests.test_S19_foreign_task_question_and_instance_rejected` | 799 | C5 | PASS |
| `GuidanceTests.test_S20_redisplay_and_replay_no_budget_bypass` | 814 | C3 | PASS |
| `GuidanceTests.test_S21_default_cli_korean_and_number_selection` | 833 | C5 | PASS |
| `GuidanceTests.test_S22_debug_cli_structured_contract` | 846 | C5 | PASS |
| `GuidanceTests.test_S23_import_is_silent_and_inert` | 859 | C7 | PASS |
| `GuidanceTests.test_S24_runtime_has_no_external_or_erp_access` | 867 | C6 | PASS |
| `LifecycleTests.test_T01_new_question_after_limit` | 917 | C3 | PASS |
| `LifecycleTests.test_T02_explicit_restart_creates_empty_task` | 928 | C3 | PASS |
| `LifecycleTests.test_T03_unsupported_new_task_does_not_inherit_context` | 943 | C3 | PASS |
| `LifecycleTests.test_T04_sensitive_slots_never_leak_into_new_task` | 953 | C3 | PASS |
| `LifecycleTests.test_T05_closed_task_cannot_take_fourth_question` | 967 | C3 | PASS |
| `LifecycleTests.test_T06_cli_restarts_after_limit` | 979 | C3 | PASS |

## 4. 실제 테스트와 모의 테스트의 구분

| 증거 종류 | 실제 수행 | 증명하지 않는 것 |
| --- | --- | --- |
| 순수 Python 실제 실행 | 날짜/Decimal/슬롯 필수성/대화 병합/한도/선택지 비교/CLI 렌더링·번호 입력 | 실제 ERP 데이터의 정답·도구 실행 |
| 합성 fixture | ORGS 4개, 기준일 2026-12-08(기존 테스트) 및 2026-12-09(이번 추가 점검), 동명 조직/잘못된 ID·버전 | 실제 사용자별 허용 조직·계정 권한 |
| 가짜 분류기 | R36 FakeClassifier의 `predict` 주입과 fit 호출 0 확인 | 학습 artifact 존재·실제 모델 추론 품질·속도 |
| 연구 실행 게이트 | R31–R33 및 다수 보조 assert의 `ExecutionGate.allowed=False`, `invalidate_context`로 연구 캐시 폐기 | Java 세션·권한 회수·동시 요청·SSE·실제 감사 성공 |
| import/런타임 안전성 | R35/S23의 하위 Python 프로세스, S24의 audit hook 하 실행 | 모든 OS 경로나 미래 코드의 안전성에 대한 완전 증명 |
| 무결성 | R36 동결 파일 SHA/AST 비교 + 이번 전체 연구 기준 목록 비교 | testing.csv 재평가나 모델 정확도 재측정 |

실제 Java 인증·세션 소유권·행/필드/기간 인가·권한 회수·내구 감사·서버 API 경합은 **NOT TESTED**. 현재 연구에는 그 실제 통합 경로/시험 환경 연결 자체가 없다. Java 코드 읽기는 SOURCE REVIEW이며 실행 PASS가 아니다. 브라우저/운영 배포 검증은 이번 산출물에 NOT APPLICABLE(범위 밖)이며, 실제 ERP 연결 인수 증거로는 NOT TESTED다.

## 5. 대화 상태·추천 질문·빠른 선택 인수 결과

새 실험 파일 없이 inline Python과 기존 CLI를 실행했다. 모든 조직/질문/금액은 합성 fixture이며 모든 관찰 Reply의 실행 게이트는 false였다. 아래 추가 점검은 기존 66개 테스트 수에 합산하지 않는다.

| 요구 사례 | 실제 관찰 | 판정 |
| --- | --- | --- |
| 1. `기획실 인원은? → 둘 다 → 작년 말` | 동일 task 유지, COUNT, 기획실 ID=1, HEADCOUNT/FTE, asOf=2025-12-31. 확인 예산 1→2→2, 최종 ANALYSIS_READY | PASS(해석·상태만) |
| 2. `연구실은? → 기획실은? → 월급은?` | 활성 연구실 초안 유지. 기획실은 전환 후보로 교체됨. 마지막 월급 입력은 `_independent` 근거 부족으로 후보 교체되지 않고 기획실 후보를 그대로 유지한 채 확인 예산 3이 됨 | 조건 보존 PASS. 짧은 새 주제의 처리/후보 표시 계약은 미해결(F03); 월급 후보로 교체됐다고 보고할 수 없음 |
| 3. 연구실 task 한도 종료 후 `기획실 인원은?` | 종료 task ID `e5e572af-c42b-4c9e-8281-b7757e0d0d75`, 새 ID `ba487f3d-5078-4011-97fc-2d43fbfaaf29`, 예산 3→1. 새 초안에 기획실/COUNT만 있고 이전 연구실 없음 | PASS. UUID는 이번 관찰 예시이며 고정 기대값이 아님 |
| 4. 기획실이 허용 목록에 없을 때 기간/FTE 인원 질문 | TARGET_UNRESOLVED, selected 없음, 허용된 연구실/영업부/생산팀만 추천. 영업부 ID=3 선택 후 COUNT·기간 2025-01-01~12-31·FTE 보존. asOf는 별도 누락이어서 확인 질문 발행 | PASS(단일 미확인 조직 경로); 기간을 임의 기준일로 변환하지 않음 |
| 5. Quick Replies | 기존 S15/S16/S18/S19/S20/S21을 실제 재실행해 단일 조직의 클릭/자유 입력, stale/foreign/version/replay 검증. 별도로 CLI에서 `기획실 인원은? → 3 → 2` 실행, 계산 기준 둘 다/작년 말 선택 결과가 사례 1과 같음 | 기본 경로 PASS. 복수 조직의 동일 정책은 F01 FAIL |
| 6. `연구실 위치는?` | 즉시 IN_DOMAIN_UNSUPPORTED, 예산 0, 조직 슬롯 빈 배열(지원 불가 early return), 실행 없음. 위치 값/주소를 조회한 것처럼 출력하지 않음 | 비실행 PASS. 위치 의도+연구실 엔티티를 동시에 보존하는 상세 해석은 현재 구현 안 됨 |

CLI 실실행 명령: `python -B main.py --demo --as-of 2026-12-09`, stdin을 `기획실 인원은?`, `3`, `2`, `exit` 순서로 전달했다. 최종 한국어 출력에 “질문 해석 완료”, “조직: 기획실”, “조회: 인원수”, “기준일: 2025-12-31”, “계산 기준: 실제 직원 수, FTE”, “공통 확인 예산: 2/3 · 실제 ERP 조회 없음”을 확인했다. 버튼 번호는 해당 시점 표시 목록에만 유효하다.

### 추가 인수 발견 사항 — 수정하지 않음

**F01 / FAIL / P1 / 복수 조직에서 클릭·직접 입력의 결과 불일치**

- 동일 fixture: ID1 기획실, ID2 연구실, ID3 영업부, ID4 생산팀.
- 입력 `기획실 영업분 인원은?` → ENTITY_CONFIRMATION_REQUIRED, 조직 `[기획실(selected=1), 영업분(unselected)]`, COUNT, 예산1.
- 영업부 버튼 선택 → 조직 `[영업부(selected=3)]`만 남음, 예산2.
- 별도 동일 초안에서 자유 입력 `영업부` → 조직 `[기획실(selected=1), 영업부(selected=3)]`, 예산2.
- 근거: `dialogue.py:_organization_answer` 240–271은 selected 엔티티를 보존하지만 `_confirm_organization` 479–482는 전체를 교체하고 `choose`의 ORG 분기가 이를 호출한다. 단일 조직을 검증한 S15로는 이 차이가 잡히지 않는다.
- 복수 조직 업무를 아직 지원하지 않는다면 안전하게 보류하는 것도 가능하지만, 기존 확정 조직을 조용히 삭제해서는 안 된다. 복수 조직 실행을 새로 구현하라는 제안은 아니다.

**F02 / FAIL / P1 / 제한 표시 목록 밖 동명 조직 때문에 이름 자동 확정**

- fixture: `(1,기획실), (2,영업부), (3,생산팀), (9,기획실)` 모두 SYNTHETIC.
- `영업분 인원은?` → 미확인 후보 영업부를 앞에 둔 3개 표시: 영업부, 기획실(SYNTHETIC/1), 생산팀. 다른 기획실 ID9는 표시 밖.
- 자유 입력 `기획실` → CLARIFICATION_REQUIRED로 진행하며 ID1이 USER_CONFIRMED로 자동 선택됨. 전체 허용 목록에는 동명 ID9가 있어 이름만으로 ID1을 확정할 근거가 없다.
- 근거: `_organization_answer` 259 부근은 `_choices`의 visible 조직 중 동명 개수만 검사한다. `_decorate`가 3개로 자르는 것과 결합된 결함이다. `Nlu.resolve_org`는 전체 목록의 중복을 보존하지만 이 경로는 그 검사를 우회한다.
- S13은 동명 2개가 모두 표시되는 fixture만 검증하므로 PASS와 모순되지 않는다. 권한 밖 이름 노출을 재현한 것은 아니며, 현재 허용된 서로 다른 ID 중 잘못된 확정의 문제다.

**F03 / P1 계약 보완 / 짧은 새 주제·전환 후보 가시성**

- `_independent` 193–204는 다른 조직/범위 또는 filters+operations 차이로 독립성을 판단한다. `월급은?`은 pay_basis만 있어 후보 교체 근거가 없다.
- 확정하지 않고 보류하는 것은 안전하지만 `_ask_switch` 206–208은 후보를 식별하지 않는 동일한 “새로운 질문으로 전환할까요?”만 반환한다. 사용자가 마지막 월급 요청을 승인한다고 생각해도 서버 후보는 기획실이다.
- 어떤 짧은 주제를 독립 요청으로 볼지는 미확정이다. 새 정규식을 추가하거나 월급으로 자동 교체하라고 확정하지 않는다. 후보 유지/미확정 입력을 명시하는 계약이 필요하다.

**F04 / P1 설계 정합성 / task 예산과 전환 episode 예산의 차이**

- `연구 task → 영업부 인원 질문 → 응`에서 새 task의 `questions_asked=1`, `clarification_budget_used=3`, `Task.budget_used=3`을 관찰했다.
- `_start(continuing_episode=True)`는 새 task에도 이전 확인 예산을 넘긴다. 한도 종료 후 새 task는 0에서 시작하며 T01/T02는 통과한다. 따라서 “모든 새 task가 항상 0”이라고 일반화하면 틀리다.
- 이는 R29/S04가 고정한 기존 전환 예산 정책과 02-17-4의 task 단위 표현을 조정해야 하는 계약 문제다. 이번에 테스트를 완화하거나 정책을 임의 변경하지 않았다.

## 6. 분류기 연결 준비도

기존 86% 기록은 `data/final_holdout_02_15_4.txt`의 **100문항 중 86 정답**이라는 별도 독립 의도 분류 기록이다(기본 TF-IDF 73/100, 2차 판단 86/100). 현재 대화 시스템 전체 정확도나 이번 66개 계약 테스트의 백분율이 아니다. 이번에는 이 기록을 읽고 해시만 확인했다.

- 원본 `02_15_3_entity_operation.py` 27–36: `Pipeline(TfidfVectorizer(analyzer='char', ngram_range=(2,4)), LinearSVC(random_state=42))`; 최상위 training/validation 읽기·fit·평가가 있다. 이 파일을 운영 import하면 안 된다.
- `02_15_4_frozen_holdout.py`의 runpy/시험 실행은 옛 독립 시험 절차다. 기존 보고서가 있으면 출력 후 종료하는 가드가 있지만, 어떤 경로에서도 이번 점검에서 이를 실행하지 않았다.
- 현재 NLU는 `Classifier.predict(list[str])` 하나를 요구하고 결과 길이 1/문자열을 검사한다. 학습된 sklearn Pipeline은 구조상 이 인터페이스에 연결 가능하다. 현재 가짜 predict 연결만 실제 검증됐고, 실제 학습 모델은 없다.
- `Nlu.analyze`는 주입 model이 있고 ERP 후보일 때 predict를 1회 호출한다. `first_intent`를 보존하고 기존 `second_stage`를 수행한다. 슬롯 추출·지원 도구 판정이 실제 분류 라벨과 어떻게 일치하는지는 별도 계약 검증이 필요하다. 모델 연결만으로 미지원 업무가 실행 가능해지지 않는다.
- 원본 변경 없이, 별도 승인된 오프라인 모델 준비 절차에서 동일 정의와 허용 training으로 생성 → 승인된 artifact/manifest 저장 → 프로세스 시작 때 검증/로드 → singleton 수준 재사용 → 추론만 수행하는 분리가 가능하다는 **설계 제안**이다. 이번에는 구현/학습/저장/로드하지 않았다. 저장 포맷·artifact 신뢰 경계(임의 pickle/joblib 금지)도 결정 필요다.

후속 manifest 제안: classifier/vectorizer/labelMap 버전·hash, Python/sklearn 의존성, training/validation hash, frozen testing·원본 분류기·86% 기록 참조 hash, 사전/alias/정규화 버전, parser/pipeline/contract 버전, 허용 후보 버전, 승인한 capabilities·unsupported 규칙, 출처·라이선스·재현 명령. 현재 `parser_version='research-nlu-v1'`, `candidate_version='unverified'` 기본값만으로는 이 manifest를 대신할 수 없다.

실제 모델 연결 이후 **NOT TESTED**인 항목: 규칙 vs ML/2차 판단 충돌, OOS·업무 미지원의 false accept/reject, 조직·날짜·비교/금액 슬롯과 intent 일치, 복수 동작·대화의 모호성, 모델다운/잘못된 반환/schema/version mismatch, cold/warm 추론 비용·메모리·동시성·타임아웃. 새로운 고정 합성 회귀와 승인된 validation 절차를 사용하고 frozen testing을 재튜닝에 쓰지 않아야 한다.

## 7. ERPModuleV2 아키텍처·권한·도구 계약 대조

### 7.1 9계층 배치와 재사용 경계

| ERP 논리 계층 | 현재 연구의 대응 | 연결 전에 필요한 조건 |
| --- | --- | --- |
| 1 UI | main.py의 출력/번호 선택은 연구 CLI | React는 Java API만 호출. Choice는 표시용이며 인증 아님 |
| 2 요청/문맥 관리 | Dialogue의 task/turn/revision은 연구 참조 | Java가 세션 소유 conversation/turn/task와 최신 권한 epoch·취소·TTL 관리. Python 메모리 객체를 운영 세션 저장소로 사용하지 않음 |
| 3 NLU | Nlu/Classifier/Interpretation | 모델중립 ERP Interpretation v1로 명시 매핑. 모델 준비 별도 승인 |
| 4 계획 | required_slots/refresh/상태 전이는 참고 가능 | Java가 허용 슬롯·ID·단위·기간·부족/모호함을 검증하고 typed plan 작성 |
| 5 도구 관리 | 연구 COUNT/LIST 표시 목록뿐 | 실제 고정 registry/handler/schema/version/enabled/readiness 구현 없음. 연구 동작 이름을 toolId로 오인하지 않음 |
| 6 보안 | 항상 false인 연구 게이트·invalidate hook | 기존 Spring Security/LatestPermissionFilter/Emp3Policy 재사용, 사용자 소유권 및 매 실행·결과전 재인가 |
| 7 업무 서비스 | 연구에 연결 없음 | 승인된 도구에서 기존 Java Service 호출. Python 직접 Oracle/SQL 금지 |
| 8 결과 검증 | 실제 결과 없음 | 단위·기간·버전·출처·결측·합성/LIVE·수치 근거 envelope 필요 |
| 9 운영/감사 | CLI/debug, 테스트 결과 | 원문/급여/이름 로그 금지, 민감 조회의 Emp3Audit 내구 성공 전 응답 차단, 안전 오류/metrics |

연구 상태 전이는 합성 입력-이벤트-슬롯-상태-예산의 전이 명세와 동등성 fixture로 Java가 재사용할 수 있다. Python Dialogue를 네트워크 세션 권한 서비스로 노출할 필요는 없다. 동일 의미의 slot/choice event를 Java에서 검증해 처리하고 Python NLU는 후보/근거만 반환하도록 역할을 유지한다. 실제 Java 이식·HTTP API·fixture 파일은 이번에 만들지 않았다.

### 7.2 선택지/해석 계약 차이

- Choice의 필수 11필드(`choiceId`, `kind`, `label`, `targetSlots`, `choiceValue`, `taskId`, `questionId`, `stateRevision`, `candidateVersion`, `enabled`)와 stale/foreign/version 거절은 연구에서 구현·합성 검증됐다.
- 입력/출력에 Python snake_case와 Choice camelCase가 섞여 있다. ERP `InterpretRequest/Interpretation v1`의 requestId/questionRef, contract/model/dictionary/pipeline 버전, toolCandidates/arguments schema, temporal 끝포함 규칙, errors·deadline/cancellation을 모두 갖춘 wire DTO가 아니다. 직렬화해 그대로 연결하면 안 된다.
- ERP 설계 clarification은 Java가 최신 인가 후 이름 후보를 채우는 방식이다. 연구 `allowed_orgs`는 외부 주입된 합성 목록이며 current principal/dataset/asOf 인가를 계산하지 않는다. 주입 후보와 candidateVersion은 Java의 서버 소유 참조로 관리해야 한다.
- 현재 `research_actions=('COUNT','LIST')`는 연구 해석 예시 필터다. 실제 활성 도구 registry의 지원 범위가 아니다. ERP에서는 안전 DTO/인가/감사/상한이 준비된 도구만 추천해야 한다.
- 권한 회수 후 `invalidate_context(nlu=...)`가 연구 상태를 지우는 것은 실제 Python 테스트로 확인했지만 Java/SSE가 그것을 적시에 호출하는 통합은 없다. 운영에서는 세션/권한 epoch와 후보 버전을 함께 갱신하고 늦은 응답·기존 선택지·과거 답변을 무효화해야 한다.
- 자유 입력과 버튼은 최종 동일 정책을 따라야 한다. F01/F02는 그 인수 조건을 현재 만족하지 못하는 사례다.

### 7.3 19개 도구 후보와 실제 기존 서비스

다음은 **기존 업무 진입점 존재의 소스 확인**이며 챗봇 도구 구현 완료가 아니다. Java/React/Python 소스의 chatbot/ToolRegistry/InterpretRequest/NluAdapter/toolId 검색에서는 운영 챗봇 구현을 확인하지 못했고, STATUS도 10-1 설계 완료/10-2 이후 미착수다. 새 handler/등록 시스템을 만들지 않았다. 아래 공통 조건은 전 항목에 적용한다: 서버 고정 handler·typed schema·최신 principal 인가·출력 whitelist·실제 조회 상한·출처/단위·실패 매핑·필요 감사·직접 호출 부정 테스트.

| 후보 | 기존 코드/기능 근거 | 추가 연결 조건(미구현) |
| --- | --- | --- |
| dept.list | DeptService.findAll | DEPT_READ 재사용 + DB 단계 상한/필터 검토 |
| dept.get | DeptService.findById | deptno 검증·동일 읽기 정책·미허용/없음 안전 처리 |
| emp.list | EmpService.findAll | EMP_READ + SAL/COMM 제외 DTO·부서필터/상한 |
| emp.get | EmpService.findById, EmpRestController.Employee | 기존 DTO에 sal/comm 있음. 기본 챗봇 결과에서 명시 제외 |
| emp2.records | Emp2Service.findAll(start,end) | 명시 기간·상한·기록 ID 의미(실직원 ID 아님) |
| emp2.get | Emp2Service.findById | EMP2_READ·단건/개인 점수 최소필드 |
| emp2.statistics | Emp2Service.statistics | sum/average enum, 양끝 포함 기간, 관측분모·그룹 필터 의미 |
| emp2.distribution | analytics 기존 controller/client 경로 목록 및 도구 설계 | 기존 내부 Python 계약·키/loopback·점수/본문/구간 상한을 후속 실행 검증 |
| emp3.dictionary | Emp3Service.dictionary | 인가된 최소 사전만, 물리/보안 필드 노출 억제 |
| emp3.records | Emp3Service.list, Emp3Controller.list | capability/행/필드/기간·페이지·감사. 보안 자원 금지 |
| emp3.chart | Emp3Workspace.chart, Emp3Controller.chart | dataset/asOf, HR_PROFILE_READ, 허용 노드와 현재 인가 재확인 |
| emp3.preview | Emp3EvaluationService.preview | 정확 appraisal/배정 인가·임시/기본/실측 구분·감사 |
| emp3.analysis | Emp3Analysis.report | 평가+프로필·모델/기간/비교·허용 집계·감사 |
| emp3.economics | Emp3EvaluationService.economics | 평가/급여/원가 행·기간 교집합, 통화/발생액·감사 |
| emp3.observations | Emp3Insights.observations | 평가 권한·관측 단위·기존 페이지·감사 |
| emp3.manpower | Emp3Insights.manpower | 시점+기간/출처, HR 및 필요 경제 권한 교집합 |
| emp3.contribution | Emp3Insights.contributionTrace | 승인 배분·원가/평가 권한·전체성과와 개인귀속 구분 |
| emp3.sensitivity | Emp3Insights.sensitivity | 비영속 POST만, CSRF/가중치 범위·모델·동일집단·감사 |
| emp3.detail | Emp3Service.detail/Emp3Analysis.exact | 관리 inspect·정확한 행·민감필드; 기본 disabled 유지 |

`LatestPermissionFilter.doFilterInternal`은 최신 계정 상태/authority를 재검사하며 DB 오류 시 503으로 fail closed한다. SecurityConfig의 `permissionAccess`는 private HTTP 경로 인가이고, DeptService/EmpService.findAll 자체에는 같은 인가가 없다. 챗봇 도구가 Service를 직접 호출할 때 HTTP 정책을 빠뜨리면 안 된다. SecurityConfig의 특정 SSE 완료 디스패치용 permitAll 분기를 ERP API 전체 공개로 오인하지 않았다.

`Emp3Policy.require` 15–29는 현재 계정·현재/요청기간 grant·dataset/ORG/SELF/ASSIGNED 매핑을 검사한다. `Emp3Service.detail`은 응답전 재인가/필드 보호/감사를 호출하며, 평가 economics는 보수·원가·평가 교집합을 확인한다. `Emp3Audit.read`는 append 실패/비활성 시 SERVICE_UNAVAILABLE로 응답을 막는 구현이다. 이것을 일반 best-effort AuditTrail로 대체해서는 안 된다. 이번에는 해당 메서드를 호출하지 않아 감사 쓰기가 없었다.

### 7.4 실제 연결을 막는 준비 조건

1. 확정된 연구→ERP DTO/단위/기간/버전 매핑 없음. 19개 도구는 설계 후보이고 공통 registry/handler·계획/결과 envelope는 없음.
2. 운영 Java 세션 소유권·최신 권한 epoch·선택지 무효화·민감 필드 whitelist·감사 실패 차단을 챗봇 경로에 연결한 구현/인수 증거 없음.
3. 실제 분류 모델 artifact/승인 pipeline/오류·성능 검증 없음. 규칙 연구를 계속할 수는 있지만 이를 TF-IDF 통합 완료로 볼 수 없음.
4. F01/F02의 연구 조직 확정 결함과 F03/F04의 상태 계약 차이가 남아 있다.

실제 로그인·인증·권한 회수·행/필드/기간·동시성·CSRF·감사·실데이터 정확성은 모두 NOT TESTED. 소스 대조가 이 공백을 채우지 않는다. 지금 실데이터 연결을 승인할 근거는 없다.

## 8. 위험도별 미해결 문제

위험도는 다음 작업의 순서를 정하기 위한 분류이며 실행 사고가 났다는 뜻이 아니다. 현재 연구는 executor/외부 연결이 없고 게이트가 항상 false여서, 이번 범위에서 즉시 악용되는 운영 P0 결함은 확인하지 못했다. **운영 인가·감사 없이 연구 결과를 실행 허가로 승격하는 것은 P0 연결 차단 조건**이며, 이 조건을 충족하기 전 실제 ERP 활성화는 금지해야 한다. 오프라인 연구 후속 작업을 진행하기 위해 모든 ERP 구현을 먼저 만들라는 뜻은 아니다.

| ID/중요도 | 유형 | 미해결·조치 경계 |
| --- | --- | --- |
| F01 P1 | 현재 연구 구조 결함 | 조직 선택 클릭/텍스트의 확정 슬롯 소실 차이. 통합 전 같은 전이 규칙 필요 |
| F02 P1 | 현재 연구 구조 결함 | 표시 밖 동명 ID가 있으면 이름만으로 자동 확정. 전체 허용 후보 기준 모호성 보존 필요 |
| F03 P1 | 현재 기능/계약 | 짧은 주제 입력이 후보를 바꾸지 않은 사실과 실제 보류 후보가 안내되지 않음. 의미 정책 확정 필요 |
| F04 P1 | 현재 설계·테스트 계약 | task별 초기화와 전환 episode 예산 계승 표현의 불일치. R29/S04와 최신 의도를 함께 검토해야 함 |
| M01 P1 | 실제 모델 미연결 | artifact/manifest/승인·로드·추론 검증 절차 없음. 별도 승인 필요 |
| I01 P1, 보안 우회 시 P0 | ERP 신규 구현 | typed DTO, 소유권/인가/후보 epoch, registry·safe DTO·내구 감사·상한 없음. 실제 연결 전 별도 구현/부정 인수 필요 |
| U01 P2 | UX | 예산 표시 `questions_asked`와 budget_used의 차이 설명, 직접 입력 안내·후보 유지 설명 개선 후보 |
| U02 P2 | 연구 유지관리 | 기본 parser/candidate 버전이 고정/미검증 문자열. 배포 manifest와 호환성 계약으로 교체할 때 기준 필요 |

새 정규식/파일/프레임워크를 계속 추가하는 방식은 권고하지 않는다. 전체 리팩터링, 모델 학습과 Java 연결의 동시 착수도 권고하지 않는다.

## 9. 다음 단계 최소 권장 작업

**한 가지 권고: 조직 후보 확정의 공통 전이 계약 보강(F01/F02).** 이번 보고서 작성으로 그 구현을 승인하거나 시작하지 않았다.

- 이유: 현재 66개가 통과해도 확정 조직이 소실되거나 동명 ID가 잘못 선택되는 구체적 재현이 있다. 실제 모델이나 DB 없이 가장 작은 범위에서 해결·검증할 수 있다.
- 범위: 기존 `dialogue.py`의 조직 확정 경로와 `tests/test_contract.py`만. 클릭/텍스트가 동일한 확정 함수·불변식을 따르게 하고, 전체 허용 후보에 동명이 있으면 안정 ID 확인 전 자동 확정하지 않도록 한다. 이미 확인된 조직을 보존하거나, 복수 조직 미지원이면 명시 보류한다. 새 복수 조직 업무 실행 기능은 만들지 않는다.
- 선행 조건: 사용자 후속 구현 승인, 기존 66개/동결 해시 확보. 복수 조직을 조용히 단일화하지 않는 안전한 정책을 명시한다. 모델/ERP/Oracle 접근 불필요.
- 완료 기준: 기존 66개 기준 유지, F01의 동일 입력에서 버튼/자유 입력 결과 동등, 기존 confirmed 슬롯 비의도적 소실 0, F02에서 표시 밖 동명 ID가 있어도 이름만으로 미확정 유지·ID 선택 성공, stale/foreign/version·재질문 한도 유지, gate=false, 원본·데이터 해시 보존.
- 하지 않을 일: 모델 생성/학습/저장, testing 재평가, ERP API/registry/React/권한 신규 구현, F03/F04 및 모든 UX 개선의 동시 해결. 나머지는 이번 보고서의 후속 결정 사항으로 남긴다.

## 10. 변경·보존 확인

허용된 신규 산출물은 이 보고서 하나다: `C:\PythonStudy\Condamin\ERPChatbotResearch\docs\02_17_5_acceptance_review.md`.

- 기존 연구 소스/테스트/실험/CSV/독립시험 기록 변경 없음. 신규 Python/CSV/UI/실험 파일 없음. 기존 기준 파일 83개의 최종 SHA-256/목록 비교 결과는 아래 종료 확인에 기록한다.
- ERP는 읽기 전용 조사만 수행했다. 시작/종료 Git HEAD·작업트리 상태와 관련 문서/Java 파일 해시 표본을 비교한다. 전체 ignored 파일 불변이나 Oracle 데이터 스냅샷 검증을 수행했다고 주장하지 않는다.
- Oracle 접속·DDL/DML·실계정/감사 쓰기·서버 시작/재시작/배포·외부 AI API·모델 설치/학습/저장·testing 예측 없음. commit/push도 수행하지 않았다.
- 검증 FAIL 발견은 F01/F02로 명시했으며 기존 66개 PASS를 전체 요구사항 충족으로 바꾸지 않았다. F03/F04는 관찰된 계약 공백이다. 미검증 Java 기능은 NOT TESTED로 유지한다.

### 종료 확인

최종 비교 PASS: 기존 연구 기준 83개 파일 모두 동일 SHA-256, 기존 파일 변경/삭제 0개, 추가 파일은 이 보고서 1개뿐이다. ERP 관련 문서/코드 모니터링 55개 모두 동일 SHA-256이며 종료 Git 작업트리도 clean, HEAD `2a5b9ca192be8cf1a3b86f923610086834f2be36`로 시작과 같다. 이 55개는 해시 비교 표본이며 모두를 정독했다고 주장하지 않는다. 보고서 본문의 SHA-256 값은 실제 파일에서 계산했다.

검증/보고 단계에서 종료한다. 후속 구현·모델 학습·ERP 연결은 시작하지 않았다.
