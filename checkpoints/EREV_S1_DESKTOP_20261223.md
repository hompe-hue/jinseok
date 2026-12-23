# S1 데스크톱 실행 준비 기록 · 2026-12-23

[기존 S1 발급 및 판정 기준](EREV_S1_READY_20261207.md)을 유지했다. 기준 커밋은 363fd2e919e899a27ae3d97f014be7146f0c4c5d이다. 이번 변경은 Windows에서 한 건을 실행하고 결과를 수집하기 위한 보조 자료다.

**상태**  S0와 S2까지 기본 비교 2/15건 완료. 13건 남음. 이번 작업에서 CRUISE M 실행 0회. S1 유효 판정 후 12건 남음. 추가 연구 단계나 시나리오를 만들지 않았다.

## 다음 시작점

1. [S1 데스크톱용 묶음](https://chatgpt.com/library?file_id=libfile_07250e7f6e5c8191960eab1901aa2282&account_id=personal)을 Windows에서 풀고 [실행 안내](../research/erev_s1_desktop_20261223/START_HERE.txt)를 확인한다. 파일 접근은 해당 계정에 한정된다.
2. [공식 데스크톱 앱 안내](https://learn.chatgpt.com/docs/computer-use)에 따라 앱 접근 권한을 확인한다. Windows 창을 볼 수 있는 세션에서 [작업 지시문](../research/erev_s1_desktop_20261223/DESKTOP_TASK_KO.md)을 따른다. 이 기록을 작성한 환경에서는 Windows 조작과 실제 AVL 구문 및 실행 확인이 불가능했다.
3. EREV_Grade4_120_S1_720s.proj의 REEV_MBE / Cycle Run / ANL61905060을 확인하고 해당 Job이 없을 때만 720초 1회 실행한다. 진행 중인 Job을 중복 제출하지 않는다. 완료한 Job이 있으면 저장 결과부터 확인한다.
4. 같은 Job의 CSV 7개와 Job Log를 확보한다. 각 CSV는 0~720초, 10 ms 간격, 데이터 72,001행이다. Generator Monitor는 24채널과 Time 총 25열이다. 누락된 CSV는 같은 Job에서 다시 내보낸다. 평가기와 실제 신호 검증을 거쳐야 유효 사례로 집계한다.

## 보존 및 확인 범위

- EREV_S1_Desktop_20261223.zip SHA256 `9a5f2527ff7fe0d88175c59e473e912a2e9509f1fde833387034a8ae26b97377`
- 발급된 PROJ, FMU 및 protocol 7개 파일의 바이트 일치를 확인했다. [구성 및 신호명](../research/erev_s1_desktop_20261223/S1_SOURCE.json)과 [체크섬](../research/erev_s1_desktop_20261223/SHA256SUMS.txt)을 보존했다.
- [수집 코드](../research/erev_s1_desktop_20261223/collect_s1.py)는 로컬 CSV를 검사하고 원본을 묶는다. 시뮬레이터 조작 및 외부 전송 기능은 없다. Job의 동일성은 화면과 기록으로 확인한다.
- [파일 검사 내역](../research/erev_s1_desktop_20261223/PACKAGING_QA.json)에 기존 S2의 16채널, 누락 및 잘린 파일의 거부 결과와 임시 형식 시험 범위를 기록했다. 형식 시험에 쓴 자료는 연구 결과로 사용하지 않았다.
