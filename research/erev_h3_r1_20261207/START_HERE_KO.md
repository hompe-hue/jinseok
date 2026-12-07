# 다음 실제 실행: H3R1 클록·FMU 종료 설정 보완, 540초 1회

**실행 파일은 이 패키지 맨 위의 EREV_H3R1_ClockStop540.proj입니다.** 정적·컴파일 검사는 완료했으며 CRUISE M 실제 실행은 아직0회입니다.

## 실행 순서
1. ZIP을 새 폴더에 풀고 동봉 **EREV_Request26_H3R1.fmu**를 **C:/CRUISEM/EREV_Request26_H3R1.fmu**에 복사합니다. 이전 EREV_Request26.fmu와 이름이 다릅니다. 다른 경로를 쓰면 Electrical FMU 1 → File에서 새 H3R1 FMU를 선택합니다.
2. 맨 위의 **EREV_H3R1_ClockStop540.proj**를 엽니다. reproduction_sources 폴더의 원본은 재현용 출발 파일이므로 다음 실행에 사용하지 않습니다.
3. **REEV_MBE → Cycle Run → ANL61905060**을 실행합니다. End time **540초**, 계산/통신 **2 ms**, 원시 결과 기록 **10 ms**가 이미 설정돼 있습니다.
4. 같은 새 Job에서 아래7개 CSV를 **0–540초 전체·54,001행**으로 내보냅니다. 원래 컴포넌트명·단위2행 헤더를 유지하고, 그래프 축 범위에 맞춰 자르거나 다운샘플링하지 않습니다.

| 내보낼 컴포넌트/결과 | 평가기용 파일 이름 |
|---|---|
| BMS Monitor 전체 | BMS.csv |
| Vehicle Monitor 전체 | Vehicle.csv |
| Range Extender Monitor 전체 | RangeExtender.csv |
| Wheel FL / Mechanical 전체 | Wheel_FL.csv |
| Wheel FR / Mechanical 전체 | Wheel_FR.csv |
| Generator Monitor 전체 **15개 채널** | Generator.csv |
| Electrical FMU 1 / Plus의 Current·Potential·Power·Energy | FMU_Plus.csv |

Generator Monitor에는 기존13개에 **Request Clock Actual s**, **Request Clock Index**가 추가됐습니다. 이 두 채널도 포함해야 실제 내부 시각과 기록 순서를 확인할 수 있습니다. CSV 원래 숫자 정밀도를 보존합니다.

5. **이번 R1 Job Log 전체**도 확보합니다. 로그 입력 경로가 H3R1 계산을 가리키는지 확인합니다. 가능하면 이번 결과 폴더의 **REEV_MBE.efm** 또는 실행 후 저장PROJ도 함께 보존합니다. 기존 H3의09:30:03 로그를 R1 로그로 다시 쓰지 않습니다.

## 이번 수정이 필요한 이유
기존 H3는 실제 Plus 단자를 포함한 사전30개 조건 중29개를 통과했습니다. 최대 DC 잔차는0.003322972W로 물리 수지는 일치했습니다. 다만100.00초 요청ON 한 표본이 기대1/기록0이어서 원래 전체합격은 보류 상태입니다. 부동소수점 시각 누적으로 같은 양상을 재현할 수 있지만 실제 커널 시각은 이전 로그에 없었습니다.

R1에서는 **기준을 완화하지 않고** 시험용 요청의 명목2ms 스텝 인덱스를 사용합니다. ON은50,000번째 스텝(100초), OFF는267,500번째 스텝(535초)입니다. 컴파일한 원본/수정 C코드를270,001개 고정 스텝에 적용했을 때 누적시각 불일치는 원본1개, 수정본0개였으며 부하·충전수용·보호 출력은 동일했습니다. 이는 오프라인 검사이며 R1 실제30/30 합격을 뜻하지 않습니다.

또한 원래 배포 FMU의 DefaultExperiment stopTime16 때문에 실제 로그에 초과 경고가 나타났습니다. 이번 FMU와 프로젝트 캐시의 기본종료 메타데이터는 **540.002초**입니다. 실제 미션/프로파일/결과 종료는 계속 **540초**이며,0.002초는 끝점 부동소수점 초과 경고를 피하기 위한 한 통신 스텝의 메타데이터 여유입니다. End time을540.002로 바꾸지 않습니다. 실제 Windows 실행에서 경고가 없어졌는지는 새 로그로 확인합니다.

## 유지한 연구 조건과 검증
- 차량/배터리/질량/도로/보조0.4kW/구동계/기존제어와 솔버는 보존했습니다. 초기SOC16%, 목표0→120km/h50초 후 유지,2km 이후4% 경사입니다.
- 발전정격26kW, 지연0.5초, 상승20kW/s, 하강50kW/s, 최소ON10초/OFF5초는 그대로입니다. 본래 Range Extender는 계속OFF입니다.
- 새 FMU는 modelDescription.xml의 stopTime만 바꿨습니다. Windows DLL·Linux SO·발전원 C소스는 원본과 바이트까지 같습니다. 새 FMU 전체해시는 달라졌습니다.
- 원래30개 수치 판정과 허용기준을 그대로 사용합니다. 시각을 사후 이동하거나 이전29/30 결과를PASS로 다시 표시하지 않습니다.
- 새 시각 관측2채널은 모니터에만 연결되며 차량/발전 제어로 되먹임하지 않습니다. 관측 포트의 방향/인덱스·중복/누락/선행 참조·압축 무결성과 전체 의미 구조 되돌림 검사를 통과했습니다.
- E-Motor 대수루프에 임의의 Signal Decoupling을 추가하거나 초기마찰/열모델을 수정하지 않았습니다. 다른 경고는 원문을 남겨 해석합니다.

## 현재 완료와 남은 횟수
| 구분 | 현재 상태 |
|---|---|
| 원래 H3 | 실제Job1회,540초 완료,29/30; 원판정 보존 |
| 이번 R1 준비 | 실제Job0회, 정적·컴파일 검사 완료 |
| 다음 R1 보완 확인 | **1회** |
| S0–S4 주 비교 | 완료0/15, **15회 남음** |
| 현재 기본 신규 예정 | **총16회 = R1 1 + S0–S4 15** |
| 민감도/확장/추가 보완 | 조건부 별도 |

R1이 원래 기준을 충족하면 다음 전략 단계로 넘어가고 핵심15회가 남습니다. 기존 H2·066·정차 보호/충전/재기동 시험을 다시 실행하지 않습니다. 이16회는 논문 종료까지의 확정 총횟수가 아닙니다.

## 파일 식별·재현
- PROJ SHA-256: 982635b2e7faefaaccbcedd5dd0afbc0ac0fad4a12adbb7bd078f51fcb811510
- 새 FMU SHA-256: a9d24a2e63a63d5cb4292060c306e4b64323981e2a3a0cc5720d73e3b727b347
- 동결평가기 SHA-256: 3875fcb8a233c8774fab50b9df522cb7e7be907dc7f0bceb878891f64807016f

실제 CSV7개를 exports 폴더에 두고 `python protocol/evaluate_h3.py exports actual_result`로 원래 판정을 실행합니다. numpy/pandas/scipy가 필요합니다. 새 관측2채널과 로그 메타데이터는 별도 보완 감사로 확인합니다. 현재 실제 결과는 없습니다.

PROJ/FMU 재생성: `python build_h3_r1.py --source-project reproduction_sources/H3_ORIGINAL.proj --source-fmu reproduction_sources/EREV_Request26_ORIGINAL.fmu --evaluator protocol/evaluate_h3.py --out rebuilt`

컴파일 클록 검사(Linux/gcc): `python check_h3_r1_clock.py --out .`

다음 시작점은 **이 R1의 실제540초 1회 실행**입니다. 원래 H3 결과가 없는 것으로 돌아가거나 요청 기준을 재정의하지 않습니다.
