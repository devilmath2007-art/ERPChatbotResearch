# ERPChatbotResearch — 현재 상태

## 2026-12-21 순위 계약 실제 반영 및 작업 종료

- 공식 Analytics 정상 종료/시작 후 원본8000 PID37480/연구worker37344. 실제 HTTP는 ANALYSIS_READY/DEPT_HEADCOUNT_RANK/MIN/HEADCOUNT/2025-12-31. 원본 브라우저 동률5부서와 추가 질문5개는 사용자 검증 PASS. 자동 어댑터40 PASS 재사용.
- 격리 Python과 Java만 관리 stop 신호로 정상 종료, 원본Java/Python·8001 유지. 개인별 연봉 순위는 미지원. 모델·Oracle·권한 변경/추가 코딩/재학습 없음.
- 검증 소스3개와 본STATUS만 로컬 커밋 대상. 두 GitHub 저장소의 실제 visibility가 Public으로 확인되어 Private 조건과 불일치, 푸시는 사용자 공개 범위 결정 전 보류.

## 2026-12-21 격리 검증 순위 계약 원본 최소 반영 — 자동 검증 PASS, 미적용

- 원본에 누락된 DEPT_HEADCOUNT_RANK/DEPT_SALARY_RANK의 명시 MAX/MIN 규칙과 ERP 어댑터 허용 조건, 기존 격리 계약 테스트2개만 반영. 변경: nlu.py/erp_interpret.py/tests/test_erp_interpret.py. Dialogue·격리 전용 설정·추가 미지원 분석 차단 규칙/안내문은 반영하지 않음.
- 기존 condamin Python에서 `-B -m unittest discover -s tests -p test_erp_interpret.py -q`: 40 PASS, FAIL/ERROR/SKIP0. 모델·기존 대화 정책·Java/React·Oracle·서버 변경 없음. 저장 완료, stage/commit/push 없음.
- 원본 실제 HTTP/브라우저는 NOT TESTED. Java/React 원본 소스와 순위 의도 계약 연결 준비 완료이며, 실행 반영은 별도 승인 후 Python 최신 코드 적용과 안전한 새 WAR 빌드/배포가 필요. 이번 단계 종료.

## 2026-12-19 부서별 계약 기본연봉 평균 — 구현·단위 검증 완료, 미적용

- 승인 범위로 nlu.py/dialogue.py/erp_interpret.py/tests/test_erp_interpret.py 보완. 명시적인 전체/부서별 평균 연봉은 DEPT_SALARY_AVG/AVERAGE/ANNUAL_BASE. 비교 의도와 분리하며 화면 기본일·명시일·YYYY년12-31/날짜 후속·기존 질문 전환을 재사용한다. 일반 직원·인원·추세·미등록 조직 요청을 이 집계로 확대하지 않는다. gate_allowed=false 유지.
- 기존 condamin 환경에서 어댑터38+연구 계약88=126 PASS/FAIL0/SKIP0. 첫 ERP venv 시도는 sklearn 부재로0개/환경 ERROR1이며 환경 확인 후 성공했다. 모델 작업트리 blob과 HEAD 9b160e0bae479ff64226559bef43d77164872d67 일치. 학습/모델 변경·Oracle·서버·commit/push 없음. 기존 미커밋·백업 보존.
- ERP 체크포인트 stage-dept-salary-2026-12-19에 구현/검증 기록. 현재 HTTP·실제 ERP 조회/브라우저 NOT TESTED. 4단계 종료,5단계는 사용자 별도 승인 대기.

## 2026-12-19 부서별 직원 수 집계 의도 — 단위 검증 완료, 미적용

- 명시 문장만 DEPT_HEADCOUNT/COUNT/HEADCOUNT/조직선택없음으로 보정. 화면 기본일·명시일·후속 날짜와 기존 Dialogue 의도 전환 재사용. 미등록 이름 접두어는 집계로 조용히 확대하지 않도록 전체 문장 규칙 제한. erp_interpret.py 무변경.
- 관련 Python123 PASS/FAIL0/SKIP0. nlu.py/dialogue.py/tests/test_erp_interpret.py/본STATUS 변경. intent-v1.joblib 해시 동일, 학습·기존 미추적백업·평균연봉 기능/Oracle/서버/commit·push 변경 없음. 실제 HTTP/ERP 화면 NOT TESTED. ERP 체크포인트 stage-dept-headcount-2026-12-19 참조, 후속 적용 자동 수행 없음.

## 2026-12-17 ERP 화면 기준일 계약 보완 — 미배포

- 명시적 필요 확인: Java가 화면 asOf를 전달하지 않아 COUNT 날짜 확인이 반복됐다. 선택적 defaultAsOf를 어댑터/NLU에 추가하고 기존 요청·businessDate·ExecutionGate·Dialogue 병합은 보존했다. 명시 날짜·기간·오류를 덮지 않으며, 완료 후 단독 날짜는 재조회하지 않는다.
- 기존 어댑터28+연구 계약88=116 PASS/FAIL0/SKIP0. 변경 nlu.py/erp_interpret.py/tests/test_erp_interpret.py/본 STATUS. 기존 미커밋·백업·CRLF 보존. 학습·모델 변경/실행 worker 재시작/Oracle/commit·push 없음.
- 운영8000/8001은 아직 이전 프로세스다. ERP 체크포인트 stage-chatbot-date-layout-2026-12-17에 배포 순서·미검증을 기록했다. 승인 전 후속 적용 없음.

## 2026-12-16 실제 ERP 검증 결과 — 평가 권한 부족

- 브라우저devil2026의해당기간capabilities는HR_PROFILE_READ만으로APPRAISAL_READ가없다.영업부성과질문은Python200후기존평가권한검사에서차단/대화무효화,실제성과수치미완료.나머지3표현의PythonHTTP해석PASS는유효하나실ERP성과조회PASS는아니다.권한부여·우회없음.
- 기존COUNT는영업부별칭으로2025-12-31 직접소속1명실조회PASS.ERP확대화면1536px실측PASS.다음은해당조직·기간의APPRAISAL_READ가이미있는승인계정으로브라우저검증.신규권한변경은이번에하지않고종료한다.

## 2026-12-16 자연어 부서 성과 연결 — Python 자동/HTTP PASS

- 승인범위에서nlu.py에허용조직후보내(가상)/부접미사/ID별칭과충돌확인,DEPT_PERFORMANCE의도·명시년도period추가.dialogue.py/erp_interpret.py의기존조회계약에최소확장,COUNT기존의도유지.모델재학습/동결자료변경없음.
- Python113 PASS/FAIL0,신규회귀2개(4질문/기간/충돌).8000정상재기동후실제HTTP4개모두ANALYSIS_READY/DEPT_PERFORMANCE/SALES,2025년기간일치.Oracle업무·권한변경없음.
- ERP연결Java78/React23 PASS,8088분리WAR적용·login200,사용자로그인후실제성과수치브라우저검증대기.완료로표시하지않음.기존미커밋/미추적보존,commit/push없음.상세C:/ERPModuleV2/docs/ERPModuleV2/stage-department-performance-2026-12-16/CHECKPOINT.md.

## 2026-12-16 intent 누락 수정 1단계 — 소스·회귀 완료

- 지정3대화는 모델 없음 null/저장 모델 TREND 의도가 잘못 READY로 이어졌다. nlu.py의 명시 직원 COUNT/LIST 슬롯과 legacy 의도 판정을 정렬하고, dialogue.py에서 명시 COUNT/기존 사용자 확인 버튼의 의도를 보존했다. 근거 없는 COUNT 기본값 없음. 슬롯 완성 후 intent 없으면 확인 보류, 기존 예산/전환/조직·기간·필터 유지.
- 변경: nlu.py/dialogue.py/tests/test_erp_interpret.py(회귀2개), 본 STATUS. erp_interpret.py/legacy 원문/모델/학습자료 미변경. Python111 PASS/FAIL0/ERROR0/SKIP0, 마지막 무명시 COUNT 방지 추가 후 해당1개만 재검증. 기존 FTE·버튼·전환 회귀 기대를 완화하지 않았다.
- ERP 측 승인 범위에서 null READY502 거부와 회귀2개, Java63 PASS. 실제 Oracle/서버/브라우저/배포·부분 검색·연속 조건 구현 없음. 서버 전체 통합 NOT TESTED이며 기존8000 실행 계약 차이도 이번에 적용하지 않았다.
- 상세 근거: C:/ERPModuleV2/docs/ERPModuleV2/stage-intent-null-2026-12-16/CHECKPOINT.md. HEAD0088b70/기존 미추적 백업 보존, stage/commit/push 없음. 보고 후 종료하며 다음 작업은 사용자 승인 범위 확인부터 시작한다.

## 2026-12-14 ERP 자연어 조회 3단계 실제 검증 보완

- 승인된8089 실브라우저 검증 중 COUNT 안내 '직접 소속 인원'/'직접 주 소속 인원' 미인식 확인→nlu.py HEADCOUNT 규칙1줄 추가. FTE 미지원 초안이 새 직원 질문의 ASK_SWITCH_CONFIRMATION을 어댑터에서 가리는 원인 확인→erp_interpret.py 해당 전환 확인만 덮어쓰기 제외. 기존 gate false/실행 allowlist/FTE 미지원·예산·모델 유지. tests/test_erp_interpret.py 회귀2개 추가.
- 최종 이번 Python109 PASS/FAIL0/ERROR0/SKIP0(contract88+adapter21), 실제 새 대화 COUNT4명/재질문0·FTE 미지원→명단 전환 확인→목록→직원선택 보고 PASS. 기존 지정7질문도 실검증(부서명은 실제 경영기획 (가상) 대체), 직원후속 추세 표 PASS. ERP 체크포인트 3단계에 상세/감사·제한 기록.
- 모델 재학습/학습자료 변경/독립 holdout 재평가 없음. 기존 연구 변경·미추적 보존. stage/commit/push 없음. ERP 쪽 승인된 기존 감사 INSERT382행(READ379/AUTH3)만, 업무/스키마/권한 쓰기 없음. 다음 단계 자동 착수 없이 종료.

## 2026-12-14 자연어 직원·부서 조회 2단계 소스·비영속 검증 완료

- nlu.py: 사번/한글 조사·공백/이름 앞뒤·부서 단독/명시 명단/직원 평가·추세/부서 통계 해석. 잘못된 명시 식별자를 빈 검색어로 바꾸지 않는다. dialogue.py: 직원 검색어/의도 병합·독립 전환과 기존 조직 복구·예산 유지. erp_interpret.py: EMP_REPORT/명시 EMP_LIST/EMP_TREND/DEPT_STATS, 선택 query_period만 기존 계약에 확장. 모델/학습·DB 접근·ExecutionGate false 불변.
- 선택 최종 Python107 PASS/FAIL0/SKIP0(기존 계약88/저장 모델 어댑터19). 지정7개 질문/조사/이름/무효 식별/전환/기간·기존 COUNT/FTE/예산 확인. 새로 지원하는 명시 직원 명단의 과거 UNSUPPORTED 기대만 갱신하고, 대상 불명 목록 등 거부는 유지했다. 신규 시험 자료/재학습/holdout 반복 없음.
- ERP Java53·React26 PASS, 실제 Oracle/실감사/실브라우저·서버 갱신은 NOT TESTED/미실행. 기존 변경/백업·미추적 보존, 로컬 저장만, stage/commit/push 없음. 상세 C:/ERPModuleV2/docs/ERPModuleV2/stage-chatbot-natural-lookup-2026-12-14/CHECKPOINT.md. 승인된 소스/비영속 검증 단계에서 종료.


## 2026-12-14 '인원 정보' 직원 조회 오분류 수정

- 수정 전 정확 문장의 EMP_COUNT/COUNT+measures 누락→재질문1/2/3/한도 도달을 재현했다. nlu.py 기존 직원 보고 정규식에 인원 정보·직원 상세 정보 동의 표현과 날짜 전치 처리만 보완. 명시 COUNT/HEADCOUNT/FTE는 교정 대상에서 제외해 기존 정책 유지. 모델/학습/Dialogue/erp_interpret.py 변경 없음.
- 수정 파일 nlu.py/tests/test_erp_interpret.py/본 STATUS. 기존 변경 보존. 저장 모델 어댑터15+기존 대화 계약88=103 PASS/FAIL0, 게이트false 유지. 모호 조직 확인 후 동일 날짜/예산 보존·인원 수/몇 명 COUNT·명시 FTE 기존 미지원 확인. ERP Java40·React23 PASS 및 실제8089에서 해당일 직원10명 목록→버튼 선택 보고 확인(권한·감사는 Java 소관).
- 이번 실브라우저 기존 감사 INSERT는 사용자가 별도 승인. 상세는 C:/ERPModuleV2/docs/ERPModuleV2/stage-personnel-info-fix-2026-12-14/CHECKPOINT.md. 연구 자체 DB/감사 쓰기 없음. 로컬 저장만, stage/commit/push 없음. 이번 문제 종료·부서 종합 보고 미착수.


## 2026-12-14 EMP3 직원 보고 해석 계약 확장

- 사용자 지시의 기존 연구 NLU/Dialogue 재사용 범위: 명시적 직원 정보 표현→EMP_REPORT, 선택 employee_query 출력만 추가. 이름/코드 문자열은 Java가 허용 직원에서 대조하며 후보 직원/보고 원문을 Python에 전달하지 않는다. 기존 조직 확인·Dialogue 예산3·gate false·저장 모델 유지, 재학습 없음.
- 변경: nlu.py/erp_interpret.py/tests/test_erp_interpret.py 및 본 STATUS. 기존 I02 미커밋·미추적 문서 보존. 어댑터13·기존 대화 계약88 PASS/FAIL0. 이름 끝 '의'와 직원 코드/부서 조건 사례 포함. 전체/holdout 재평가 없음.
- ERP 실브라우저에서 합성 직원 코드·이름·부서 정보/직원 선택 보고 확인. 실제 권한·감사·보고 조합은 Java 소관이며 상세는 C:/ERPModuleV2/docs/ERPModuleV2/stage-employee-report-2026-12-14/CHECKPOINT.md. 연구 자체 DB 접속/권한/실감사 쓰기 없음. 로컬 저장만, commit/push 없음. 부서 종합 보고 미착수.


## 2026-12-14 I02-18-57 조직 표현 위치 기반 중복 제거 PASS

- 기준 연구5b54600 / ERP1c6c238. 기존 I02-17 미커밋 변경과 미추적 문서 보존. extract_org의 원문 span으로 정확 조직명 내부의 부분 표현만 제거하고 다른 위치의 조직은 유지. resolve_org/모델/학습자료 불변.
- 기준 코드에서 신규 테스트 1 FAIL/0 ERROR(조직 2개 추출)를 재현. 수정 후 저장 모델 어댑터12 + 기존 NLU/Dialogue 계약88 = 100 PASS/0 FAIL/0 ERROR/0 SKIP. RD 단일 ANALYSIS_READY, 다른 위치 복수 조직 UNSUPPORTED, 동명/유사/미등록 보호 확인. 전체 테스트·재학습 없음.
- 이번 변경 nlu.py/tests/test_erp_interpret.py/본 STATUS 3개, 신규0. 기존 I02-17 변경은 commit에서 제외. 실제 ERP 권한·감사·브라우저 NOT TESTED, DB/서버 조작 없음. 검토 후 이번 변경만 commit/push. 다음 단계 사용자 승인 대기.

## 2026-12-11 I02-17 EMP3 조직 목록 해석 계약 PASS

- 기존저장모델/Dialogue/serve/stdout필드계약재사용. DEPT_LIST+LIST/조직대상만최소허용,Python organizations는선택된ID만(빈선택의권한범위전체조회판단은Java),as_of없을때임의날짜주입없음. 필터/기간/FTE/하위/복수대상·불명확조직은실행READY로승격하지않음. EMP_COUNT 기존COUNT/HEADCOUNT제한·gatefalse유지.
- 실제'영업부 목록 보여줘'가EMP_LIST로분류되는실패를test_erp_interpret.py에고정후허용범위에따라nlu.py의'조직만지칭한LIST'대상결합4행추가. 질문별문구규칙/재학습아님. 동명은기존ID확인·예산을재사용하며명시적직원명단은EMP_LIST로유지.
- 코드·테스트변경: erp_interpret.py/nlu.py/tests/test_erp_interpret.py,신규파일0. 선택실행어댑터10+모델7+공통계약88+serve3=108 PASS. Oracle/실권한/감사쓰기/서버/실브라우저·UI연결미검증. ERP별도Mock계약22 PASS. 기존데이터/모델/학습·평가자료변경없음.
- 기존STATUS/I01_checkpoint및ERP사용자변경보존,로컬저장만하며stage/commit/push미수행. 다음단계는별도승인,현재는Python→Java계약까지종료.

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
- F04는 기본3/설정 상한·전환 episode 누적 예산과 task 질문 수를 구분해 완료. M01 저장 TF-IDF + LinearSVC intent-v1 연결 완료, I01-B 재개 후 실제 조직·기존 HR grant 부재로 구현 전 중단. U01의 나머지 사용성/U02 버전 운영 계약은 보류. 실제 ERP 인증·권한·감사·업무 실행은 NOT TESTED, 연구 gate=false 유지.
- ERP V1 원본 보존, V2 10-1 설계 완료·후속 보류, EMP3 9-20 완료(기존 기록). 이번 M01은 기존 설정으로 동결 training만1회 학습·저장/연결했다. ERP/V1/Oracle·학습/평가 데이터는 변경하지 않았다.
- 기존 독립시험73/100·86/100 보존. 통합 챗봇 정확도가 아니다. 이번 명시 승인으로 testing.csv를1회 재현(73/100·86/100 일치)했으며 추가 반복 평가/튜닝 금지.
- Python: `C:\Users\User\.conda\envs\condamin\python.exe`, 3.12.16. 필요한 테스트는 기존 unittest discover의 -k 선택/-q를 사용하고 전체 회귀는 영향/완료 조건상 필요할 때만 실행한다.

## Git·현재 진행

- 저장소: https://github.com/devilmath2007-art/ERPChatbotResearch — private 확인. 브랜치 main, upstream origin/main. 최초 기준 스냅샷 push와 로컬/원격 SHA 일치 확인 완료.
- 최초 기준 SHA: `8b4934aca7eb88130e5bf7a345373abe61781ccd`(87개 추적 파일). 과거 미게시 836932db81414a2190e9011ddba885c9282b43a4의 작성자·커미터 이메일을 수정한 루트 커밋이며, 이 수정은 공유 전에 한 번만 수행했다. 02-17-6~7 과거 단계별 Git diff는 없다.
- GH007 처리 완료: 사용자가 제공한 정확한 GitHub no-reply 주소를 local user.email에만 적용하고 author/committer 반영을 확인했다. 이름·전역 Git/GitHub 공개·보호 설정은 유지했고 force push하지 않았다. 이제 공유된 최초 커밋은 amend하지 않는다.
- 주소 확인 문제는 해소됐다. 개인 이메일/토큰을 요청·출력하지 않으며 GitHub no-reply 주소도 형식/ID로 추측하지 않는다. 문서 정비는 아래 기준 커밋 이후 별도 커밋으로 분리하고 최종 SHA/전송 결과는 사용자 완료 보고와 실제 Git 이력으로 확인한다.
- 최신 승인(2026-12-10): I01-P SYNTHETIC 조직·기간·DEVELOPER/HR grant READ ONLY 준비 점검만. 모든Oracle쓰기/권한변경·챗봇연결 금지. 이전 연결/감사쓰기 승인을 이번 단계에서 실행하지 않는다.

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

## I01 최신 체크포인트·다음 정확한 시작점

- M01 c807173/기존95 PASS 유지. I01-P READ ONLY 준비 점검 완료, [기존 I01 체크포인트](I01_checkpoint.md)에 누적.
- SYNTHETIC SYN-full-009a46312bca, 자료기간[2021-01-01,2026-01-01). 추천 영업 가상 팀1/SALES_T1·asOf2025-12-31·유효 재직/소속 존재·하위 없음. 실제 chart 숫자 미조회.
- 활성/승인 DEVELOPER ID1·HR_PROFILE_READ grant0. 최소 필요 ORG SALES_T1/HR_PROFILE_READ/해당dataset. 현재·조회기간 교집합 및 필수감사 준수, grant 적용/회수는 별도 승인된 절차 필요.
- 연구/ERP 소스·모델·권한/원본/감사쓰기/서버/테스트재실행 없음. 기존5문서·로컬진단 재사용, commit/push 없음. gate=false 유지.
- 다음: 결과 보고 후 대기. I01 연결·권한변경 자동 착수 금지. LIVE/영업부 부재는 이번 SYNTHETIC 검증의 차단 조건이 아니며 남은 차단은 기존grant0·연결 미구현·실보안/감사 검증 미실행이다.

## 필요한 상세 근거만 참조

- [02-17-7 F03·85개 검증](02_17_7_transition_confirmation_report.md)
- [02-17-6 F01/F02](02_17_6_organization_resolution_report.md)
- [02-17-5 인수/미해결 식별](02_17_5_acceptance_review.md)
- [02-17-1 구조 설계](02_17_1_architecture_review.md)
- 기존 RESEARCH_PLAN.md는 빈 계획 파일로 보존한다. 현재 상태/재개는 이 문서만 갱신하며, 의미 있는 작업/중단 시 완료·진행·미완료·다음 한 동작과 검증/저장/Git 상태를 간단히 적는다.
