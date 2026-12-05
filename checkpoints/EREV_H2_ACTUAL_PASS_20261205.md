# H2 실제 결과 검증 완료 — 2026-12-05

기존 H2 사전 기준 및 평가기를 그대로 적용: RESERVE_BOUNDARY_MODEL_CHECK_PASS, 모든 조건 통과. 입력 5개 CSV는 0–540초 10 ms 54,001행. 실제 Job1회로 접수; BMS 재첨부는 추가0회.

- SOC16→4.150380%; SOC5% 보간504.633212초. 예측503.648695초와 +0.984516초, SOC RMSE0.01178630 pp.
- 100–540초의 지속 차속미달 사건 없음. SOC5%는 예비량 기준이며 물리적 차속 유지 한계가 아니다.
- 적격 요구DC>배터리 가용출력 표본은 SOC5% 이전0개. S3 미발동/전략 동등성 가능성을 보존한다.
- 기존 실차 비교SOC창 밖의 저장 모델 내부 검증이다. 실차 저SOC 검증 또는 발전ON 검증을 주장하지 않는다.
- 신규 Job Log/실행 저장PROJ 부재로 실행파일 해시 연결은 미확인. CSV 정합성 검증과 구분한다.

## 잔여 횟수
H2 완료1/1, S0–S4 완료0/15, 핵심15회 잔여. 차량 결합26kW/연료경계 검증은 별도 감사 후 산정하며, 기존 정차 FMU 시험을 반복하지 않는다. 후보 민감도6/확장6은 미집행; 확정 총횟수에 합산하지 않는다.

## 완료 산출물
[원본5개·정렬trace·동결프로토콜·코드·상세판정·도표 전체 ZIP](https://chatgpt.com/library?file_id=libfile_f3cb1ba02ae48191aed10bea78bf90c0&account_id=personal)

Archive SHA-256: 78e4c1936f450fbc46c7faee3dfecc2115eb231a983a54ec4d777387026ea6d8

저장된 상세결과: research/erev_h2_actual_20261205/RESULT_KO.md 및 RESULT.json. 입력 해시 INPUT_MANIFEST.json, 시간창 평균/표준편차 WINDOW_STATISTICS.csv. 표준편차는 단일 실행 내 변동이며 반복시험 통계가 아니다.

## 다음 시작점
이 체크포인트 commit 후 검증된 요청형26kW FMU 연결본을 복원·감사하여 H2 차량버스와 결합한다. 과거 고정 파형 또는 원래 Range Extender를26kW 실차 발전원으로 바꾸어 해석하지 않는다. 주행ON 수지/연료경계 확인 전에 S0–S4 결과를 만들지 않는다. 기존 H2를 재실행하지 않는다.
