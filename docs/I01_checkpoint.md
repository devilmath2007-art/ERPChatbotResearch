# I01 — ERP 최소 연결 사전 조사 중단

기준일2026-12-10. 연구c807173 / ERP2a5b9ca. M01/F01~F04 완료 유지, I01 구현 전 중단.

## 1. 승인

최신 사용자 지시로 EMP_COUNT1개 ERP 최소 연결의 사전 조사·가능 시 구현이 승인됐다. 과거 ERP 연결 미승인은 이 범위만 대체한다. 기존 모델 재학습/튜닝/UI/다른 의도 확장은 금지다.

## 2. 확인·중단

레거시 EMP에는 부서·기준일 count 서비스가 없고 삭제 방어 COUNT를 업무 조회로 호출할 수 없다. EMP3 chart에 기존 HR grant/dataset/asOf 기반 집계가 있지만 어느 조직 체계를 쓸지, 직접/하위포함 인원 및 '관리자 이상' 역할 매핑이 미확정이다. 모델의 DEMO 조직ID를 실제 ERP ID로 전달할 수 없다. 기존 Java/Python은 EMP2 점수 분포 경로뿐이며 NLU 연결이 없다. 안전 경계 구현을 임의 확대하지 않았다.

ERP 측 근거는 C:/ERPModuleV2/docs/ERPModuleV2/stageI01-2026-12-10/CHECKPOINT.md와 그 파일이 명시한 소스다. 실제 EMP3 조회는 필수 감사 append가 있으므로 SELECT만 허용한 테스트에서 호출하지 않았다.

## 3. 검증

SOURCE REVIEW만 수행. 모델·95개 회귀·평가 재실행 없음, 기존95 PASS는 c807173 기록 재사용. 신규 테스트/모의 통합/실제 조직/직원 수/ERP 보안·감사·회수는 NOT TESTED. Oracle·API 호출/계정/감사쓰기·ERP 및 연구 소스/모델/데이터 변경 없음. gate=false 유지.

## 4. 최소 재개 조건

EMP3 chart(dataset/asOf/인가된 조직ID·직접 또는 하위포함) 재사용 또는 별도 승인할 DEPT/EMP 현재행 집계 중 대상을 확정한다. 정확한 기존 시스템 역할과 HR grant/EMP_READ 교집합, 실제 검증의 필수 감사 쓰기 허용 범위를 결정한 뒤 최소 내부 NLU/Java 대화 보안 연결 범위를 정한다. 계정/grant 자동 부여나 권한 완화는 하지 않는다.

## 5. 저장·다음

연구 변경은 이 문서와 STATUS 총2파일, ERP는 자체3문서만 로컬 저장. 정상 완료 아님, commit/push 미수행. 다음 한 동작은 대상·역할·감사 검증 범위의 사용자 결정이다. I01 중단, 다른 작업으로 확대하지 않는다.


**I01-B 재개 — 2026-12-10**

최신 사용자가 EMP3 기존 집계·DEVELOPER만+기존HR grant/행·기간 권한·필수 감사 INSERT·서버실행을 승인했다. 이전 역할/감사 미확정은 해소됐다. 원본 데이터/grant 변경은 금지다.

ERP chart 의미는 asOf 허용 범위 내 재직·직접 주 소속 인원(headcount), 하위포함 distinct(totalHeadcount)으로 평가 대상 수가 아니다. 실제 DB READ ONLY 준비점검에서 SYNTHETIC dataset1/LIVE0, 이름 영업부0, HR_PROFILE_READ grant 전체0·유효grant DEVELOPER0을 확인했다. 실제 대상/기존 grant가 없어 원본·권한을 생성하지 않고 I01-B 구현 전 중단했다. 합성/다른 조직을 실제 영업부로 대신하지 않는다.

ERP의 기존 I01 체크포인트5항에 진단 방식/제외조건/재개 근거를 누적했다. 진단은 기존 Java JDBC 설정 helper 재사용·SET TRANSACTION READ ONLY·SELECT·rollback이며 개인/비밀값 출력 없음. 업무 count/차트 API 호출·필수 감사 쓰기·서버실행은 하지 않았다.

연구 모델/95테스트/ERP 회귀 재실행 없음. 기존95 PASS는 이전 기록이며 이번 업무 인증·감사·실제 수치/회수/통합은 NOT TESTED. 연구2문서·ERP3문서만 갱신, ERP .runtime Git제외 로컬 진단파일1개 추가. commit/push 미수행. 다음은 준비된 실제 dataset/영업부 조직·기존 DEVELOPER HR grant가 있는 대상 환경 확인이다. 새 원본/grant를 임의 생성하지 않는다. M01/F01~F04 완료·gate=false 유지.


**I01-P 준비 점검 완료 — 2026-12-10**

최신 사용자는 SYNTHETIC 기반 READ ONLY 준비만 승인했다. 모델/연결/모든Oracle쓰기/권한변경 금지다. ERP 기존 체크포인트에 상세 보존: SYN-full-009a46312bca(가온제조유통 — 합성 연구 전용), 자료기간[2021-01-01,2026-01-01). 추천은 영업 가상 팀1/SALES_T1, asOf2025-12-31이며 실제 유효 재직/소속 자료와 하위조직 없음 확인. 영업부로 alias하지 않는다. headcount=허용 직접 주 소속 재직자, totalHeadcount=허용 하위포함 distinct. chart 실제 숫자는 미조회.

활성·승인 DEVELOPER 계정ID1, HR_PROFILE_READ grant0. 최소 필요 범위는 해당계정/dataset/HR_PROFILE_READ/ORG SALES_T1. 현재·조회기간 모두 유효해야 하므로 점검일2026-12-10 적용 예시[2025-12-31,2026-12-11), 적용일 변경 시 재검토 필요. 별도 검토·승인된 grant 등록/회수 절차가 필요하며 전용 관리API/UI는 현재 없다. 적용하지 않았다. 이후 민감조회는 필수 감사 append 성공 전 응답 금지.

기존 로컬 진단 재사용·READ ONLY SELECT/rollback PASS. 연구소스/모델/95개테스트/평가 재실행 없음. 권한·감사쓰기/서버/챗봇연결 없음. 이전5문서만 갱신, commit/push 없음. I01-P 완료·I01미구현. 다음은 준비 결과 보고 후 추천조건/최소권한 별도 절차 승인 대기다. 자동 부여/연결 금지.
