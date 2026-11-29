"""Forecast the saved battery's SOC reserve crossing from actual H1R1 DC demand.

This is a constant-demand extension, not a CRUISE M or low-SOC real-vehicle result.
"""
import argparse,json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.integrate import solve_ivp,quad

def forecast(root,actual):
 pack=json.loads((root/'PACK_INPUTS.json').read_text());accepted=json.loads((actual/'RESULT.json').read_text())
 assert accepted['status']=='SCREEN_WINDOW_QUALITY_PASS'
 frame=pd.read_csv(actual/'ALIGNED_TRACE.csv');tt=frame.time_s.to_numpy();pp=frame.observed_total_DC_kW.to_numpy()
 assert abs(tt[0])<1e-9 and abs(tt[-1]-120)<1e-9 and (pp>=0).all()
 pd.DataFrame({'time_s':tt,'observed_total_DC_kW':pp}).to_csv(root/'APPROACH_DEMAND.csv',index=False,float_format='%.12g')
 constant=accepted['windows']['grade4']['statistics']['observed_total_DC_kW']['time_weighted_mean']
 cap=pack['pack_capacity_Ah'];ocv=pack['curves']['IdleVoltage'];res=pack['curves']['OhmicResistanceDischarge']
 def electric(soc,power):
  u=np.interp(soc,ocv['soc_percent'],ocv['value']);r=np.interp(soc,res['soc_percent'],res['value'])
  disc=u*u-4000*r*power
  assert disc>0
  current=2000*power/(u+np.sqrt(disc))
  return current,u-r*current,current*current*r/1000
 def demand(t):return float(np.interp(t,tt,pp)) if t<=120 else constant
 def rhs(t,y):
  power=demand(t);current,voltage,loss=electric(y[0],power)
  return [-current/(36*cap),power/3600,loss/3600]
 def floor(target):
  def event(t,y):return y[0]-target
  event.direction=-1;event.terminal=(target==2)
  return event
 def solve(step):
  return solve_ivp(rhs,(0,720),[16.,0.,0.],events=[floor(5),floor(2)],dense_output=True,max_step=step,rtol=1e-9,atol=1e-11)
 coarse=solve(.25);fine=solve(.125)
 assert coarse.success and fine.success and len(fine.t_events[0])==1 and len(fine.t_events[1])==1
 t5=float(fine.t_events[0][0]);t2=float(fine.t_events[1][0]);event_delta=abs(t5-float(coarse.t_events[0][0]))
 assert event_delta<=.05
 end=int(30*np.ceil((t5+30)/30))
 assert 120<end< t2-30
 samples=np.arange(0,end+.0001,.1);state=fine.sol(samples)
 currents=[];voltages=[];powers=[]
 for t,soc in zip(samples,state[0]):
  power=demand(t);current,voltage,_=electric(soc,power)
  currents.append(current);voltages.append(voltage);powers.append(power)
 pd.DataFrame({'time_s':samples,'predicted_SOC_pct':state[0],'assumed_DC_kW':powers,
  'predicted_discharge_current_A':currents,'predicted_terminal_voltage_V':voltages,
  'predicted_terminal_energy_kWh':state[1],'predicted_I2R_energy_kWh':state[2]}).to_csv(root/'FORECAST_TRACE.csv',index=False,float_format='%.12g')
 at_floor=fine.sol(t5)
 available=quad(lambda soc:np.interp(soc,ocv['soc_percent'],ocv['value'])*cap/100000,5,16,points=list(range(6,16)),epsabs=1e-10)[0]
 energy_error=float(at_floor[1]+at_floor[2]-available);assert abs(energy_error)<1e-5
 result={'evidence_class':'OFFLINE_SAVED_MODEL_FORECAST_NOT_ACTUAL_H2','initial_SOC_pct':16.,'reference_SOC_pct':5.,
  'actual_approach_source':'H1R1 actual observed total DC 0-120s at high SOC; low-SOC demand may differ.',
  'constant_extension_DC_kW':constant,'reference_crossing_time_s':t5,'predicted_SOC2_time_s':t2,
  'selected_end_time_s':end,'predicted_SOC_at_end_pct':float(fine.sol(end)[0]),
  'floor_OCV_energy_kWh':available,'floor_terminal_energy_kWh':float(at_floor[1]),
  'floor_I2R_energy_kWh':float(at_floor[2]),'energy_closure_error_kWh':energy_error,
  'half_max_step_crossing_difference_s':event_delta,
  'ignored_in_forecast':['BMS/voltage/current limiting','speed-controller/DC changes at low SOC','thermal dynamics','generator'],
  'meaning':'SOC5% is a research reserve reference, not an imposed cutoff or a demonstrated physical speed-failure SOC.',
  'actual_H2_status':'PENDING'}
 (root/'FORECAST.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
 definition={'name':'H2_SOC16_Grade4_OFF','start_SOC_pct':16.,'reference_SOC_pct':5.,'end_time_s':end,
  'solver_step_s':.002,'native_output_every_steps':5,'native_output_step_s':.01,'expected_rows':end*100+1,
  'target_speed_time_s':[0,50,end],'target_speed_kmh':[0,120,120],
  'altitude_distance_m':[0,2000,20000],'altitude_m':[0,0,720],
  'performance_assessment_start_s':100.,'under_speed_threshold_kmh':1.,'under_speed_persistence_s':1.,
  'crossing_time_difference_tolerance_s':15.,'SOC_RMSE_until_reference_tolerance_pp':.25,
  'voltage_model_max_abs_residual_tolerance_V':.5,'OCV_energy_closure_tolerance_kWh':.02,
  'scope':'Internal saved-model reserve/energy/power consistency outside existing real-data SOC validation window. Not real-car low-SOC validation.'}
 (root/'TEST_DEFINITION.json').write_text(json.dumps(definition,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('actual_H1R1',type=Path)
 a=p.parse_args();forecast(a.root,a.actual_H1R1)
