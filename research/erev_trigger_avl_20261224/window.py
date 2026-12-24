"""Post-hoc reading of the finished CRUISE M grid. No simulation and no change to the pre-fixed selection.
usage: python -B window.py <folder with TR_*.csv.gz traces> <folder with v8_proc.py>
Writes WINDOW.json: (1) longest continuous time above H per route, (2) T at which SOC after the overtake would reach 5 %
(linear extension of the 60 s and 90 s runs, not simulated), (3) fuel sum of the two climbs before and after the V8 stored-energy correction."""
import json,sys
from pathlib import Path
import numpy as np,pandas as pd
D=Path(__file__).resolve().parent;TR=Path(sys.argv[1]);sys.path.insert(0,sys.argv[2])
import v8_proc as V
R={x['job']:x for x in(json.loads(p.read_text(encoding='utf8')) for p in(D/'results').glob('TR_*.json'))}
def longest(t,w,th,t1=1e9):
    best=0.;s=None
    for i in range(len(t)):
        if t[i]>t1:break
        if w[i]>th:
            if s is None:s=t[i] if i==0 else np.interp(th,[w[i-1],w[i]],[t[i-1],t[i]])
            best=max(best,t[i]-s)
        elif s is not None:
            best=max(best,np.interp(-th,[-w[i-1],-w[i]],[t[i-1],t[i]])-s);s=None
    return round(float(best),1)
routes={'WLTC':('D_WLTC_SOC',1e9),'US06':('D_US06_SOC',1e9),'FTP75':('D_FTP75_SOC',1e9),'HWFET':('D_HWFET_SOC',1e9),'accel_to_100_before_climb':('P_100_6_W45_T90',97),'accel_to_120_before_climb':('P_120_4_W45_T90',85)}
T={k:(pd.read_csv(TR/f'TR_{j}.csv.gz'),e) for k,(j,e) in routes.items()}
out=dict(longest_s_above_H={H:{k:longest(d.t.values,d.wheel.values,H*1e3,e) for k,(d,e) in T.items()} for H in(25,30,35,40,45)},T_at_5pct_SOC_s={},fuel_two_climbs_g={})
for H in(25,30,35,40,45):
    q={}
    for r in('P_100_6','P_120_4'):
        a,b=[R[f'TR_{r}_W{H}_T{t}']['SOC_after_accel'] for t in(60,90)];q[r]=round(90+(b-5)/((a-b)/30),1)
    out['T_at_5pct_SOC_s'][H]=q
for t in(15,30,60,90):
    for H in(25,30,35,40,45):
        x=[R[f'TR_{r}_W{H}_T{t}'] for r in('P_100_6','P_120_4')];f=sum(y['fuel_est_g'] for y in x);e=sum(V.ocvE(y['soc0'],y['SOC_end']) for y in x)
        out['fuel_two_climbs_g'][f'H{H}_T{t}']=dict(raw=round(f,1),battery_energy_used_kWh=round(float(e),3),corrected=round(float(f+e/.97*V.FU['g_per_kWh_net_DC']),1))
(D/'WINDOW.json').write_text(json.dumps(out,indent=1)+'\n',encoding='utf8')
c=[v['corrected'] for v in out['fuel_two_climbs_g'].values()];r=[v['raw'] for v in out['fuel_two_climbs_g'].values()];print('raw',min(r),max(r),'corrected',min(c),max(c));print(json.dumps(out['longest_s_above_H']));print(out['T_at_5pct_SOC_s'])
