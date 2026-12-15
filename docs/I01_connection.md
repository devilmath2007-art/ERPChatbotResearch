# I01 EMP_COUNT 최소 연결 체크포인트

2026-12-10. 기준 연구c807173/ERP c344794. 기존 미커밋 STATUS/I01_checkpoint는 그대로 보존하며 이 작업에 혼입하지 않는다.

## 구현

erp_interpret.py는 신뢰된 Java 조직 snapshot·bounded transcript를 기존 load_model/Nlu/Dialogue에 전달해해석후보만stdout JSON으로반환한다. DB/업무집계/직원명단/HTTP세션/키·업무실행권한없음, gate=false. core nlu/dialogue/model/학습평가자료변경없음. 실제모델환경과ERP FastAPI환경이달라서기존FastAPI가고정로컬연구Python을shell없이호출한다.재학습없음. 문장별실험파일추가없음.

## 현재 검증

신규 tests/test_erp_interpret.py5 PASS/FAIL0/ERROR0/SKIP0(3.487초). 실제예시질문은EMP_COUNT·조직SALES_T1·2025-12-31·measures누락으로1회확인, 실제직원수답변후HEADCOUNT/ANALYSIS_READY. 전환승인/거절·예산3·복수조직/FTE/하위포함/명단미지원·동명미확정·runtime fit금지검증. 기존95 PASS는관련코드/모델불변의c807173결과를재사용하며이번재실행아님. ERP 실제worker subprocess3.375초/정상해석확인. Java집계/실권한·감사는ERP체크포인트에서별도구분한다.

## 다음

ERP경계/보안회귀·빌드후새POST경로실로그인/부여전차단→임시grant적용→자연어/확인답변→기존집계/실감사→정확회수/기존세션차단을확인한다.현재이번grant/서버미적용. core95·동결평가재실행/학습금지. 완료후이작업신규어댑터/테스트/이체크포인트만보안검토하여연구저장소별도commit/push예정. 기존STATUS수정/미추적I01_checkpoint는그대로남긴다.


## 실제 새 경로 완료 — 2026-12-10

ERP POST /api/chatbot/emp-count에서실제사용자계정1/DEVELOPER/기존HR grant·인가조직snapshot만받아실저장모델해석. 질문'2025년12월31일영업가상팀1의재직인원수는?'→EMP_COUNT·조직SALES_T1·날짜확정·measures누락1회→'실제직원수'→HEADCOUNT/ANALYSIS_READY → Java기존chart·필수감사 → HTTP200 COUNT_RESULT/영업가상팀1/2025-12-31/headcount10/synthetictrue. worker에는직원/chart/결과·로그인쿠키/DB정보를보내지않는다. gatefalse·기존상태/질문예산그대로, 임의FTE/하위/복수조직변환없음.

ERP실인증새경로부여전403·임시grant적용후응답·정확회수COMMIT후같은세션403 PASS. 실감사성공사이클READ8/[1,7]확인, grant최종0·이번서버종료. 중간요청/502실패는즉시회수하고ERP체크포인트에보존, 추가분석/리팩터링/테스트재실행없이마지막실응답/감사/회수완료. 실재타dataset/실감사장애/전체ERP보안인수는미검증.

연구신규5 PASS, 기존95 PASS는core/model/데이터불변으로재사용. ERP선택Java23/Python11 PASS·WAR완료. 이번신규3파일만commit/push하며기존docs/STATUS.md수정·미추적docs/I01_checkpoint.md는그대로보존/혼입하지않는다. baseline c807173, 최종SHA는실제이력/완료보고확인. 후속기능미착수.

## 2026-12-11 I01 worker TIMEOUT 격리 측정

- 기존 연구ee2d7a7에 erp_interpret.py의 ERP_WORKER_TIMING=1 선택 진단만 추가. stderr의 고정 stage/숫자만 기록, stdout JSON·기존 interpret/load_model·학습자료/모델 불변. 운영 FastAPI의 child 환경 allowlist에는 진단플래그가 없어 기본비활성. 기존 STATUS수정/I01_checkpoint미추적 보존.
- 신뢰된condamin Python3.12.16/동일cwd·argv(-B erp_interpret.py)·입출력계약·정제환경, 합성질문/조직1개로 진단2회+비진단대조1회. 격리상한15초(운영4초불변). 총5561.875/2374.525/2115.081ms, 세stdout JSON완전일치/gatefalse/exit0 PASS. 최초측정은시스템cold보장이아님·진단hook오버헤드별도정량화안함.
- 진단1/2: 시작~entry47.305/45.838, stdlib16.933/16.485, Dialogue/NLU import91.992/71.100, 모델load전체5042.559/2013.312(이중sklearn계열import합5035.091/2007.619), 검증/역직렬화잔여7.468/5.693, NLU/Dialogue157.704/35.127, JSON직렬화0.021/0.022, stdoutflush0.014/0.013, 출력후종료/수집204.659/192.424ms. 잔여시간은load전체에서선택import시간을뺀값이며세부함수별실측이아님.
- 선택 tests/test_erp_interpret.py5 PASS(1.743초), 전체/holdout/재학습/DB/ERP서버/권한실행없음. 반복새프로세스에서sklearn import·모델load가병목이며세부의존성/OS원인미확정. 제안은기존해석함수·저장모델을재사용하는관리형단일연구worker의기동시1회준비·요청별재사용(미구현/성능미검증). 요청4초/Java5·7초제한은유지하고기동준비/종료·실패회복·동시성상한을별도검증해야함.

## 2026-12-11 연구 모델 상주 worker 모드 추가

- erp_interpret.py --serve는기존신뢰저장모델1회load후READY JSON,이후줄단위기존request/response JSON처리. 기존단발main/stdout·선택stderr타이밍계약유지,각request의기존interpret가새Nlu/Dialogue를만들고처리후raw/request/result참조와조직정규식캐시정리. 사용자상태/권한캐시/학습없음. EOF정상종료/입력초과·잘못된프레임은일반오류JSON뒤종료,과거응답재사용없음.
- 실제모델을사용한ERP관리자측로컬측정: 준비2199.545ms,5개준비후요청35.510/7.243/8.325/9.684/8.468ms,종료165.375ms. 같은process에서A/B조직·예산격리/A반복동일/gatefalse/소유잔존0 PASS. 연구선택serve3+기존어댑터5 PASS; 전체/holdout/재학습·데이터/모델변경없음. 실제ERP/권한/브라우저는미검증.
- ERP FastAPI가준비15초/요청4초/대기열0·최대1회복구/종료를관리하며Java5·7초불변. 다음은별도승인된실통합검증. 기존연구STATUS변경/I01_checkpoint미추적보존,이번erp_interpret.py/tests/test_serve.py/기존STATUS·I01_connection만분리commit/push. 다른업무확장없음.

## 2026-12-11 I02-17 EMP3 조직 목록 해석 계약 PASS

- 기존저장모델/Dialogue/serve/stdout필드계약재사용. DEPT_LIST+LIST/조직대상만최소허용,Python organizations는선택된ID만(빈선택의권한범위전체조회판단은Java),as_of없을때임의날짜주입없음. 필터/기간/FTE/하위/복수대상·불명확조직은실행READY로승격하지않음. EMP_COUNT 기존COUNT/HEADCOUNT제한·gatefalse유지.
- 실제'영업부 목록 보여줘'가EMP_LIST로분류되는실패를test_erp_interpret.py에고정후허용범위에따라nlu.py의'조직만지칭한LIST'대상결합4행추가. 질문별문구규칙/재학습아님. 동명은기존ID확인·예산을재사용하며명시적직원명단은EMP_LIST로유지.
- 코드·테스트변경: erp_interpret.py/nlu.py/tests/test_erp_interpret.py,신규파일0. 선택실행어댑터10+모델7+공통계약88+serve3=108 PASS. Oracle/실권한/감사쓰기/서버/실브라우저·UI연결미검증. ERP별도Mock계약22 PASS. 기존데이터/모델/학습·평가자료변경없음.
- 기존STATUS/I01_checkpoint및ERP사용자변경보존,로컬저장만하며stage/commit/push미수행. 다음단계는별도승인,현재는Python→Java계약까지종료.
