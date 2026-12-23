# S1 실행 전 Windows 연결 점검 · 2026-12-23

기준 커밋은 b28a793d3305bdb9c10d37353d349b22ca517288이다. 재개 시 [최신 진행 기록](EREV_CURRENT.json)과 실제 Job을 먼저 확인한다. 이 문서는 연결 점검 이력이다.

## 확인 범위

- 최신 AGENTS.md, 진행 기록, [S1 발급 기준](EREV_S1_READY_20261207.md), [연속 실행 지시문](../research/erev_progress/desktop/DESKTOP_TASK_KO.md)을 대조했다. [직전 원격 검사](https://github.com/hompe-hue/jinseok/actions/runs/51282964187)와 로컬 audit.py가 통과했다.
- [연속 실행 묶음](EREV_CONTINUOUS_20261223.md)의 ZIP 무결성과 구성 파일 20개의 해시를 대조했다. 프로젝트·FMU·사전 판정기와 분석 환경을 확인했다. S1의 판정 항목 32개는 실행 전 기준이며 통과했다는 의미가 없다.
- 이 작업에서 Windows 앱 목록 및 창 제어 연결을 두 번 확인했다. 사용할 수 있는 데스크톱 앱은 0개였다. CRUISE M의 Open, 기존 Job 조회, Run 및 결과 내보내기는 수행하지 못했다. 확인 가능한 저장 자료에 새 S1 결과가 없었다. PC의 기존 Job 유무는 아직 알 수 없다.
- 제공된 화면 캡처에서 CRUISE M의 Project → New 화면과 왼쪽 Open 메뉴를 확인했다. 캡처만으로 실제 창 조작이나 프로젝트 로드 여부를 확인할 수 없다.
- 신규 Job 0건, 시뮬레이션 실패 0건. 유효 사례는 S0와 S2로 2/15건이고 잔여 13건이다. 진행 기록, 물리 입력 및 판정 기준을 변경하지 않았다.

## 다시 연결할 때

1. CRUISE M이 실행 중인 Windows PC의 ChatGPT 데스크톱 앱에서 새 채팅을 열고 `@Computer`로 시작한다. 활성 데스크톱에서 CRUISE M 창이 실제로 보이는지 확인한다. [공식 컴퓨터 사용 안내](https://learn.chatgpt.com/docs/computer-use)
2. 같은 S1이 대기 중이면 에이전트가 보관된 실행 묶음과 공통 FMU를 대조한다. 실행 중인 Job이나 저장되지 않은 작업을 보호한다. 해당 프로젝트가 아직 열려 있지 않으면 CRUISE M의 **Open**으로 `EREV_Grade4_120_S1_720s.proj`를 연다.
3. REEV_MBE / Cycle Run / ANL61905060, 종료 720초와 10 ms 기록을 확인한다. 동일 사례가 진행 중이면 관찰하고, 완료 결과가 있으면 그대로 분석한다. 새 실행이 필요할 때만 한 번 제출한다.
4. 이후 분석·백업·원격 확인·다음 실행은 연속 실행 지시문을 따른다. 창 접근 확인만으로 실행 횟수를 올리지 않는다.
