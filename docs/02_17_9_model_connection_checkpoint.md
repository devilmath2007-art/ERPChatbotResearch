# 02-17-9 — M01 저장 모델 준비·연결 완료

기준일: 2026-12-10 (Asia/Seoul). 기준 commit fd8b8f63039d35aec538fe30432a8612ac3b87fb. M01 재개·완료. 아래1~4항은 최초 중단 근거를 보존한 역사 기록이며, 최신 승인·결과는5항을 따른다.

## 1. 승인·범위

최신 사용자 지시로 기존 저장 TF-IDF + LinearSVC 모델의 로드·질문 처리 연결만 승인됐다. 재학습/튜닝/데이터 변경은 금지이며, 모델이 없으면 원인·최소 해결 방안을 보고하고 중단한다. I01·ERP/Oracle·외부 AI는 미승인이다.

## 2. 확인 근거

- 시작 작업트리 깨끗함, HEAD와 원격 main이 기준 commit에 일치.
- 프로젝트 내부 models/ 및 results/ 파일 0개. 프로젝트 내부 재귀 파일명 확인에서 .pkl/.pickle/.joblib/.skops/.onnx artifact 0개. 외부 경로의 모델 존재 여부는 미확인.
- docs/02_17_5_acceptance_review.md의 M01 관련 부분도 저장 artifact 없음으로 기록한다.
- experiments/02_15_3_entity_operation.py:27~35는 문자 TF-IDF ngram(2,4) + LinearSVC(random_state=42)를 정의하고 training.csv로 fit한다. 저장/로드 절차는 없다. 소스만 읽고 실행/import하지 않았다.
- experiments/02_16_1_local_chat.py:7~16은 위 파일을 runpy로 실행한 뒤 state[model]을 얻는다. 저장 모델 재사용이 아니라 매 실행 학습이므로 현재 금지 조건에서 사용할 수 없다.
- nlu.py의 Classifier.predict(list[str]) 주입 인터페이스 및 Nlu.analyze의 first_intent → second_stage → 슬롯/refresh 경로는 이미 존재한다. main.py는 모델 미주입 Nlu를 Dialogue에 전달한다. 예측 예외/미등록 라벨의 운영 실패 처리는 실제 모델 연결 때 관련 계약 검증이 필요하다.
- 기존 73/100·86/100은 과거 독립 의도 분류 기록이며 현재 실모델 추론이나 챗봇 성공률이 아니다. 평가 데이터/과거 실험을 실행하지 않았다.

## 3. 변경·검증

변경 파일은 이 체크포인트와 C:/PythonStudy/Condamin/ERPChatbotResearch/docs/STATUS.md 두 문서뿐이다. 코드·테스트·학습/평가 자료·모델·ERP는 변경하지 않았다.

SOURCE REVIEW: 저장 artifact 부재와 기존 재학습 경로 확인. 실제 모델 로드/자연어 예측/대화 전달/오류·전환·예산의 실모델 테스트는 NOT TESTED(모델 부재). 신규 테스트 실행 없음; PASS/FAIL/ERROR/SKIP 집계 없음. 기존 88 PASS는 fd8b8f6의 유효한 회귀 기록으로만 재사용하며 이번 실행 결과가 아니다.

## 4. 최소 해결·재개 조건

우선 기존 학습 완료 artifact가 별도 위치/백업에 있다면 그 정확한 경로와 출처·의존성 정보를 확인한다. 신뢰 가능한 기존 TF-IDF vectorizer + LinearSVC pipeline artifact가 확보되어야 로드/연결을 재개할 수 있다. 임의 pickle/joblib을 실행하지 않는다.

기존 artifact가 없다면 현 승인 범위로 해결할 수 없다. 별도 승인으로 동결 training만 사용해 동일 정의로 1회 학습·저장하는 준비 단계가 필요하다. validation/testing을 학습에 넣거나 평가를 반복해 튜닝하지 않는다. 이번에는 이 준비 단계를 구현/실행하지 않았다.

## 5. 저장·다음 한 동작

로컬 문서 저장만 수행. M01 정상 완료 조건 불충족으로 commit/push하지 않았다. 다음 한 동작은 기존 저장 artifact의 정확한 위치/출처 확인 또는 별도 모델 준비 승인이다. M01 미완료, I01 착수 불가·미착수, gate=false 유지. F01~F04는 기존 완료 상태 유지.


**재개 체크포인트 — 2026-12-10**

최신 사용자 승인으로 동결 training 300개만 기존 설정으로 1회 fit·저장·로드를 수행했다. 이전 재학습 금지/모델 부재 중단은 이번 준비 범위에 한해 대체된다. validation/testing 각100개는 학습에 사용하지 않았다. 해시 일치·질문 exact overlap0 확인.

저장: models/intent-v1.joblib(46,107 bytes) + models/intent-v1.json. Python3.12.16/scikit-learn1.9.1. 저장 전후 validation/testing 총200개 예측 일치. validation 73/100→2차판단97/100, testing 73/100→86/100으로 과거 독립시험 재현. fit1회이며 재실행/튜닝하지 않는다. 생성 코드는 prepare_model.py(기존 artifact 있으면 중단), 로드는 model_store.py(고정 로컬 경로/해시/버전/구조 검증). CLI·NLU 연결/실패 처리·테스트 완료. I01 미착수.

실행: `C:/Users/User/.conda/envs/condamin/python.exe -B main.py --model --demo --as-of 2026-12-10` (`--debug`로 의도 포함 구조화 결과). --model은 시작 때 검증된 저장 모델을1회 로드·주입하며 fit하지 않는다. 플래그 없는 기존 규칙 모드는 그대로 유지한다. 임의 경로 인수는 받지 않으며 모델·manifest의 고정 로컬 경로/리다이렉트/해시/라벨/의존성/구조를 검증한다. joblib은 신뢰된 로컬 생성물만 허용하며 해시는 악의적인 모델+manifest 동시 교체의 진위를 보장하지 않는다.

자연어 → model.predict → first_intent → 기존 second_stage → Interpretation → Dialogue 연결 PASS. 기존 명시 슬롯·2차 판단 규칙을 우선하고 모델만 제안하는 COUNT/LIST는 evidence로 보존할 뿐 누락 동작을 자동 확정하지 않는다. 미등록/잘못된 반환·예측 예외는 MODEL_ERROR, 기존 초안/pending/사용예산 유지·실행0. 로드 실패는 CLI 종료코드2로 입력 시작 전 중단하며 조용한 규칙 대체 없음. 미지원 요청은 기존 비실행 상태로 유지한다. decision score/확률/임계값을 새로 도입하지 않았다.

실제 모델 예시(허용 합성 조직: 영업부, 기준일2026-12-10):
- 영업부 직원은 몇 명이야? → 1차 EMP_LIST → 2차 EMP_COUNT, CLARIFICATION_REQUIRED(기준일·계산 기준 누락). 기존 슬롯 규칙의 COUNT/LIST 복수 검출도 보존했다.
- 개발부 인원 알려줘. → EMP_COUNT → EMP_COUNT, TARGET_UNRESOLVED(허용 목록에 개발부 없음). 임의 조직 확정 없음.
- 영업부 직원 수를 보여줘. → EMP_COUNT → EMP_COUNT, CLARIFICATION_REQUIRED(기준일 누락).
세 예시는 training에 동일 원문이 없는 입력이며 모두 gate=false. 표현 일반화·실직원/이름 확인 품질·챗봇 전체 성공률을 보장하지 않는다.

테스트 실제 실행: `python -B -m unittest discover -s tests -p test_model.py -q` → 신규7 PASS/FAIL0/ERROR0/SKIP0, 7.305초. 전체 `python -B -m unittest discover -s tests -q` → 기존88+신규7=95 PASS/FAIL0/ERROR0/SKIP0, 13.529초. 저장 모델 로드/예측/CLI·누락 조건/조직/전환 승인·거절/한도·stale/잘못된 라벨·예측 예외/로드 실패·버전·해시/실행 중 fit금지/조직 확인+추가 조건 분류 실패 시 선확정 방지를 검증했다. 전체 회귀에서 동결 원본·데이터 해시도 유지됐다. 이후 모델 추론 예시만 확인했으며 holdout 재평가·fit 반복 없음. 실제 ERP/Oracle/인증·권한·감사는 NOT TESTED(범위 밖).

변경11파일: .gitignore, dialogue.py, main.py, nlu.py, model_store.py, prepare_model.py, tests/test_model.py, models/intent-v1.joblib, models/intent-v1.json, docs/STATUS.md, 이 기존 체크포인트. 데이터/과거 실험·기존 테스트 파일은 변경하지 않았다. .gitignore 예외는 해당 모델1개만 허용하며 46,107 bytes로 일반 Git 저장에 적합하다. training에서 파생된 문자 vocabulary/가중치·라벨만 보존하고 원문 질문 배열/비밀설정은 저장하지 않는다. 추가 의존성 설치 없음. 현재 의존성/전체 기본 설정은 manifest에 기록했다.

파일 저장·검증 완료. 변경11파일(모델은 압축 해제된 payload 포함) 비밀정보 패턴 검출0, 합성 질문 출처/변경 diff 검토 PASS, 모델·동결 데이터 해시 일치 PASS. 승인된11파일만 명시 stage 후 단일 commit/push한다. 최종 SHA·전송은 실제 Git 이력/완료 보고로 확인하며 SHA 기록용 반복 commit은 하지 않는다. M01 구현 잔여 없음. 다음 한 동작은 별도 I01 범위·선행조건 승인 확인이며 자동 착수하지 않는다. U01 잔여/U02 운영 버전 계약은 보류이고 본 manifest는 운영 계약 전체를 대신하지 않는다.
