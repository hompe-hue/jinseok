# EREV 기본 비교 진행 현황

**기본 비교 2/15건 완료 · 13건 남음**　2026-12-23 기준

실제 CSV와 동결 판정이 일치한 고유 사례만 집계합니다. 예비 SOC 미충족도 유효한 관측입니다. 민감도와 확장 시험은 별도입니다.

| 사례 | 검증 통과 | 종료 SOC | 예비 SOC 5% | 발전 단자 | 최대 DC 잔차 | Job Log |
|---|---:|---:|---|---:|---:|---|
| [120kmh_4pct_600s_S0](EREV_S0_ACTUAL_20261207.md) | 22 | 3.1371% | 미충족 | 1.8488 kWh | 0.00332 W | 미확보 |
| [120kmh_4pct_600s_S2](EREV_S2_ACTUAL_20261207.md) | 22 | 8.1176% | 충족 | 4.6456 kWh | 0.00333 W | 미확보 |

S0와 S2의 Job Log 및 실행 후 저장한 프로젝트 해시는 미확보입니다. 기존 Job에서만 보완합니다. 종료 SOC가 달라 발전량 차이를 연비 우열로 해석하지 않습니다.

## 다음 작업

**[EREV_Grade4_120_S1_720s.proj](EREV_S1_READY_20261207.md)** · REEV_MBE / Cycle Run / ANL61905060 · 720초 · 10 ms

해당 Job이 이미 있으면 이어서 처리합니다. 결과는 같은 Job의 CSV 7개, 파일당 72,001행, Generator Monitor는 시간 포함 25열입니다. Job Log도 보존합니다.

[데스크톱 실행 묶음과 재개 방법](EREV_CONTINUOUS_20261223.md) · [연속 실행 운영 절차](../research/erev_progress/desktop/DESKTOP_TASK_KO.md) · [원본 백업](../research/erev_progress/raw) · [검사 절차](../research/erev_progress/README.md) · [진행 기록](EREV_CURRENT.json)
