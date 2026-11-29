# 다음 실제 실행: 066 30초 / 전역 2 ms

이 파일은 2026-11-29 실제 30초 자료에서 확인된 **10 ms 기록 간격의 원인**을 수정한 별도 사본이다. 앞선 물리 신호 검산은 완료 상태로 보존한다. 이 사본의 실제 AVL 로드/실행은 아직 확인하지 않았다.

1. `BEV_066_DriveSignalGate_30s_Global2ms.proj`를 새 이름으로 연다. REEV_MBE → Cycle Run → ANL61905060을 선택한다. 슬롯 표시는 060, 내장 차속표는 기존 066이다.
2. 전역(Global) 솔버의 시간 스텝은 Fixed / 0.002 s, 전역 동기화 시간은 0.002 s, 종료시간은 30 s, 결과는 매 1스텝임을 확인하고 한 번 실행한다. 기존 Cooling and Lubrication 도메인의 1 ms 표시를 전역 스텝으로 해석하지 않는다.
3. 같은 Job의 BMS Monitor, Vehicle Monitor, Range Extender Monitor, Wheel FL Mechanical, Wheel FR Mechanical을 이전처럼 채널/단위 2행 헤더와 함께 재표본화 없이 전체 내보낸다. CSV 시간 간격 ≤0.002 s, 0–30 s가 판정 기준이다. 2 ms 균일 출력이면 예상 15,001행이지만 실제 CSV로 확인한다.
4. 동일 Job Log를 보존한다. 가능하면 결과 폴더 `REEV_MBE.efm` 또는 실행 후 저장한 PROJ도 함께 보존해 실행본 식별을 보완한다.

기존 Job 결과에 원래 ≤2 ms 데이터가 있다면 재실행 없이 그 데이터를 재내보내도 된다. **10 ms CSV를 보간한 2 ms 데이터는 사용하지 않는다.** 현재 첨부된 자료는 모두 10 ms여서 원래 기준을 충족하지 않는다.

실제 수정 범위는 5개 필드뿐이다: 전역 동기화 10→2 ms, 전역 스텝 선택 auto→fixed, 전역 고정/초기 스텝 10→2 ms, 전역 최대 스텝 10→2 ms. 출력 빈도와 30초 종료는 기존 값을 유지한다. 물리 파라미터·맵·속도표·SOC·발전 OFF·제어 C 코드·배선은 보존했다. 대수 루프 경고를 제거하려는 Signal Decoupling은 추가하지 않았다.

분석 기준은 기존 그대로다. `Consumer Power Total`은 보조부하, 모터와 합한 값이 총 관측 DC 수요다. 휠 유입 Dynamic power와 -Static power 사이에는 회전 저장 전력이 있다. 현재 고SOC 30초 결과로 저SOC 고부하 유지 성능이나 26 kW 발전 ON을 판정하지 않는다.

이 한 번의 목적은 기존 기록 조건을 마무리하고 전력수지·맵 복원이 더 촘촘한 출력에서도 유지되는지 확인하는 것이다. 새로운 발전원 정차 벤치 시험은 필요하지 않다. 통과 후 다음 단계는 지속 고부하 경계식 검증이며 S0–S4 전략 비교가 뒤따른다. 전체 남은 실행 횟수는 경계 검증 결과와 시나리오 행렬 확정 전에는 확정하지 않는다.

오프라인 재생성:

```bash
python build_dense_fix.py /path/to/BEV_066_DriveSignalGate_30s.proj BEV_066_DriveSignalGate_30s_Global2ms.proj
```

원본 SHA-256: `4048cfc65ce59ea3a708d304bd8623257cd8e9bae62dd60a50b8a90cf3e6b67a`.
수정본 SHA-256: `5761583ce9f5e3a11a8c026ef0783260056335c3131169e9a13c7eead20fb75f`.
CRC·ID/참조·기존 구조와의 5필드 한정 변경 검사는 BUILD_QA.json에 기록했다. BUILD_QA의 런타임 상태는 PENDING이다.
