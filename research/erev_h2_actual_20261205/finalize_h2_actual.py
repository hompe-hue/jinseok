"""Package observed H2 evidence without changing its frozen evaluator."""
from pathlib import Path
import hashlib, json, shutil, zipfile
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

root=Path('/workspace/scratch/bbb74e4e14a9')
out=root/'outputs/erev_h2_actual_20261205'
protocol=root/'recovered_h2_protocol'
r=json.loads((out/'RESULT.json').read_text())
assert r['status']=='RESERVE_BOUNDARY_MODEL_CHECK_PASS' and all(r['checks'].values())
d=pd.read_csv(out/'ALIGNED_TRACE.csv')
manifest=[]
names={'BMS.csv':'bms 4(1).csv','Vehicle.csv':'vehicle monitor in 4.csv','RangeExtender.csv':'range extender 4.csv','Wheel_FL.csv':'Wheel FL Mechanical 4.csv','Wheel_FR.csv':'Wheel FR Mechanical 4.csv'}
for name,uploaded in names.items():
 p=out/'inputs'/name
 assert p.read_bytes()==(root/'upload'/uploaded).read_bytes()
 manifest.append({'path':'inputs/'+name,'uploaded_name':uploaded,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'size_bytes':p.stat().st_size})
for p in protocol.iterdir():
 if p.is_file():shutil.copy2(p,out/'protocol'/p.name)
shutil.copy2(__file__,out/'finalize_h2_actual.py')
(out/'INPUT_MANIFEST.json').write_text(json.dumps({'date_KST':'2026-12-05','actual_job_count':1,'same_job_identity':'User submission and matching native time/channel data; no new Job Log or executed project supplied, so hash linkage remains unverified','replacement':'bms 4(1).csv replaces unreadable bms 4.csv; zero additional Jobs','files':manifest},ensure_ascii=False,indent=2)+'\n')
stats=[]
cross=r['SOC5_reference_crossing']['interpolated_time_s']
for label,a,b in [('settled_grade',100,120),('last_60s_before_SOC5',cross-60,cross),('after_SOC5',504.64,540)]:
 w=d[d.time_s.between(a,b)]
 for c in ['actual_speed_kmh','observed_total_DC_kW','qualified_requested_DC_kW','available_discharge_kW','DC_balance_residual_kW']:
  x=w[c].dropna()
  stats.append({'window':label,'start_s':a,'end_s':b,'channel':c,'n':len(x),'mean':x.mean(),'sample_sd_ddof1':x.std(ddof=1),'min':x.min(),'max':x.max()})
pd.DataFrame(stats).to_csv(out/'WINDOW_STATISTICS.csv',index=False)
fig,ax=plt.subplots(3,1,figsize=(9,8),sharex=True,constrained_layout=True)
ax[0].plot(d.time_s,d.SOC_observed_pct,label='Observed saved-model SOC')
ax[0].plot(d.time_s,d.SOC_forecast_pct,'--',label='Frozen offline forecast')
ax[0].axhline(5,color='gray',ls=':');ax[0].set_ylabel('SOC (%)');ax[0].legend()
ax[1].plot(d.time_s,d.target_speed_kmh,label='Target');ax[1].plot(d.time_s,d.actual_speed_kmh,'--',label='Actual');ax[1].set_ylabel('Speed (km/h)');ax[1].legend()
ax[2].plot(d.time_s,d.observed_total_DC_kW,label='Total observed DC demand')
ax[2].plot(d.time_s,d.available_discharge_kW,label='Available battery discharge')
ax[2].set_ylabel('Power (kW)');ax[2].set_xlabel('Simulation time (s)');ax[2].legend()
for a in ax:a.axvline(cross,color='gray',ls=':');a.grid(alpha=.25)
fig.suptitle('H2: SOC reserve crossing and speed retention are separate outcomes')
fig.savefig(out/'H2_RESULTS.png',dpi=170);fig.savefig(out/'H2_RESULTS.pdf');plt.close(fig)
energy=r['energy_until_last_native_SOC_ge_5']
text=f'''# H2 실제 CSV 검증 완료 — 2026-12-05

기존 H2 평가기와 사전 기준을 변경하지 않고 입력 CSV 5개를 평가했다. 결과는 **RESERVE_BOUNDARY_MODEL_CHECK_PASS**, {len(r['checks'])}개 조건 전체 통과다. 초기 SOC16%, 발전 OFF, 목표120 km/h, 거리2 km 이후4% 경사, 종료540초의 저장 모델 내부 검증이다.

| 항목 | 실제 CSV 결과 |
|---|---:|
| 각 파일 표본 / 기록 간격 | 54,001 / 10 ms |
| SOC 시작 → 종료 | 16.0000 → {r['SOC_start_end_pct'][1]:.6f}% |
| SOC5% 최초 도달, 선형 보간 | {cross:.6f} s |
| 최초 하회 표본 / 보간 구간 폭 | 504.64 s / 0.01 s |
| 사전 예측 도달 시점 | {r['offline_reference_time_s']:.6f} s |
| 실제−예측 시점 | {r['crossing_time_difference_s']:.6f} s (기준 ±15 s) |
| SOC 예측 RMSE, 도달까지 | {r['SOC_trajectory_RMSE_pp']:.8f} percentage points (기준 ≤0.25) |
| OCV/R 단자전압 최대 잔차 | {r['max_voltage_model_residual_V']:.8f} V (기준 ≤0.5) |
| SOC5% 직전까지 단자 방전 에너지 | {energy['terminal_kWh']:.9f} kWh |
| 같은 구간 I²R 손실 | {energy['I2R_kWh']:.9f} kWh |
| 같은 구간 OCV 에너지 감소 | {energy['OCV_draw_kWh']:.9f} kWh |
| 단자+I²R−OCV 에너지 잔차 | {energy['closure_error_kWh']:.9f} kWh (기준 절대0.02) |

## 연구 해석과 한계
SOC5%는 예비량 기준 도달이다. 100초부터 평가했을 때 목표보다1 km/h 이상 낮은 상태가1초 이상 지속되는 사건은540초까지 관측되지 않았다. 따라서504.63초를 실제 등판 성능 상실 시간 또는 최대 지속가능 시간으로 쓰지 않는다. 차속 실패 관측은540초에서 우측 중도절단된다.

SOC5% 이전의 적격 사전제한 요구DC가 배터리 가용출력을 초과한 표본은0개다. 이 조건에서는 S3 가용출력 예측 개입이 발생하지 않을 수 있으며, 전략 간 동일 결과도 정당한 연구 결과다. 효과를 만들 목적으로 가용출력 또는 배터리 맵을 임의로 낮추지 않는다. 향후 출력 제약을 다루면 해당 미션 선정 및 근거를 먼저 동결한다.

저SOC16→5%는 기존 실차 비교SOC창 밖이므로 실제 Bolt 저SOC 성능 검증을 주장하지 않는다. 저장 OCV/R과 같은 모델의 예측/수지 일치이며, 독립적인 실차 검증이 아니다. 기존 BEV 실차 DC 에너지 오차 목표15%는 유지한다.

원본 CSV 헤더·단위·시간축을 보존했다. 첨부5개가 같은 Job이라는 사용자 제출 맥락 및 수치 일관성이 있으나, 이번 Job Log와 실행 후 저장PROJ/EFM은 없어 실행파일 해시 연결은 미확인이다. 기존066의 Job Log를 H2 로그로 대체하지 않는다. 원본PROJ SHA-256은 c45dd500068e79cefb41ec4ec60735663c759bd5a87c34e9bbec3870d479f806이며 실제 실행파일 해시라고 단정하지 않는다.

WINDOW_STATISTICS.csv의 평균/표본표준편차(ddof=1)는 한 실행 내 시간 변동이다. 독립 반복시험의 평균/표준편차나 통계적 유의성으로 해석하지 않는다. 기존4개 실차 비교 사례는 조건 간 비교로 별도 유지한다.

## 완료 범위와 잔여 횟수
이번 접수 H2 실제Job1회, 수치검증 통과1회. BMS 재첨부/재내보내기와 오프라인 분석은 신규0회. 핵심 계획16회 중 H2 1회가 완료되어 **S0–S4 0/15, 핵심15회 잔여**다. 차량 결합 발전원·연료경계 검증은 별도 필요성을 구현 감사 후 집계한다. 민감도/확장 후보 각6회는 아직 집행 확정이 아니며 핵심15회에 포함하지 않는다. 전체 과거Job 누적 또는 논문 완료까지 확정 총횟수는 주장하지 않는다.

## 다음 시작점
이 단계의 결과·체크포인트 commit 후 기존 검증된 요청형26 kW FMU 프로젝트와 차량 H2 모델의 결합 경로를 감사한다. 발전ON 주행 수지와 연료 경계가 검증되기 전 S0–S4 실제 결과를 만들지 않는다. 기존 발전OFF H2/066/정차 보호·재기동 시험을 다시 실행하지 않는다.

## 재현
`python protocol/evaluate_h2.py inputs reproduced`로 동결 평가를 재현한다. Python numpy/pandas/scipy 필요. 결과图의 생성만 matplotlib 필요. 수동 시계열 정렬·평활화·예측 맞춤 보정은 하지 않았다. 입력 원본 해시는 INPUT_MANIFEST.json, 전체 보존 파일 해시는 SHA256SUMS.txt 참조.
'''
(out/'RESULT_KO.md').write_text(text)
checksums=[]
for p in sorted(out.rglob('*')):
 if p.is_file() and p.name!='SHA256SUMS.txt':checksums.append(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+str(p.relative_to(out)))
(out/'SHA256SUMS.txt').write_text('\n'.join(checksums)+'\n')
archive=root/'outputs/EREV_H2_Actual_PASS_20261205.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
 for p in sorted(out.rglob('*')):
  if p.is_file():z.write(p,p.relative_to(out))
with zipfile.ZipFile(archive) as z:assert z.testzip() is None
print(json.dumps({'archive':str(archive),'bytes':archive.stat().st_size,'files':len(checksums)+1,'all_checks_pass':True},ensure_ascii=False))
