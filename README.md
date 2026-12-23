## EREV 연구 재개

> **2026-12-24 최신 인계:** [휠파워 시동 연구 진행 상황과 이어서 할 일](checkpoints/EREV_HANDOFF_LATEST.md) · 모델 검증 6/6건, 본 시뮬레이션 16/24건 완료. 아래 현황보다 이 문서를 먼저 읽습니다.

**[현재 완료 현황과 다음 실행](checkpoints/EREV_CURRENT.md)** · [진행 기록](checkpoints/EREV_CURRENT.json) · [검사 절차](research/erev_progress/README.md)

실행 전에 최신 main과 해당 Job을 확인하고, 결과 분석과 원본 백업을 검증한 다음 이어갑니다. 아래 기록은 작성 당시의 이력입니다.

<details>
<summary>이전 단계별 기록 보기</summary>

> 2026-12-07 다음실행: [120kmh4%10분 S0/S2 첫비교 준비](checkpoints/EREV_SOC_PAIR_C2_READY_20261207.md). H3R2실제30/30완료. 먼저S0_720s 한건,0–120초접근+120–720초600초지속평가. 새MS720 FMU필수,7CSV72,001행+로그. 전략실제0/15·기본15회남음. SOC5%미달도유효한연구결과이며자동재실행하지않음.

> 2026-12-07 최신 완료: [H3R2 실제30/30 수치검증통과](checkpoints/EREV_H3R2_ACTUAL_PASS_20261207.md). 요청시각보완해소·DC잔차0.003323W. R2JobLog/실행hash는미확인이나추가재실행요구없음. 다음S0–S4준비,기본신규15회남음(완료0/15). 과거실패/29of30보존.

> 2026-12-07 다음 실행: [H3R2 파서구문 보완 준비](checkpoints/EREV_H3R2_PARSER_FIX_READY_20261207.md). R1 long파서실패보존·R1재실행중단. R2는double/비교로동일제어,함수본문1곳만변경·FMU동일. 실제AVL파서/540초확인은대기. 기본성공예정16=보완1+핵심15.

> 2026-12-07 최신: [H3R1 실제파서실패](checkpoints/EREV_H3R1_PARSER_FAILED_20261207.md). long 선언이AVL C-Function파서에서거부됨. R1재실행중단,다음은같은H3의R2 double문법보완. 이번초기화실패시도별도보존,원H3 29/30유지. 기본성공예정은보완1+핵심15=16.

> 2026-12-07 다음 실제 실행: [H3R1 클록·FMU종료 설정 보완 준비 완료](checkpoints/EREV_H3R1_CLOCK_STOP_READY_20261207.md). 원H3실제29/30유지;R1실행전. 새PROJ·고유FMU필수,540초1회(기록10ms). 남은기본신규16회=R1 1+S0–S4 15. 관측2채널추가,기준완화/전략재정의없음.

> 2026-12-07 최신: [H3 실제7CSV·현재로그 전체검토29/30](checkpoints/EREV_H3_FULL_REVIEW_29OF30_20261207.md). Plus 누락해소·물리수지통과,원래요청경계1표본FAIL유지. 다음은 같은H3의클록/16초메타데이터R1보완. 신규예정16회=R1 1+핵심비교15. S0–S4아직0/15.

> 2026-12-07 최신: [H3 실제6CSV 부분검토 완료](checkpoints/EREV_H3_PARTIAL_REVIEW_20261207.md). 동결 확인가능19/20통과,100초 요청경계1표본검토, 물리FMU Plus의존10항목보류. 전체PASS 아님. 다음은 기존Job Plus·JobLog·실행저장본보충,현재재실행요구없음. S0–S4신규기본15회, H3기존Job판정보류1건.

> 2026-12-05 다음 실제 실행: [H3 26kW 주행 연동 준비 완료](checkpoints/EREV_H3_COUPLED_READY_20261205.md). H2 실제 검증 완료; H3 실제 로드/실행 대기. 남은 기본16회 = H3 별도1회 + S0–S4 핵심15회. 조건부 추가는 별도.

> 2026-12-05 최신 완료: [H2 실제 CSV 검증 통과](checkpoints/EREV_H2_ACTUAL_PASS_20261205.md). SOC5% 도달504.63초, 540초까지 지속 차속미달 없음. 핵심 잔여15회(S0–S4 0/15). 다음은 기존26kW 발전원 주행 결합 감사.

> **2026-12-05 재개·실행 횟수 관리**
> [최신 재개 및 잔여 횟수 기록](checkpoints/EREV_RESUME_AND_RUN_COUNTS_20261205.md): H1R1 부하 검증 완료, 다음은 기존 H2 초기SOC16%·발전OFF·540초1회다. 현재 핵심 잔여 계획은 H2 1 + 대표3미션×S0–S4 15 = **16회**이며 주비교 완료0/15다. 발전원 결합 확인·민감도·수정 재실행은 별도 집계한다. 매 검증 후 완료/기본 잔여/조건부 추가/다음 PROJ를 보고한다. H2 신규 실제 결과는 이번 재개에서 접수되지 않았고 모델이나 기준을 바꾸지 않았다.

> **2026-11-29 최신 재개 지점**
> [H1R1 실제4%경사 부하 확인 통과](checkpoints/EREV_H1R1_ACTUAL_LOAD_PASS_20261129.md):경사 원신호/차량 적용4%, 저항력크기689N, DC수요 평지25.52kW·경사49.25kW와 모든 기존 검산을 확인했다. **다음 실제 실행은 [H2 초기SOC16%·발전OFF·540초1회](checkpoints/EREV_H2_SOC16_BOUNDARY_READY_20261129.md)**다. 계산2ms 유지, 장시간 출력만10ms이며 SOC5% 예비량 도달과 지속 차속미달을 별도로 판정한다. 오프라인 예측503.65초는 실제H2 결과가 아니다. H1R1·066 신호 시험은 반복하지 않는다. 이후 내부 경계 검증→26kW 결합·S0–S4 비교로 진행한다. 저SOC는 기존 실측SOC창 밖이며 실차저SOC 검증으로 표현하지 않는다. 아래 과거 배치의 다음 작업을 현재 재개 지점으로 사용하지 않는다.

> **2026-10-15 재개·원자료 게시 완료:** END9500 원본 CSV3개와 재개기록을 `cdb9301`로 게시하고 원격 파일해시를 대조했습니다. 기존 분석·공통후보·검증기준은 유지했습니다. 다음은 새 후보 **067 전체10122.190356초 실제CRUISE 실행**입니다. [최신 재개 기록](checkpoints/BOLT_SESSION_RESUME_20261015.md). 아래 과거의 원자료 게시 미완료 문구는 이번 배치에 한해 해소됐습니다.

> **2026-10-15 END9500 진단 완료·공통 최종 후보 5건 준비:** 9500초 구간은 기존7기준을 충족했지만 모델이0.9673kWh 더 소비했고 끝점 전압은−10.57V 차이였습니다. 용량·OCV를 유지하고 구동측 유효 손실/공통저항을 보완한 동일모델 확인5건(067→060→058→059→066)을 준비했습니다. 새 후보는 실제CRUISE 실행 전입니다. 원자료 대용량Git 전송은 중단되어 미완료이며 원본 식별자/해시는 기록했습니다. [실행 안내](research/cruise_m_build_20261011/runs/unified_BEV_model_20261014/final_candidate_batch_20261015/START_HERE_KO.md) · [재개 기록](checkpoints/BOLT_BEV_FINAL_CANDIDATE_BATCH_20261015.json)

> **2026-10-15 067 실패 CSV 확보 불가·종료시간9500초 진단 준비:** 사용자가 실패 결과의 CSV를 확인할 수 없다고 알려, End time만10122.190356→9500초로 변경한 프로젝트 사본을 준비했습니다. 초기SOC81.75359%와 모든 모델·제어·Case·내장 프로파일은 유지했습니다. 소진 전 데이터를 확보하는 진단 실행이며 전체067 검증을 대체하지 않습니다. 이전의 '재실행 없이 실패CSV 확보' 단계는 사용자 확인에 따라 이 진단 실행으로 갱신합니다. [실행 안내](research/cruise_m_build_20261011/runs/unified_BEV_model_20261014/diagnostic_067_end9500_20261015/START_HERE_KO.md) · [재개 기록](checkpoints/BOLT_C3_067_END9500_DIAGNOSTIC_20261015.json)

> **2026-10-15 실제058 통과·067 종료 전 소진:** 공통 C3 제한 후보058은 기존7기준을 모두 통과했습니다(에너지−2.35%,전압RMSE0.752V). 067은 약9906초 화면에서SOC0/failed로 보고됐고, 예정 종료10122초를 완료하지 못했습니다. 실측 전력 입력 사전 계산과 실제 차량 결합 실행의 차이를 명시했습니다. 다음은 재실행이 아니라 실패 구간CSV·오류 원문 분석입니다. 최종 검증 묶음과 종료 범위를 정리했으며 원자료3CSV·실패화면도 보존했습니다. [결과·원인 구분](research/cruise_m_build_20261011/runs/unified_BEV_model_20261014/common_limits_20261015/actual_058_20261015/RESULT_KO.md) · [검증 종료 계약](research/cruise_m_build_20261011/runs/unified_BEV_model_20261014/common_limits_20261015/actual_058_20261015/BEV_CLOSURE_KO.md) · [재개 기록](checkpoints/BOLT_C3_058_PASS_067_FAILURE_20261015.json)

> **2026-10-15 공통 C3 충방전 제한 후보·058/067 준비 완료:** 실제060 통과 상태를 유지하고 진단용 SOC20% 방전 차단을 정적 전압·전류 경계 기반 표로 대체한 공통 후보를 준비했습니다. 전류 한계는 OEM 식별값이 아닌 모델 가정입니다. 두 파일 모두 기존 Case ANL61905060을 유지하고 각 시험 프로파일을 내장했습니다. 다음은 실제058→067 실행이며 새 solver 실행은 아직0회입니다. [실행 안내](research/cruise_m_build_20261011/runs/unified_BEV_model_20261014/common_limits_20261015/START_HERE_KO.md) · [근거·가정](research/cruise_m_build_20261011/runs/unified_BEV_model_20261014/common_limits_20261015/POLICY_KO.md) · [재개 기록](checkpoints/BOLT_C3_COMMON_LIMITS_READY_20261015.json)

> **2026-10-15 C3 R2 실제060 구현확인 통과:** 에너지+0.912%,전압RMSE1.255V/평균편차−0.0167V,속도RMSE0.421km/h 등7기준을충족했고실제C3 배터리적용을확인했습니다.060재실행은필요없습니다.저SOC방전·고SOC충전제한의충돌계산도완료했으며최종공통BMS규칙보완이남아있습니다. [실제 결과](research/cruise_m_build_20261011/runs/unified_BEV_model_20261014/implementation_060/actual_R2_20261015/RESULT_KO.md) · [재개 기록](checkpoints/BOLT_C3_R2_ACTUAL060_CONFIRMED_20261015.json)

> **2026-10-14 C3 Case 오류 R2 수정:** 이전C3 이름변경으로Case 내부이름인덱스가불일치했고사용자Cases 화면에서프로파일빈칸/Internal error가발생했습니다. 정상실행된C2의Case/프로파일/Pool구조를그대로보존한R2를전달했습니다. 파일C3_IMPL_61905060_R2.proj에서선택할Case/Profile은ANL61905060입니다. 배터리후보값은유지했고수정본실제열기/solver확인은아직남았습니다. [수정 실행안내](research/cruise_m_build_20261011/runs/unified_BEV_model_20261014/implementation_060/START_HERE_KO.md) · [전달파일](research/cruise_m_build_20261011/runs/unified_BEV_model_20261014/implementation_060/deliverables.json) · [재개 기록](checkpoints/BOLT_C3_CASE_REPAIR_R2_20261014.json)

> **2026-10-14 C3 공통 배터리 첫 구현확인 준비 완료:** 공통배터리 후보와확인된BMS 모듈신호연결을 반영한 C3_IMPL_61905060.proj를 전달했습니다. 첫 실제실행은REEV_MBE → Cycle Run → C3_IMPL_61905060의ANL060 1회/CSV3개입니다. 저SOC방전제한은아직최종값이 아니며새CRUISE실행은0회입니다. [실행 안내](research/cruise_m_build_20261011/runs/unified_BEV_model_20261014/implementation_060/START_HERE_KO.md) · [전달파일](research/cruise_m_build_20261011/runs/unified_BEV_model_20261014/implementation_060/deliverables.json) · [재개 기록](checkpoints/BOLT_C3_IMPLEMENTATION_READY_20261014.json)

> **2026-10-14 최종 목표·우선순위 정정:** 하나의 공통 Bolt BEV 모델을 개선·검증한 뒤 가상 EREV 기반으로 사용합니다. C2는 과거 온난 검증 버전으로 보존하며 영구 동결하지 않습니다. 공통 배터리 개발 후보는 주행5건/장시간방전2건의 전류·고정전력 입력 전압 점검을 계산상 충족했습니다. 새CRUISE/BMS 확인 전이며 최종 모델로 채택하지 않았습니다. C2 성능4회는 지금 필수 실행이 아닙니다. [최신 판단·계산·순서](research/cruise_m_build_20261011/runs/unified_BEV_model_20261014/DECISION_KO.md) · [재개 기록](checkpoints/BOLT_UNIFIED_BEV_MODEL_20261014.json)

> **2026-10-14 C2 공식 성능 비교 실행자료 준비 완료:** 가속SOC94/100 및 EPA 원본UDDS/HWFET 반복 사본4개를 준비했습니다. C2맵·용량·방전제한은 보존했고 실제CRUISE 성능 실행은0회입니다. 첫 실행은REEV_MBE의C2_ACC_SOC94.proj → Performance/FLA입니다. [첫 실행 안내](research/cruise_m_build_20261011/runs/C2_performance_extension_20261014/START_HERE_KO.md) · [전달파일·해시](research/cruise_m_build_20261011/runs/C2_performance_extension_20261014/deliverables.json) · [재개 기록](checkpoints/BOLT_C2_PERFORMANCE_PREPARED_20261014.json)

> **2026-10-14 C2 적용 범위 정정·방전 확장 재검토 완료:** 058/059는 동일 차량의 보정 미사용 시험 평가(모델SOC79.5–94.2%)입니다. 동결 C2의 ANL064/067 실측전류 입력 재현은 전압RMSE4.03/3.92V와 모델SOC 소진을 보여 저SOC·전체 방전까지의 적용을 지지하지 않습니다. 온난 기준모델은 보존합니다. [새 근거·판단](research/cruise_m_build_20261011/runs/C2_performance_extension_20261014/RESULT_KO.md).

> **2026-10-14 중간보고7장 제작 완료:** 첨부연세대4:3디자인을 유지해 EREV배경·목적, 공식2017Bolt/C2비교, 실제CRUISE토폴로지·실측검증, 도구장단점·보완, 향후연구를 정리했습니다. 확정기준프로젝트는C2_CAL_61905060.proj. 가속·인증항속의C2직접실행은 미완료로구분합니다. [제작결과](research/midterm_20261014/RESULT_KO.md) · [파일/Canva식별자](research/midterm_20261014/deliverables.json) · [재개기록](checkpoints/MIDTERM_CANVA_7SLIDES_20261014.json)

> **2026-10-14 Bolt C2 온난 BEV 기준모델 검증 마무리:** 미적합 독립058/059 전체7항목 통과. 순DC에너지−3.36/+0.21%, 전압RMSE0.78/1.27V·평균편차+0.22/+0.974V. C2 보정값을 그대로 확정하고 이번 BEV 판정을 위한 추가실행은 없습니다. 저SOC/저온/BMS·발전계 검증은 이 결론의 범위 밖이며 회수에너지와059의좁은전압여유를 명시했습니다. [최종 결과](research/cruise_m_build_20261011/runs/C2_battery_common_20261014/independent_review/RESULT_KO.md) · [다음 단계](research/cruise_m_build_20261011/runs/C2_battery_common_20261014/EREV_BASELINE_HANDOFF_KO.md) · [재개 기록](checkpoints/BOLT_C2_WARM_VALIDATION_COMPLETE_20261014.json)

> **2026-10-14 C2 실제 보정 확인 완료:** actual060/061/066 순DC에너지 오차+0.91/−0.69/−2.36%, 전압RMSE1.40/1.19/0.86V·평균편차+0.37/+0.52/+0.20V로 모두 사전 전체 기준을 충족했습니다. C2 고정 후 다음은 미적합 독립058/059 실행2회·CSV6개입니다. 전체 검증은 아직 미완료이고 C1 독립066 실패는 보존합니다. [실제 결과](research/cruise_m_build_20261011/runs/C2_battery_common_20261014/actual_results/RESULT_KO.md) · [다음 실행](research/cruise_m_build_20261011/runs/C2_battery_common_20261014/NEXT_HOLD_RUNS_KO.md) · [재개 기록](checkpoints/BOLT_C2_ACTUAL_CAL_CONFIRMED_20261014.json)

> **2026-10-14 C2 공통 배터리 보정 후보·실행 준비 완료:** C1 독립066 평균편차 미달을 보존하고060/061/066 공통 유효 배터리를 보완했습니다. 계산상 전압 기준 충족이며 실제 검증은 미완료입니다. 현재 작업은 C2 CAL060/061/066 실행·CSV9개 확인 → 통과 후 새 HOLD058/059입니다. [실행 안내](research/cruise_m_build_20261011/runs/C2_battery_common_20261014/START_HERE_KO.md) · [결과](research/cruise_m_build_20261011/runs/C2_battery_common_20261014/RESULT_KO.md) · [재개 기록](checkpoints/BOLT_C2_CANDIDATE_PREPARED_20261014.json)

> **2026-10-14 C1 독립066 평가 완료·전압 평균편차 미달:** 에너지 −2.36%, 전압 RMSE1.90V는 기준 충족, 평균편차 −1.36V는 미달입니다. C1과 기준은 그대로 보존했습니다. 공통 배터리 C2 보완을 검토하며066은 C2 보정자료로 전환하고 새 독립시험을 분리합니다. [결과·원인 검토](research/cruise_m_build_20261011/runs/final_candidate_C1_20261014/actual_results/61905066/RESULT_KO.md) · [재개 기록](checkpoints/BOLT_C1_HOLD066_REVIEW_20261014.json)

> **2026-10-14 C1 실제 보정 확인 통과:** 실제060/061의 에너지 오차 +0.91/−0.69%, 전압 RMSE1.30/1.59V로 연구용 기준을 만족했습니다. C1을 고정하고 다음 작업을 HOLD066 연속 실행1회로 정리했습니다. 최종 독립 검증은 아직 미완료입니다. [실제 결과](research/cruise_m_build_20261011/runs/final_candidate_C1_20261014/actual_results/RESULT_KO.md) · [066 전 고정 기록](research/cruise_m_build_20261011/runs/final_candidate_C1_20261014/frozen_for066.json) · [재개 기록](checkpoints/BOLT_C1_CAL_CONFIRMED_20261014.json)

> **2026-10-14 C1 전달 파일 수정:** 기존 CAL060/061의 0KB 문제를 수정했습니다. 최신 패키지 버전2를 다시 내려받아 모든 파일 크기·해시와 프로젝트 XML을 확인했습니다. 보정 수치는 그대로이며 CRUISE M 열기·실행 확인은 남아 있습니다. [수정 기록](research/cruise_m_build_20261011/runs/final_candidate_C1_20261014/DELIVERY_REPAIR_KO.md) · [재개 기록](checkpoints/BOLT_C1_DELIVERY_REPAIR_20261014.json)

> **2026-10-14 C1 보정안 확정·실행 패키지 준비:** 따뜻한 조건의 차량 수준 유효 보정이며 아직 CRUISE 확인 실행 전입니다. 현재 작업은 C1 CAL060/061 실행 및 새 CSV 6개 비교 → 통과 후 HOLD066 연속 독립 검증입니다. [적용 수치·근거](research/cruise_m_build_20261011/runs/final_candidate_C1_20261014/DECISION_KO.md) · [실행 안내](research/cruise_m_build_20261011/runs/final_candidate_C1_20261014/START_HERE_KO.md) · [재개 기록](checkpoints/BOLT_C1_CANDIDATE_FIXED_20261014.json)

> **2026-10-14 DIS80 저장본 연결 완료:** 현재 파일의 80 kW 상한·060 프로파일·OCV/R·EDU 표를 실제 출력과 대조했습니다. 저장본 요청은 해결됐고, 오차 보정·066 독립 검증은 남아 있습니다. [최신 분석](research/cruise_m_build_20261011/runs/dis80_project_closure_20261014/RESULT_KO.md) · [재개 기록](checkpoints/BOLT_DIS80_PROJECT_CLOSURE_20261014.json)

> **Bolt BEV 실측 비교 재개(2026-10-14):** [새 구간별 잔차 진단·남은 작업·066 준비](research/cruise_m_build_20261011/runs/validation_closure_20261014/RESULT_KO.md) · [재개 기록](checkpoints/BOLT_VALIDATION_CLOSURE_20261014.json).066 연속 7630.893초 입력과 자동 비교 코드 준비 완료. 보정 입력 동결·066 실제 CRUISE 실행은 미완료입니다. 최신 업로드 .proj는 이전45kW 저장본이므로 DIS80 현재 저장 프로젝트1개가 다음 필요한 입력입니다.

> **EREV 구동 경계 확인(2026-10-14):** [엔진의 기계 구동과 발전 전력 공급의 구분](research/research_direction_20261013/EREV_POWER_PATH_CLARIFICATION_20261014.md) · [재개 기록](checkpoints/EREV_POWER_PATH_20261014.json). 순수 직렬 구조에서 발전 전기는 구동 전기 부하에 기여할 수 있고, 배터리는 수요와 발전의 차이를 충전/방전합니다. PHEV와 병렬형은 동의어가 아닙니다. 모델 변경·새 실행은 없습니다.

> **최신 연구 방향과 중간보고 준비(2026-10-13):** [비판적 검토·계산·실행 계획](research/research_direction_20261013/RESULT_KO.md) · [12장 발표 원고](research/research_direction_20261013/midterm_content.json) · [다음 세션 재개 기록](checkpoints/RESEARCH_DIRECTION_20261013.json). 유한 주행 미션의 성능 유지 경계와 기존 S0~S4의 조건부 효과를 중심에 둡니다. 054의 조건부 재현 목표 충족과 060 에너지 +9.484% 미충족을 함께 보고하며, 066 독립 평가와 전체 모델 검증은 아직 완료하지 않았습니다.

> **최신 작업:** [Bolt 핵심 근거 검토](research/cruise_m_build_20261011/runs/core_evidence_20261013/RESULT_KO.md) · [재개 기록](checkpoints/CORE_EVIDENCE_20261013.json). 새 CAN·soak·완전충전 자료를 검토했습니다. 에너지 +9.484% 편차와 계측경계 불확실성은 남아 있으며, 모델입력 변경이나 추가 사용자 실행 요청은 없습니다.

> **최신 검토(2026-10-13):** Bolt EV 잔여 항목의 접근 가능한 자료 검토를 완료했습니다. [검토 결과](research/cruise_m_build_20261011/runs/remaining_review_20261013/RESULT_KO.md)와 [재개 기록](checkpoints/REMAINING_REVIEW_20261013.json)을 먼저 읽으세요. DIS80 에너지 +9.484% 편차는 미해소이며, 추가 사용자 실행이나 모델 입력 변경은 없습니다. Bolt 분리손실 및 계측경계 근거가 다음 시작점입니다.

> 최신 BOLT EV 비교 재개: [완료 결과·다음 시작점](checkpoints/bolt_validation_resume_20261013_2114.md) · [지속 게시 승인](checkpoints/PROJECT_PUBLICATION_AUTHORIZATION.md) · [실제 게시 상태](checkpoints/PROJECT_PUBLICATION_STATUS.json).

# 논문 연구 자료

Bolt 기반 BEV 검증과 Volt 발전계 기반 가상 EREV/EMS 연구의 CRUISE M 입력자료 및 작업 기록입니다.

## 최신 단계 — 2026-10-13

[회생 복구 후 실측 비교와 중간보고 자료](research/cruise_m_build_20261011/runs/ANL61905054_regen_20261013/RESULT.md): 초기화구간 이후 전압RMSE0.663V, 에너지차이+3.57%. 기존 제안 목표를 해당시험 조건부 재현에서 만족했다. 회생 충전맵은 진단가정이며 독립시험·실차 충전전압 경계검증은 후속과제다. [최신 재개 지점](research/cruise_m_build_20261011/empirical_alignment_20261013/RESUME.md)을 우선한다.

[FTP75 발전 정지 검증 완료](research/cruise_m_build_20261011/runs/FTP75_2477s_20261012_1626/generator_verification.md): 사용자 generator.csv의 0–2477초 / 2478점에서 발전기·엔진 출력/회전수·전류·연료가 모두 0이며, 기존 배터리/속도 export와 일치합니다.

[ANL 실측 속도 실행 검증 완료](research/cruise_m_build_20261011/runs/ANL61905054_20261013/RESULT.md). [최신 재개 지점](research/cruise_m_build_20261011/empirical_alignment_20261013/RESUME.md)을 확인하세요. 후보 적용 및 회생진단 실행까지 완료됐습니다. 기존 설정 화면 확인은 반복하지 않습니다. 독립 실차 검증 통과는 아직 판정하지 않았습니다.

화면 자료 복구의 최신 반영 범위는 [PUBLISH_STATUS.json](research/cruise_m_build_20261011/session_recovery_20261012_1649/PUBLISH_STATUS.json)에 기록합니다.

## 복구 기록 — 2026-10-12

[CRUISE M 입력표 복구: 최신 완료 상태와 다음 시작점](research/cruise_m_build_20261011/session_recovery_20261012_1649/RESUME.md)

FTP75 실행·수치 점검과 Report Page 오류 해결까지 기존 커밋에 저장돼 있습니다. 누락된 결과 CSV와 화면 자료를 추가했습니다. FTP75 발전 정지 확인은 완료됐습니다. 과거의 첫 실행 전 체크리스트보다 최신 runs 체크포인트와 위 인계 기록을 우선합니다.

## 초기 구축 기록 — 2026-10-11

[CRUISE M 구축 기록과 재개 체크리스트](research/cruise_m_build_20261011/README.md)

- 모터 EDU 손실맵 regular DAT 및 배터리 OCV/R DAT import 성공을 화면에서 확인했습니다.
- 작동한 DAT·ZIP, 원본 export 문법, 주요 화면 6장, 설정의 확인/미확인 상태와 입력 검산을 보관했습니다.
- 마지막 REEV_MBE Data Checks는 `No data check messages`. 주행 시뮬레이션과 실측 대비 검증은 아직 미완료입니다.
- 다음 시작점은 Range Extender Control로 발전을 비활성화하고 Power Consumer 보조부하 조건을 확인하는 것입니다.
- 실제 Windows CRUISE M 프로젝트 파일은 아직 전달받지 않아 저장소에 없습니다.

## 기존 연구 자료

- [검증 보완 및 SOC/완성맵 적용 한계](research/validation_fix_20261006/README_검증보완.md)
- [Bolt + Volt Gen2 가상 EREV 자료](research/bolt_volt_genset_20261006/README_가상EREV.md)
- [이전 Range Extender 입력자료](research/range_extender_20261006/RESUME.md)

이전 65 kW 표는 가정 기반 후보이며 실측 연속 정격 검증이 아닙니다. 과거 GitHub 쓰기 거절 기록은 이전 시도에 관한 것으로, 이후 동기화 완료 기록과 최신 커밋으로 실제 반영 상태를 확인합니다.



</details>
