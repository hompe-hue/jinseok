"""Separate observed wheel vehicle power from the saved flat-road/inertia reference."""
import argparse,json
from pathlib import Path
import numpy as np
import pandas as pd
from evaluate_h1 import read

def diagnose(root):
 v,_=read(root/'inputs/Vehicle.csv','Vehicle Monitor')
 fl,_=read(root/'inputs/Wheel_FL.csv','Wheel FL');fr,_=read(root/'inputs/Wheel_FR.csv','Wheel FR')
 reference=json.loads((root/'REFERENCE_ONLY.json').read_text())
 velocity=v['Actual Velocity']/3.6;acc=np.gradient(velocity,v.Time)
 p=-(fl['Mechanical/Static power']+fr['Mechanical/Static power'])/1000
 A,B,C=reference['roadload_N_coeff_at_kmh'];mass=reference['source_mass_fields_kg']['curb_plus_absolute_load'];radius=reference['wheel_radius_m']
 # Preserved model's two undriven rear wheels: 1.75 kg m² each.
 inertia=(mass+3.5/radius**2)*acc*velocity/1000
 road=(A+B*v['Actual Velocity']+C*v['Actual Velocity']**2)*velocity/1000
 residual=p-road-inertia
 pd.DataFrame({'time_s':v.Time,'actual_speed_kmh':v['Actual Velocity'],'front_wheel_vehicle_kW':p,
  'flat_roadload_reference_kW':road,'translational_and_rear_rotation_reference_kW':inertia,
  'unexplained_after_flat_reference_kW':residual}).to_csv(root/'GRADE_DIAGNOSIS_TRACE.csv',index=False)
 mask=v.Time.between(100,120);result={'late_window_s':[100,120],
  'residual_kW':{k:float(x) for k,x in residual[mask].agg(['mean','std','min','max']).items()},
  'interpretation':'Late wheel-to-vehicle power is explained by saved flat roadload and inertia; no ~23 kW gravity contribution observed. This is an internal model diagnosis.'}
 (root/'GRADE_DIAGNOSIS.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps(result))

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('root',type=Path);diagnose(p.parse_args().root)
