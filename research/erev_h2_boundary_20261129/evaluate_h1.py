"""Evaluate actual 120-second generator-OFF load screen using predeclared windows."""
import argparse,csv,json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.interpolate import RegularGridInterpolator

WINDOWS={'flat':(70.,80.),'grade4':(100.,120.)}
STOPPED=['Actual Engine Speed','Desired Engine Speed','Cumulated Fuel Consumption',
         'Fuel Massflow','Current','Load Signal Generator','Operating Mode','Power Generator','Power ICE']

def read(path,label):
 with path.open(encoding='utf-8-sig',newline='') as f:
  r=csv.reader(f);raw=next(r);units=next(r)
 assert raw[0]=='Time' and units[0]=='s'
 assert all(s.endswith(' ('+label+')') for s in raw[1:]),'Wrong component identity: '+path.name
 names=[s.removeprefix('In/').split(' (')[0] for s in raw]
 assert len(set(names))==len(names)==len(units)
 frame=pd.read_csv(path,header=0,skiprows=[1],names=names)
 assert np.isfinite(frame.to_numpy()).all()
 return frame,dict(zip(names,units))

def mean(t,x):return float(np.trapezoid(x,t)/(t[-1]-t[0]))

def evaluate(exports,out,reference):
 frames=[read(exports/(key+'.csv'),label) for key,label in
         [('BMS','BMS Monitor'),('Vehicle','Vehicle Monitor'),('RangeExtender','Range Extender Monitor'),('Wheel_FL','Wheel FL'),('Wheel_FR','Wheel FR')]]
 b,v,r,fl,fr=[x[0] for x in frames];t=b.Time.to_numpy()
 assert len(t)>1 and all(np.array_equal(t,x[0].Time) for x in frames)
 assert abs(t[0])<1e-9 and abs(t[-1]-120)<.00200001,'Requires the full actual 0-120 second H1 run'
 for i,name,unit in [(0,'Power','kW'),(0,'Motor DC Actual','kW'),(0,'Consumer Power Total','kW'),
                     (0,'Motor Speed','rad/s'),(0,'Motor Torque Actual','N.m'),(0,'Discharge Available','kW'),
                     (1,'Actual Velocity','km/h'),(1,'Desired Velocity','km/h'),(1,'Distance','km'),
                     (2,'Power Generator','kW')]:assert frames[i][1][name].strip()==unit
 for i in [3,4]:
  for name,unit in [('Dynamic power','W'),('Static power','W'),('Kinetic power','W'),('Dynamic torque','N.m'),('Speed','1/min')]:assert frames[i][1]['Mechanical/'+name].strip()==unit
 dt=np.diff(t);assert (dt>0).all()
 speed=v['Actual Velocity'].to_numpy();dist=v.Distance.to_numpy()*1000
 acc=np.gradient(speed/3.6,t)
 observed=b['Motor DC Actual']+b['Consumer Power Total']
 wheel_in=(fl['Mechanical/Dynamic power']+fr['Mechanical/Dynamic power'])/1000
 wheel_vehicle=-(fl['Mechanical/Static power']+fr['Mechanical/Static power'])/1000
 wheel_storage=(fl['Mechanical/Kinetic power']+fr['Mechanical/Kinetic power'])/1000
 shaft=b['Motor Torque Actual']*b['Motor Speed']/1000
 loss=pd.read_csv(Path(__file__).with_name('EDU_Q1_LOSS_NODES.csv')).pivot(index='rpm',columns='torque',values='loss_kW')
 lookup=RegularGridInterpolator((loss.index,loss.columns),loss.values,bounds_error=False,fill_value=np.nan)
 rpm=b['Motor Speed']*60/(2*np.pi);torque=b['Motor Torque Actual']
 request_torque=b['Drive Load In']/100*b['Motor Torque Max']
 map_motor=shaft+lookup(np.c_[rpm,torque])
 request_dc=request_torque*b['Motor Speed']/1000+lookup(np.c_[rpm,request_torque])+b['Consumer Power Total']
 verified=(b['Drive Load In']>1)&(b['Motor Speed']>20)&(torque>0)&np.isfinite(request_dc)&np.isfinite(map_motor)&((b['Drive Load In']-b['Drive Load Out']).abs()<=1e-8)&((map_motor-b['Motor DC Actual']).abs()<=.1)
 bus=(-b.Power-observed).abs()
 checks={'native_max_dt_2ms':bool(dt.max()<=.00200001),
         'generator_OFF_nine_channels':bool((r[STOPPED]==0).all().all()),
         'desired_speed_profile_matches':bool(abs(v['Desired Velocity']-np.interp(t,[0,50,120],[0,120,120])).max()<=1e-6),
         'DC_balance_under_0p1_kW':bool(bus.max()<=.1),
         'wheel_storage_boundary_under_1e-8_kW':bool(abs(wheel_in-wheel_vehicle-wheel_storage).max()<=1e-8)}
 for label,f in [('FL',fl),('FR',fr)]:
  err=f['Mechanical/Dynamic torque']*f['Mechanical/Speed']*np.pi/30-f['Mechanical/Dynamic power']
  checks[label+'_Tomega_under_1e-5_W']=bool(abs(err).max()<=1e-5)
 summaries={}
 for label,(start,end) in WINDOWS.items():
  mask=(t>=start-1e-9)&(t<=end+1e-9);tt=t[mask]
  assert len(tt)>=2,'Missing declared window '+label
  ss=speed[mask];dd=dist[mask];vv=verified[mask].to_numpy()
  q={'speed_within_1kmh_at_least_95pct':bool(np.mean(abs(ss-120)<=1)>=.95),
     'speed_temporal_sd_at_most_0p25_kmh':bool(np.std(ss,ddof=1)<=.25),
     'abs_mean_accel_at_most_0p02_m_s2':bool(abs(mean(tt,acc[mask]))<=.02),
     'prelimit_reconstruction_at_least_95pct':bool(np.mean(vv)>=.95),
     'correct_distance_region':bool((dd<2000-1e-3).all()) if label=='flat' else bool((dd>2000+1e-3).all())}
  channels={'speed_kmh':ss,'observed_total_DC_kW':observed[mask].to_numpy(),
            'battery_discharge_kW':-b.Power[mask].to_numpy(),'motor_shaft_kW':shaft[mask].to_numpy(),
            'front_wheel_input_kW':wheel_in[mask].to_numpy(),'front_wheel_to_vehicle_kW':wheel_vehicle[mask].to_numpy(),
            'available_discharge_kW':b['Discharge Available'][mask].to_numpy()}
  stats={name:{'time_weighted_mean':mean(tt,x),'time_sample_mean':float(np.mean(x)),
               'time_sample_sd_ddof1':float(np.std(x,ddof=1)),'min':float(np.min(x)),'max':float(np.max(x))} for name,x in channels.items()}
  verified_mean=float(np.mean(request_dc[mask].to_numpy()[vv])) if vv.any() else None
  summaries[label]={'window_s':[start,end],'rows':len(tt),'quality_checks':q,'quality_pass':all(q.values()),
                    'statistics':stats,'verified_prelimit_DC_sample_mean_kW':verified_mean,
                    'SOC_start_end_pct':[float(b.SoC[mask].iloc[0]),float(b.SoC[mask].iloc[-1])],
                    'observed_DC_energy_kWh':float(np.trapezoid(channels['observed_total_DC_kW'],tt)/3600),
                    'distance_m':[float(dd[0]),float(dd[-1])],
                    'mean_DC_minus_26kW':stats['observed_total_DC_kW']['time_weighted_mean']-26}
 flat=summaries['flat']['statistics']['front_wheel_to_vehicle_kW']['time_weighted_mean']
 hill=summaries['grade4']['statistics']['front_wheel_to_vehicle_kW']['time_weighted_mean']
 expected=reference['grade_wheel_power_addition_kW_geometric_reference']
 relative=(hill-flat-expected)/expected
 checks['grade_power_uplift_sanity_within_10pct']=bool(abs(relative)<=.10)
 pd.DataFrame({'time_s':t,'actual_speed_kmh':speed,'distance_m':dist,'observed_total_DC_kW':observed,
               'battery_discharge_kW':-b.Power,'motor_shaft_kW':shaft,'front_wheel_input_kW':wheel_in,
               'front_wheel_to_vehicle_kW':wheel_vehicle,'front_wheel_storage_kW':wheel_storage,
               'verified_prelimit_DC_kW':np.where(verified,request_dc,np.nan),'DC_balance_residual_kW':bus}).to_csv(out/'ALIGNED_TRACE.csv',index=False)
 ok=all(checks.values()) and all(s['quality_pass'] for s in summaries.values())
 result={'status':'SCREEN_WINDOW_QUALITY_PASS' if ok else 'SCREEN_REVIEW_REQUIRED','checks':checks,
         'max_step_s':float(dt.max()),'max_DC_balance_residual_kW':float(bus.max()),'windows':summaries,
         'measured_grade_wheel_uplift_kW':hill-flat,'reference_grade_addition_kW':expected,
         'grade_uplift_relative_difference':relative,
         'scope':'Actual load-screen only; temporal SD is not repeated-trial uncertainty. No generator-ON fuel/SOC sustainability or low-SOC duration validation.'}
 (out/'RESULT.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
 print(result['status'])

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('exports',type=Path);p.add_argument('out',type=Path)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 reference=json.loads(Path(__file__).with_name('REFERENCE_ONLY.json').read_text())
 evaluate(a.exports,a.out,reference)
