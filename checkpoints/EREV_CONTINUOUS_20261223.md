# EREV 연속 실행과 검증 · 2026-12-23

[현재 진행 현황](EREV_CURRENT.md) · [Windows 작업 지시문](../research/erev_progress/desktop/DESKTOP_TASK_KO.md) · [데스크톱 실행 묶음](https://chatgpt.com/library?file_id=libfile_a9445798f2d4819193e6cb4f86d39aae&account_id=personal)

기본 비교 2/15건 완료, 13건 남음. 추가 실행 0회. S0와 S2는 각 22개 항목을 통과했다. S1이 유효하면 3/15건으로 갱신하고 12건이 남는다. 미션 추가나 원래 연구 기준 변경은 없다. S0·S2의 미확보 Job Log와 저장 프로젝트 해시는 기존 Job에서만 보완한다.

## 저장과 대조

- [첫 번째 커밋](https://github.com/hompe-hue/jinseok/commit/8a31d5cd99bb2951e81e1abf3ec7cb548e034f14)에 S0와 S2의 CSV 14개를 원본 그대로 복구할 수 있도록 압축해 보존했다. 5개 묶음의 해시와 내부 체크섬 139건을 대조했다. [복구 기록](../research/erev_progress/BASELINE_RESTORE_20261223.json)
- [두 번째 커밋](https://github.com/hompe-hue/jinseok/commit/ca485479578c2063aa0cd16e0200d05bc64d3cc3) 이후 main의 관련 변경마다 GitHub에서 원본과 집계의 일치 여부를 검사한다. [첫 원격 검사](https://github.com/hompe-hue/jinseok/actions/runs/51281673167)가 통과했다. 검사는 저장소에 올라온 자료에 적용되며 PC의 AVL 프로그램을 감시하거나 실행하지 않는다.
- [분석 도구 점검](../research/erev_progress/desktop/REVIEW_QA.json)에서 기존 두 주행의 구간 통계 100개, 발전 응답과 에너지·SOC 차이를 검산했다. S0·S2를 S1으로 제출하는 경우를 거부했다. 실제 S1의 Windows 실행과 판정은 아직 확인되지 않았다.

## 다음 시작점

사용자 PC를 제어할 수 있는 데스크톱 세션에서 먼저 기존 Job의 진행 여부를 확인한다. 보관된 묶음은 계정에 저장된 EREV_Desktop_Continuous_20261223.zip이다. 직접 불러와서 처음 필요할 때만 별도 폴더에 푼다. 기존 [S1 발급 기준](EREV_S1_READY_20261207.md)과 동일한 PROJ·FMU·판정 파일을 사용한다. 조작 권한은 [공식 설정 안내](https://learn.chatgpt.com/docs/computer-use)를 따른다.

현재 대기 프로젝트는 EREV_Grade4_120_S1_720s.proj, 720초다. 연속 운영에서는 한 번에 한 Job만 실행한다. S1 원시 신호 7개와 로그 확보, 동결 판정 및 비교 해석, 실제 결과 커밋과 원격 확인까지 진행한다. 이후 조건을 원계획에서 확인해 다음 실행본을 따로 준비하고 커밋한다. 사용자가 프로젝트를 받아 실행할 때까지 기다리지 않고 같은 데스크톱 작업에서 실행을 이어간다. 사전 확정되지 않은 후속 조건은 임의로 채우지 않는다.

원래 S1 묶음의 단일 실행 지시를 위 연속 운영 방식으로 갱신했다. 새 묶음은 지시문과 분석 도구를 포함한다. Windows 창 제어와 사례 간 전환은 연결된 데스크톱 에이전트가 수행한다. ZIP 자체에 AVL 무인 실행기, 외부 업로드 또는 상시 서비스가 들어 있지 않다.

묶음 SHA-256 `ecea8b3b2209105712a389807755e7652913cef13126e0805b4420d5b3550c10`
