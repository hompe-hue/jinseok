# CRUISE M에서 S1 한 건 실행 및 결과 수집

연구 기준은 hompe-hue/jinseok의 363fd2e919e899a27ae3d97f014be7146f0c4c5d에 기록돼 있다. S0와 S2까지 2/15건을 완료했다. 이 문서의 작업 범위는 동일 주행 조건의 S1 한 건이다.

## 1. 중복 실행 확인

- 사용자에게 허용받은 Windows 데스크톱에서 AVL CRUISE M 창이 실제로 보이는지 확인한다. 로컬 앱에 접근할 수 없으면 그 사실과 필요한 설정만 알려 준다.
- 이 폴더의 작업 기록과 CRUISE M의 Run Overview 또는 Job Overview를 확인한다. 연결된 경우 GitHub의 최신 체크포인트도 확인한다. 이미 해당 S1이 진행 중이면 완료까지 관찰하고, 완료된 결과가 있으면 같은 Job에서 내보낸다. 프로젝트에 남은 다른 전략 결과와 구분한다.
- 대상은 EREV_Grade4_120_S1_720s.proj, REEV_MBE / Cycle Run / ANL61905060이다. 같은 케이스명을 여러 프로젝트에서 쓰므로 프로젝트명과 Job 시작 시각을 함께 기록한다. 이전 결과를 삭제하거나 다른 프로젝트의 편집 내용을 덮어쓰지 않는다.

## 2. 실행

- 원본 해시 목록은 S1_SOURCE.json에 있다. Python 3.9 이상이 있으면 이 폴더에서 python collect_s1.py로 구성 파일을 확인할 수 있다. 해당 명령은 시뮬레이션을 시작하지 않는다.
- 공통 FMU의 참조 위치는 C:\CRUISEM\EREV_Request26_MS720.fmu 이다. 같은 해시이면 그대로 쓰고, 없으면 동봉본을 그 위치로 복사한다. 다른 버전이 있으면 덮어쓰지 말고 차이를 보고한다. 모델 설정 변경 없이 이 폴더의 S1 프로젝트를 연다.
- Simulations에서 Cycle Run, ANL61905060과 End time 720 s를 확인한다. 초기 SOC 16%, 120 km/h, 2 km 이후 경사 4%, 순발전 26 kW, 2 ms 계산, 10 ms 기록이다. 총 720초에 준비 120초와 지속 구간 600초가 들어 있다.
- 대상 Job이 없다면 Run을 한 번 누른다. Job 시각과 진행 상태를 기록한다. 응답이 느려도 중복 클릭하지 않는다. 완료와 결과 기록 성공을 확인한다. 실패 시 이 Job의 전체 로그와 최초 오류를 남기고 설정 변경 및 자동 재시도는 하지 않는다.

## 3. 같은 Job의 원시 기록 내보내기

이 폴더 아래 jobs\S1_YYYYMMDD_HHMMSS처럼 실제 실행 시각을 붙여 새 폴더를 만든다. 여기에 해당 Job의 결과만 넣는다. Results의 Data Browser에서 해당 Job과 아래 구성요소를 선택하고 기본 시간축과 단위 행을 유지해 CSV를 내보낸다. 표시된 실제 메뉴를 이용한다. 시간 범위는 0~720초이고 각 파일의 데이터는 72,001행이다.

| 저장 권장명 | CRUISE M에서 선택할 신호 |
|---|---|
| BMS.csv | BMS Monitor의 In 전체 |
| Vehicle.csv | Vehicle Monitor의 In 전체 |
| RangeExtender.csv | Range Extender Monitor의 In 전체 |
| Wheel_FL.csv | Wheel FL의 Mechanical 전체 |
| Wheel_FR.csv | Wheel FR의 Mechanical 전체 |
| Generator.csv | Generator Monitor의 In 24채널과 Time, 총 25열 |
| FMU_Plus.csv | Electrical FMU 1의 Plus 전체 |

Generator Monitor의 정확한 채널명은 S1_SOURCE.json에 있다. 특히 SOC Request, Power Request, S1 Low Since s, Prelimit Wheel Request W, EMS Long Acceleration, EMS Drive Load, EMS Motor Torque Max, EMS Motor Speed가 있어야 한다. 누락 시 기존 Job에서 해당 CSV만 다시 내보낸다.

동일 Job의 Job Log를 JobLog.txt로 보존한다. 로그에서 커널 경로, 시작 시각, 종료, 결과 쓰기 성공, 최초 오류 및 경고를 확인한다. 같은 결과 폴더의 summary.xml도 있으면 복사한다. 과거 로그를 섞지 않는다. 프로젝트명이 경로에서 축약될 수 있어 해당 Job의 화면 정보와 함께 확인한다.

실행 후 저장된 프로젝트 사본과 해당 Job 결과의 REEV_MBE.efm이 있으면 원본에 덮어쓰지 않고 Job 폴더 아래 snapshot 폴더에 별도로 보존한다. 두 파일은 기본 수집 ZIP에 포함되지 않는다.

## 4. 검사와 전달

이 폴더에서 아래 명령 중 적합한 하나를 사용한다. 대괄호 안을 실제 새 Job 폴더 경로로 교체한다. 파일 접근과 셸 실행에는 별도 앱 권한이 필요할 수 있다.

- Python 3.9 이상으로 수집만 할 때  python collect_s1.py "[Job 폴더]"
- NumPy 2 이상, pandas, SciPy도 설치되어 있고 사전 확정 평가까지 할 때  python collect_s1.py "[Job 폴더]" --evaluate

수집 도구는 CSV 7개의 부품명, 주요 채널, 시간축, 행 수와 유한한 수치를 점검한다. 원본은 그대로 두고 같은 폴더에 S1_capture_*.zip을 만든다. 로그가 없으면 MISSING으로 기록한다. 실행 결과와 경고가 불명확하면 해당 Job에서 확인한다. 자동으로 다른 서비스에 파일을 보내지 않는다.

Python을 쓸 수 없으면 같은 Job 폴더의 CSV 7개와 JobLog.txt, 있으면 summary.xml을 Windows의 압축 기능으로 묶는다. 수집 도구나 평가기를 실행하지 않았다면 미검증으로 명시한다. 실행 오류나 평가기 오류만을 이유로 시뮬레이션을 다시 돌리지 않는다.

ZIP 경로, Job의 프로젝트명과 시작 시각, CSV 누락 여부, 최초 오류 또는 경고, 평가 상태를 보고한다. 파일을 읽을 수 있으면 이 작업에서 직접 분석한다. 다른 채팅으로 옮겨야 하면 ZIP 한 개만 사용한다. 숫자 검증과 S1 제어 및 발전 응답을 확인한 뒤에만 유효 사례로 집계한다. 예비 SOC 5% 목표를 달성하지 못한 유효 사례도 포함한다. S1을 인정하면 3/15건 완료, 12건 남음이다.
