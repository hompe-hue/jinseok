"""Preserve actual data provenance, full mechanical balance, and publication plots."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from evaluate_h1 import read,mean

def summarize(root):
 b,bu=read(root/'inputs/BMS.csv','BMS Monitor');v,_=read(root/'inputs/Vehicle.csv','Vehicle Monitor')
 fl,_=read(root/'inputs/Wheel_FL.csv','Wheel FL');fr,_=read(root/'inputs/Wheel_FR.csv','Wheel FR')
 ref=json.loads((root/'REFERENCE_ONLY.json').read_text());result=json.loads((root/'RESULT.json').read_text())
 t=v.Time.to_numpy();velocity=v['Actual Velocity'].to_numpy()/3.6;acc=np.gradient(velocity,t)
 A,B,C=ref['roadload_N_coeff_at_kmh'];mass=ref['source_mass_fields_kg']['curb_plus_absolute_load'];radius=ref['wheel_radius_m']
 road=(A+B*velocity*3.6+C*(velocity*3.6)**2)*velocity/1000
 inertia=(mass+3.5/radius**2)*acc*velocity/1000
 gravity=mass*ref['g_m_s2']*np.sin(np.arctan(b['Road Gradient Actual'].to_numpy()/100))*velocity/1000
 observed=-(fl['Mechanical/Static power']+fr['Mechanical/Static power']).to_numpy()/1000
 residual=observed-road-inertia-gravity
 frame=pd.DataFrame({'time_s':t,'front_wheel_to_vehicle_kW':observed,'roadload_reference_kW':road,
  'vehicle_and_rear_rotation_inertia_kW':inertia,'gravity_from_observed_grade_kW':gravity,
  'mechanical_balance_residual_kW':residual})
 frame.to_csv(root/'MECHANICAL_BALANCE_TRACE.csv',index=False,float_format='%.12g')
 rows=[];summary={}
 for label,(start,end) in {'flat':(70,80),'grade4':(100,120)}.items():
  mask=(t>=start)&(t<=end);tt=t[mask]
  summary[label]={'mean_mechanical_residual_kW':mean(tt,residual[mask]),
                  'max_abs_mechanical_residual_kW':float(abs(residual[mask]).max()),
                  'mean_gravity_power_kW':mean(tt,gravity[mask])}
  stats=result['windows'][label]['statistics']
  for signal,data in stats.items():rows.append({'window':label,'signal':signal,**data})
 flat=result['windows']['flat']['statistics']['observed_total_DC_kW']['time_weighted_mean']
 hill=result['windows']['grade4']['statistics']['observed_total_DC_kW']['time_weighted_mean']
 summary['conditional_26kW_bus_arithmetic']={'flat_26_minus_demand_kW':26-flat,'grade_demand_minus_26_kW':hill-26,
  'scope':'Power arithmetic from an OFF run; not generator-ON SOC sustainability or fuel validation.'}
 (root/'MECHANICAL_BALANCE.json').write_text(json.dumps(summary,indent=2)+'\n')
 pd.DataFrame(rows).to_csv(root/'WINDOW_STATISTICS.csv',index=False)
 source={'BMS.csv':('bms 수정3.csv','libfile_44826f64ab248191b68cb6e9f433be95'),
 'Vehicle.csv':('vehicle monitor in 수정3.csv','libfile_922fe019728c81918f8a9462a4e5f1e3'),
 'RangeExtender.csv':('range extender 수정3.csv','libfile_c97eaf1c94488191919f457a55523ecb'),
 'Wheel_FL.csv':('Wheel FL Mechanical 수정3.csv','libfile_6c6df3e05298819192b6704dfeed0315'),
 'Wheel_FR.csv':('Wheel FR Mechanical 수정3.csv','libfile_efb1ae1d52ec8191935ed2e7a26002cf')}
 manifest={name:{'original_name':a,'library_file_id':i,'sha256':hashlib.sha256((root/'inputs'/name).read_bytes()).hexdigest()} for name,(a,i) in source.items()}
 (root/'SOURCE_MANIFEST.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
 fig,axes=plt.subplots(4,1,figsize=(9,9),sharex=True,constrained_layout=True)
 axes[0].plot(t,v['Desired Velocity'],'k--',label='Target');axes[0].plot(t,v['Actual Velocity'],label='Actual');axes[0].set_ylabel('Speed (km/h)')
 axes[1].plot(t,b['Motor DC Actual']+b['Consumer Power Total'],label='Observed total DC')
 axes[1].plot(t,observed,label='Front wheel to vehicle');axes[1].axhline(26,color='gray',ls=':',label='26 kW reference (OFF)');axes[1].set_ylabel('Power (kW)')
 axes[2].plot(t,b['Road Inclination Source'],label='Source');axes[2].plot(t,b['Road Gradient Actual'],'--',label='Applied');axes[2].set_ylabel('Grade (%)')
 axes[3].plot(t,b['Inclination Resistance Force'],color='tab:red',label='Signed grade resistance');axes[3].set_ylabel('Force (N)');axes[3].set_xlabel('Time (s)')
 for ax in axes:
  ax.axvspan(70,80,color='tab:green',alpha=.10);ax.axvspan(100,120,color='tab:orange',alpha=.10)
  ax.grid(alpha=.25);ax.legend(loc='best',fontsize=8)
 fig.suptitle('H1R1 actual generator-OFF load screen; 2 ms exports')
 for suffix in ['png','svg','pdf']:fig.savefig(root/('H1R1_ACTUAL.'+suffix),dpi=180)
 plt.close(fig)
 print(json.dumps(summary,indent=2))

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('root',type=Path);summarize(p.parse_args().root)
