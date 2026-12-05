"""Frozen H3 gate: native seven-CSV exports, no time shift or smoothing."""
from pathlib import Path
import argparse,json,hashlib
import numpy as np,pandas as pd
from scipy.integrate import quad
from evaluate_h1 import read,STOPPED

ROOT=Path(__file__).resolve().parent
def reference_power(t):
 return np.where(t<535,np.clip(20*(t-100.5),0,26),np.maximum(0,26-50*(t-535)))
def source_gates(t,pg):
 steady=(t>=103)&(t<=534)
 return {'source26kW_steady':bool(np.max(abs(pg[steady]-26))<=.1),
 'source_profile_unshifted_RMSE_under0p1kW':bool(np.sqrt(np.mean((pg-reference_power(t))**2))<=.1),
 'source_OFF_before100_and_after536':bool(np.max(abs(pg[(t<100)|(t>=536)]))<=.05)}
def evaluate(exports,out):
 definition=json.loads((ROOT/'TEST_DEFINITION.json').read_text())
 names=[('BMS','BMS Monitor'),('Vehicle','Vehicle Monitor'),('RangeExtender','Range Extender Monitor'),('Wheel_FL','Wheel FL'),('Wheel_FR','Wheel FR'),('Generator','Generator Monitor'),('FMU_Plus','Electrical FMU 1')]
 data=[read(exports/(name+'.csv'),label) for name,label in names]
 b,v,r,fl,fr,g,p=[d[0] for d in data];t=b.Time.to_numpy();dt=np.diff(t)
 assert len(t)==definition['expected_rows'],'Requires complete native0..540s10ms export'
 assert np.all(dt>0) and dt.max()<=.01000001 and abs(t[0])<=1e-9 and abs(t[-1]-540)<=1e-8
 assert all(np.array_equal(t,x[0].Time) for x in data),'All seven files must have the identical native time axis'
 for i,name,unit in [(0,'Power','kW'),(0,'Current','A'),(0,'Voltage','V'),(0,'SoC','%'),(0,'Motor DC Actual','kW'),(0,'Consumer Power Total','kW'),(0,'Charge Available','kW'),(0,'Discharge Available','kW'),(0,'Motor Current Limit','A'),(0,'Road Gradient Actual','%'),(0,'Road Inclination Source','%'),(0,'Inclination Resistance Force','N'),(1,'Actual Velocity','km/h'),(1,'Distance','km'),(5,'Generated W','W'),(5,'Terminal Power W','W'),(5,'Terminal Current A','A'),(5,'Generated Energy J','J'),(5,'Load W','W'),(5,'Charge Available W','W'),(6,'Plus/Power','W'),(6,'Plus/Current','A'),(6,'Plus/Potential','V')]:assert data[i][1][name].strip()==unit,(name,unit)
 pg=-p['Plus/Power'].to_numpy()/1000;pb=-b.Power.to_numpy();load=(b['Motor DC Actual']+b['Consumer Power Total']).to_numpy();voltage=b.Voltage.to_numpy()
 residual=pb+pg-load;steady=(t>=103)&(t<=534);before=t<100
 expected_request=((t>=100)&(t<535)).astype(float)
 pack=json.loads((ROOT/'PACK_INPUTS.json').read_text());soc=b.SoC.to_numpy();u=pack['curves']['IdleVoltage'];rr=pack['curves']['OhmicResistanceDischarge']
 ocv=np.interp(soc,u['soc_percent'],u['value']);res=np.interp(soc,rr['soc_percent'],rr['value']);volt_err=voltage-(ocv+b.Current.to_numpy()*res)
 energy_terminal=float(np.trapezoid(pb,t)/3600);energy_loss=float(np.trapezoid(b.Current.to_numpy()**2*res/1000,t)/3600)
 energy_ocv=quad(lambda s:np.interp(s,u['soc_percent'],u['value'])*pack['pack_capacity_Ah']/100000,soc[-1],soc[0],points=[s for s in u['soc_percent'] if soc[-1]<s<soc[0]],epsabs=1e-8)[0]
 charge_expected=np.minimum(abs(b['Charge Available'].to_numpy())*1000,160*voltage)
 current_limit_expected=np.maximum(0,np.minimum(530,np.maximum(0,b['Discharge Available'].to_numpy()*1000/np.maximum(1,voltage)))-p['Plus/Current'].to_numpy()-b['Consumer Power Total'].to_numpy()*1000/np.maximum(1,voltage))
 wheel_in=(fl['Mechanical/Dynamic power']+fr['Mechanical/Dynamic power']).to_numpy()/1000
 wheel_to_vehicle=-(fl['Mechanical/Static power']+fr['Mechanical/Static power']).to_numpy()/1000
 wheel_storage=(fl['Mechanical/Kinetic power']+fr['Mechanical/Kinetic power']).to_numpy()/1000
 ref=json.loads((ROOT/'REFERENCE_ONLY.json').read_text());mass=ref['source_mass_fields_kg']['curb_plus_absolute_load']
 expected_force=mass*ref['g_m_s2']*np.sin(np.arctan(b['Road Gradient Actual'].to_numpy()/100))
 scale={'m':1.,'km':1000.}.get(data[0][1]['Road Altitude Source'].strip());assert scale is not None
 checks={'complete_native_aligned_time_axes':True,'initial_SOC16':abs(soc[0]-16)<=1e-5,
 'native_range_extender_stays_OFF':bool((r[STOPPED]==0).all().all()),
 'target_profile_H2':np.max(abs(v['Desired Velocity']-np.interp(t,[0,50,540],[0,120,120])))<=1e-6,
 'clock_request100_to535':np.max(abs(g['Request ON']-expected_request))<=1e-8,
 'one_start_only':abs(g['Start Count'].max()-1)<=1e-8,
 'no_unrequested_protection_after_initialization':np.max(abs(g['Protection Active'][t>=.02]))<=1e-8,
 'DC_bus_max_abs_under0p1kW':np.max(abs(residual))<=.1,
 'FMU_plus_VI_power':np.max(abs(p['Plus/Power']-p['Plus/Potential']*p['Plus/Current']))<=.1,
 'same_bus_voltage':np.max(abs(p['Plus/Potential']-voltage))<=.1,
 'generator_load_uses_motor_plus_aux':np.max(abs(g['Load W']/1000-load))<=.1,
 'charge_acceptance_steady_160A_and_saved_BMS_cap':np.max(abs(g['Charge Available W'].to_numpy()[steady]-charge_expected[steady]))<=100,
 'generator_current_in_motor_limit_steady':np.max(abs(b['Motor Current Limit'].to_numpy()[steady]-current_limit_expected[steady]))<=.5,
 'monitor_to_terminal_steady':np.max(abs(g['Generated W'].to_numpy()[steady]/1000-pg[steady]))<=.1,
 'monitor_terminal_sign_steady':np.max(abs(g['Terminal Power W'].to_numpy()[steady]/1000+pg[steady]))<=.1,
 'generator_energy_integral_under1Wh':abs((g['Generated Energy J'].iloc[-1]-g['Generated Energy J'].iloc[0])/3600000-np.trapezoid(pg,t)/3600)<=.001,
 'steady_speed_within1kmh':np.max(abs(v['Actual Velocity'].to_numpy()[steady]-120))<=1,
 'grade_source_and_apply4pct':np.max(abs(b['Road Gradient Actual'].to_numpy()[steady]-4))<=.01 and np.max(abs(b['Road Inclination Source'].to_numpy()[steady]-4))<=.01,
 'grade_force_magnitude':np.mean(abs(abs(b['Inclination Resistance Force'].to_numpy()[steady])-abs(expected_force[steady]))<=np.maximum(1,.01*abs(expected_force[steady])))>=.95,
 'altitude_path':np.max(abs(b['Road Altitude Source'].to_numpy()*scale-.04*np.maximum(0,v.Distance.to_numpy()*1000-2000)))<=.1,
 'wheel_storage_boundary':np.max(abs(wheel_in-wheel_to_vehicle-wheel_storage))<=1e-8,
 'saved_OCV_R_voltage_residual':np.max(abs(volt_err))<=.5,
 'OCV_terminal_I2R_energy_closure':abs(energy_terminal+energy_loss-energy_ocv)<=.02}
 checks.update(source_gates(t,pg))
 for name,w,units in [('FL',fl,data[3][1]),('FR',fr,data[4][1])]:
  for key,unit in [('Dynamic power','W'),('Static power','W'),('Kinetic power','W'),('Dynamic torque','N.m'),('Speed','1/min')]:assert units['Mechanical/'+key].strip()==unit
  checks[name+'_Tomega']=np.max(abs(w['Mechanical/Dynamic torque']*w['Mechanical/Speed']*np.pi/30-w['Mechanical/Dynamic power']))<=1e-5
 baseline=pd.read_csv(ROOT/'H2_BASELINE_TRACE.csv');assert np.array_equal(t,baseline.time_s)
 checks['preON_reproduces_H2_load']=np.max(abs(load[before]-baseline.observed_total_DC_kW.to_numpy()[before]))<=.2
 checks['steady_load_kept_from_H2']=abs(np.mean(load[steady])-baseline.observed_total_DC_kW.to_numpy()[steady].mean())<=.5
 result={'status':'H3_COUPLED_NUMERIC_PASS' if all(checks.values()) else 'H3_REVIEW_REQUIRED','checks':{k:bool(v) for k,v in checks.items()},'samples':len(t),'maximum_DC_bus_residual_kW':float(np.max(abs(residual))),'source_profile_RMSE_kW':float(np.sqrt(np.mean((pg-reference_power(t))**2))),'SOC_start_end_pct':[float(soc[0]),float(soc[-1])],'steady_generation_mean_kW':float(pg[steady].mean()),'steady_generation_sample_SD_kW':float(pg[steady].std(ddof=1)),'steady_battery_discharge_mean_kW':float(pb[steady].mean()),'steady_load_mean_kW':float(load[steady].mean()),'energy_kWh':{'battery_terminal':energy_terminal,'I2R':energy_loss,'OCV_draw':energy_ocv,'closure':energy_terminal+energy_loss-energy_ocv,'generator_terminal':float(np.trapezoid(pg,t)/3600)},'run_provenance':'CSV numerical checks only; inspect current Job Log and executed saved PROJ/EFM separately. Do not borrow old066 log.','fuel_scope':'No full fuel comparison: warm map domain and uncovered transient/low-load energy must be reported separately.','counts':'If accepted: H3 additional1 complete; core S0-S4 still0/15 and15 remaining. CSV count and offline replay do not add Jobs.','input_sha256':{name:hashlib.sha256((exports/(name+'.csv')).read_bytes()).hexdigest() for name,_ in names}}
 out.mkdir(parents=True,exist_ok=True);(out/'RESULT.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
 pd.DataFrame({'time_s':t,'generation_kW':pg,'battery_discharge_kW':pb,'load_kW':load,'DC_bus_residual_kW':residual,'SOC_pct':soc,'actual_speed_kmh':v['Actual Velocity']}).to_csv(out/'ALIGNED_TRACE.csv',index=False)
 print(result['status']);return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('exports',type=Path);p.add_argument('out',type=Path);a=p.parse_args();r=evaluate(a.exports,a.out);raise SystemExit(0 if all(r['checks'].values()) else 1)
