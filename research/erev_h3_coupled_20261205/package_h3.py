from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import hashlib,json,shutil

ROOT=Path(__file__).resolve().parents[1];out=ROOT/'outputs/erev_h3_coupled_20261205'
qa=json.loads((out/'BUILD_QA.json').read_text());replay=json.loads((out/'OFFLINE_REPLAY_QA.json').read_text())
assert qa['status']=='STATIC_GRAFT_PASS_RUNTIME_PENDING' and replay['status']=='OFFLINE_LONG_REPLAY_PASS'
assert qa['data_connection_direction_checks']==23
for name in ['build_h3_coupled.py','replay_h3_fmu.py','package_h3.py']:shutil.copy2(ROOT/'audit_scripts'/name,out/name)
(out/'sources').mkdir(exist_ok=True)
shutil.copy2(ROOT/'recovered_h2_protocol/BEV_H2_SOC16_Grade4_OFF_540s.proj',out/'sources/H2_SOURCE.proj')
shutil.copy2(ROOT/'recovered_generator_protocol/EREV_Request26_Restart_Profile20s.proj',out/'sources/REQUEST_SOURCE.proj')
(out/'logs').mkdir(exist_ok=True)
for name in ['h3_build.log','h3_build_r1.log','h3_build_r2.log','h3_offline_replay.log']:shutil.copy2(ROOT/'outputs'/name,out/'logs'/name)
definition=json.loads((out/'TEST_DEFINITION.json').read_text())
definition['frozen_before_actual_run']='2026-12-05'
definition['evaluation_reference']='evaluate_h3.py; thresholds in this script are fixed before actual H3 submission'
definition['scope']='One clock-requested coupled source run; not S0-S4 and not complete fuel/engine validation'
(out/'TEST_DEFINITION.json').write_text(json.dumps(definition,ensure_ascii=False,indent=2)+'\n')
doc=f'''# 다음 실제 실행: H3 26 kW 주행 결합 검증 1회

상태: 정적 연결 검사 및 Linux FMI 장시간 입력 재생 통과. **CRUISE M 로드·주행 실행·수렴은 아직 확인 전**이다. 이 파일은 S0–S4 비교 결과가 아니다.

## 실행할 파일
`EREV_H3_26kW_Coupled_540s.proj`

동봉 `EREV_Request26.fmu`를 **C:/CRUISEM/EREV_Request26.fmu**에 둔다. 다른 경로이면 Electrical FMU 1의 File에서 동봉 FMU를 선택한다. 기존 FMU 바이트를 그대로 사용한다.

- PROJ SHA-256: {qa['output_project_sha256']}
- FMU SHA-256: {qa['unchanged_FMU_sha256']}
- H2 원본: {qa['H2_source_sha256']}

## 이번 실행의 목적과 조건
H2에서 확인한 차량과4% 경사에 검증된 요청형26 kW DC 발전원을 결합하고, 실제 발전 전류가 차량 전류 제한과 공통 DC 버스 수지에 반영되는지 확인한다. 원래 엔진/발전기는 계속 OFF다. 실제 Volt 엔진 기동·열·연료의 통합 검증으로 해석하지 않는다.

| 항목 | 설정 |
|---|---|
| Case | REEV_MBE / Cycle Run / ANL61905060 |
| 종료 | 540초; 속도 입력 프로파일 마지막도540초 |
| 계산·FMU 통신 | 2 ms |
| 원시 결과 기록 | 10 ms, 54,001행 |
| 초기SOC | 양쪽 모듈16% |
| 목표속도 | 0→120 km/h를50초까지, 이후120 유지 |
| 도로 | 거리2 km 이후4% 경사; H2 경사 연결 유지 |
| 보조전력 | 기존0.4 kW 유지 |
| 발전 ON 요청 | 100.000초 |
| 발전 OFF 요청 | 535.000초 |
| 발전원 | 26 kW net DC, 지연0.5초, 상승20 kW/s, 정상하강50 kW/s |
| 최소 ON / OFF | 기존10초 / 5초 |
| 충전수용 | min(저장 BMS 충전가용출력 절댓값, 160 A×버스전압) |
| 외부 보호 자극 | 없음; 기존100–500 V FMU 수치 보호 유지 |

약100.5초부터 상승,101.8초 부근26 kW,535초부터 감소하여535.52초 부근0이 기준파형이다. 통신·기록에 따른 표본 양자화가 있다. 103–534초를 정상창으로 정했다. 수치100–500 V와160 A는 연구 모델 가정이며 실제 OEM 한도가 아니다.

현재 발전OFF H2의 등판 DC 수요는 약49.25 kW다. 발전ON 정상창에서는 발전26 kW와 배터리 약23.25 kW의 분담을 예상하지만, 이 수치는 아직 주행 실행 관측값이 아니다. SOC5% 또는 차속실패 시점과 S0–S4 유효성은 이번 실행의 합격 항목에 섞지 않는다.

## 같은 Job에서 확보할 자료
새 계산 결과가 선택됐는지 먼저 확인한다. CSV는 그래프 이미지가 아닌 전체 원시0–540초, 채널·단위2행 헤더를 유지한다. 아래 이름으로 보관하면 평가기에 바로 넣을 수 있다.

| 원래 컴포넌트·결과 경계 | 보관 이름 |
|---|---|
| BMS Monitor 전체 채널 | BMS.csv |
| Vehicle Monitor 전체 채널 | Vehicle.csv |
| Range Extender Monitor 전체 채널, native OFF 확인용 | RangeExtender.csv |
| Wheel FL / Mechanical의 Dynamic/Static/Kinetic power, Dynamic torque, Speed | Wheel_FL.csv |
| Wheel FR / 같은 Mechanical 채널 | Wheel_FR.csv |
| Generator Monitor 13개 전체 채널 | Generator.csv |
| Electrical FMU 1 / Plus의 Current, Potential, Power, Energy | FMU_Plus.csv |

추가로 **이번 Job Log 전체** 및 실행 후 저장PROJ 또는 EFM을 보존한다. 현재 입력 경로·실행 시각·완료/경고/결과 저장 문구가 필요하다. 예전066 로그는 이번 로그를 대신하지 않는다. 컴포넌트 이름/CSV 헤더를 임의로 바꾸거나 다운샘플링하지 않는다. CSV 7개는 Job1회다. 출력이16초에서 끝나면 새 프로젝트와 Case·속도 프로파일 끝점이540초인지 확인하고, 그 결과를540초 완료로 처리하지 않는다.

## 동결한 수치 판정
사전 평가기는 원시 시각 그대로 적용한다. 시간 이동·평활화·발전 전력의 사후 크기 보정은 하지 않는다.

- 동일 시각0–540초·54,001행·최대10 ms, 초기SOC16%, 기존 목표 프로파일.
- native Range Extender의9개 속도/연료/출력/상태 채널0.
- 요청100–535초, 기동1회, 정상 발전26±0.1 kW, 원래 파형 RMSE≤0.1 kW, 요청 전/정지 후 발전≤0.05 kW.
- 배터리 방전(+) + 발전 주입(+) − 모터DC − 보조DC의 최대 절대잔차≤0.1 kW.
- Plus V·I 전력, 버스전압, 발전원 Load 입력, 충전수용, 전류 제한 집계를 각 원래 단위와 부호로 대조한다. 정상창 전류제한 식 잔차≤0.5 A.
- 103–534초 목표속도차≤1 km/h, 도로 원신호/적용4%, 고도/등판저항·휠회전 저장 경계 일치.
- OCV/R 전압 최대잔차≤0.5 V, 배터리 단자+I²R−OCV 에너지 절대잔차≤0.02 kWh.
- H2와 발전 요청 전 DC수요 최대차≤0.2 kW, 정상창 DC수요 평균차≤0.5 kW. 기존 부하를 바꿔서 수지를 맞추지 않는다.

전체 구현 조건과 원본 해시는 evaluate_h3.py 및 BUILD_QA.json에 있다. 평균/표본표준편차는 한 Job의 시간 변동으로만 보고한다.

## 준비 검증과 한계
차량 원본에 새 FMU·요청 인터페이스·발전 모니터3개 역할, 전기 단자2개 및 데이터/집계 연결만 추가했다. 전부 되돌리면 H2 전체 의미 구조와 일치한다. 기존 배터리·구동계·질량·경사·제어 코드·솔버는 보존됐다. 추가/교체 데이터 연결23개의 포트와 IN/OUT 방향, 중복ID·누락/선행 참조가 없음을 확인했다.

Linux 원본 FMU에540초 명시 실험을 설정하여270,001개2 ms 표본을 입력 재생했다. 파형 RMSE는{replay['profile_RMSE_W']:.6f} W, 기동1회·26 kW·정지·단자부호가 일치했다. 요청 C 함수를 별도 컴파일해100/535초 경계·부하 합산·충전 상한을 확인했다. FMU 내부 XML의16초 DefaultExperiment는 바이너리 동일성을 위해 그대로 유지했고, 프로젝트 캐시·미션 종료는540초다. 해당 기본값이 하드 정지로 작동하지 않음은 명시적540초 FMI 재생에서 확인했다.

이 재생은 H2 전압/부하를 입력으로 고정하고 충전수용 입력은160 A×해당 전압을 사용했다. 차량/배터리/DC 버스를 함께 풀지 않았으므로 H3 실제 결과로 쓰지 않는다. OFFLINE_FMI_REPLAY.csv는 이 진단이며 actual CSV와 별도다. 전력 부족이 발생하지 않는 조건에서 S3의 이득을 강제로 만들지 않는다.

연료는 기존 Volt Gen2 공개 온간 정상맵의 지원 전력/전압 범위와 안정 구간을 별도로 감사한 후 후처리한다. 이번 전기 검증만으로 전체 연료량·냉간·시동·저부하·열 모델 검증을 주장하지 않는다. 실제 실행 전압이406 V 자료와 다르면 사용 가정과 불확실성을 구분한다.

## 남은 실행 횟수
H2 실제1회 수치검증 통과. 현재 H3 준비 과정의 실제 CRUISE 실행은0회다.

| 구분 | 남은 예정 실행 |
|---|---:|
| H3 차량 결합 검증 | 1 |
| S0–S4 주 비교, 3미션×5전략 | 15 (완료0/15) |
| 현재 기본 계획 합계 | 16 |
| 민감도/확장/실패 보완 | 조건부, 위16회에 미포함 |

H3는 시각 요청을 사용해 S0–S4 전략과 달라 별도1회로 집계했다. 통과하면15회가 남는다. 후보 민감도6/확장6은 아직 집행하지 않는다. 이16회는 논문 완료까지의 확정 총횟수가 아니다.

## 재현·다음 시작점
실제 CSV를 exports 폴더에 위7개 이름으로 두고 `python evaluate_h3.py exports actual_result`를 실행한다. numpy/pandas/scipy 필요. Job Log/실행 해시는 별도로 대조한다.

프로젝트 재생성: `python build_h3_coupled.py --h2 sources/H2_SOURCE.proj --donor sources/REQUEST_SOURCE.proj --fmu EREV_Request26.fmu --output rebuilt`

진단 재생성(Linux): `python replay_h3_fmu.py --output . --input-trace H2_BASELINE_TRACE.csv` (gcc 필요). 오프라인이며 신규 Job0회.

다음 시작점은 이 프로젝트의 **실제 CRUISE M 1회 실행 결과 수령**이다. 추가 OFF 경계나 완료된 정차 보호/재기동 시험을 반복하지 않는다. 결과를 검증한 뒤 다음 번호인 전략 주행 준비로 넘어간다.
'''
(out/'START_HERE_KO.md').write_text(doc)
hashes=[]
for p in sorted(out.rglob('*')):
 if p.is_file() and '__pycache__' not in p.parts and p.name!='SHA256SUMS.txt':hashes.append(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+str(p.relative_to(out)))
(out/'SHA256SUMS.txt').write_text('\n'.join(hashes)+'\n')
archive=ROOT/'outputs/EREV_H3_26kW_Coupled_540s_20261205.zip'
with ZipFile(archive,'w',ZIP_DEFLATED) as z:
 for p in sorted(out.rglob('*')):
  if p.is_file() and '__pycache__' not in p.parts:z.write(p,p.relative_to(out))
with ZipFile(archive) as z:assert z.testzip() is None
print(json.dumps({'archive':str(archive),'files':len(hashes)+1,'bytes':archive.stat().st_size,'project_sha256':qa['output_project_sha256'],'status':'READY_FOR_ONE_ACTUAL_H3_RUN'},ensure_ascii=False))
