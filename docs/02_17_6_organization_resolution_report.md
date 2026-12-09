# ERP 챗봇 연구 02-17-6 — 조직 후보 확정 경로 통합 결과

작업일: 2026-12-09 (Asia/Seoul). **완료: F01/F02 수정, 기존 66개 + 신규 10개 = 76 PASS / 0 FAIL / 0 ERROR / 0 SKIP.** 실제 ERP 실행/권한 검증이 아닌 합성 연구 계약 검증이다. 02-17-7·모델 연결·ERP 10-2는 시작하지 않는다.

## 1. 작업 목적 및 기준 상태

대상은 `C:\PythonStudy\Condamin\ERPChatbotResearch`. 02-17-5 인수 보고서를 읽고 F01/F02만 수정했다. 기존 보고서의 실행시간 0.574초/66 PASS는 과거 기준으로 재사용하고, 변경 후에는 전체 회귀검증을 실제 재실행했다.

시작 파일 기준은 84개: 02-17-5 이전 83개 + `docs/02_17_5_acceptance_review.md` 1개. `.idea`, `__pycache__`, `.git`은 파일 무결성 집계에서 제외했다. 이 기준 목록의 SHA-256을 작업 시작 때 메모리에 확보했으며 별도 manifest/실험 파일을 생성하지 않았다.

ERPModuleV2의 기준 HEAD는 `2a5b9ca192be8cf1a3b86f923610086834f2be36`. 이번 연구 작업에서 ERP 소스/설정·DB·서버는 변경하거나 실행하지 않았다. ERP의 문서 갱신 일반 규칙보다 이번 사용자의 수정 파일 제한·ERP 변경 금지를 우선한다.

시작 SHA-256:

| 파일 | 작업 전 SHA-256 |
| --- | --- |
| dialogue.py | f841b877834308e28a86ef1906454c3c37bce8a74558b9ed325aa87ccb4c0563 |
| tests/test_contract.py | 30d5f43f27f3aeff1b717e135bb16e0c9c6c6b264aa9195294fe3a215afb4970 |
| nlu.py | 4070f25560ebe76615765e00eaa9658c9ebfa5991c3506e06a49b41965666287 |
| main.py | 3fe9d42c216d9284cdaee88a6462a4b102b45194831d83906a7f88537ff3e188 |
| docs/02_17_5_acceptance_review.md | f0a4286f0413a0490a3ac096b763c8a1a11d280b433fe0e228a24a4a1c2f6209 |

## 2. 조사한 파일 및 관련 함수

- `docs/02_17_5_acceptance_review.md`: 코드 구조/66개 결과/F01・F02/미해결 문제/최소 작업/보존 기준을 확인했다.
- `dialogue.py`: `_organization_answer`, `_confirm_organization`, `choose`의 ORG 경로, `_process`의 blocked 조직 복구, `_decorate`의 후보 3개 표시, task/예산·버전·중복 요청 계약.
- `nlu.py` 읽기 전용: 모듈 함수 `resolve_org(name, allowed_orgs)` 316–325, `Organization/Entity`, 허용 후보 주입과 필수 슬롯 검사. 이전 문서의 `Nlu.resolve_org` 표현과 달리 실제로는 모듈 수준 함수다.
- `main.py` 읽기 전용: 번호를 기존 choose 계약으로 전달하는 CLI. CLI에 조직 정책을 추가하지 않았다.
- `tests/test_contract.py`: 기존 R/S/T 66개를 보존하고 OrganizationResolutionTests에 신규 테스트를 추가했다.

SOURCE REVIEW: 버튼 입력의 소속/버전/허용 목록 검사는 기존 `choose`를 재사용하고, 자유 입력의 후보 해석과 최종 확정은 아래 공통 정책으로 연결했다. 질문마다 정규식/조건을 추가하지 않았다.

## 3. F01 수정 전 재현 결과와 실제 원인

fixture는 SYNTHETIC ID1 기획실, ID2 연구실, ID3 영업부, ID4 생산팀이다. 신규 `test_V01_multi_org_click_and_text_preserve_confirmed`를 먼저 추가하여 기존 소스에서 실행했다.

`기획실 영업분 인원은?` → ENTITY_CONFIRMATION_REQUIRED, `[기획실(selected=1), 영업분(unselected)]`, COUNT, 예산1.

- 버튼 영업부: 수정 전 `[3]`, 예산2. 기대 `[1,3]`에 대해 FAIL.
- 직접 입력 영업부: 기존 조사와 동일하게 기존 selected 조직을 보존하는 경로다. 수정 후 신규 테스트가 양 경로를 직접 비교한다.
- 실패 출력: `AssertionError: Lists differ: ['3'] != ['1', '3']`.

실제 원인(SOURCE REVIEW): `_organization_answer`는 기존 selected 엔티티 뒤에 선택 결과를 추가하지만 `_confirm_organization`은 배열 전체를 선택한 1개로 대체했다. 버튼의 ORG 분기가 후자를 호출하여 이미 확인된 기획실을 삭제했다.

## 4. F02 수정 전 재현 결과와 실제 원인

fixture는 SYNTHETIC `(1,기획실), (2,영업부), (3,생산팀), (9,기획실)`이다. 신규 `test_V04_hidden_duplicate_name_must_remain_unconfirmed`를 수정 전에 실행했다.

`영업분 인원은?`의 실제 표시 ID는 `[2,1,3]`, ID9는 화면 밖이었다. 이어 `기획실` 입력 시 기존 코드는 ID1을 선택하고 CLARIFICATION_REQUIRED로 진행했다. ENTITY_CONFIRMATION_REQUIRED/미확정 유지를 요구한 테스트가 FAIL했다.

실제 원인(SOURCE REVIEW): `_organization_answer`가 `_choices`에 들어 있는 visible 조직만으로 이름의 유일성을 판단했다. 전체 허용 후보에서 이름 중복을 보존하는 `resolve_org`를 사용하지 않았다. 표시 3개 제한 자체는 결함이 아니므로 변경하지 않았다.

수정 전 두 결함 테스트 실행: 2 tests / 0 PASS / 2 FAIL / 0 ERROR / 0 SKIP, 0.022초, 종료 코드1. 66개 전체 테스트를 수정 전 다시 반복한 결과로 오인하지 않는다.

## 5. 공통 조직 확정 계약

1. 버튼: 기존 선택지 ID/task/question/stateRevision/candidateVersion/enabled 검증 후 서버가 보유한 typed 조직을 전달한다. 문구를 NLU로 재분류하지 않는다.
2. 직접 입력: 전체 주입 허용 목록에서 dataset/ID → 유일한 bare ID → 기존 `resolve_org`의 정확한 이름 결과 순서로 식별한다. 이름이 모호하면 확정하지 않고 기존 후보 선택 계약으로 되돌린다. bare ID도 dataset 간 중복이면 확정하지 않는다.
3. 최종 `_confirm_organization`은 현재 task 상태(ACTIVE/BLOCKED), 허용 조직 membership, 초안 candidate_version, pending 조직 확인 질문을 검증한다. 소속/리비전 검증은 해당 입력 진입점의 기존 처리를 유지한다.
4. `_organization_target`은 미확정 엔티티가 하나면 그것을, 여러 개라면 선택 조직을 후보로 갖는 엔티티가 정확히 하나일 때만 대상을 찾는다. 대상을 특정하지 못하면 임의로 여러 조건을 지우지 않고 보류한다.
5. 지정한 미확정 엔티티 하나만 대체한다. 이미 확정된 다른 조직과 다른 미확정 조직은 유지한다. `(dataset,id)`가 이미 확정되어 있으면 중복 추가하지 않는다.
6. 공통 확정 후 기존 `_advance`/`refresh`로 남은 필수 조건만 확인한다. 기존 재질문 예산·한도·전환·취소·재시작 정책을 재사용한다.
7. 모든 실행 게이트는 false다. 복수 조직을 파싱 초안에 보존하는 것이 복수 조직 업무 조회/합산/비교 기능을 새로 구현했다는 뜻은 아니다.

## 6. 실제 수정 내용 및 변경 이유

`dialogue.py`만 런타임 소스로 수정했다.

- 기존 nlu의 모듈 함수 `resolve_org`를 import하여 읽기 전용 NLU의 정확/동명 탐색을 재사용했다.
- `_organization_answer`: visible 목록 기반 식별을 제거하고 전체 허용 후보를 사용한다. 동명 이름이면 미확정 Entity로 유지하고 해당 후보들을 기존 `_advance`에서 제시한다. 명확한 이름/ID/기존 단일 후보 동의는 공통 `_confirm_organization`을 호출한다. 기존 `응 작년 말 FTE` 같은 복합 답변 처리도 유지한다.
- 작은 내부 함수 `_organization_target`을 추가했다. 이는 전체 프레임워크/새 클래스가 아니라 어떤 미확정 언급을 바꿀 수 있는지 결정하는 공통 보조 함수다.
- `_confirm_organization`: membership/상태/후보 버전 검사와 기존 조직 보존·중복 방지를 구현했다. 버튼과 직접 입력이 같은 정책을 사용한다.
- `choose`의 턴 캐시/버전 처리나 `_independent`/`_ask_switch`/예산 정책은 리팩터링하지 않았다. 표시 제한/신규 검색·페이지 UI/모델·업무 executor도 변경하지 않았다.

## 7. 수정 전·후 버튼 선택과 직접 입력 결과 비교

| 입력/경로 | 수정 전 | 수정 후 실제 검증 |
| --- | --- | --- |
| F01 영업부 버튼 | 조직 `[3]`, COUNT, 예산2 | 조직 `[1,3]`, COUNT, 예산2 |
| F01 영업부 직접 입력 | 조직 `[1,3]`, COUNT, 예산2 | 조직 `[1,3]`, COUNT, 예산2 |
| F02 이름 기획실 | ID1 자동 확정 | selected 없음, 후보 ID1/ID9, ENTITY_CONFIRMATION_REQUIRED, 예산2 |
| F02 이후 `9` 또는 `SYNTHETIC/9` | 수정 전 검증하지 않음 | ID9만 선택, COUNT 유지, gate=false |
| F02 이후 ID9 버튼 | 수정 전 검증하지 않음 | ID9만 선택, COUNT 유지, gate=false |

V01/V12는 서로 다른 task/question UUID를 비교하지 않고 조직 ID·동작·대상·기간/기준일·계산 기준·필터·누락/충돌·상태·예산의 의미상 결과를 비교했다.

CLI 실제 실행: condamin Python의 기존 `main.py --demo --as-of 2026-12-09`에 `기획실 영업분 인원은? → 2 → exit`를 stdin으로 전달했다. 이 목록에서 2번은 영업부였으며 선택 후 `조직: 기획실, 영업부`, `조회: 인원수`, 남은 `기준일 / 계산 기준`, 예산2/3을 확인했다. 앞서 3번(연구실)을 선택한 별도 실행도 기획실+연구실을 보존했다. 번호를 고정 의미 ID로 간주하지 않는다.

## 8. 표시 목록 밖 동명 조직 처리 결과

V04는 최초 visible ID가 정확히 `[2,1,3]`임을 검사하여 실제 결함 조건을 고정했다. 이름 기획실의 모호성은 전체 허용 후보를 재사용해 판단하며, 기존 후보 표시 로직이 ID1/ID9를 식별 가능한 label/ID로 제시한다. 표시 개수는 그대로 최대3이다.

inline 실제 실행: `영업분 인원은?` → ENTITY_CONFIRMATION_REQUIRED/예산1, `기획실` → ENTITY_CONFIRMATION_REQUIRED/미확정/예산2, `SYNTHETIC/9` → ID9 선택/CLARIFICATION_REQUIRED/예산3. 이때 COUNT의 기준일·계산 기준은 아직 누락이므로 실행 준비 완료로 보고하지 않는다.

V05는 동명 이름을 ID9의 버튼/bare ID/dataset-ID로 명확하게 선택하는 경로와, 서로 다른 dataset의 같은 bare ID `X`는 보류하고 `B/X`로 구분하는 경우를 검증했다. 이 ID 확인은 연구 허용 목록 검증이며 실제 ERP 권한 검증이 아니다.

## 9. 기존 조건 및 상태 보존 결과

- V12: 날짜 기준 COUNT/FTE 질문 및 기간·월급 500만원 LT 필터/LIST/FTE 질문에서 조직 확정 전후 `operations`, `targets`, `as_of`, `period`, `measures`, `filters`, `pay_basis`가 동일함을 검사했다. Decimal 비교값·업무 기간을 바꾸지 않았다.
- V13: 두 미확정 언급 중 영업부를 확인해도 나머지 기힉실 언급이 원형 그대로 남으며 추가 조직 확인을 유지한다.
- V16: 선택한 조직이 이미 확정 목록에 있어도 중복 추가하지 않는다. 동일 turnId 재전송은 같은 Reply이고 예산은 증가하지 않는다. 오래된 선택지의 새 요청은 거절된다.
- V09/V17: 다른 task/question/Dialogue, stale stateRevision/candidateVersion, 현재 allowlist에서 사라진 조직은 거절되고 snapshot은 변하지 않는다.
- V15: 모호한 이름 반복은 예산2→3→한도 종료이며 네 번째 확인 질문이 없다. 기존 R/S/T의 예산/종료/새 task/취소 검증도 모두 통과했다.

## 10. 기존 테스트 및 신규 테스트 결과

실제 사용 인터프리터는 IDE 설정의 `~\.conda\envs\condamin`을 확인하여 선택했다.

- 경로: `C:\Users\User\.conda\envs\condamin\python.exe`
- 버전: Python **3.12.16**, Anaconda, Windows AMD64.
- PATH 기본 Python은 `C:\Python312\python.exe` 3.12.10(이전 02-17-5 환경)이었으나 이번 전체 테스트는 condamin을 우선 사용했다. PATH에서 conda 명령은 확인되지 않아 IDE 설정의 실제 python.exe 경로로 실행했다. 환경 설치/변경은 없었다.

```powershell
$env:PYTHONIOENCODING='utf-8'
$env:PYTHONDONTWRITEBYTECODE='1'
& 'C:\Users\User\.conda\envs\condamin\python.exe' -B -m unittest discover -s tests -p test_contract.py -v
```

| 구분 | 메서드 수 | PASS | FAIL | ERROR | SKIP |
| --- | ---: | ---: | ---: | ---: | ---: |
| 기존 R01–R36 | 36 | 36 | 0 | 0 | 0 |
| 기존 S01–S24 | 24 | 24 | 0 | 0 | 0 |
| 기존 T01–T06 | 6 | 6 | 0 | 0 | 0 |
| 기존 합계 | 66 | 66 | 0 | 0 | 0 |
| 신규 OrganizationResolutionTests | 10 | 10 | 0 | 0 | 0 |
| 전체 | 76 | 76 | 0 | 0 | 0 |

실제 최종 출력: `Ran 76 tests in 0.734s`, `OK`, 종료 코드0. 중간 신규 10개 검증도 `Ran 10 tests in 0.049s / OK`였다. 마지막 전체 검증으로 최종 판정했으며 문서 작성 후 코드가 바뀌지 않아 같은 전체 검증을 다시 반복하지 않는다. subTest/여러 assert를 별도 테스트로 세지 않았다.

신규 테스트의 실제 이름:

- `test_V01_multi_org_click_and_text_preserve_confirmed` (현재 1018행): PASS
- `test_V04_hidden_duplicate_name_must_remain_unconfirmed` (현재 1033행): PASS
- `test_V05_duplicate_stable_ids_and_dataset_boundaries` (현재 1048행): PASS
- `test_V06_unique_name_outside_display_and_invalid_input` (현재 1069행): PASS
- `test_V09_stale_foreign_and_versioned_org_choices` (현재 1095행): PASS
- `test_V12_all_non_organization_conditions_preserved` (현재 1118행): PASS
- `test_V13_other_unresolved_organization_is_preserved` (현재 1137행): PASS
- `test_V15_ambiguity_repeats_are_bounded` (현재 1150행): PASS
- `test_V16_duplicate_selection_and_replay` (현재 1165행): PASS
- `test_V17_current_allowlist_and_candidate_epoch_required` (현재 1182행): PASS

검증 요구사항 재사용 지도:

| 요구사항 | 실제 근거 |
| --- | --- |
| V01/V02/V03 | 신규 V01, V12: F01 및 클릭/텍스트 의미 동등·기존 확정 조직 보존 |
| V04 | 신규 V04: 표시 밖 동명 후보 결함 고정 |
| V05 | 신규 V05: ID9·dataset/ID·버튼 명확 선택 |
| V06/V07/V08 | 신규 V06: 유일 이름/표시 밖 유일 이름/잘못된 ID, 기존 S10/S12/S14 허용 후보/없는 후보 |
| V09/V10/V11 | 신규 V09/V17, 기존 S18/S19: stale/foreign/version/current allowlist |
| V12 | 신규 V12: 동작/기간/날짜/금액/계산 기준 보존 |
| V13/V14 | 신규 V13/V04 및 기존 R13/R14: 미확정 조건 남으면 확인 유지 |
| V15 | 신규 V15, 기존 R25–R30/S04/S05/T01–T06: 한도·마지막 답변·종료/재시작 |
| V16 | 신규 V16, 기존 S20: 중복 추가 방지·재전송/예산 불변 |
| V17 | 신규 각 테스트 gate=false assert, 기존 R31–R34/S24: 비실행 경계 |

## 11. 실제 검증과 모의 검증의 구분

- PASS: Python 실제 조직 탐색·상태 전이·예산·선택지·캐시 테스트, 합성 CLI 실행, 파일 SHA 비교.
- SOURCE REVIEW: 공통 조직 확정 함수의 상태/버전/membership 검사, NLU 재사용과 변경 범위 확인.
- MOCK/합성: 조직 데이터·가짜 분류기·invalidate_context/ExecutionGate는 연구용이며, S24의 실행 감사 hook은 지정 합성 경로에서 외부 호출/쓰기 없음만 검증한다.
- NOT TESTED: 실제 Java 세션/최신 권한/행·필드·기간/감사/업무 도구/실데이터 정답·브라우저·SSE 연계. 연구용 허용 목록 테스트를 실서비스 권한 PASS라고 표현하지 않는다.

## 12. 변경 파일 목록

| 구분 | 절대경로 | 이유 |
| --- | --- | --- |
| 수정 | `C:\PythonStudy\Condamin\ERPChatbotResearch\dialogue.py` | 공통 확정 경로·전체 허용 후보 기반 식별·조직 보존 |
| 수정 | `C:\PythonStudy\Condamin\ERPChatbotResearch\tests\test_contract.py` | 기존 66개 유지, 신규 10개 고정 회귀 추가 |
| 신규 | `C:\PythonStudy\Condamin\ERPChatbotResearch\docs\02_17_6_organization_resolution_report.md` | 지정 작업 결과 보고서 |

런타임 함수 위치(현재 AST 기준):

- `dialogue.py:_organization_answer` 240–280행
- `dialogue.py:_organization_target` 488–495행
- `dialogue.py:_confirm_organization` 497–517행
- `dialogue.py:choose` 519–574행

## 13. 변경 허용 범위 밖 파일의 해시 보존 결과

최종 비교: 기준 84개 중 승인된 dialogue.py 및 tests/test_contract.py만 변경, 나머지 82개 해시 동일, 삭제 0개. 추가 파일은 지정 보고서 1개뿐이다. `nlu.py`, `main.py`, 기존 보고서는 읽기 전용이며 수정하지 않았다. 새 Python/CSV/모델/UI/manifest 파일을 생성하지 않았다. 비교 제외 IDE/cache 영역 전체의 불변까지 주장하지 않는다.

## 14. 기존 연구 데이터 및 독립시험 결과 보존 여부

training/validation/testing, 동결 분류기 원본, 02-15/02-16 실험, 73/100·86/100 기록은 기존 해시를 보존한다. R36도 동결 파일 SHA와 추출 정의를 실제 비교하여 PASS했다. `testing.csv`는 해시에만 사용했고 재평가·오답 탐색·튜닝하지 않았다. 모델 생성/학습/저장/로드/외부 AI API는 수행하지 않았다.

기존 73/100과 86/100은 별도 독립 의도 분류 시험의 과거 기록이다. 이번 계약 테스트 결과나 현재 대화 전체 정확도로 환산하지 않는다.

## 15. F03·F04 등 미해결 문제

- F03: 짧은 새 주제와 실제 보류 후보/안내의 차이. `_independent`, `_ask_switch` 정책을 변경하지 않았다.
- F04: task questions_asked와 전환 episode에서 계승하는 budget_used의 차이. 기존 R29/S04 기준을 유지했다.
- M01: 실제 모델/artifact 미연결. I01: 운영 DTO/registry/Java 인가·감사 연결 미구현.
- U01: 안내/예산 표시, U02: model/dictionary/parser 버전 운영 계약은 후속으로 남긴다.

이번 작업에서 이 항목을 해결했다고 보고하지 않으며 별개 문제를 포함한 리팩터링도 수행하지 않았다.

## 16. 실제 ERP 연동 및 보안 미검증 항목

실제 ERP 인증·세션 소유권·최신 권한·후보 epoch·행/필드/기간·필수 감사·업무 실행은 NOT TESTED. 모든 연구 실행 게이트는 false 유지다. 조직 두 개를 보존하는 초안이 생겨도 복수 조직 실조회/집계/비교를 실행하지 않는다.

ERPModuleV1에 접근/변경하지 않았고 ERPModuleV2 소스/문서·Oracle·실계정/권한·감사·서버·배포를 변경하지 않았다. ERP는 상태 확인용 Git 읽기만 수행했다. 신규 Java handler/React UI/실제 분류 모델 연계를 구현하지 않았다. 02-17-7 및 ERP 10-2는 미착수다.

## 17. 다음 단계 최소 권장 작업 하나

**F03의 전환 후보 안내 계약 정리**만 권고한다. 현재 전환 후보가 무엇인지와 짧은 입력을 확정하지 않은 사실을 명확히 알리는 최소 범위다. 동의/거절 대상의 혼동이 남아 있다는 기존 인수 관찰을 근거로 한다. 선행 조건은 별도 사용자 승인과 현재 76개/해시 기준 확보다. 완료 조건은 후보/미확정 입력의 안내가 실제 상태와 일치하고 전환 거절 복원·기존 예산·gate=false가 유지되는 고정 검증이다. F04·모델 학습·ERP 연결·새 자연어 규칙을 함께 착수하지 않는다.

### 종료 확인

최종 목록/해시 비교 PASS: 기준 84개 중 허용된 소스/테스트 2개만 변경, 나머지 82개 SHA-256 동일, 삭제 0개, 신규 파일은 이 보고서 1개. nlu.py/main.py/이전 보고서/동결 분류기/모든 기존 CSV와 독립시험 기록 보존. ERPModuleV2 Git 작업트리는 clean, HEAD는 기준 2a5b9ca192be8cf1a3b86f923610086834f2be36과 동일했다. ERP/V1/Oracle 변경·실제 보안 인수는 수행하지 않았다. 02-17-6에서 종료하며 후속 구현은 시작하지 않는다.
