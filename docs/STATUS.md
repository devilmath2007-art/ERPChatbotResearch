# ERPChatbotResearch — 현재 상태

## 2026-12-14 I02-18-57 조직 표현 위치 기반 중복 제거 PASS

- 기준 연구5b54600 / ERP1c6c238. 기존 I02-17 미커밋 변경과 미추적 문서 보존. extract_org의 원문 span으로 정확 조직명 내부의 부분 표현만 제거하고 다른 위치의 조직은 유지. resolve_org/모델/학습자료 불변.
- 기준 코드에서 신규 테스트 1 FAIL/0 ERROR(조직 2개 추출)를 재현. 수정 후 저장 모델 어댑터12 + 기존 NLU/Dialogue 계약88 = 100 PASS/0 FAIL/0 ERROR/0 SKIP. RD 단일 ANALYSIS_READY, 다른 위치 복수 조직 UNSUPPORTED, 동명/유사/미등록 보호 확인. 전체 테스트·재학습 없음.
- 이번 변경 nlu.py/tests/test_erp_interpret.py/본 STATUS 3개, 신규0. 기존 I02-17 변경은 commit에서 제외. 실제 ERP 권한·감사·브라우저 NOT TESTED, DB/서버 조작 없음. 검토 후 이번 변경만 commit/push. 다음 단계 사용자 승인 대기.

## 2026-12-11 연구 모델 상주 worker 모드 추가

- erp_interpret.py --serve는기존신뢰저장모델1회load후READY JSON,이후줄단위기존request/response JSON처리. 기존단발main/stdout·선택stderr타이밍계약유지,각request의기존interpret가새Nlu/Dialogue를만들고처리후raw/request/result참조와조직정규식캐시정리. 사용자상태/권한캐시/학습없음. EOF정상종료/입력초과·잘못된프레임은일반오류JSON뒤종료,과거응답재사용없음.
- 실제모델을사용한ERP관리자측로컬측정: 준비2199.545ms,5개준비후요청35.510/7.243/8.325/9.684/8.468ms,종료165.375ms. 같은process에서A/B조직·예산격리/A반복동일/gatefalse/소유잔존0 PASS. 연구선택serve3+기존어댑터5 PASS; 전체/holdout/재학습·데이터/모델변경없음. 실제ERP/권한/브라우저는미검증.
- ERP FastAPI가준비15초/요청4초/대기열0·최대1회복구/종료를관리하며Java5·7초불변. 다음은별도승인된실통합검증. 기존연구STATUS변경/I01_checkpoint미추적보존,이번erp_interpret.py/tests/test_serve.py/기존STATUS·I01_connection만분리commit/push. 다른업무확장없음.

## 2026-12-11 I01 worker TIMEOUT 격리 측정

- 기존 연구ee2d7a7에 erp_interpret.py의 ERP_WORKER_TIMING=1 선택 진단만 추가. stderr의 고정 stage/숫자만 기록, stdout JSON·기존 interpret/load_model·학습자료/모델 불변. 운영 FastAPI의 child 환경 allowlist에는 진단플래그가 없어 기본비활성. 기존 STATUS수정/I01_checkpoint미추적 보존.
- 신뢰된condamin Python3.12.16/동일cwd·argv(-B erp_interpret.py)·입출력계약·정제환경, 합성질문/조직1개로 진단2회+비진단대조1회. 격리상한15초(운영4초불변). 총5561.875/2374.525/2115.081ms, 세stdout JSON완전일치/gatefalse/exit0 PASS. 최초측정은시스템cold보장이아님·진단hook오버헤드별도정량화안함.
- 진단1/2: 시작~entry47.305/45.838, stdlib16.933/16.485, Dialogue/NLU import91.992/71.100, 모델load전체5042.559/2013.312(이중sklearn계열import합5035.091/2007.619), 검증/역직렬화잔여7.468/5.693, NLU/Dialogue157.704/35.127, JSON직렬화0.021/0.022, stdoutflush0.014/0.013, 출력후종료/수집204.659/192.424ms. 잔여시간은load전체에서선택import시간을뺀값이며세부함수별실측이아님.
- 선택 tests/test_erp_interpret.py5 PASS(1.743초), 전체/holdout/재학습/DB/ERP서버/권한실행없음. 반복새프로세스에서sklearn import·모델load가병목이며세부의존성/OS원인미확정. 제안은기존해석함수·저장모델을재사용하는관리형단일연구worker의기동시1회준비·요청별재사용(미구현/성능미검증). 요청4초/Java5·7초제한은유지하고기동준비/종료·실패회복·동시성상한을별도검증해야함.

기준일: 2026-12-10. 대상: `C:\PythonStudy\Condamin\ERPChatbotResearch`.

## 완료·검증 기준

- **02-17-9 M01 완료, F01~F04 해결 유지.** 기존88+신규7 = **95 PASS / 0 FAIL / 0 ERROR / 0 SKIP**, 13.529초(2026-12-10 실제 회귀). [F04 계약](02_17_8_question_budget_report.md) · [M01 검증](02_17_9_model_connection_checkpoint.md).
- F04는 기본3/설정 상한·전환 episode 누적 예산과 task 질문 수를 구분해 완료. M01 저장 TF-IDF + LinearSVC intent-v1 연결 완료, I01 ERP 운영 연결 미착수. U01의 나머지 사용성/U02 버전 운영 계약은 보류. 실제 ERP 인증·권한·감사·업무 실행은 NOT TESTED, 연구 gate=false 유지.
- ERP V1 원본 보존, V2 10-1 설계 완료·후속 보류, EMP3 9-20 완료(기존 기록). 이번 M01은 기존 설정으로 동결 training만1회 학습·저장/연결했다. ERP/V1/Oracle·학습/평가 데이터는 변경하지 않았다.
- 기존 독립시험73/100·86/100 보존. 통합 챗봇 정확도가 아니다. 이번 명시 승인으로 testing.csv를1회 재현(73/100·86/100 일치)했으며 추가 반복 평가/튜닝 금지.
- Python: `C:\Users\User\.conda\envs\condamin\python.exe`, 3.12.16. 필요한 테스트는 기존 unittest discover의 -k 선택/-q를 사용하고 전체 회귀는 영향/완료 조건상 필요할 때만 실행한다.

## Git·현재 진행

- 저장소: https://github.com/devilmath2007-art/ERPChatbotResearch — private 확인. 브랜치 main, upstream origin/main. 최초 기준 스냅샷 push와 로컬/원격 SHA 일치 확인 완료.
- 최초 기준 SHA: `8b4934aca7eb88130e5bf7a345373abe61781ccd`(87개 추적 파일). 과거 미게시 836932db81414a2190e9011ddba885c9282b43a4의 작성자·커미터 이메일을 수정한 루트 커밋이며, 이 수정은 공유 전에 한 번만 수행했다. 02-17-6~7 과거 단계별 Git diff는 없다.
- GH007 처리 완료: 사용자가 제공한 정확한 GitHub no-reply 주소를 local user.email에만 적용하고 author/committer 반영을 확인했다. 이름·전역 Git/GitHub 공개·보호 설정은 유지했고 force push하지 않았다. 이제 공유된 최초 커밋은 amend하지 않는다.
- 주소 확인 문제는 해소됐다. 개인 이메일/토큰을 요청·출력하지 않으며 GitHub no-reply 주소도 형식/ID로 추측하지 않는다. 문서 정비는 아래 기준 커밋 이후 별도 커밋으로 분리하고 최종 SHA/전송 결과는 사용자 완료 보고와 실제 Git 이력으로 확인한다.
- 최신 승인(2026-12-10): 동결 training으로 기존 TF-IDF+LinearSVC1회 학습·저장·재로드/평가·M01 연결·회귀 및 commit/push. 이전 재학습 금지/모델 부재 중단을 이번 범위만 대체한다. I01·ERP 연결은 미승인.

## 최근 체크포인트·보존

- 축약 전 AGENTS/STATUS를 로컬 Git 커밋 `71922ccd9feb2dbd2e653a773126ba9549601a66`에 바이트 동일하게 보존했다. 참조: **refs/checkpoints/pre-management-simplification**. 원격에 올린 이력은 아니며 main HEAD/작업트리를 이동하지 않았다.
- 과거 Git/보안/데이터/무결성 상세: 위 로컬 체크포인트 또는 원격에도 보존된 기준 8b4934aca7eb88130e5bf7a345373abe61781ccd의 docs/STATUS.md에서 복구한다. 예: git show 8b4934aca7eb88130e5bf7a345373abe61781ccd:docs/STATUS.md. 별도 요약/백업 파일은 생성하지 않는다.
- 주요 결정 유지: private/auto_init=false 신규 저장소, 기존 작성자 이름 유지, 이 저장소만 core.autocrlf=false로 동결 blob 바이트 보존(전역 설정 변경 없음), .gitignore로 비밀정보·IDE/cache/환경·backup/로그/모델 생성물 제외. CSV/MD/연구 JSON은 일괄 제외하지 않는다.
- 기존 보안 검토는 88개 내용 후보의 비밀정보/개인정보 패턴 검출0·CSV24개 구조/생성 출처 확인·87개 명시 stage/바이트 동일 검증이었다. 데이터는 질문/의도 예문·개념/스키마 메타데이터·합성 스모크 결과/동결시험 기록이며 실업무 레코드는 확인되지 않았다. 패턴/소스 검토는 완전한 개인정보 부재 증명이 아니다. 새 변경은 영향 범위만 확인한다.
- 이전 보존 결과는 시작94개 중 관리문서2개 외92개 동일·삭제0, 제외8개(IDE6/backup2) 로컬 보존이었다. 이번 F04에서는 전체 SHA를 반복하지 않고 git status/diff로 승인된4파일만 변경됨을 확인했다.
- F04 commit/push 완료: fd8b8f63039d35aec538fe30432a8612ac3b87fb, 이번 시작 시 HEAD/원격 main 일치·깨끗한 작업트리 확인. 기존88 PASS는 재실행 없이 재사용.
- M01 완료: models/intent-v1.joblib(46,107 bytes), intent-v1.json. Python3.12.16/sklearn1.9.1. 동결 training300개만 fit1회. validation/testing 각100개는 학습 제외, exact 질문 중복0, 해시 유지. 저장 전후200개 예측 일치. 독립시험73/100→2차판단86/100 재현(챗봇 성공률 아님).
- 실행: `python -B main.py --model --demo`(필요시 --debug). 모델 로드 실패는 명시 종료2, 잘못된 예측은 MODEL_ERROR·초안/예산 보존. 기존 규칙 모드 유지, 실행 중 학습 없음. [기존 체크포인트에 재개·완료 근거 보존](02_17_9_model_connection_checkpoint.md).
- 검증: 신규7 PASS(7.305초), 기존88 포함 전체95 PASS/FAIL0/ERROR0/SKIP0(13.529초). 실제 ERP 보안/업무 실행 NOT TESTED, gate=false. 변경11파일 저장·검증 완료, 이 변경만 보안/diff 점검 후 단일 commit/push. 최종 SHA/전송 결과는 실제 Git/완료 보고로 확인한다.

## 다음 정확한 시작점

1. 중단 시 승인된 M01 변경11파일의 commit/push·원격 SHA 일치 여부만 대조하여 미전송만 재개한다. 저장 모델이 있으므로 fit·holdout 평가를 반복하지 않는다.
2. M01 구현 잔여 없음. I01은 별도 범위·보안/권한·감사/연결 선행조건의 명시 승인 후 검토하며 자동 착수하지 않는다.
3. F01~F04 완료 유지. U01 잔여/U02 운영 계약 보류. 기존 원본·학습/평가 자료 보호,95개 검증의 불필요한 반복 금지.

## 필요한 상세 근거만 참조

- [02-17-7 F03·85개 검증](02_17_7_transition_confirmation_report.md)
- [02-17-6 F01/F02](02_17_6_organization_resolution_report.md)
- [02-17-5 인수/미해결 식별](02_17_5_acceptance_review.md)
- [02-17-1 구조 설계](02_17_1_architecture_review.md)
- 기존 RESEARCH_PLAN.md는 빈 계획 파일로 보존한다. 현재 상태/재개는 이 문서만 갱신하며, 의미 있는 작업/중단 시 완료·진행·미완료·다음 한 동작과 검증/저장/Git 상태를 간단히 적는다.
