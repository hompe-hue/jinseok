"""Distinguish a SOC reserve reference from persistent actual speed failure."""
import argparse,json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.integrate import quad
from scipy.interpolate import RegularGridInterpolator
from evaluate_h1 import read,mean,STOPPED

def crossing(t,x,value):
 indices=np.flatnonzero(x<=value)
 if not len(indices):return None
 i=int(indices[0])
 if i==0:return {'interpolated_time_s':float(t[0]),'first_sample_time_s':float(t[0]),'bracket_width_s':0.}
 f=(x[i-1]-value)/(x[i-1]-x[i])
 return {'interpolated_time_s':float(t[i-1]+f*(t[i]-t[i-1])),
         'first_sample_time_s':float(t[i]),'bracket_width_s':float(t[i]-t[i-1])}

def first_persistent(t,mask,duration):
 edges=np.diff(np.r_[False,mask,False].astype(int));starts=np.flatnonzero(edges==1);ends=np.flatnonzero(edges==-1)-1
 for i,j in zip(starts,ends):
  if t[j]-t[i]>=duration-1e-9:return {'first_time_s':float(t[i]),'last_time_s':float(t[j]),'confirmed_duration_s':float(t[j]-t[i])}
 return None

def evaluate(exports,out,root):
 definition=json.loads((root/'TEST_DEFINITION.json').read_text());forecast=json.loads((root/'FORECAST.json').read_text());pack=json.loads((root/'PACK_INPUTS.json').read_text())
 data=[read(exports/(n+'.csv'),label) for n,label in [('BMS','BMS Monitor'),('Vehicle','Vehicle Monitor'),('RangeExtender','Range Extender Monitor'),('Wheel_FL','Wheel FL'),('Wheel_FR','Wheel FR')]]
 b,v,r,fl,fr=[x[0] for x in data];t=b.Time.to_numpy();soc=b.SoC.to_numpy();dt=np.diff(t)
 assert all(np.array_equal(t,x[0].Time) for x in data)
 assert abs(t[0])<1e-9 and abs(t[-1]-definition['end_time_s'])<=.01000001,'Requires complete H2 mission, not the prior H1R1 run'
 assert abs(soc[0]-16)<1e-5,'Requires initial SOC16%'
 assert (dt>0).all()
 for i,name,unit in [(0,'Power','kW'),(0,'Current','A'),(0,'Voltage','V'),(0,'SoC','%'),(0,'Motor DC Actual','kW'),(0,'Consumer Power Total','kW'),(0,'Motor Speed','rad/s'),(0,'Discharge Available','kW'),(0,'Road Gradient Actual','%'),(0,'Road Inclination Source','%'),(0,'Inclination Resistance Force','N'),(1,'Actual Velocity','km/h'),(1,'Distance','km')]:assert data[i][1][name].strip()==unit
 height_scale={'m':1.,'km':1000.}.get(data[0][1]['Road Altitude Source'].strip());assert height_scale is not None
 speed=v['Actual Velocity'].to_numpy();target=v['Desired Velocity'].to_numpy();distance=v.Distance.to_numpy()*1000
 source=b['Road Inclination Source'].to_numpy();grade=b['Road Gradient Actual'].to_numpy();height=b['Road Altitude Source'].to_numpy()*height_scale
 battery=-b.Power.to_numpy();dc=b['Motor DC Actual']+b['Consumer Power Total'];bus=abs(battery-dc)
 wheel_in=(fl['Mechanical/Dynamic power']+fr['Mechanical/Dynamic power'])/1000
 wheel_vehicle=-(fl['Mechanical/Static power']+fr['Mechanical/Static power'])/1000
 wheel_ke=(fl['Mechanical/Kinetic power']+fr['Mechanical/Kinetic power'])/1000
 checks={'native_logging_max_10ms':bool(dt.max()<=.01000001),'generator_OFF':bool((r[STOPPED]==0).all().all()),
  'target_profile':bool(abs(target-np.interp(t,definition['target_speed_time_s'],definition['target_speed_kmh'])).max()<=1e-6),
  'DC_balance_under_0p1_kW':bool(bus.max()<=.1),
  'wheel_storage_boundary_under_1e-8_kW':bool(abs(wheel_in-wheel_vehicle-wheel_ke).max()<=1e-8)}
 for label,frame,units in [('FL',fl,data[3][1]),('FR',fr,data[4][1])]:
  assert all(units['Mechanical/'+n].strip()==u for n,u in [('Dynamic power','W'),('Static power','W'),('Kinetic power','W'),('Speed','1/min'),('Dynamic torque','N.m')])
  error=frame['Mechanical/Dynamic torque']*frame['Mechanical/Speed']*np.pi/30-frame['Mechanical/Dynamic power']
  checks[label+'_Tomega_under_1e-5_W']=bool(abs(error).max()<=1e-5)
 stable=(t>=100)&(distance>=2100)
 checks['nonempty_uphill_window']=bool(stable.any())
 checks['grade_source_and_apply_4pct']=bool(stable.any() and abs(source[stable]-4).max()<=.01 and abs(grade[stable]-4).max()<=.01)
 checks['source_to_vehicle_grade']=bool(stable.any() and abs(source[stable]-grade[stable]).max()<=.01)
 checks['altitude_path']=bool(stable.any() and abs(height[stable]-.04*np.maximum(0,distance[stable]-2000)).max()<=.1)
 ref=json.loads((root/'REFERENCE_ONLY.json').read_text());mass=ref['source_mass_fields_kg']['curb_plus_absolute_load']
 expected_force=mass*ref['g_m_s2']*np.sin(np.arctan(grade/100));force=b['Inclination Resistance Force'].to_numpy()
 checks['grade_force_magnitude']=bool(stable.any() and (abs(abs(force[stable])-abs(expected_force[stable]))<=np.maximum(1,.01*abs(expected_force[stable]))).mean()>=.95)
 cap=pack['pack_capacity_Ah'];u=pack['curves']['IdleVoltage'];rr=pack['curves']['OhmicResistanceDischarge']
 ocv=np.interp(soc,u['soc_percent'],u['value']);resistance=np.interp(soc,rr['soc_percent'],rr['value'])
 voltage_predicted=ocv+b.Current.to_numpy()*resistance
 voltage_error=b.Voltage.to_numpy()-voltage_predicted
 checks['saved_OCV_R_voltage_consistency']=bool(abs(voltage_error).max()<=definition['voltage_model_max_abs_residual_tolerance_V'])
 grid=pd.read_csv(root/'EDU_Q1_LOSS_NODES.csv').pivot(index='rpm',columns='torque',values='loss_kW')
 loss=RegularGridInterpolator((grid.index,grid.columns),grid.values,bounds_error=False,fill_value=np.nan)
 omega=b['Motor Speed'];torque=b['Motor Torque Actual'];rpm=omega*30/np.pi;request_torque=b['Drive Load In']/100*b['Motor Torque Max']
 motor_predicted=torque*omega/1000+loss(np.c_[rpm,torque])
 requested=request_torque*omega/1000+loss(np.c_[rpm,request_torque])+b['Consumer Power Total']
 qualified=(b['Drive Load In']>1)&(omega>20)&(torque>0)&np.isfinite(requested)&((b['Drive Load In']-b['Drive Load Out']).abs()<=1e-8)&((motor_predicted-b['Motor DC Actual']).abs()<=.1)
 margin=requested-b['Discharge Available']
 endpoint=crossing(t,soc,5.)
 speed_event=first_persistent(t,(t>=100)&(speed<target-1),definition['under_speed_persistence_s'])
 before_reference=(t>=100)&(soc>=5)
 checks['prelimit_qualification_before_reference']=bool(before_reference.any() and qualified[before_reference].mean()>=.95)
 checks['SOC5_reference_observed']=endpoint is not None
 predicted=pd.read_csv(root/'FORECAST_TRACE.csv');soc_pred=np.interp(t,predicted.time_s,predicted.predicted_SOC_pct)
 until_reference=t<=(endpoint['first_sample_time_s'] if endpoint else t[-1])
 rmse=float(np.sqrt(np.mean((soc[until_reference]-soc_pred[until_reference])**2)))
 timing_error=endpoint['interpolated_time_s']-forecast['reference_crossing_time_s'] if endpoint else None
 checks['SOC5_time_consistency']=bool(endpoint is not None and abs(timing_error)<=definition['crossing_time_difference_tolerance_s'])
 checks['SOC_trajectory_consistency']=bool(rmse<=definition['SOC_RMSE_until_reference_tolerance_pp'])
 speed_before=bool(speed_event and (endpoint is None or speed_event['first_time_s']<endpoint['interpolated_time_s']))
 checks['no_persistent_speed_failure_before_SOC5']=not speed_before
 # Energy consistency through the last native sample on/above the reference SOC.
 energy_mask=soc>=5;energy_t=t[energy_mask];last_soc=float(soc[energy_mask][-1])
 ocv_draw=quad(lambda x:np.interp(x,u['soc_percent'],u['value'])*cap/100000,last_soc,float(soc[0]),points=[x for x in u['soc_percent'] if last_soc<x<soc[0]],epsabs=1e-9)[0]
 terminal=float(np.trapezoid(battery[energy_mask],energy_t)/3600)
 loss_energy=float(np.trapezoid((b.Current.to_numpy()**2*resistance/1000)[energy_mask],energy_t)/3600)
 closure=terminal+loss_energy-ocv_draw
 checks['OCV_terminal_I2R_energy_closure']=bool(abs(closure)<=definition['OCV_energy_closure_tolerance_kWh'])
 result={'status':'RESERVE_BOUNDARY_MODEL_CHECK_PASS' if all(checks.values()) else 'BOUNDARY_REVIEW_REQUIRED',
  'checks':checks,'samples':len(t),'max_logging_step_s':float(dt.max()),'SOC_start_end_pct':[float(soc[0]),float(soc[-1])],
  'SOC5_reference_crossing':endpoint,'offline_reference_time_s':forecast['reference_crossing_time_s'],
  'crossing_time_difference_s':timing_error,'SOC_trajectory_RMSE_pp':rmse,
  'persistent_speed_failure_from_t100':speed_event,'speed_failure_before_SOC_reference':speed_before,
  'speed_event_censoring':'No persistent event observed through mission end' if speed_event is None else 'First observed event reported; short excursions remain in trace',
  'qualified_requested_DC_exceeds_available_count_before_reference':int(((margin>0)&qualified&before_reference).sum()),
  'max_voltage_model_residual_V':float(abs(voltage_error).max()),
  'energy_until_last_native_SOC_ge_5':{'OCV_draw_kWh':ocv_draw,'terminal_kWh':terminal,'I2R_kWh':loss_energy,'closure_error_kWh':closure},
  'meaning':'SOC5% reserve reference, not a forced stop or proof of physical performance loss. Internal saved-model check outside real-data SOC validation range.',
  'temporal_statistics_scope':'Any means/SD describe one time history, not independent repeat trials.'}
 out.mkdir(parents=True,exist_ok=True)
 pd.DataFrame({'time_s':t,'SOC_observed_pct':soc,'SOC_forecast_pct':soc_pred,'actual_speed_kmh':speed,'target_speed_kmh':target,
  'observed_total_DC_kW':dc,'battery_discharge_kW':battery,'qualified_requested_DC_kW':np.where(qualified,requested,np.nan),
  'available_discharge_kW':b['Discharge Available'],'qualified_request_minus_available_kW':np.where(qualified,margin,np.nan),
  'vehicle_grade_pct':grade,'source_grade_pct':source,'source_altitude_m':height,'voltage_observed_V':b.Voltage,
  'voltage_OCV_R_V':voltage_predicted,'DC_balance_residual_kW':bus}).to_csv(out/'ALIGNED_TRACE.csv',index=False,float_format='%.12g')
 (out/'RESULT.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(result['status'])

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('exports',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
 evaluate(a.exports,a.out,Path(__file__).resolve().parent)
