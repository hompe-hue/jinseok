from pathlib import Path
import sys,json,shutil,hashlib,zipfile
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
out=ROOT/'outputs/erev_s0_actual_20261207';proto=ROOT/'outputs/erev_soc_pair_20261207'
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
counts={'core_valid_cases':1,'core_planned_cases':15,'core_remaining':14,'completed':['120kmh_4pct_600s_S0'],'next_actual':'EREV_Grade4_120_S2_720s.proj','next_end_time_s':720,'extra_sensitivity_extension':'conditional_not_activated','invalid_mission_goal_is_not_invalid_case':True,'additional_S0_run_required':False}
(out/'RUN_COUNTS.json').write_text(json.dumps(counts,indent=2)+'\n')
forecast=json.loads((proto/'PREFLIGHT_QA.json').read_text())
(out/'OFFLINE_FORECAST_REFERENCE.json').write_text(json.dumps(forecast,indent=2)+'\n')
doc=f'''# S0 実行結果 / 실제 비교 1회 완료 — 2026-12-07

**동결 검증 {sum(r['integrity_checks'].values())}/{len(r['integrity_checks'])} 통과, VALID_RESEARCH_CASE. 예비 SOC 목표 미충족을 포함하는 유효 연구 사례다.** 기준과 평가기는 수정하지 않았다.

| 항목 | 실제 결과 |
|---|---:|
| 시간축 | 0–720초 / 10ms / 72,001행 × 7 CSV |
| 지속 미션 | 120–720초, 120km/h·4%·600초 |
| SOC 시작→종료 | 16 → {r['initial_end_SOC_pct'][1]:.6f}% |
| SOC 5% 도달 | {r['mission_outcome']['SOC5_reference_time_s']:.6f}초, 미션 시작 후 {r['mission_outcome']['SOC5_reference_elapsed_from120_s']:.6f}초 |
| SOC 제어 최초 ON 기록 | {on:.2f}초 |
| 실제 발전 >25.99kW 최초 기록 | {full:.2f}초 |
| 기동 횟수 | 1회 |
| 지속 차속 미달 ≥2km/h·1초 | 관측 없음 |
| 목표 참조 휠 출력 부족 >1kW·0.1초 | 관측 없음 |
| 적격 DC 불가능 조건 | 관측 없음, 지속구간 재구성 커버리지 100% |
| 전체 배터리 단자 방전 | {r['phase_energy']['whole']['battery_terminal_kWh']:.9f}kWh |
| 전체 발전 단자 공급 | {r['phase_energy']['whole']['generator_terminal_kWh']:.9f}kWh |
| 전체 부하 DC 에너지 | {r['phase_energy']['whole']['load_terminal_kWh']:.9f}kWh |
| 최대 DC 수지 잔차 | {r['maximum_DC_residual_kW']*1000:.9f}W |

## 해석
SOC 5%는 예비량 기준이다. 이번 결과는 10분간 차속을 유지하면서 예비량이 먼저 소진될 수 있음을 보여준다. 실제 차속 상실 시각이나 무한 지속 가능성을 뜻하지 않는다. 정격 26kW 발전 후에도 약49.13kW의 DC 부하를 전부 충당하지 못하므로 배터리 방전은 계속된다. 원래 S0의 6/8% 제어를 실제 입력 SOC로 검증했으며 효과를 만들기 위한 배터리 출력 변경은 없다.

평균·표준편차는 WINDOW_STATISTICS.csv에 접근/지속/발전 안정 구간별로 저장했다. 한 실행의 시간 표본 변동이며 독립 반복시험의 통계적 불확실성으로 쓰지 않는다. 총 에너지 값 하나에서 반복 표준편차를 만들지 않는다. 저SOC는 기존 실차 검증 범위 밖의 모델 기반 결과이며 작은 내부 전력 잔차를 실차 정확도로 주장하지 않는다. 연료와 연비 순위는 산출하지 않았다.

초기 0초에 Protection Active=1이 한 표본 관측됐고 0.01초 이후 모두0이다. 기동 지령은462.86초이며 발전 동작 중 보호개입은 없었다. 보조검토 스크립트의 최초 all-time 보호0 가정은 이 초기 표본 때문에 중단됐다. 원래 동결 판정은 통과했고, 보조 검토는 초기 상태를 삭제하지 않고 별도 기록하도록 바로잡았다. 이는 동결 판정 기준 변경이 아니다.

## 추적성과 미확인 사항
첨부 원본 이름·바이트·해시와 정규화 입력을 함께 보존했다. 현재 존재하는 7개 첨부를 사용했고, 이전 7.csv 원본들이 보이지 않으므로 (1) 재출력본과의 동일성은 주장하지 않는다. 원본 이름 변경이나 재첨부를 새 시뮬레이션으로 세지 않는다. 이번 Job Log와 실행 저장 PROJ/EFM은 미첨부라 실행 경고 부재·실행 스냅샷 해시까지 확인한 것은 아니다. 이미 완료한 실행의 해당 파일로 보완하며 그 목적으로 S0를 다시 돌리지 않는다.

## 다음 시작점과 횟수
**기본 15개 중 1개 완료, 14개 남음.** 다음은 이미 발급한 `EREV_Grade4_120_S2_720s.proj` 720초 1회다. 공통 `EREV_Request26_MS720.fmu`와 물리모델·초기조건은 그대로 두고 15/18% SOC 전략을 실행한다. 동일 Job CSV 7개와 Job Log를 확보한다. 이후 두 전략의 종료 SOC/OCV 저장에너지 차이를 함께 비교하고, 동일 종료 자원의 연비 개선으로 해석하지 않는다. 다른 후보 미션은 사전 선별 전 실행 확정으로 세지 않는다.

재현: `python protocol/evaluate_soc_case.py S0 exports reproduced`. NumPy/Pandas/SciPy 필요. 원본·해시·정렬 trace·동결 평가기·보조 검토·도표·실행횟수를 보존했다.
'''
(out/'RESULT_KO.md').write_text(doc.replace('実行結果 / ',''))
fig,axs=plt.subplots(3,1,figsize=(9,8),sharex=True,constrained_layout=True)
axs[0].plot(t,d.SOC_pct);axs[0].axhline(5,color='red',ls='--',label='5% reserve');axs[0].axvline(on,color='gray',ls=':');axs[0].set_ylabel('SOC (%)');axs[0].legend()
for name in ['load_kW','battery_discharge_kW','generation_kW']:axs[1].plot(t,d[name],label=name)
axs[1].set_ylabel('DC power (kW)');axs[1].legend(fontsize=8)
axs[2].plot(t,d.actual_speed_kmh,label='Actual');axs[2].plot(t,np.interp(t,[0,50,720],[0,120,120]),'--',label='Target');axs[2].set_ylabel('Speed (km/h)');axs[2].set_xlabel('Time (s)');axs[2].legend()
for ax in axs:ax.axvspan(0,120,color='gray',alpha=.08);ax.grid(alpha=.25)
fig.suptitle('S0: valid case; reserve criterion breached, speed maintained')
fig.savefig(out/'S0_ACTUAL.png',dpi=160);fig.savefig(out/'S0_ACTUAL.pdf');plt.close(fig)
(out/'protocol').mkdir(exist_ok=True)
for name in ['evaluate_soc_case.py','evaluate_h1.py','TEST_DEFINITION.json','REFERENCE_ONLY.json','PACK_INPUTS.json','EDU_Q1_LOSS_NODES.csv','MISSION_REFERENCE.csv','SHA256SUMS.txt','EREV_Grade4_120_S0_720s.proj','EREV_Request26_MS720.fmu']:
 shutil.copy2(proto/name,out/'protocol'/name)
shutil.copy2(__file__,out/Path(__file__).name)
(out/'SHA256SUMS.txt').write_text('\n'.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+str(p.relative_to(out)) for p in sorted(out.rglob('*')) if p.is_file() and p.name!='SHA256SUMS.txt')+'\n')
archive=ROOT/'outputs/EREV_S0_Actual_20261207.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
 for p in sorted(out.rglob('*')):
  if p.is_file():z.write(p,p.relative_to(out))
with zipfile.ZipFile(archive) as z:assert z.testzip() is None
print(json.dumps({'archive':str(archive),'bytes':archive.stat().st_size,'review':review},indent=2))
