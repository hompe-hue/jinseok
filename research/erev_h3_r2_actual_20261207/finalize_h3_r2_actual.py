from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import hashlib,json,shutil,sys
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1];out=ROOT/'outputs/erev_h3_r2_actual_20261207';proto=ROOT/'outputs/erev_h3_r2_20261207/protocol'
sys.path.insert(0,str(proto));from evaluate_h1 import read
r=json.loads((out/'frozen_result/RESULT.json').read_text());assert r['status']=='H3_COUPLED_NUMERIC_PASS' and len(r['checks'])==30 and all(r['checks'].values())
spec=[('BMS','bms 6.csv','BMS Monitor','libfile_93437dac1538819188736642ebf53656'),('Vehicle','vehicle monitor in 6.csv','Vehicle Monitor','libfile_0e71fd5e4ac48191b412e4d9559162e8'),('RangeExtender','range extender 6.csv','Range Extender Monitor','libfile_87d48579f7d48191bf6bf1a94f1e7c2b'),('Wheel_FL','Wheel FL Mechanical 6.csv','Wheel FL','libfile_5ab42b28d5c881918b571b8134a0baeb'),('Wheel_FR','Wheel FR Mechanical 6.csv','Wheel FR','libfile_020e30ca974081918c85d22ed98c5712'),('Generator','generator 6.csv','Generator Monitor','libfile_8ace0609250481918b7c947df10ccab4'),('FMU_Plus','fmu plus 6.csv','Electrical FMU 1','libfile_121cdc35c9808191b2c79ce743060b06')]
frames={};manifest=[]
for key,name,label,lid in spec:
 p=out/'inputs'/(key+'.csv');assert p.read_bytes()==(ROOT/'upload'/name).read_bytes();frames[key]=read(p,label)[0]
 manifest.append({'path':'inputs/'+p.name,'uploaded_name':name,'library_file_id':lid,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'size_bytes':p.stat().st_size})
b=frames['BMS'];v=frames['Vehicle'];g=frames['Generator'];p=frames['FMU_Plus'];t=b.Time.to_numpy();mask=(t>=103)&(t<=534)
actual_clock=g['Request Clock Actual s'].to_numpy();raw_index=g['Request Clock Index'].to_numpy();req=g['Request ON'].to_numpy()
from_index=((raw_index+.5>=50000)&(raw_index+.5<267500)).astype(float);assert np.array_equal(req,from_index)
observers={'scope':'supplemental observation, not changed primary criteria','actual_clock_max_difference_from_export_time_s':float(abs(actual_clock-t).max()),'raw_index_max_difference_from_export_nominal_index':float(abs(raw_index-t/.002).max()),'request_reconstructed_from_raw_index_mismatches':int((req!=from_index).sum()),'at100':{'export_time_s':100.,'observed_realTime_s':float(actual_clock[t==100][0]),'observed_raw_index':float(raw_index[t==100][0]),'observed_request':float(req[t==100][0])},'actual_AVL_operation_evidence':'Full540s15-channel Generator plus other physical CSV with R2 raw clock expression; supports successful execution of this controller syntax. No executed snapshot hash supplied.'}
(out/'CLOCK_OBSERVER_REVIEW.json').write_text(json.dumps(observers,ensure_ascii=False,indent=2)+'\n')
(out/'INPUT_MANIFEST.json').write_text(json.dumps({'files':manifest,'same_job':'User submission and aligned native traces; no new R2 Job Log or executed PROJ/EFM in this submission','issued_R2_project_sha256':'007edd30bdf44d134e1edf75cfa81b22f630867d4c029c20c23dccc4efc644b6','issued_FMU_sha256':'a9d24a2e63a63d5cb4292060c306e4b64323981e2a3a0cc5720d73e3b727b347','warning_audit':'No current R2 Job Log supplied; absence of16s metadata warning not independently verified; do not reuse original H3 or failed R1 logs'},ensure_ascii=False,indent=2)+'\n')
pg=-p['Plus/Power'].to_numpy()/1000;pb=-b.Power.to_numpy();load=(b['Motor DC Actual']+b['Consumer Power Total']).to_numpy()
stats=[]
for name,x,unit in [('physical_generator',pg,'kW'),('battery_discharge',pb,'kW'),('motor_aux_DC',load,'kW'),('actual_speed',v['Actual Velocity'].to_numpy(),'km/h')]:
 xx=x[mask];stats.append({'window_start_s':103,'window_end_s':534,'n':int(mask.sum()),'channel':name,'unit':unit,'mean':float(xx.mean()),'sample_SD_ddof1':float(xx.std(ddof=1)),'min':float(xx.min()),'max':float(xx.max())})
pd.DataFrame(stats).to_csv(out/'WINDOW_STATISTICS.csv',index=False)
base=pd.read_csv(proto/'H2_BASELINE_TRACE.csv');off_energy=float(np.trapezoid(base.battery_discharge_kW,t)/3600);dem_energy=float(np.trapezoid(load,t)/3600)
comparison={'H2_OFF_battery_terminal_kWh':off_energy,'R2_motor_aux_terminal_demand_kWh':dem_energy,'R2_battery_terminal_kWh':r['energy_kWh']['battery_terminal'],'R2_generator_terminal_kWh':r['energy_kWh']['generator_terminal'],'R2_sources_sum_kWh':r['energy_kWh']['battery_terminal']+r['energy_kWh']['generator_terminal'],'SOC_end_OFF_pct':float(base.SOC_observed_pct.iloc[-1]),'SOC_end_R2_pct':float(b.SoC.iloc[-1]),'claim':'Source allocation and battery reserve retention under same mission; do not call reduced battery draw a reduction in total vehicle energy or fuel economy improvement.'}
(out/'SOURCE_ALLOCATION_COMPARISON.json').write_text(json.dumps(comparison,indent=2)+'\n')
counts={'R2_actual_received_Jobs':1,'R2_numeric_accepted_Jobs':1,'R2_full_checks':[30,30],'H3_coupling_successful_requirement_remaining':0,'S0_S4_completed':0,'S0_S4_core_remaining':15,'planned_new_successful_runs':15,'historical_attempts_separately_retained':['original H3 completed540s strict29/30','R1 failed initialization/parser','R2 current540s strict30/30'],'additional_warning_only_rerun_requested':False,'conditional_sensitivity_extension_rework':'not activated'}
(out/'RUN_COUNTS.json').write_text(json.dumps(counts,ensure_ascii=False,indent=2)+'\n')
doc=f'''# H3R2 실제 발전원·차량 결합 검증 통과 — 2026-12-07

**원래 동결30개 수치 기준 전부 통과: H3_COUPLED_NUMERIC_PASS.** 초기화에서 실패했던 R1과 원래29/30이었던 H3는 그대로 보존했다. 평가기/단위/조건/허용오차를 바꾸지 않았다.

| 항목 | 실제 CSV 결과 |
|---|---:|
| 각 파일 시간축·행 수 | 0–540초 / 10ms /54,001행 |
| 정상103–534초 실제Plus 발전 평균±시간표본SD | {r['steady_generation_mean_kW']:.9f} ± {r['steady_generation_sample_SD_kW']:.9f} kW |
| 같은 창 배터리 단자방전 평균 | {r['steady_battery_discharge_mean_kW']:.9f} kW |
| 같은 창 모터+보조DC 평균 | {r['steady_load_mean_kW']:.9f} kW |
| 최대 DC버스 잔차 | {r['maximum_DC_bus_residual_kW']:.12f} kW = {r['maximum_DC_bus_residual_kW']*1000:.9f} W |
| 원파형 대비 실제Plus RMSE | {r['source_profile_RMSE_kW']:.9f} kW |
| SOC 시작→종료 | 16.000000 → {r['SOC_start_end_pct'][1]:.6f}% |
| 실제 발전 단자 에너지 | {r['energy_kWh']['generator_terminal']:.9f} kWh |
| 배터리 단자 방전 에너지 | {r['energy_kWh']['battery_terminal']:.9f} kWh |
| 배터리 단자+I²R−OCV 에너지 잔차 | {r['energy_kWh']['closure']:.9f} kWh |

표준편차는 한 실행의43,101개 정상창 표본의 시간 변동이다. 독립 반복시험의 표준편차/유의성 또는 하드웨어 측정 정확도로 표현하지 않는다. 전기 수지의 작은 잔차는 내부 수치 검산이며 실차 EREV 정확도 지표가 아니다.

## 요청 시각·구문 보완의 실제 확인
100.00초 요청이1,535.00초 요청이0으로 기록돼 기존 요청경계 실패가 해소됐다. 실제 관측 realTime과 CSV 명목시각의 최대차는 {observers['actual_clock_max_difference_from_export_time_s']:.12g}초다. 100초 표본 내부시각은 {observers['at100']['observed_realTime_s']:.17g}초이며 원시좌표에+0.5 후 정수경계를 비교한 요청과 모든 기록이 일치했다(불일치0개). 원시시각/좌표를 관측했으므로 R1의 일반C 검사와 달리 이번에는 실제 실행 CSV에서 동작 근거를 확인했다. 실행파일 해시까지 독립 증명한 것은 아니다.

## 에너지 해석과 연구 범위
H2 OFF 배터리 단자방전은 {off_energy:.9f}kWh였다. 이번 배터리와 발전 단자 합은 {comparison['R2_sources_sum_kWh']:.9f}kWh이며 부하 단자 에너지는 {dem_energy:.9f}kWh다. 발전으로 배터리 사용량을 분담한 결과다. 이것을 전체 차량 소비에너지 절감 또는 연비 개선으로 쓰지 않는다. 온간 연료맵의 지원영역/전압과 미산정 과도구간을 별도 확인하기 전 총연료량 비교를 만들지 않는다. native Range Extender의 연료0은 가상DC 발전원 연료0을 뜻하지 않는다.

저SOC는 기존 실차 검증SOC창 밖이다. 이번은 저장 모델 내부의 발전원/배터리/구동 부하·신호·에너지 경계 검증이다. 주 연구는 지속 고부하 성능 유지와SOC 예비량 경계이며, 이번 수치/구문 보완을 엔진기동 지연 중심의 연구로 바꾸지 않는다.

## 출처와 미확인 항목
새CSV7개는 동일한 원시시간축·컴포넌트·단위를 가진다. 휠 CSV는 이전 동일 미션과 같을 수 있으며 같은 기계 수요를 유지하는 조건의 결정론적 출력과 일치한다. 파일해시만으로 동일Job을 독립 입증하지 않는다. 이번 R2 Job Log 및 실행 저장PROJ/EFM은 미첨부다. 따라서 stopTime16 경고가 없어졌다고 단정하지 않으며 예전H3/R1 로그를 대신 쓰지 않는다. 경고 확인을 위한 신규시뮬레이션은 요구하지 않는다. 확보 가능한 기존 R2 로그/스냅샷으로 보완할 항목이다.

## 완료·남은 실행·다음 시작점
이번 R2 실제Job1회,동결30/30 수치합격1회. H3 보완 확인의 성공 요구1회는 완료됐다. 남은 기본 신규예정은 **S0–S4 0/15,15회**다. 기존실패/검토 시도는 소요 이력으로 별도 유지한다. 민감도/확장/추가실패보완은 조건부이며 확정 수에 가산하지 않는다.

이 단계 원본·판정·로그상태를저장·commit한뒤, 이미 제시된 100km/h4%10분 /120km/h4%10분 /120km/h6%15분 후보와 기존 S0–S4 규칙을 다시 대조해 전략비교를 준비한다. 후보를 기존확정 미션으로 오인하지 않고, 접근구간과 지속목표시간 및SOC0 수치종료 위험을 사전계산으로 구분한다. 효과를 만들려고 배터리 가용출력/정격을 낮추지 않는다. 현재 M0에서예측개입이 발생하지 않으면 동일 결과도 기록한다.

## 재현
`python protocol/evaluate_h3.py inputs reproduced`로 원래30기준을 그대로 재현한다(numpy/pandas/scipy). 동결평가기SHA2563875fcb8a233c8774fab50b9df522cb7e7be907dc7f0bceb878891f64807016f. 입력 원본/해시/판정/정렬trace/관측검토/평균SD/도표/발급본을 보존했다.
'''
(out/'RESULT_KO.md').write_text(doc)
fig,ax=plt.subplots(3,1,figsize=(9,8),sharex=True,constrained_layout=True)
ax[0].plot(t,load,label='Motor + auxiliary DC');ax[0].plot(t,pg,label='Physical generator injection');ax[0].plot(t,pb,label='Battery discharge');ax[0].legend(fontsize=8);ax[0].set_ylabel('Power (kW)')
ax[1].plot(t,b.SoC,label='R2 actual BMS');ax[1].plot(t,base.SOC_observed_pct,'--',label='H2 OFF');ax[1].legend(fontsize=8);ax[1].set_ylabel('SOC (%)')
ax[2].plot(t,(pb+pg-load)*1000);ax[2].set_ylabel('DC residual (W)');ax[2].set_xlabel('Time (s)')
for x in ax:x.grid(alpha=.25)
fig.suptitle('H3R2: all 30 frozen numerical gates passed');fig.savefig(out/'H3R2_ACTUAL_PASS.png',dpi=170);fig.savefig(out/'H3R2_ACTUAL_PASS.pdf');plt.close(fig)
(out/'protocol').mkdir(exist_ok=True)
for x in proto.iterdir():
 if x.is_file():shutil.copy2(x,out/'protocol'/x.name)
for n in ['EREV_H3R2_ParserFix540.proj','EREV_Request26_H3R1.fmu','REQUEST_INTERFACE_R2.c']:shutil.copy2(ROOT/'outputs/erev_h3_r2_20261207'/n,out/'protocol'/n)
shutil.copy2(__file__,out/Path(__file__).name)
hashes=[]
for p in sorted(out.rglob('*')):
 if p.is_file() and p.name!='SHA256SUMS.txt':hashes.append(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+str(p.relative_to(out)))
(out/'SHA256SUMS.txt').write_text('\n'.join(hashes)+'\n')
archive=ROOT/'outputs/EREV_H3R2_Actual_PASS_20261207.zip'
with ZipFile(archive,'w',ZIP_DEFLATED) as z:
 for p in sorted(out.rglob('*')):
  if p.is_file():z.write(p,p.relative_to(out))
with ZipFile(archive) as z:assert z.testzip() is None
print(json.dumps({'status':r['status'],'archive':str(archive),'bytes':archive.stat().st_size,'remaining_core_runs':15},ensure_ascii=False))
