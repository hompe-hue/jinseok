"""Current-model mission screening and controller intent tests, not AVL results."""
from pathlib import Path
import ctypes as C,hashlib,json,subprocess
import numpy as np,pandas as pd
from scipy.integrate import solve_ivp
ROOT=Path(__file__).resolve().parents[1];out=ROOT/'outputs/erev_soc_pair_20261207';proto=ROOT/'outputs/erev_h3_r2_20261207/protocol'
pack=json.loads((proto/'PACK_INPUTS.json').read_text());ref=pd.read_csv(proto/'H2_BASELINE_TRACE.csv');steady=ref[(ref.time_s>=300)&(ref.time_s<=500)];tail=float(steady.observed_total_DC_kW.mean())
cap=pack['pack_capacity_Ah'];uc=pack['curves']['IdleVoltage'];rc=pack['curves']['OhmicResistanceDischarge']
def demand(t):return float(np.interp(t,ref.time_s,ref.observed_total_DC_kW,right=tail))
def electric(soc,power):
 u=np.interp(soc,uc['soc_percent'],uc['value']);r=np.interp(soc,rc['soc_percent'],rc['value']);disc=u*u-4000*r*power
 assert disc>0
 i=2000*power/(u+np.sqrt(disc));return i,i*i*r/1000
def run(strategy,on):
 def ev(t,y):return y[0]-on
 ev.terminal=True;ev.direction=-1
 def rhs0(t,y):
  i,loss=electric(y[0],demand(t));return[-i/(36*cap),demand(t)/3600,loss/3600,0]
 first=solve_ivp(rhs0,[0,720],[16.,0.,0.,0.],events=ev,dense_output=True,max_step=.1,rtol=1e-9,atol=1e-11);assert first.success and len(first.t_events[0])==1
 start=float(first.t[-1])
 def gen(t):return min(26.,max(0.,20*(t-start-.5)))
 def rhs(t,y):
  pg=gen(t);pb=demand(t)-pg;i,loss=electric(y[0],pb);return[-i/(36*cap),pb/3600,loss/3600,pg/3600]
 def reserve(t,y):return y[0]-5
 reserve.terminal=False;reserve.direction=-1
 second=solve_ivp(rhs,[start,720],first.y[:,-1],events=reserve,dense_output=True,max_step=.1,rtol=1e-9,atol=1e-11);assert second.success
 t=np.arange(72001)*.01;v=np.empty((4,len(t)));m=t<=start;v[:,m]=first.sol(t[m]);v[:,~m]=second.sol(t[~m])
 assert v[0].min()>.5,'Do not issue a mission predicted to reach the saved SOC0 failure region'
 assert v[0,~m].max()<(8 if strategy=='S0' else 18),'Single-start approximation needs revisiting if OFF threshold is reached'
 frame=pd.DataFrame({'time_s':t,'SOC_offline_pct':v[0],'demand_reference_kW':[demand(x) for x in t],'generator_offline_kW':[gen(x) if x>start else 0 for x in t],'battery_terminal_cumulative_kWh':v[1],'I2R_cumulative_kWh':v[2],'generator_cumulative_kWh':v[3]});frame.to_csv(out/f'OFFLINE_FORECAST_{strategy}.csv',index=False,float_format='%.12g')
 crossings=second.t_events[0]
 return {'strategy':strategy,'predicted_request_time_s':start,'SOC5_crossing_absolute_s':float(crossings[0]) if len(crossings) else None,'SOC5_crossing_from_mission120_s':float(crossings[0]-120) if len(crossings) else None,'predicted_end_SOC_pct':float(v[0,-1]),'predicted_end_above0p5_safety_screen':True,'predicted_reserve5_through720':bool(v[0,-1]>=5),'predicted_generator_kWh':float(v[3,-1]),'predicted_battery_terminal_kWh':float(v[1,-1]),'scope':'Offline OCV/R and Coulomb screen driven by actual H2 load0..540 plus measured steady tail; no new vehicle simulation'}
reports=[run('S0',6),run('S2',15)]
work=out/'offline_controller';work.mkdir(exist_ok=True);tests=[]
for strategy,on,off in [('S0',6.,8.),('S2',15.,18.)]:
 code=(out/f'REQUEST_{strategy}.c').read_text();source='#include <math.h>\n#define min fmin\n#define max fmax\nvoid controller(double*a,double*y,double realTime){\n'+code+'\n}\n';(work/f'{strategy}.c').write_text(source)
 so=work/f'{strategy}.so';subprocess.run(['gcc','-shared','-fPIC','-O2',str(work/f'{strategy}.c'),'-lm','-o',str(so)],check=True)
 f=C.CDLL(str(so.resolve())).controller;f.argtypes=[C.POINTER(C.c_double),C.POINTER(C.c_double),C.c_double];a=(C.c_double*5)(49000,400,-70000,350,16);y=(C.c_double*7)()
 sequence=[(0.,16.,0),(1.,on+.1,0),(2.,on,1),(3.,on+.5,1),(4.,off-.01,1),(5.,off,0),(6.,on+.5,0),(7.,on-.1,1)]
 for t,soc,want in sequence:
  a[4]=soc;f(a,y,t);assert y[0]==want and y[6]==soc and y[1]==49400 and y[2]==56000 and y[3]==0
 tests.append({'strategy':strategy,'explicit_buffer_hysteresis_sequence':'PASS','samples':sequence,'scope':'compiled controller intent using retained y[] buffer; AVL integration persistence/compliance remains to be verified in the actual case'})
report={'status':'OFFLINE_MISSION_AND_CONTROLLER_PREFLIGHT_PASS','forecast':reports,'controller_tests':tests,'measured_DC_tail_kW':tail,'unchanged_pack_capacity_Ah':cap,'source_data':'Actual generator-OFF H2 native load from the accepted same plant','limitations':['Constant measured tail after540 assumes same unconstrained120kmh4pct state','Discharge OCV/R also used for brief possible charging segment; not an independent charge identification','No thermal/BMS/motor/driver dynamics solved offline','Forecast is not actual speed retention; no hard cutoff at5 imposed in PROJ'],'new_CRUISE_jobs':0}
(out/'PREFLIGHT_QA.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps({'status':report['status'],'forecast':reports},ensure_ascii=False,indent=2))
