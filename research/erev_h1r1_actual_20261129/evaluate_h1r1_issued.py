"""Keep frozen H1 checks and additionally verify the observed gradient path."""
import argparse,json
from pathlib import Path
import numpy as np
import pandas as pd
from evaluate_h1 import read,evaluate,mean,WINDOWS

CHANNELS={'Road Inclination Source':'%','Road Gradient Actual':'%',
          'Inclination Resistance Force':'N','Road Altitude Source':'m'}

def run(exports,out):
 b,units=read(exports/'BMS.csv','BMS Monitor');v,_=read(exports/'Vehicle.csv','Vehicle Monitor')
 missing=set(CHANNELS)-set(b)
 if missing:raise ValueError('Missing four grade-path channels; choose H1R1 result: '+', '.join(sorted(missing)))
 assert all(units[c].strip()==unit for c,unit in CHANNELS.items()),'Retain original observed units'
 assert np.array_equal(b.Time,v.Time)
 reference=json.loads(Path(__file__).with_name('REFERENCE_ONLY.json').read_text())
 evaluate(exports,out,reference)
 original=json.loads((out/'RESULT.json').read_text())
 t=b.Time.to_numpy();distance=v.Distance.to_numpy()*1000
 source=b['Road Inclination Source'].to_numpy();applied=b['Road Gradient Actual'].to_numpy()
 force=b['Inclination Resistance Force'].to_numpy();height=b['Road Altitude Source'].to_numpy()
 mass=reference['source_mass_fields_kg']['curb_plus_absolute_load'];g=reference['g_m_s2']
 expected_force=mass*g*np.sin(np.arctan(applied/100))
 expected_height=np.maximum(0,distance-2000)*.04
 windows={};checks={}
 for label,(start,end) in WINDOWS.items():
  mask=(t>=start-1e-9)&(t<=end+1e-9);tt=t[mask];desired=0. if label=='flat' else 4.
  local={
   'source_gradient_matches_expected_pct':bool((abs(source[mask]-desired)<=.01).mean()>=.95),
   'applied_gradient_matches_expected_pct':bool((abs(applied[mask]-desired)<=.01).mean()>=.95),
   'source_to_vehicle_matches_pct':bool(abs(source[mask]-applied[mask]).max()<=.01),
   'altitude_table_observed_within_0p1m':bool(abs(height[mask]-expected_height[mask]).max()<=.1),
   'force_magnitude_matches_applied_grade':bool((abs(abs(force[mask])-abs(expected_force[mask]))<=np.maximum(1,.01*abs(expected_force[mask]))).mean()>=.95)}
  checks.update({label+'_'+key:value for key,value in local.items()})
  stats={name:{'time_weighted_mean':mean(tt,b[name].to_numpy()[mask]),
                'time_sample_sd_ddof1':float(np.std(b[name].to_numpy()[mask],ddof=1)),
                'minimum':float(np.min(b[name].to_numpy()[mask])),
                'maximum':float(np.max(b[name].to_numpy()[mask]))} for name in CHANNELS}
  windows[label]={'observed_checks':local,'observed_statistics':stats}
 pd.DataFrame({'time_s':t,'distance_m':distance,'source_grade_pct':source,'vehicle_grade_pct':applied,
               'inclination_resistance_force_signed_N':force,'expected_force_magnitude_N':abs(expected_force),
               'source_altitude_m':height,'expected_altitude_m':expected_height}).to_csv(out/'GRADE_PATH_TRACE.csv',index=False)
 result=dict(original)
 result['frozen_H1_status']=original['status'];result['grade_path_checks']=checks;result['grade_path_windows']=windows
 result['force_sign_scope']='Raw signed force retained. Magnitude checked against m*g*sin(atan(grade)); original positive wheel-uplift check independently verifies uphill work.'
 result['status']='SCREEN_WINDOW_QUALITY_PASS' if original['status']=='SCREEN_WINDOW_QUALITY_PASS' and all(checks.values()) else 'SCREEN_REVIEW_REQUIRED'
 (out/'RESULT.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
 print('H1R1:',result['status'])

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('exports',type=Path);p.add_argument('out',type=Path)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);run(a.exports,a.out)
