"""Evaluate available H3 gates; physical FMU Plus gates stay explicitly pending.

No missing terminal file is fabricated from the monitor or a reference waveform.
The frozen evaluator is copied byte-for-byte and is never edited.
"""
from pathlib import Path
import ast,hashlib,json,shutil,sys
import numpy as np,pandas as pd
from scipy.integrate import quad

ROOT=Path(__file__).resolve().parents[1]
PROTO=ROOT/'outputs/erev_h3_coupled_20261205'
OUT=ROOT/'outputs/erev_h3_actual_partial_20261207';OUT.mkdir(parents=True,exist_ok=True)
INPUT=OUT/'inputs';INPUT.mkdir(exist_ok=True)
sys.path.insert(0,str(PROTO))
from evaluate_h1 import read,STOPPED
from evaluate_h3 import source_gates,reference_power

frozen=PROTO/'evaluate_h3.py'
assert hashlib.sha256(frozen.read_bytes()).hexdigest()=='3875fcb8a233c8774fab50b9df522cb7e7be907dc7f0bceb878891f64807016f'
spec=[('BMS','bms 5.csv','BMS Monitor','libfile_b2111852793c8191b2c44d9de5c707d5'),('Vehicle','vehicle monitor in 5.csv','Vehicle Monitor','libfile_c3b66ff6241881919e8c6691f8954dbf'),('RangeExtender','range extender 5.csv','Range Extender Monitor','libfile_08de431478408191b8f7fc6107727ea2'),('Wheel_FL','Wheel FL Mechanical 5.csv','Wheel FL','libfile_cb3b308a98b48191889a7615359a5347'),('Wheel_FR','Wheel FR Mechanical 5.csv','Wheel FR','libfile_88c397bf55648191b53656452c17d6c9'),('Generator','generator 5.csv','Generator Monitor','libfile_91c28a451cdc8191a789c73984e21426')]
manifest=[];data=[]
for name,uploaded,label,lid in spec:
 source=ROOT/'upload'/uploaded;dest=INPUT/(name+'.csv');shutil.copy2(source,dest)
 assert source.read_bytes()==dest.read_bytes()
 data.append(read(dest,label))
 manifest.append({'path':'inputs/'+dest.name,'uploaded_name':uploaded,'library_file_id':lid,'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'size_bytes':dest.stat().st_size})
b,v,r,fl,fr,g=[x[0] for x in data];t=b.Time.to_numpy();dt=np.diff(t)
definition=json.loads((PROTO/'TEST_DEFINITION.json').read_text())
assert len(t)==definition['expected_rows'] and np.all(dt>0) and dt.max()<=.01000001
assert abs(t[0])<=1e-9 and abs(t[-1]-540)<=1e-8
assert all(np.array_equal(t,x[0].Time) for x in data)
# Same unit checks as the original evaluator, for the six available files.
tree=ast.parse(frozen.read_text());fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='evaluate')
unit_loop=next(n for n in fn.body if isinstance(n,ast.For) and isinstance(n.iter,ast.List) and len(n.iter.elts)>15)
scope=globals()
units_checked=0
for row in ast.literal_eval(unit_loop.iter):
 i,name,unit=row
 if i==6:continue
 assert data[i][1][name].strip()==unit,(name,unit);units_checked+=1

pb=-b.Power.to_numpy();load=(b['Motor DC Actual']+b['Consumer Power Total']).to_numpy();voltage=b.Voltage.to_numpy()
steady=(t>=103)&(t<=534);before=t<100
expected_request=((t>=100)&(t<535)).astype(float)
pack=json.loads((PROTO/'PACK_INPUTS.json').read_text());soc=b.SoC.to_numpy();u=pack['curves']['IdleVoltage'];rr=pack['curves']['OhmicResistanceDischarge']
ocv=np.interp(soc,u['soc_percent'],u['value']);res=np.interp(soc,rr['soc_percent'],rr['value']);volt_err=voltage-(ocv+b.Current.to_numpy()*res)
energy_terminal=float(np.trapezoid(pb,t)/3600);energy_loss=float(np.trapezoid(b.Current.to_numpy()**2*res/1000,t)/3600)
energy_ocv=quad(lambda s:np.interp(s,u['soc_percent'],u['value'])*pack['pack_capacity_Ah']/100000,soc[-1],soc[0],points=[s for s in u['soc_percent'] if soc[-1]<s<soc[0]],epsabs=1e-8)[0]
charge_expected=np.minimum(abs(b['Charge Available'].to_numpy())*1000,160*voltage)
wheel_in=(fl['Mechanical/Dynamic power']+fr['Mechanical/Dynamic power']).to_numpy()/1000
wheel_to_vehicle=-(fl['Mechanical/Static power']+fr['Mechanical/Static power']).to_numpy()/1000
wheel_storage=(fl['Mechanical/Kinetic power']+fr['Mechanical/Kinetic power']).to_numpy()/1000
ref=json.loads((PROTO/'REFERENCE_ONLY.json').read_text());mass=ref['source_mass_fields_kg']['curb_plus_absolute_load']
expected_force=mass*ref['g_m_s2']*np.sin(np.arctan(b['Road Gradient Actual'].to_numpy()/100))
scale={'m':1.,'km':1000.}.get(data[0][1]['Road Altitude Source'].strip());assert scale is not None

# Evaluate verbatim frozen expressions only where no Plus-dependent quantity is used.
check_assignment=next(n for n in fn.body if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='checks' for x in n.targets))
blocked={'pg','p','residual','current_limit_expected'}
checks={};pending={};expressions={}
for key_node,value_node in zip(check_assignment.value.keys,check_assignment.value.values):
 key=ast.literal_eval(key_node);dependencies={n.id for n in ast.walk(value_node) if isinstance(n,ast.Name)}
 expressions[key]=ast.unparse(value_node)
 if dependencies & blocked:
  pending[key]='FMU_Plus.csv not supplied; no replacement terminal data permitted';continue
 checks[key]=bool(eval(compile(ast.Expression(value_node),str(frozen),'eval'),scope))
for name,w,units in [('FL',fl,data[3][1]),('FR',fr,data[4][1])]:
 for key,unit in [('Dynamic power','W'),('Static power','W'),('Kinetic power','W'),('Dynamic torque','N.m'),('Speed','1/min')]:assert units['Mechanical/'+key].strip()==unit
 checks[name+'_Tomega']=bool(np.max(abs(w['Mechanical/Dynamic torque']*w['Mechanical/Speed']*np.pi/30-w['Mechanical/Dynamic power']))<=1e-5)
baseline=pd.read_csv(PROTO/'H2_BASELINE_TRACE.csv');assert np.array_equal(t,baseline.time_s)
checks['preON_reproduces_H2_load']=bool(np.max(abs(load[before]-baseline.observed_total_DC_kW.to_numpy()[before]))<=.2)
checks['steady_load_kept_from_H2']=bool(abs(np.mean(load[steady])-baseline.observed_total_DC_kW.to_numpy()[steady].mean())<=.5)
for key in source_gates(t,np.zeros_like(t)):pending[key]='Frozen waveform gate uses actual Plus power, which is missing'

pg_monitor=g['Generated W'].to_numpy()/1000
monitor_balance=pb+pg_monitor-load
monitor_current_limit=np.maximum(0,np.minimum(530,np.maximum(0,b['Discharge Available'].to_numpy()*1000/np.maximum(1,voltage)))-g['Terminal Current A'].to_numpy()-b['Consumer Power Total'].to_numpy()*1000/np.maximum(1,voltage))
events=[]
for i in np.flatnonzero(np.r_[True,np.diff(g.State.to_numpy())!=0]):events.append({'sample_time_s':float(t[i]),'state':int(g.State.iloc[i]),'generated_monitor_kW':float(pg_monitor[i]),'request_ON':float(g['Request ON'].iloc[i])})
raw_equal={}
for name,uploaded,label,lid in spec:
 old=ROOT/'outputs/erev_h2_actual_20261205/inputs'/(name+'.csv')
 if old.exists():raw_equal[name]=old.read_bytes()==(INPUT/(name+'.csv')).read_bytes()
stats=[]
for label,a,z in [('preON_grade',95,99.99),('steady_ON',103,534),('after_OFF',536,540)]:
 mask=(t>=a)&(t<=z)
 for name,values,unit in [('generator_monitor',pg_monitor,'kW'),('battery_discharge',pb,'kW'),('total_motor_aux_DC',load,'kW'),('actual_speed',v['Actual Velocity'].to_numpy(),'km/h'),('monitor_based_DC_balance',monitor_balance,'kW')]:
  x=values[mask];stats.append({'window':label,'start_s':a,'end_s':z,'channel':name,'unit':unit,'n':int(mask.sum()),'mean':float(x.mean()),'sample_sd_ddof1':float(x.std(ddof=1)),'min':float(x.min()),'max':float(x.max())})
pd.DataFrame(stats).to_csv(OUT/'WINDOW_STATISTICS.csv',index=False)
diag={'boundary':'Generator Monitor channels only, not measured Plus physical result channels','monitor_waveform_checks':source_gates(t,pg_monitor),'monitor_profile_RMSE_kW':float(np.sqrt(np.mean((pg_monitor-reference_power(t))**2))),'maximum_monitor_based_DC_balance_kW':float(np.max(abs(monitor_balance))),'maximum_monitor_current_limit_residual_steady_A':float(np.max(abs(b['Motor Current Limit'].to_numpy()[steady]-monitor_current_limit[steady]))),'monitor_sign_max_W':float(np.max(abs(g['Generated W']+g['Terminal Power W']))),'reported_generation_kWh':float((g['Generated Energy J'].iloc[-1]-g['Generated Energy J'].iloc[0])/3600000),'monitor_power_integral_kWh':float(np.trapezoid(pg_monitor,t)/3600),'state_changes':events,'raw_bytes_equal_to_H2':raw_equal,'same_wheel_hash_note':'FL/FR are byte-identical to submitted H2 wheels. Identical mechanical output is possible with unchanged unconstrained demand and deterministic model. Same-Job provenance cannot be proven from matching hashes/times; new Job Log and saved project/EFM requested.'}
result={'status':'H3_PARTIAL_CHECKS_COMPLETE_PLUS_PENDING' if all(checks.values()) else 'H3_PARTIAL_REVIEW_REQUIRED','date_KST':'2026-12-07','frozen_evaluator_sha256':hashlib.sha256(frozen.read_bytes()).hexdigest(),'available_frozen_checks':checks,'available_checks_passed':sum(checks.values()),'available_checks_total':len(checks),'pending_frozen_checks':pending,'pending_count':len(pending),'missing':['same Job Electrical FMU 1/Plus CSV','current Job Log','executed saved PROJ or EFM for provenance'],'samples_each':len(t),'max_logging_step_s':float(dt.max()),'unit_fields_checked':units_checked+10,'SOC_start_end_pct':[float(soc[0]),float(soc[-1])],'SOC_end_H2_pct':float(baseline.SOC_observed_pct.iloc[-1]),'SOC_end_difference_from_H2_pp':float(soc[-1]-baseline.SOC_observed_pct.iloc[-1]),'energy_kWh':{'battery_terminal_discharge':energy_terminal,'battery_I2R':energy_loss,'OCV_draw':energy_ocv,'closure':energy_terminal+energy_loss-energy_ocv,'H2_terminal_discharge':float(np.trapezoid(baseline.battery_discharge_kW,t)/3600)},'diagnostics':diag,'counts':{'H3_actual_Job_received_user_reported':1,'H3_full_gate_accepted':0,'H3_existing_Job_pending':1,'S0_S4_accepted':0,'S0_S4_core_remaining':15,'new_H3_run_required_now':False,'H3_rerun_necessity':'not established; first obtain missing exports from this existing Job','unfinished_acceptance_items':16,'new_run_baseline_if_H3_accepted':15,'conditional_sensitivity_extension_rework':'not activated'},'scope':'Available frozen numerical checks only; no H3_COUPLED_NUMERIC_PASS until original seven-file evaluator can run with actual Plus. No fuel/strategy effectiveness claim.'}
(OUT/'PARTIAL_RESULT.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
(OUT/'INPUT_MANIFEST.json').write_text(json.dumps({'received':manifest,'same_Job':'User submission plus exact native axes; independent Job identity unverified','missing_terminal_reconstruction':'NOT PERFORMED'},ensure_ascii=False,indent=2)+'\n')
(OUT/'FROZEN_EXPRESSIONS_APPLIED.json').write_text(json.dumps(expressions,ensure_ascii=False,indent=2)+'\n')
pd.DataFrame({'time_s':t,'SOC_pct':soc,'actual_speed_kmh':v['Actual Velocity'],'target_speed_kmh':v['Desired Velocity'],'battery_discharge_kW':pb,'motor_aux_DC_kW':load,'generator_monitor_kW':pg_monitor,'monitor_based_DC_balance_kW':monitor_balance,'H2_SOC_pct':baseline.SOC_observed_pct,'H2_battery_discharge_kW':baseline.battery_discharge_kW,'wheel_input_FL_FR_kW':wheel_in,'wheel_to_vehicle_FL_FR_kW':wheel_to_vehicle,'wheel_storage_FL_FR_kW':wheel_storage}).to_csv(OUT/'ALIGNED_MONITOR_DIAGNOSTIC_TRACE.csv',index=False,float_format='%.12g')
print(json.dumps({k:result[k] for k in ['status','available_checks_passed','available_checks_total','pending_count','SOC_start_end_pct','SOC_end_difference_from_H2_pp','energy_kWh']},ensure_ascii=False,indent=2))
print(json.dumps(diag,ensure_ascii=False,indent=2))
