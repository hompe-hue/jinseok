from pathlib import Path
import sys,json,shutil,hashlib,zipfile
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
out=ROOT/'outputs/erev_s2_actual_20261207';proto=ROOT/'outputs/erev_soc_pair_20261207'
sys.path.insert(0,str(proto))
from evaluate_h1 import read
r=json.loads((out/'evaluation/RESULT.json').read_text());assert r['status']=='VALID_RESEARCH_CASE'
b,_=read(out/'exports/BMS.csv','BMS Monitor');g,_=read(out/'exports/Generator.csv','Generator Monitor')
d=pd.read_csv(out/'evaluation/ALIGNED_TRACE.csv');t=d.time_s.to_numpy()
first=lambda mask:float(t[np.flatnonzero(mask)[0]]) if np.any(mask) else None
on=first(g['Request ON'].to_numpy()==1);positive=first(d.generation_kW.to_numpy()>.01);full=first(d.generation_kW.to_numpy()>25.99)
settled=t>=full+.02
review={'scope':'Supplemental observed source response; frozen evaluator unchanged','request_ON_first_export_s':on,'source_first_over10W_export_s':positive,'source_first_over25p99kW_export_s':full,'source_full_after_request_s':full-on,'observed_start_count':float(g['Start Count'].max()),'protection_max':float(g['Protection Active'].max()),'protection_active_export_times_s':g.loc[g['Protection Active']>0,'Time'].tolist(),'protection_after_initialization_max':float(g.loc[g.Time>=.01,'Protection Active'].max()),'target_while_requested_min_max_W':[float(g.loc[g['Request ON']==1,'Target W'].min()),float(g.loc[g['Request ON']==1,'Target W'].max())],'physical_generation_settled_min_max_kW':[float(d.loc[settled,'generation_kW'].min()),float(d.loc[settled,'generation_kW'].max())],'observed_states':sorted(g.State.unique().tolist()),'current_Job_Log':'NOT_SUPPLIED','executed_saved_project_hash':'NOT_SUPPLIED','same_job_evidence':'User submitted set; exact aligned native times, labels, physical energy balance. Not independently identified by a Job ID.'}
assert on<positive<full<720 and full-on<2 and g['Start Count'].max()==1 and g.loc[g.Time>=.01,'Protection Active'].max()==0
assert d.loc[settled,'generation_kW'].min()>25.99
(out/'SOURCE_RESPONSE_REVIEW.json').write_text(json.dumps(review,indent=2)+'\n')
stats=[]
for window,a,z in [('approach',0,120),('sustained',120,720),('source_settled',full+.02,720)]:
 m=(t>=a)&(t<=z)
 for col,unit in [('generation_kW','kW'),('battery_discharge_kW','kW'),('load_kW','kW'),('actual_speed_kmh','km/h'),('SOC_pct','%')]:
  x=d.loc[m,col].to_numpy();tt=t[m]
  stats.append({'window':window,'start_s':float(tt[0]),'end_s':float(tt[-1]),'n':len(x),'channel':col,'unit':unit,'sample_mean':float(x.mean()),'sample_SD_ddof1':float(x.std(ddof=1)),'time_weighted_mean':float(np.trapezoid(x,tt)/(tt[-1]-tt[0])),'min':float(x.min()),'max':float(x.max())})
pd.DataFrame(stats).to_csv(out/'WINDOW_STATISTICS.csv',index=False)
s0=json.loads((ROOT/'outputs/erev_s0_actual_20261207/evaluation/RESULT.json').read_text())
d0=pd.read_csv(ROOT/'outputs/erev_s0_actual_20261207/evaluation/ALIGNED_TRACE.csv');assert np.array_equal(t,d0.time_s)
rows=[]
for label,q in [('S0',s0),('S2',r)]:
 rows.append({'strategy':label,'SOC_end_pct':q['initial_end_SOC_pct'][1],'SOC5_cross_s':q['mission_outcome']['SOC5_reference_time_s'],'reserve5_goal':q['mission_outcome']['SOC_reserve5_satisfied_entire_main'],'mission_goal':q['mission_goal_all_satisfied'],'battery_terminal_kWh':q['phase_energy']['whole']['battery_terminal_kWh'],'generator_terminal_kWh':q['phase_energy']['whole']['generator_terminal_kWh'],'load_terminal_kWh':q['phase_energy']['whole']['load_terminal_kWh'],'OCV_draw_kWh':q['OCV_draw_kWh'],'I2R_kWh':q['I2R_kWh']})
pd.DataFrame(rows).to_csv(out/'PAIR_COMPARISON.csv',index=False)
extra=r['phase_energy']['whole']['generator_terminal_kWh']-s0['phase_energy']['whole']['generator_terminal_kWh']
saved=s0['OCV_draw_kWh']-r['OCV_draw_kWh'];loss_saved=s0['I2R_kWh']-r['I2R_kWh']
comparison={'extra_S2_generation_kWh':extra,'S2_retained_OCV_energy_vs_S0_kWh':saved,'S2_lower_I2R_kWh':loss_saved,'S2_minus_S0_end_SOC_pp':r['initial_end_SOC_pct'][1]-s0['initial_end_SOC_pct'][1],'S2_minus_S0_load_kWh':r['phase_energy']['whole']['load_terminal_kWh']-s0['phase_energy']['whole']['load_terminal_kWh'],'stored_energy_identity_residual_kWh':saved-extra-loss_saved,'interpretation':'Earlier generation retains battery reserve; unequal terminal resource; not total vehicle energy savings or fuel ranking','qualification':'Low-SOC model extrapolation, not real EREV performance validation'}
assert abs(comparison['S2_minus_S0_load_kWh'])<1e-6 and abs(comparison['stored_energy_identity_residual_kWh'])<.001
(out/'PAIR_ENERGY_REVIEW.json').write_text(json.dumps(comparison,indent=2)+'\n')
counts={'core_valid_cases':2,'core_planned_cases':15,'core_remaining':13,'completed':['120kmh_4pct_600s_S0','120kmh_4pct_600s_S2'],'next_stage':'Prepare remaining existing strategy with verified causal signal mapping; no new AVL run issued in this checkpoint','extra_sensitivity_extension':'conditional_not_activated','additional_S0_or_S2_run_required':False}
(out/'RUN_COUNTS.json').write_text(json.dumps(counts,indent=2)+'\n')
doc=f'''# S2 실제 검증 및 S0 비교 완료 — 2026-12-07

동결 기준22/22 통과, VALID_RESEARCH_CASE. 7개 CSV 모두0–720초/10ms/72,001행이며 원래15/18% SOC제어와 26kW물리공급을 확인했다. 원래 평가기는 수정하지 않았다.

| 항목 | S0 실제 | S2 실제 |
|---|---:|---:|
| 초기 SOC | 16% | 16% |
| 종료 SOC | {s0['initial_end_SOC_pct'][1]:.6f}% | {r['initial_end_SOC_pct'][1]:.6f}% |
| SOC5% 도달 | 552.109020초 | 720초까지 없음 |
| 배터리 단자방전 | {s0['phase_energy']['whole']['battery_terminal_kWh']:.9f}kWh | {r['phase_energy']['whole']['battery_terminal_kWh']:.9f}kWh |
| 발전원 단자공급 | {s0['phase_energy']['whole']['generator_terminal_kWh']:.9f}kWh | {r['phase_energy']['whole']['generator_terminal_kWh']:.9f}kWh |
| 부하 DC에너지 | {s0['phase_energy']['whole']['load_terminal_kWh']:.9f}kWh | {r['phase_energy']['whole']['load_terminal_kWh']:.9f}kWh |
| OCV 저장에너지 인출 | {s0['OCV_draw_kWh']:.9f}kWh | {r['OCV_draw_kWh']:.9f}kWh |
| 배터리 I²R손실 | {s0['I2R_kWh']:.9f}kWh | {r['I2R_kWh']:.9f}kWh |
| 예비량 목표 | 미충족 | 충족 |
| 지속 속도/휠/DC 부족 사건 | 관측 없음 | 관측 없음 |

S2 최초요청 {on:.2f}초, 실제공급>10W {positive:.2f}초, >25.99kW {full:.2f}초, 기동1회다. 지속구간DC요구재구성100%, 최대DC잔차 {r['maximum_DC_residual_kW']*1000:.9f}W. 0초 보호1표본은 보존했고0.01초 이후 보호0을 확인했다.

## 연구 해석
S2는 준비구간에서 일찍 발전을 시작하여 종료 예비량을 확보했다. S0보다 발전단자공급이 {extra:.9f}kWh 많고, I²R손실이 {loss_saved:.9f}kWh 적으며, OCV기준 배터리 저장에너지가 {saved:.9f}kWh 더 남았다. 동일초기상태·동일부하에서 공급원 분담 및 내부손실 차이가 저장량 차이를 설명한다. 종료자원이 다르므로 연비 개선/총에너지 절감으로 바꾸지 않는다. 연료는 미평가이며 native RE 연료0은 가상발전원 연료0이 아니다.

S0도차속120km/h를 유지했다. 따라서 S2가 차속 실패를 해결했다고 주장하지 않는다. 이번 조건의 차별성은600초 미션의5% 예비량 유지다. 약49.13kW 부하가26kW발전보다 크므로 S2도무한유지가능하지 않다. 저SOC결과는 실차 검증SOC범위 밖의모델 기반 결론이다.

평균/표준편차는 WINDOW_STATISTICS.csv에 창별로 저장했다. 시간표본 변동이며 독립 반복시험 불확실성/통계적 유의성으로 표현하지 않는다. 에너지 하나에서 반복SD를 만들지 않는다.

## 추적성
현재 첨부원본7개/해시/정렬신호/단위검증/발급PROJ·FMU/동결평가기·참조/도표를 보존했다. 해당 Job Log와 실행저장PROJ/EFM은 미첨부다. 경고부재 또는 실행파일해시 동일성까지 주장하지 않는다. 기존 Job로그를 보완하며 그목적재실행은 없다. 다음실행은 후속 전략 준비체크포인트에서 별도 발급한다.

## 횟수와 다음 단계
기본15개중2개완료·13개남음. S0/S2재실행없음. 이단계를 저장·검증·commit한뒤, 원래S1의현재 제한전휠요구35kW 정의와 실제모델의신호경계를 대조하여 다음파일을 준비한다. S3미래정보 금지·기존하드웨어 유지·조건부민감도 미활성 원칙 유지.

재현: `python protocol/evaluate_soc_case.py S2 exports reproduced`. S0 원본은 직전 보존자료를 사용한다.'''
(out/'RESULT_KO.md').write_text(doc)
fig,axs=plt.subplots(3,1,figsize=(9,8),sharex=True,constrained_layout=True)
for label,tr in [('S0',d0),('S2',d)]:
 axs[0].plot(t,tr.SOC_pct,label=label)
 axs[1].plot(t,tr.generation_kW,label=label+' generator')
 axs[2].plot(t,tr.actual_speed_kmh,label=label)
axs[0].axhline(5,color='red',ls='--',label='Reserve5%');axs[0].set_ylabel('SOC (%)')
axs[1].set_ylabel('Generation (kW)');axs[2].set_ylabel('Speed (km/h)');axs[2].set_xlabel('Time (s)')
for ax in axs:ax.axvspan(0,120,color='gray',alpha=.08);ax.grid(alpha=.25);ax.legend(fontsize=8)
fig.suptitle('S0 vs S2: reserve retention; speed maintained in both')
fig.savefig(out/'S0_S2_ACTUAL.png',dpi=160);fig.savefig(out/'S0_S2_ACTUAL.pdf');plt.close(fig)
(out/'protocol').mkdir(exist_ok=True)
for name in ['evaluate_soc_case.py','evaluate_h1.py','TEST_DEFINITION.json','REFERENCE_ONLY.json','PACK_INPUTS.json','EDU_Q1_LOSS_NODES.csv','MISSION_REFERENCE.csv','SHA256SUMS.txt','EREV_Grade4_120_S2_720s.proj','EREV_Request26_MS720.fmu']:
 shutil.copy2(proto/name,out/'protocol'/name)
shutil.copy2(__file__,out/Path(__file__).name)
(out/'SHA256SUMS.txt').write_text('\n'.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+str(p.relative_to(out)) for p in sorted(out.rglob('*')) if p.is_file() and p.name!='SHA256SUMS.txt')+'\n')
archive=ROOT/'outputs/EREV_S2_Actual_20261207.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
 for p in sorted(out.rglob('*')):
  if p.is_file():z.write(p,p.relative_to(out))
with zipfile.ZipFile(archive) as z:assert z.testzip() is None
print(json.dumps({'archive':str(archive),'bytes':archive.stat().st_size,'review':review},indent=2))
