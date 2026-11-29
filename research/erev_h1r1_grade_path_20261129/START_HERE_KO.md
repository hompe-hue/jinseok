# 다음 실제 실행: H1R1 경사 입력 연결 확인 / 발전 OFF / 120초 1회

이전 H1의 120초 기록은 정상이나 계획상 경사 구간의 중력 부하가 나타나지 않았다. 실패 결과는 그대로 보존했다. **이번 파일은 빠져 있던 경사 신호 경로를 명시적으로 연결하고 적용 상태를 기록하는 수정본**이다. 오프라인 검사 완료, 실제 AVL 로드·실행은 아직 대기다.

## 실행

1. `BEV_H1R1_GradeConnected_OFF_120s.proj`를 연다. REEV_MBE → Cycle Run → ANL61905060, 종료120초, 전역 스텝/동기화0.002초, 매1스텝 출력을 유지하고 한 번 실행한다.
2. 주행 지령과 고도표는 이전 H1과 동일하다. 0–50초에0→120 km/h, 이후120 km/h 유지. 거리2km 전 고도0m, 이후 고도/거리 기울기0.04다. SOC·차량/배터리/모터 맵·질량·보조0.4kW·발전OFF는 변경하지 않았다.
3. 같은 Job에서 BMS Monitor, Vehicle Monitor, Range Extender Monitor, Wheel FL/FR Mechanical을 원래 이름·단위2행 헤더 및 원시2ms 간격으로 내보내고 Job Log를 함께 보존한다. 이번 BMS에는 아래4채널이 추가된다. 전부0–120초면 각60,001행이 예상된다. Data Browser에서 새 H1R1 결과를 선택하고 FR 헤더가 `(Wheel FR)`인지 확인한다.
4. 가능하면 실행 후 저장PROJ나 같은 결과 폴더의REEV_MBE.efm도 보존한다. 발행본 해시와 실제 실행본 식별은 별개로 기록한다.

| 추가 BMS 채널 | 단위 | 평지70–80초 예상 | 경사100–120초 예상 |
|---|---|---:|---:|
| Road Inclination Source | % | 0 부근 | 4 부근 |
| Road Gradient Actual | % | 0 부근 | 4 부근 |
| Inclination Resistance Force | N | 0 부근 | 크기 약689 |
| Road Altitude Source | m | 0 부근 | 거리2km 이후 증가 |

위 숫자는 **경로 점검용 예상**이며 실제 결과가 아니다. 경사 원신호와 적용 경사가 동시에4%여야 한다. 내부 무차원 경사는0.04이고 모니터의% 단위 변환으로4를 표시한다. 원신호와 적용 신호의 어느 쪽이0인지, 고도만 증가하는지에 따라 다음 진단 지점을 나눌 수 있다. 저항력의 원래 부호는 보존하고 크기를 검산한다.

## 구체적인 수정

| 구간 | 연결/설정 |
|---|---|
| Cycle Run 내부 | Environment.Road inclination → 새 Cycle Run 출력 Road inclination |
| System | Cycle Run.Road inclination → Vehicle.Road gradient |
| Vehicle | road_gradient_from_data_bus = true |
| 고도 관측 | Environment.Road altitude → 새 Cycle Run 출력 Road altitude → BMS Monitor |
| 차량 적용 관측 | Vehicle.Road gradient Out 및 Resistance force - inclination → BMS Monitor |

활성/템플릿 두 System 토폴로지에 동일 연결을 넣었다. Environment 고도모드와 기존 거리 입력은 그대로다. 새로운 경사 C 함수를 만들거나4% 상수를 차량에 하드코딩하지 않았다. 배선 구조·단위·ID/참조·CRC를 검사했고, 추가분과 설정1개를 되돌리면 원본 구조와 같음을 검산했다. 독립 속성 비교에서는 Vehicle.Settings1건만 변경되고 나머지1454건은 같다. 실제 동작 완료를 의미하지는 않는다.

## 기존 판정 유지와 관측 조건

기존 H1의 평지70–80초/경사100–120초 창, 차속±1km/h 내95% 이상, 시간표본SD≤0.25km/h, 평균가속도 절댓값≤0.02m/s², 제한 전 수요 복원 적격률≥95%, 거리 구간·발전OFF·2ms·DC수지·휠 경계 및 경사 중력 출력 증가±10% 기준은 **그대로**다. 이전 실패를 통과로 바꾸지 않는다.

새 관측 검사는 각 창의 원신호/적용 경사가 예상0% 또는4%에서±0.01%p 이내인 표본≥95%, 두 경사 신호 차이≤0.01%p, 고도표 계산값과 관측 고도 차이≤0.1m, 저항력 크기와 m·g·sin(atan(적용경사)) 차이가 max(1N,1%) 이내인 표본≥95%다. 이는 새 경사 연결의 작동 확인이며 BEV 실차 에너지 정확도 목표15%를 변경하지 않는다.

결과가 통과하면 실제 경사 DC 수요를 경계식 입력 후보로 삼는다. 고SOC120초 결과를 저SOC 장시간 유지나 S0–S4 전략 우열로 확대하지 않는다. 26kW 발전 성능은 이번에도OFF이므로 직접 평가하지 않는다.

## 분석

CSV 이름을 BMS.csv / Vehicle.csv / RangeExtender.csv / Wheel_FL.csv / Wheel_FR.csv로 맞춘 뒤:

```bash
python evaluate_h1r1.py /path/to/exports /path/to/output
```

기존 evaluate_h1.py는 원본 그대로 포함한다. 수정 평가기는 먼저4개 새 관측 채널을 요구하고, 기존 H1 검사 후 연결 관측을 추가한다. 이전 H1 실제 자료가 새 관측 채널 없이 잘못 통과하지 않도록 확인했다. Python/numpy/pandas/scipy가 필요하며 실제H1R1 양성 판정은 아직 없다.

원본 H1 SHA-256: acb7bef451273d6907b61be11d5be84f88044c592b33a6384ddb82da198f5d6f.
이번 H1R1 SHA-256: 65c7ad634cd8da0467697a6ea332ff56bee1268a967e8418dd428f4143ed1806.

현재 즉시 필요한 실행은 **이 수정본120초1회**다. 066 신호 시험이나 발전원 정차 시험은 반복하지 않는다. 이후 실제 경사 부하 선별 → 지속 고부하 경계식 검증 → S0–S4 비교 순서를 유지한다.
