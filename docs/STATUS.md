# ERPChatbotResearch — 현재 상태

기준일: 2026-12-10. 대상: `C:\PythonStudy\Condamin\ERPChatbotResearch`.

## 완료·검증 기준

- **02-17-8 완료, F01~F04 해결.** 기존85+신규3 = **88 PASS / 0 FAIL / 0 ERROR / 0 SKIP**, 2.046초(2026-12-10 실제 회귀). [F04 계약·검증](02_17_8_question_budget_report.md).
- F04는 기본3/설정 상한·전환 episode 누적 예산과 task 질문 수를 구분해 완료. M01 실제 모델 미연결, I01 ERP 운영 연결 미착수. U01의 나머지 사용성/U02 버전 운영 계약은 보류. 실제 ERP 인증·권한·감사·업무 실행은 NOT TESTED, 연구 gate=false 유지.
- ERP V1 원본 보존, V2 10-1 설계 완료·후속 보류, EMP3 9-20 완료(기존 기록). 이번 F04는 연구 주석·테스트·문서만 변경하며 ERP/V1/Oracle·데이터·모델은 변경하지 않는다.
- 기존 독립시험73/100·86/100 보존. 통합 챗봇 정확도가 아니며 testing.csv 재평가/튜닝 금지.
- Python: `C:\Users\User\.conda\envs\condamin\python.exe`, 3.12.16. 필요한 테스트는 기존 unittest discover의 -k 선택/-q를 사용하고 전체 회귀는 영향/완료 조건상 필요할 때만 실행한다.

## Git·현재 진행

- 저장소: https://github.com/devilmath2007-art/ERPChatbotResearch — private 확인. 브랜치 main, upstream origin/main. 최초 기준 스냅샷 push와 로컬/원격 SHA 일치 확인 완료.
- 최초 기준 SHA: `8b4934aca7eb88130e5bf7a345373abe61781ccd`(87개 추적 파일). 과거 미게시 836932db81414a2190e9011ddba885c9282b43a4의 작성자·커미터 이메일을 수정한 루트 커밋이며, 이 수정은 공유 전에 한 번만 수행했다. 02-17-6~7 과거 단계별 Git diff는 없다.
- GH007 처리 완료: 사용자가 제공한 정확한 GitHub no-reply 주소를 local user.email에만 적용하고 author/committer 반영을 확인했다. 이름·전역 Git/GitHub 공개·보호 설정은 유지했고 force push하지 않았다. 이제 공유된 최초 커밋은 amend하지 않는다.
- 주소 확인 문제는 해소됐다. 개인 이메일/토큰을 요청·출력하지 않으며 GitHub no-reply 주소도 형식/ID로 추측하지 않는다. 문서 정비는 아래 기준 커밋 이후 별도 커밋으로 분리하고 최종 SHA/전송 결과는 사용자 완료 보고와 실제 Git 이력으로 확인한다.
- 최신 승인(2026-12-10): F04 검증·필요한 최소 수정·기존 저장소 commit/push. 이전 문서 정비만 승인 문구를 대체한다. M01·ERP 연결은 미승인.

## 최근 체크포인트·보존

- 축약 전 AGENTS/STATUS를 로컬 Git 커밋 `71922ccd9feb2dbd2e653a773126ba9549601a66`에 바이트 동일하게 보존했다. 참조: **refs/checkpoints/pre-management-simplification**. 원격에 올린 이력은 아니며 main HEAD/작업트리를 이동하지 않았다.
- 과거 Git/보안/데이터/무결성 상세: 위 로컬 체크포인트 또는 원격에도 보존된 기준 8b4934aca7eb88130e5bf7a345373abe61781ccd의 docs/STATUS.md에서 복구한다. 예: git show 8b4934aca7eb88130e5bf7a345373abe61781ccd:docs/STATUS.md. 별도 요약/백업 파일은 생성하지 않는다.
- 주요 결정 유지: private/auto_init=false 신규 저장소, 기존 작성자 이름 유지, 이 저장소만 core.autocrlf=false로 동결 blob 바이트 보존(전역 설정 변경 없음), .gitignore로 비밀정보·IDE/cache/환경·backup/로그/모델 생성물 제외. CSV/MD/연구 JSON은 일괄 제외하지 않는다.
- 기존 보안 검토는 88개 내용 후보의 비밀정보/개인정보 패턴 검출0·CSV24개 구조/생성 출처 확인·87개 명시 stage/바이트 동일 검증이었다. 데이터는 질문/의도 예문·개념/스키마 메타데이터·합성 스모크 결과/동결시험 기록이며 실업무 레코드는 확인되지 않았다. 패턴/소스 검토는 완전한 개인정보 부재 증명이 아니다. 새 변경은 영향 범위만 확인한다.
- 이전 보존 결과는 시작94개 중 관리문서2개 외92개 동일·삭제0, 제외8개(IDE6/backup2) 로컬 보존이었다. 이번 F04에서는 전체 SHA를 반복하지 않고 git status/diff로 승인된4파일만 변경됨을 확인했다.
- 최근 체크포인트(2026-12-10): 기준 main/원격 9801c7e7fd88b40d4b64ef10df492efadc95099e 및 깨끗한 작업트리 확인. F04 계약 확정·주석/테스트3개/보고서/STATUS 총4파일 저장, 동작 로직 수정 없음. 선택3+신규3 및 전체88 PASS. 이번 4파일만 보안/diff 검토 후 단일 commit/push하며 최종 결과는 실제 이력/완료 보고로 확인한다. M01/I01 미착수.

## 다음 정확한 시작점

1. 중단 시 02-17-8 변경4파일의 commit/push 및 원격 SHA 일치를 확인하고 미전송만 이어간다. 완료된88개 테스트를 이유 없이 반복하지 않는다.
2. F04 구현 잔여 없음. M01은 별도 승인 후 범위·선행조건을 확인한다. 모델/ERP 연결을 자동 시작하지 않는다.
3. ChatGPT 연결 도구의 저장소 접근은 로컬 push와 별개이며 이번 F04 완료 조건에 포함하지 않았다.

## 필요한 상세 근거만 참조

- [02-17-7 F03·85개 검증](02_17_7_transition_confirmation_report.md)
- [02-17-6 F01/F02](02_17_6_organization_resolution_report.md)
- [02-17-5 인수/미해결 식별](02_17_5_acceptance_review.md)
- [02-17-1 구조 설계](02_17_1_architecture_review.md)
- 기존 RESEARCH_PLAN.md는 빈 계획 파일로 보존한다. 현재 상태/재개는 이 문서만 갱신하며, 의미 있는 작업/중단 시 완료·진행·미완료·다음 한 동작과 검증/저장/Git 상태를 간단히 적는다.
