"""Preserve the unchanged 29/30 H3 result, current Job log, and real Plus data."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import hashlib,json,shutil,sys
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

root=Path(__file__).resolve().parents[1];out=root/'outputs/erev_h3_full_review_20261207';proto=root/'outputs/erev_h3_coupled_20261205';partial=root/'outputs/erev_h3_actual_partial_20261207'
sys.path.insert(0,str(proto));from evaluate_h1 import read
r=json.loads((out/'frozen_result/RESULT.json').read_text());assert len(r['checks'])==30 and sum(r['checks'].values())==29
assert [k for k,v in r['checks'].items() if not v]==['clock_request100_to535']
log=(out/'JOB_LOG_USER_TEXT.log').read_text();assert '07.12.2026 09:30:03' in log and 'Result writing successful.' in log and 'configured stop time 16' in log
data=[read(out/'inputs'/p,label)[0] for p,label in [('BMS.csv','BMS Monitor'),('Vehicle.csv','Vehicle Monitor'),('Generator.csv','Generator Monitor'),('FMU_Plus.csv','Electrical FMU 1')]]
b,v,g,p=data;t=b.Time.to_numpy();steady=(t>=103)&(t<=534);pg=-p['Plus/Power'].to_numpy()/1000;pb=-b.Power.to_numpy();load=b['Motor DC Actual']+b['Consumer Power Total']
stats=[]
for name,x,unit in [('generator_physical_Plus',pg,'kW'),('battery_discharge',pb,'kW'),('motor_aux_DC',load.to_numpy(),'kW'),('actual_speed',v['Actual Velocity'].to_numpy(),'km/h')]:
 s=x[steady];stats.append({'window_start_s':103,'window_end_s':534,'samples':int(steady.sum()),'channel':name,'unit':unit,'mean':float(s.mean()),'sample_SD_ddof1':float(s.std(ddof=1)),'min':float(s.min()),'max':float(s.max())})
pd.DataFrame(stats).to_csv(out/'WINDOW_STATISTICS.csv',index=False)
manifest=json.loads((partial/'INPUT_MANIFEST.json').read_text());manifest['received'].append({'path':'inputs/FMU_Plus.csv','uploaded_name':'fmu plus 5.csv','library_file_id':'libfile_9d135d6d7e688191abff5008457cc7e2','sha256':r['input_sha256']['FMU_Plus'],'size_bytes':(out/'inputs/FMU_Plus.csv').stat().st_size})
manifest.update(Job_Log={'path':'JOB_LOG_USER_TEXT.log','source':'User pasted current Job Log, saved UTF-8/LF; not a byte-for-byte original exported logfile','sha256':hashlib.sha256((out/'JOB_LOG_USER_TEXT.log').read_bytes()).hexdigest(),'start_time_KST':'2026-12-07T09:30:03+09:00'},executed_saved_PROJ_or_EFM='not supplied; log project path supports linkage but not cryptographic project identity')
(out/'INPUT_MANIFEST.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
warning={'reported_warning_count':29,'completion':'Simulation ended; curve/series/text/result writing successful; seven native CSV end540s','FMU_stop_time_warning':{'root':'Issued FMU modelDescription.xml DefaultExperiment stopTime16; project cached end540 did not remove this warning','observed_effect':'Warning did not stop this run: native source output active100..535s and all CSV end540s','action':'Correct only FMU metadata in a new, separately hashed R1; preserve DLL/SO/source and old results'},'co_simulation_loop':{'count':1,'components':['E-Motor Current','E-Motor Control/Control Load Signal Mod','E-Motor Control/Control Switch'],'action':'Retain structure. Numeric checks do not prove time-step/loop convergence; no unrequested Signal Decoupling or physical parameter change'},'initial_wheel_mu':{'event':'0 at initialization, restored to1 at same t0 according to log','action':'Retain initial warning and recovery; no unsupported friction edit'},'MFD_Thermal':{'event':'Undefined thermal result ports during result writing; message concerns MFD display','action':'Do not call this a thermal model validation or claim a dynamic failure from display warning alone'}}
(out/'JOB_LOG_REVIEW.json').write_text(json.dumps(warning,ensure_ascii=False,indent=2)+'\n')
counts={'actual_H3_original_Jobs':1,'additional_CSV_and_log_new_Jobs':0,'completed_to540s_Jobs':1,'original_full_frozen_accepted':0,'original_frozen_passed_checks':29,'original_frozen_total_checks':30,'core_S0_S4_accepted':0,'core_S0_S4_remaining':15,'planned_corrective_H3R1_run':1,'currently_planned_new_runs':16,'reason_for_extra_run':'Preserve original exact request-edge gate; prospectively verify deterministic fixed-step clock repair and corrected FMU stop metadata together. Not a repeat for failed physical DC balance.','conditional_sensitivity_extension_rework':'not activated'}
(out/'RUN_COUNTS.json').write_text(json.dumps(counts,ensure_ascii=False,indent=2)+'\n')
baseline=pd.read_csv(proto/'H2_BASELINE_TRACE.csv')
fig,axs=plt.subplots(3,1,figsize=(9,8),sharex=True,constrained_layout=True)
axs[0].plot(t,load,label='Motor + auxiliary DC');axs[0].plot(t,pg,label='Physical FMU Plus injection');axs[0].plot(t,pb,label='Battery discharge');axs[0].set_ylabel('Power (kW)');axs[0].legend(fontsize=8)
axs[1].plot(t,b.SoC,label='H3 actual BMS');axs[1].plot(t,baseline.SOC_observed_pct,'--',label='H2 OFF reference');axs[1].set_ylabel('SOC (%)');axs[1].legend(fontsize=8)
axs[2].plot(t,(pb+pg-load)*1000);axs[2].set_ylabel('Physical DC residual (W)');axs[2].set_xlabel('Time (s)')
for ax in axs:ax.grid(alpha=.25)
fig.suptitle('H3: 29/30 frozen gates; original request-edge mismatch retained')
fig.savefig(out/'H3_FULL_REVIEW.png',dpi=170);fig.savefig(out/'H3_FULL_REVIEW.pdf');plt.close(fig)
doc=f'''# H3 물리단자·현재 Job Log 검토 완료 — 2026-12-07

**원래 사전 판정29/30 통과, 전체판정 H3_REVIEW_REQUIRED 유지.** 기존 Plus 누락10항목은 실제 파일로 전부 검증됐다. 남은 불일치는100.00초 요청ON 단일 표본이며 기준을 완화하거나 전체PASS로 소급하지 않았다.

## 실제 물리 결과
7개 CSV는 같은0–540초10ms54,001행, 원래컴포넌트/단위/유한값/동일시간축을 충족한다. 이번추가Plus와로그는 기존Job 보충이므로 신규실행0회다.

| 항목 | 실제 결과 |
|---|---:|
| 정상창103–534초 실제 Plus 발전 평균±시간표본SD | {r['steady_generation_mean_kW']:.9f} ± {r['steady_generation_sample_SD_kW']:.9f} kW |
| 같은 창 배터리 방전 평균 | {r['steady_battery_discharge_mean_kW']:.9f} kW |
| 같은 창 모터+보조DC 평균 | {r['steady_load_mean_kW']:.9f} kW |
| 최대 공통DC 잔차 | {r['maximum_DC_bus_residual_kW']:.12f} kW = {r['maximum_DC_bus_residual_kW']*1000:.9f} W |
| 실제Plus 기준 발전 파형RMSE | {r['source_profile_RMSE_kW']:.9f} kW |
| 실제Plus 발전 단자 에너지 | {r['energy_kWh']['generator_terminal']:.9f} kWh |
| 배터리 단자 방전 에너지 | {r['energy_kWh']['battery_terminal']:.9f} kWh |
| SOC 시작→종료 | 16.000000 → {r['SOC_start_end_pct'][1]:.6f}% |
| 배터리 단자+I²R−OCV 잔차 | {r['energy_kWh']['closure']:.9f} kWh |

모니터만으로 보았던최대약49.97W 차이와 구분한다. 새 실제Plus를 사용한 최대잔차는약0.003323W이며 기준0.1kW를충족했다. Plus V·I·P, 동일버스전압, 발전에너지적분, 발전전류의 모터한도 집계, 충전수용 및 정해진 속도/경사/휠경계를 모두 통과했다. 고정클록 발전원 부하분담의 수치결과이며 S0–S4 성능/연비/실차 저SOC 검증이 아니다. 평균/SD는한실행의 시간변동이다.

## 원래 요청경계 FAIL 유지
기대ON이100.00초에1인데 기록0, 최초ON100.01초.535.00초OFF는일치한다. 부동소수점 누적시각을 원래C코드에 넣으면 같은방향의경계불일치를재현할 수 있지만, 사용자Job Log에는 내부 realTime의정밀값이없다. 실제커널 원인을 단정하지 않는다. 동결평가기SHA256은3875fcb8a233c8774fab50b9df522cb7e7be907dc7f0bceb878891f64807016f이고 변경하지 않았다.

사전 정확시각 기준을 유지하기 위해 기존100/535초와 고정2ms를 그대로 쓰되 시험용 요청판정을 명목고정스텝 인덱스로 계산하는 R1을 준비한다. 통신시각 반올림은 고정2ms 시험클록의 부동소수점 표현만 다루며 SOC전략·기동지연·램프·발전정격·100/535초 경계는바꾸지 않는다. 원판정과R1을 구분하고 R1 실제결과 전에는30/30을 주장하지 않는다.

## Job Log와16초경고
현재 로그는 H3프로젝트 경로, 시작2026-12-07 09:30:03, 계산72.09초, 정상종료와 결과저장성공을 포함한다. 72.09/0.133496은 반올림 수준에서약540초와일치하고, 실제CSV종료도540초다. 실행후 저장PROJ/EFM 자체는미첨부이므로 발급본해시와 실행스냅샷해시의 동일성까지 주장하지 않는다.

`Solver proceeded now beyond its configured stop time 16`은 배포FMU modelDescription.xml의 DefaultExperiment stopTime이16으로 남아있는 점과일치한다. 프로젝트캐시만540으로바꾼것으로는이경고가없어지지않았다. 실제공급은100초이후에시작해535초까지존재하므로 이번실행이16초에서잘린것은아니다. 다음R1에서FMU기본종료시간을540으로맞추고DLL/SO/발전원C소스는그대로보존한다. 메타데이터변경후 FMU전체해시는달라지므로새이름과해시로구분한다.

E-Motor 제어의대수루프1개, 초기휠마찰입력0→1회복, 결과작성중MFD Thermal 표시포트경고는원문과분류를보존했다. 이유없이Signal Decoupling을추가하거나마찰/물리맵을바꾸지않는다. 이번수치통과를솔버시간간격수렴/열모델검증의증거로확대하지않는다.

## 완료 범위·다음 시작점·횟수
H3 원Job1회는540초실행완료, 사전29/30이며전체합격0회다. 기존부분검토의Plus누락은해소됐다. 이번새CSV·로그보충은신규0회다.

현재단계의원본/판정/로그를commit한후 같은H3의수정배치R1을준비·검증·commit한다. 다음번호전략주행으로넘어가지않는다. R1에서원래정확경계와FMU종료메타데이터를한번에확인하는실제540초1회가필요하다. 현재기본신규예정은 **R1보완1회 + S0–S4주비교15회 =16회**다. 기존H3를성공완료로차감하지않고소요실적으로남긴다. 민감도/확장/추가실패보완은조건부별도다. 이전에새실행필요성이미확정이었던상태에서전항목검토후보완1회를추가한이유를명시한다.

## 재현
동결protocol/evaluate_h3.py에inputs/를넣어실행하면동일H3_REVIEW_REQUIRED와요청경계FAIL이재현된다. 원CSV7개/붙여넣기Job Log/상세JSON/정렬trace/도표/전부해시를보존했다. Job Log는대화제공텍스트를UTF-8/LF로보존한사본이며원래내보내기파일의바이트해시라고표현하지않는다.
'''
(out/'RESULT_KO.md').write_text(doc)
(out/'protocol').mkdir(exist_ok=True)
for n in ['evaluate_h3.py','evaluate_h1.py','TEST_DEFINITION.json','PACK_INPUTS.json','REFERENCE_ONLY.json','H2_BASELINE_TRACE.csv','EREV_H3_26kW_Coupled_540s.proj','EREV_Request26.fmu','REQUEST_INTERFACE.c']:shutil.copy2(proto/n,out/'protocol'/n)
shutil.copy2(__file__,out/Path(__file__).name)
hashes=[]
for f in sorted(out.rglob('*')):
 if f.is_file() and f.name!='SHA256SUMS.txt':hashes.append(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+str(f.relative_to(out)))
(out/'SHA256SUMS.txt').write_text('\n'.join(hashes)+'\n')
archive=root/'outputs/EREV_H3_Full_Review_29of30_20261207.zip'
with ZipFile(archive,'w',ZIP_DEFLATED) as z:
 for f in sorted(out.rglob('*')):
  if f.is_file():z.write(f,f.relative_to(out))
with ZipFile(archive) as z:assert z.testzip() is None
print(json.dumps({'archive':str(archive),'bytes':archive.stat().st_size,'frozen_gate':'29/30; original FAIL retained','status':r['status']},ensure_ascii=False))
