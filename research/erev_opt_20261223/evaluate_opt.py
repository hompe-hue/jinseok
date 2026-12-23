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

def mission_reference(t,V,G,T=720):
 q=json.loads((ROOT/'REFERENCE_ONLY.json').read_text());a,b,c=q['roadload_N_coeff_at_kmh'];m=q['source_mass_fields_kg']['curb_plus_absolute_load'];g=q['g_m_s2']
 v=np.interp(t,[0,50,T],[0,V,V]);x=np.r_[0,np.cumsum((v[1:]+v[:-1])/7.2*np.diff(t))];acc=np.where(t<50,V/3.6/50,0.)
 F=a+b*v+c*v*v+m*g*np.sin(np.arctan(np.where(x>2000,G/100,0.)))+m*acc
 return pd.DataFrame({'time_s':t,'goal_wheel_to_vehicle_kW':F*v/3600})
def rule_check(strategy,g,soc_latch,req,clock):
 if strategy in('S0','S2','O'):return bool(np.array_equal(req,soc_latch))
 p=g['Power Request'].to_numpy();ok=np.array_equal(g['SOC Request'],soc_latch) and np.array_equal(req,np.where((soc_latch>=.5)|(p>=.5),1.,0.))
 if strategy=='S1':
  w=g['Prelimit Wheel Request W'].to_numpy();i=clock>0;return bool(ok and (p[i&(w>35000)]==1).all() and not ((np.diff(p)>0)&(w[1:]<=35000)).any() and not ((np.diff(p)<0)&(w[1:]>=30000)).any())
 m=g['S3 Margin W'].to_numpy();i=clock>0;est=g['S3 Source Estimate W'].to_numpy();act=g['Generated W'].to_numpy()
 return bool(ok and np.array_equal(p[i],(m[i]>0).astype(float)) and np.max(abs(est-act))<=500)
def evaluate(exports,strategy,out,V=120.,G=4.,limit='M0',on=None,off=None,T=720,cap=26.,parallel=3):
 definition=json.loads((ROOT/'TEST_DEFINITION.json').read_text());on,off=(on,off) if strategy=='O' else {'S0':(6,8),'S1':(6,8),'S3':(6,8),'S2':(15,18),'S4':(15,18)}[strategy]
 spec=[('BMS','BMS Monitor'),('Vehicle','Vehicle Monitor'),('RangeExtender','Range Extender Monitor'),('Wheel_FL','Wheel FL'),('Wheel_FR','Wheel FR'),('Generator','Generator Monitor'),('FMU_Plus','Electrical FMU 1')]
 data=[read(exports/(name+'.csv'),label) for name,label in spec];b,v,r,fl,fr,g,p=[x[0] for x in data];t=b.Time.to_numpy();dt=np.diff(t);main=(t>=120)&(t<=T)
 assert len(t)==T*100+1 and abs(t[0])<=1e-9 and abs(t[-1]-T)<=1e-8
 assert np.all(dt>0) and dt.max()<=.01000001 and all(np.array_equal(t,x[0].Time) for x in data)
 for i,key,unit in [(0,'SoC','%'),(0,'Power','kW'),(0,'Current','A'),(0,'Voltage','V'),(0,'Motor DC Actual','kW'),(0,'Consumer Power Total','kW'),(0,'Discharge Available','kW'),(0,'Motor Speed','rad/s'),(0,'Motor Torque Actual','N.m'),(0,'Motor Torque Max','N.m'),(0,'Drive Load In','%'),(0,'Drive Load Out','%'),(0,'Motor Current Limit','A'),(1,'Actual Velocity','km/h'),(1,'Desired Velocity','km/h'),(1,'Distance','km'),(5,'EMS SOC Actual','%'),(5,'Generated W','W'),(5,'Load W','W'),(6,'Plus/Power','W'),(6,'Plus/Current','A'),(6,'Plus/Potential','V'),(6,'Plus/Energy','J')]:assert data[i][1][key].strip()==unit,(key,unit)
 soc=b.SoC.to_numpy();used=g['EMS SOC Actual'].to_numpy();req=g['Request ON'].to_numpy();clock=g['Request Clock Actual s'].to_numpy();expected=np.zeros(len(t))
 for i in range(len(t)):
  prev=expected[i-1] if i else 0.
  expected[i]=0. if clock[i]<=0 else (1. if used[i]<=on else (0. if used[i]>=off else prev))
 pg=-p['Plus/Power'].to_numpy()/1000;pb=-b.Power.to_numpy();demand=(b['Motor DC Actual']+b['Consumer Power Total']).to_numpy();residual=pb+pg-demand;voltage=b.Voltage.to_numpy()
 settings=json.loads((ROOT/'REFERENCE_ONLY.json').read_text());mass=settings['source_mass_fields_kg']['curb_plus_absolute_load'];grade=b['Road Gradient Actual'].to_numpy();force=mass*settings['g_m_s2']*np.sin(np.arctan(grade/100))
 scale={'m':1.,'km':1000.}.get(data[0][1]['Road Altitude Source'].strip());assert scale is not None
 wheel=-((fl['Mechanical/Static power']+fr['Mechanical/Static power']).to_numpy())/1000
 wheel_in=(fl['Mechanical/Dynamic power']+fr['Mechanical/Dynamic power']).to_numpy()/1000;wheel_store=(fl['Mechanical/Kinetic power']+fr['Mechanical/Kinetic power']).to_numpy()/1000
 reference=mission_reference(t,V,G,T)
 wheel_shortfall=np.maximum(0,reference.goal_wheel_to_vehicle_kW.to_numpy()-wheel)
 pack=json.loads((ROOT/'PACK_INPUTS.json').read_text());u=pack['curves']['IdleVoltage'];rr=pack['curves']['OhmicResistanceDischarge'];rr['value']=[x*3/parallel for x in rr['value']];pack['pack_capacity_Ah']*=parallel/3;ocv=np.interp(soc,u['soc_percent'],u['value']);res=np.interp(soc,rr['soc_percent'],rr['value']);volterr=voltage-(ocv+b.Current.to_numpy()*res)
 eb=float(np.trapezoid(pb,t)/3600);eg=float(np.trapezoid(pg,t)/3600);eloss=float(np.trapezoid(b.Current.to_numpy()**2*res/1000,t)/3600)
 eocv=float(quad(lambda x:np.interp(x,u['soc_percent'],u['value'])*pack['pack_capacity_Ah']/100000,soc[-1],soc[0],points=[x for x in u['soc_percent'] if soc[-1]<x<soc[0]],epsabs=1e-8)[0])
 current_expected=np.maximum(0,np.minimum(530,np.maximum(0,b['Discharge Available'].to_numpy()*1000/np.maximum(1,voltage)))-p['Plus/Current'].to_numpy()-b['Consumer Power Total'].to_numpy()*1000/np.maximum(1,voltage))
 checks={'native_full720s_10ms_aligned':True,'initial_SOC16':abs(soc[0]-16)<=1e-5,'target_profile':np.max(abs(v['Desired Velocity']-np.interp(t,[0,50,T],[0,V,V])))<=1e-6,'native_RE_OFF':bool((r[STOPPED]==0).all().all()),'SOC_model_domain0to100':soc.min()>=0 and soc.max()<=100,
 'SOC_input_matches_BMS_after_initialization':np.max(abs(used[t>=.02]-soc[t>=.02]))<=definition['SOC_input_sync_tolerance_pp'],
 'request_rule_from_observed_signals':rule_check(strategy,g,expected,req,clock),'start_counter_nonnegative_monotonic':g['Start Count'].min()>=0 and np.all(np.diff(g['Start Count'])>=0),
 'DC_balance_max0p1kW':np.max(abs(residual))<=.1,'Plus_VI_consistency':np.max(abs(p['Plus/Power']-p['Plus/Current']*p['Plus/Potential']))<=.1,'same_bus_voltage':np.max(abs(p['Plus/Potential']-voltage))<=.1,'source_load_input':np.max(abs(g['Load W']/1000-demand))<=.1,'source_cap26p1kW':pg.max()<=cap+.1 and pg.min()>=-.05,
 'current_accounting_in_motor_limit_main':np.max(abs(b['Motor Current Limit'].to_numpy()[main]-current_expected[main]))<=.5,
 'grade_source_and_apply4pct_main':np.max(abs(grade[main]-G))<=.01 and np.max(abs(b['Road Inclination Source'].to_numpy()[main]-G))<=.01,
 'road_altitude_same4pct_past20km':np.max(abs(b['Road Altitude Source'].to_numpy()*scale-G/100*np.maximum(0,v.Distance.to_numpy()*1000-2000)))<=.1,
 'grade_force_main':np.mean(abs(abs(b['Inclination Resistance Force'].to_numpy()[main])-abs(force[main]))<=np.maximum(1,.01*abs(force[main])))>=.95,
 'wheel_storage_boundary':np.max(abs(wheel_in-wheel-wheel_store))<=1e-8,'OCV_R_voltage_residual0p5V':np.max(abs(volterr))<=.5,'OCV_energy_closure0p02kWh':abs(eb+eloss-eocv)<=.02}
 _T=json.loads((ROOT/'tables.json').read_text())[limit];checks['discharge_table_as_issued']=bool(np.max(abs(b['Discharge Available'].to_numpy()[2:]-np.interp(soc[2:],_T['soc'],_T['kW'])))<=.2)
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
 for name,a,z in [('approach',0,120),('sustained',120,T),('whole',0,T)]:
  m=(t>=a)&(t<=z);phase_energy[name]={'battery_terminal_kWh':float(np.trapezoid(pb[m],t[m])/3600),'generator_terminal_kWh':float(np.trapezoid(pg[m],t[m])/3600),'load_terminal_kWh':float(np.trapezoid(demand[m],t[m])/3600)}
 base_goal=bool(outcome['SOC_reserve5_satisfied_entire_main'] and speed_event is None and wheel_event is None)
 aggregate_goal=False if not base_goal else (bool(dc_event is None) if outcome['qualified_DC_main_coverage_fraction']>=.95 else None)
 result={'status':'VALID_RESEARCH_CASE' if all(checks.values()) else 'CASE_INTEGRITY_REVIEW_REQUIRED','strategy':strategy,'integrity_checks':{k:bool(v) for k,v in checks.items()},'mission_outcome':outcome,'mission_goal_all_satisfied':aggregate_goal,'observed_reserve_speed_wheel_goal_satisfied':base_goal,'aggregate_unknown_rule':'null if the observed base goals pass but DC qualification coverage is below95%; unknown is not success','initial_end_SOC_pct':[float(soc[0]),float(soc[-1])],'starts':float(g['Start Count'].max()),'phase_energy':phase_energy,'OCV_draw_kWh':eocv,'I2R_kWh':eloss,'closure_kWh':eb+eloss-eocv,'maximum_DC_residual_kW':float(abs(residual).max()),'fuel':'NOT_EVALUATED; native RE fuel0 is not zero virtual-source fuel','terminal_SOC_comparison_rule':'If pair difference exceeds0.1pp, report OCV storage difference; do not compare fuel as equal terminal resource','forecast_scope':'Separate offline predictions; no post-fit correction of actual traces','provenance':'Current Job Log/saved project hash review separate from numeric case integrity','count_rule':'A valid complete case counts toward15 even if its mission reserve goal fails; invalid data/controller integrity does not count','input_sha256':{name:hashlib.sha256((exports/(name+'.csv')).read_bytes()).hexdigest() for name,_ in spec}}
 out.mkdir(parents=True,exist_ok=True);(out/'RESULT.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
 pd.DataFrame({'time_s':t,'SOC_pct':soc,'SOC_controller_input_pct':used,'request_ON':req,'generation_kW':pg,'battery_discharge_kW':pb,'load_kW':demand,'DC_residual_kW':residual,'wheel_actual_kW':wheel,'wheel_goal_reference_kW':reference.goal_wheel_to_vehicle_kW,'wheel_shortfall_kW':wheel_shortfall,'actual_speed_kmh':v['Actual Velocity'],'qualified_requested_DC_kW':np.where(qualified,requested,np.nan)}).to_csv(out/'ALIGNED_TRACE.csv',index=False)
 print(result['status'],result['mission_outcome']);return result
