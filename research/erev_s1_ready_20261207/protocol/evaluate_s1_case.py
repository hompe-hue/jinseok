"""Case validity is separate from mission success: an observed reserve failure is data."""
from pathlib import Path
import argparse,json,hashlib
import numpy as np,pandas as pd
from scipy.integrate import quad
from scipy.interpolate import RegularGridInterpolator
from evaluate_h1 import read,STOPPED
ROOT=Path(__file__).resolve().parent
def event(t,mask,duration):
 e=np.diff(np.r_[False,mask,False].astype(int));starts=np.flatnonzero(e==1);ends=np.flatnonzero(e==-1)-1
 for i,j in zip(starts,ends):
  if t[j]-t[i]>=duration-1e-9:return {'first_time_s':float(t[i]),'confirmed_last_s':float(t[j]),'duration_s':float(t[j]-t[i])}
 return None
def crossing(t,x,value):
 ids=np.flatnonzero(x<=value)
 if not len(ids):return None
 i=int(ids[0])
 return float(t[0]) if i==0 else float(t[i-1]+(t[i]-t[i-1])*(x[i-1]-value)/(x[i-1]-x[i]))
def evaluate(exports,strategy,out):
 definition=json.loads((ROOT/'TEST_DEFINITION.json').read_text());on,off=definition['strategies'][strategy]
 spec=[('BMS','BMS Monitor'),('Vehicle','Vehicle Monitor'),('RangeExtender','Range Extender Monitor'),('Wheel_FL','Wheel FL'),('Wheel_FR','Wheel FR'),('Generator','Generator Monitor'),('FMU_Plus','Electrical FMU 1')]
 data=[read(exports/(name+'.csv'),label) for name,label in spec];b,v,r,fl,fr,g,p=[x[0] for x in data];t=b.Time.to_numpy();dt=np.diff(t);main=(t>=120)&(t<=720)
 assert len(t)==72001 and abs(t[0])<=1e-9 and abs(t[-1]-720)<=1e-8
 assert np.all(dt>0) and dt.max()<=.01000001 and all(np.array_equal(t,x[0].Time) for x in data)
 for i,key,unit in [(0,'SoC','%'),(0,'Power','kW'),(0,'Current','A'),(0,'Voltage','V'),(0,'Motor DC Actual','kW'),(0,'Consumer Power Total','kW'),(0,'Discharge Available','kW'),(0,'Motor Speed','rad/s'),(0,'Motor Torque Actual','N.m'),(0,'Motor Torque Max','N.m'),(0,'Drive Load In','%'),(0,'Drive Load Out','%'),(0,'Motor Current Limit','A'),(1,'Actual Velocity','km/h'),(1,'Desired Velocity','km/h'),(1,'Distance','km'),(5,'EMS SOC Actual','%'),(5,'Generated W','W'),(5,'Load W','W'),(6,'Plus/Power','W'),(6,'Plus/Current','A'),(6,'Plus/Potential','V'),(6,'Plus/Energy','J')]:assert data[i][1][key].strip()==unit,(key,unit)
 soc=b.SoC.to_numpy();used=g['EMS SOC Actual'].to_numpy();req=g['Request ON'].to_numpy();clock=g['Request Clock Actual s'].to_numpy();expected=np.zeros(len(t))
 for i in range(len(t)):
  prev=expected[i-1] if i else 0.
  expected[i]=0. if clock[i]<=0 else (1. if used[i]<=on else (0. if used[i]>=off else prev))
 expected_soc=expected.copy()
 expected=np.where((expected_soc>=.5)|(g['Power Request'].to_numpy()>=.5),1.,0.)
 pg=-p['Plus/Power'].to_numpy()/1000;pb=-b.Power.to_numpy();demand=(b['Motor DC Actual']+b['Consumer Power Total']).to_numpy();residual=pb+pg-demand;voltage=b.Voltage.to_numpy()
 settings=json.loads((ROOT/'REFERENCE_ONLY.json').read_text());mass=settings['source_mass_fields_kg']['curb_plus_absolute_load'];grade=b['Road Gradient Actual'].to_numpy();force=mass*settings['g_m_s2']*np.sin(np.arctan(grade/100))
 scale={'m':1.,'km':1000.}.get(data[0][1]['Road Altitude Source'].strip());assert scale is not None
 wheel=-((fl['Mechanical/Static power']+fr['Mechanical/Static power']).to_numpy())/1000
 wheel_in=(fl['Mechanical/Dynamic power']+fr['Mechanical/Dynamic power']).to_numpy()/1000;wheel_store=(fl['Mechanical/Kinetic power']+fr['Mechanical/Kinetic power']).to_numpy()/1000
 reference=pd.read_csv(ROOT/'MISSION_REFERENCE.csv');assert np.array_equal(t,reference.time_s)
 wheel_shortfall=np.maximum(0,reference.goal_wheel_to_vehicle_kW.to_numpy()-wheel)
 pack=json.loads((ROOT/'PACK_INPUTS.json').read_text());u=pack['curves']['IdleVoltage'];rr=pack['curves']['OhmicResistanceDischarge'];ocv=np.interp(soc,u['soc_percent'],u['value']);res=np.interp(soc,rr['soc_percent'],rr['value']);volterr=voltage-(ocv+b.Current.to_numpy()*res)
 eb=float(np.trapezoid(pb,t)/3600);eg=float(np.trapezoid(pg,t)/3600);eloss=float(np.trapezoid(b.Current.to_numpy()**2*res/1000,t)/3600)
 eocv=float(quad(lambda x:np.interp(x,u['soc_percent'],u['value'])*pack['pack_capacity_Ah']/100000,soc[-1],soc[0],points=[x for x in u['soc_percent'] if soc[-1]<x<soc[0]],epsabs=1e-8)[0])
 current_expected=np.maximum(0,np.minimum(530,np.maximum(0,b['Discharge Available'].to_numpy()*1000/np.maximum(1,voltage)))-p['Plus/Current'].to_numpy()-b['Consumer Power Total'].to_numpy()*1000/np.maximum(1,voltage))
 checks={'native_full720s_10ms_aligned':True,'initial_SOC16':abs(soc[0]-16)<=1e-5,'target_profile':np.max(abs(v['Desired Velocity']-np.interp(t,[0,50,720],[0,120,120])))<=1e-6,'native_RE_OFF':bool((r[STOPPED]==0).all().all()),'SOC_model_domain0to100':soc.min()>=0 and soc.max()<=100,
 'SOC_input_matches_BMS_after_initialization':np.max(abs(used[t>=.02]-soc[t>=.02]))<=definition['SOC_input_sync_tolerance_pp'],
 'S1_SOC_OR_validated_power_request':np.array_equal(req,expected),'start_counter_nonnegative_monotonic':g['Start Count'].min()>=0 and np.all(np.diff(g['Start Count'])>=0),
 'DC_balance_max0p1kW':np.max(abs(residual))<=.1,'Plus_VI_consistency':np.max(abs(p['Plus/Power']-p['Plus/Current']*p['Plus/Potential']))<=.1,'same_bus_voltage':np.max(abs(p['Plus/Potential']-voltage))<=.1,'source_load_input':np.max(abs(g['Load W']/1000-demand))<=.1,'source_cap26p1kW':pg.max()<=26.1 and pg.min()>=-.05,
 'current_accounting_in_motor_limit_main':np.max(abs(b['Motor Current Limit'].to_numpy()[main]-current_expected[main]))<=.5,
 'grade_source_and_apply4pct_main':np.max(abs(grade[main]-4))<=.01 and np.max(abs(b['Road Inclination Source'].to_numpy()[main]-4))<=.01,
 'road_altitude_same4pct_past20km':np.max(abs(b['Road Altitude Source'].to_numpy()*scale-.04*np.maximum(0,v.Distance.to_numpy()*1000-2000)))<=.1,
 'grade_force_main':np.mean(abs(abs(b['Inclination Resistance Force'].to_numpy()[main])-abs(force[main]))<=np.maximum(1,.01*abs(force[main])))>=.95,
 'wheel_storage_boundary':np.max(abs(wheel_in-wheel-wheel_store))<=1e-8,'OCV_R_voltage_residual0p5V':np.max(abs(volterr))<=.5,'OCV_energy_closure0p02kWh':abs(eb+eloss-eocv)<=.02}
 # S1 observer checks are additional, frozen before its actual case.
 for name,unit in [('SOC Request','-'),('Power Request','-'),('S1 Low Since s','s'),('Prelimit Wheel Request W','W'),('EMS Long Acceleration','m/s^2'),('EMS Drive Load','%'),('EMS Motor Torque Max','N.m'),('EMS Motor Speed','rad/s')]:
  got=data[5][1][name].strip()
  assert got==unit or (name=='EMS Long Acceleration' and got in ['m/s2','m/s²']),(name,got,unit)
 pw=g['Prelimit Wheel Request W'].to_numpy();pl=g['Power Request'].to_numpy();since=g['S1 Low Since s'].to_numpy();release_tol=definition['S1_power_request']['observer_release_time_tolerance_s']
 power_checks=[]
 for i in range(len(t)):
  prev=pl[i-1] if i else 0.
  if clock[i]<=0:ok=pl[i]==0 and since[i]==-1
  elif pw[i]>35000:ok=pl[i]==1 and since[i]==-1
  elif pw[i]>=30000:ok=pl[i]==prev and since[i]==-1
  elif prev==1:
   if pl[i]==1:ok=since[i]>=0 and -1e-9<=clock[i]-since[i]<1+release_tol
   else:ok=pl[i]==0 and since[i-1]>=0 and 1-release_tol<=clock[i]-since[i-1]<=1+release_tol
  else:ok=pl[i]==0
  power_checks.append(ok)
 checks['S1_power_latch_OFF1s_with_native_sampling_tolerance']=bool(all(power_checks))
 checks['S1_SOC_latch_separate_from_power']=bool(np.array_equal(g['SOC Request'],expected_soc))
 checks['S1_power_latch_binary']=bool(np.isin(pl,[0,1]).all())
 m=t>=.02
 for observed,reference_key in [('EMS Drive Load','Drive Load In'),('EMS Motor Torque Max','Motor Torque Max'),('EMS Motor Speed','Motor Speed')]:
  z=b[reference_key].to_numpy();low=np.minimum.reduce([z,np.r_[z[0],z[:-1]],np.r_[z[1:],z[-1]]]);high=np.maximum.reduce([z,np.r_[z[0],z[:-1]],np.r_[z[1:],z[-1]]]);x=g[observed].to_numpy()
  checks['S1_source_alignment_'+observed]=bool(((x[m]>=low[m]-1e-6)&(x[m]<=high[m]+1e-6)).all())
 reconstructed=np.maximum(0,np.maximum(0,g['EMS Drive Load'].to_numpy())*.01*abs(g['EMS Motor Torque Max'].to_numpy())*abs(g['EMS Motor Speed'].to_numpy())-(.041748+3.5/7.05**2)*abs(g['EMS Motor Speed'].to_numpy())*g['EMS Long Acceleration'].to_numpy()*7.05/.323)
 checks['S1_observed_wheel_request_formula_W']=bool(np.max(abs(pw-reconstructed))<=1e-5)
 unconstrained=(t>.1)&(b['Drive Load In'].to_numpy()>0)&(abs(b['Drive Load In']-b['Drive Load Out']).to_numpy()<1e-8)
 mapping_err=abs(pw[unconstrained]/1000-wheel[unconstrained]);assert unconstrained.any()
 checks['S1_wheel_boundary_matches_unlimited_physics_max']=bool(mapping_err.max()<=definition['S1_power_request']['mapping_validation_max_kW'])
 checks['S1_wheel_boundary_matches_unlimited_physics_p99']=bool(np.quantile(mapping_err,.99)<=definition['S1_power_request']['mapping_validation_p99_kW'])
 acceleration=g['EMS Long Acceleration'].to_numpy();speed=v['Actual Velocity'].to_numpy()/3.6
 integrated=np.r_[0,np.cumsum((acceleration[1:]+acceleration[:-1])*.5*np.diff(t))]
 checks['S1_live_acceleration_integral_matches_vehicle']=bool(np.max(abs(integrated-(speed-speed[0])))<=definition['S1_power_request']['accel_velocity_integral_max_m_s'])
 for label,w,units in [('FL',fl,data[3][1]),('FR',fr,data[4][1])]:
  for name,unit in [('Dynamic power','W'),('Static power','W'),('Kinetic power','W'),('Dynamic torque','N.m'),('Speed','1/min')]:assert units['Mechanical/'+name].strip()==unit
  checks[label+'_Tomega']=np.max(abs(w['Mechanical/Dynamic torque']*w['Mechanical/Speed']*np.pi/30-w['Mechanical/Dynamic power']))<=1e-5
 grid=pd.read_csv(ROOT/'EDU_Q1_LOSS_NODES.csv').pivot(index='rpm',columns='torque',values='loss_kW');loss=RegularGridInterpolator((grid.index,grid.columns),grid.values,bounds_error=False,fill_value=np.nan)
 omega=b['Motor Speed'].to_numpy();torque=b['Motor Torque Actual'].to_numpy();request_torque=b['Drive Load In'].to_numpy()/100*b['Motor Torque Max'].to_numpy();rpm=omega*30/np.pi
 actual_map=torque*omega/1000+loss(np.c_[rpm,torque]);requested=request_torque*omega/1000+loss(np.c_[rpm,request_torque])+b['Consumer Power Total'].to_numpy()
 qualified=(b['Drive Load In'].to_numpy()>1)&(omega>20)&(torque>0)&np.isfinite(requested)&(abs(b['Drive Load In']-b['Drive Load Out']).to_numpy()<=1e-8)&(abs(actual_map-b['Motor DC Actual'].to_numpy())<=.1)
 dc_margin=requested-b['Discharge Available'].to_numpy()-pg
 reserve_time=crossing(t,soc,5);speed_event=event(t,main&((v['Desired Velocity']-v['Actual Velocity']).to_numpy()>=2),1.)
 wheel_event=event(t,main&(wheel_shortfall>1),.1);dc_event=event(t,main&qualified&(dc_margin>1),.1)
 outcome={'SOC5_reference_time_s':reserve_time,'SOC5_reference_elapsed_from120_s':reserve_time-120 if reserve_time is not None else None,'SOC_reserve5_satisfied_entire_main':bool((soc[main]>=5).all()),'persistent_speed_failure_atleast2kmh_1s':speed_event,'goal_reference_wheel_shortfall_over1kW_0p1s':wheel_event,'qualified_DC_infeasibility_over1kW_0p1s':dc_event,'qualified_DC_main_coverage_fraction':float(qualified[main].mean()),'speed_event_scope':'None means no observed persistent event through720s, not infinite endurance','wheel_reference_scope':'Offline same-goal steady mission reference, not a live prelimit wheel signal; not provided to either controller','SOC5_scope':'Reserve criterion, not a forced model stop or proof of physical speed failure'}
 phase_energy={}
 for name,a,z in [('approach',0,120),('sustained',120,720),('whole',0,720)]:
  m=(t>=a)&(t<=z);phase_energy[name]={'battery_terminal_kWh':float(np.trapezoid(pb[m],t[m])/3600),'generator_terminal_kWh':float(np.trapezoid(pg[m],t[m])/3600),'load_terminal_kWh':float(np.trapezoid(demand[m],t[m])/3600)}
 base_goal=bool(outcome['SOC_reserve5_satisfied_entire_main'] and speed_event is None and wheel_event is None)
 aggregate_goal=False if not base_goal else (bool(dc_event is None) if outcome['qualified_DC_main_coverage_fraction']>=.95 else None)
 result={'status':'VALID_RESEARCH_CASE' if all(checks.values()) else 'CASE_INTEGRITY_REVIEW_REQUIRED','strategy':strategy,'integrity_checks':{k:bool(v) for k,v in checks.items()},'mission_outcome':outcome,'mission_goal_all_satisfied':aggregate_goal,'observed_reserve_speed_wheel_goal_satisfied':base_goal,'aggregate_unknown_rule':'null if the observed base goals pass but DC qualification coverage is below95%; unknown is not success','initial_end_SOC_pct':[float(soc[0]),float(soc[-1])],'starts':float(g['Start Count'].max()),'phase_energy':phase_energy,'OCV_draw_kWh':eocv,'I2R_kWh':eloss,'closure_kWh':eb+eloss-eocv,'maximum_DC_residual_kW':float(abs(residual).max()),'fuel':'NOT_EVALUATED; native RE fuel0 is not zero virtual-source fuel','terminal_SOC_comparison_rule':'If pair difference exceeds0.1pp, report OCV storage difference; do not compare fuel as equal terminal resource','S1_mapping_metrics':{'qualified_unlimited_rows':int(unconstrained.sum()),'max_error_kW':float(mapping_err.max()),'p99_error_kW':float(np.quantile(mapping_err,.99))},'forecast_scope':'Separate offline predictions; no post-fit correction of actual traces','provenance':'Current Job Log/saved project hash review separate from numeric case integrity','count_rule':'A valid complete case counts toward15 even if its mission reserve goal fails; invalid data/controller integrity does not count','input_sha256':{name:hashlib.sha256((exports/(name+'.csv')).read_bytes()).hexdigest() for name,_ in spec}}
 out.mkdir(parents=True,exist_ok=True);(out/'RESULT.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
 pd.DataFrame({'time_s':t,'SOC_pct':soc,'SOC_controller_input_pct':used,'request_ON':req,'generation_kW':pg,'battery_discharge_kW':pb,'load_kW':demand,'DC_residual_kW':residual,'wheel_actual_kW':wheel,'wheel_goal_reference_kW':reference.goal_wheel_to_vehicle_kW,'wheel_shortfall_kW':wheel_shortfall,'actual_speed_kmh':v['Actual Velocity'],'qualified_requested_DC_kW':np.where(qualified,requested,np.nan)}).to_csv(out/'ALIGNED_TRACE.csv',index=False)
 print(result['status'],result['mission_outcome']);return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('strategy',choices=['S1']);p.add_argument('exports',type=Path);p.add_argument('out',type=Path);a=p.parse_args();r=evaluate(a.exports,a.strategy,a.out);raise SystemExit(0 if r['status']=='VALID_RESEARCH_CASE' else 1)
