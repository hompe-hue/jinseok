"""Battery model against the public full-discharge test (ANL 61905064), by SOC band.
Input: 100 s samples of current, terminal voltage and displayed SOC already stored in ../validation_fix_20261006/results/battery_aligned_residual_sample.csv
Measured energy per SOC point = integral of U*I between two displayed SOC values / width of the band.
Model energy per SOC point    = 167.79 Ah * mean model terminal voltage at the measured mean current / 1e5.
Also: voltage error of the model by band, and what the 15-5 % difference does to the climb results (closed-form formula, not a simulation).
Usage: python lowsoc_energy.py  -> LOWSOC_ENERGY.json"""
import sys,json
from pathlib import Path
import numpy as np,pandas as pd
sys.dont_write_bytecode=True
H=Path(__file__).resolve().parent;R=H.parent;sys.path.insert(0,str(R/'erev_supplement_20261231'))
import predict as p
q=pd.read_csv(R/'validation_fix_20261006/results/battery_aligned_residual_sample.csv')
b=q[(q.test==61905064)&(q.SOC_channel=='displayed_SOC_percent')].sort_values('meter_time_s')
t,I,U,S=(b[c].to_numpy() for c in('meter_time_s','current_A_discharge_positive','measured_V','SOC_percent'))
cum=lambda y:np.r_[0,np.cumsum((y[1:]+y[:-1])/2*np.diff(t))]
Ah,kWh=cum(I)/3600,cum(I*U)/3.6e6;o=np.argsort(S);at=lambda s,y:float(np.interp(s,S[o],y[o]))
Uoc=lambda s:322.397+1.29836*s-.0184756*s*s+.000143235*s**3;Ri=lambda s:.0806969-.000281326*s+1.66726e-6*s*s;Q=167.79
out=dict(test=61905064,samples=len(b),SOC_from_to=[round(float(S[0]),1),round(float(S[-1]),1)],current_A=[round(float(I.min()),1),round(float(I.max()),1)],bands=[])
for hi,lo in((80,60),(60,40),(40,20),(20,10),(15,5),(5,1),(80,10)):
    dA=at(lo,Ah)-at(hi,Ah);dE=at(lo,kWh)-at(hi,kWh);i=dA/(at(lo,t)-at(hi,t))*3600;s=np.linspace(lo,hi,800);Um=float(np.mean(Uoc(s)-i*Ri(s)));m,e=Q*Um/1e5,dE/(hi-lo)
    out['bands'].append(dict(SOC=f'{hi}->{lo}',U_meas=round(dE/dA*1000,1),U_model=round(Um,1),Ah_per_pct_meas=round(dA/(hi-lo),3),Ah_per_pct_model=Q/100,kWh_per_pct_meas=round(e,4),kWh_per_pct_model=round(m,4),diff_pct=round((m/e-1)*100,1)))
v=pd.read_csv(R/'validation_fix_20261006/results/battery_voltage_by_SOC.csv');v=v[(v.test==61905064)&(v.SOC_channel=='displayed_SOC_percent')]   # 0.1 s data
out['voltage_error_V_full_data']={f'SOC {int(x.SOC_lower_inclusive_percent)}-{int(x.SOC_upper_percent)} %':dict(n=int(x.rows),mean=round(x.mean_bias_predicted_minus_measured_V,2),rmse=round(x.RMSE_V,2)) for x in v.itertuples()}
m=v[v.SOC_lower_inclusive_percent.isin([5,10])&(v.SOC_upper_percent<=20)];out['voltage_error_V_full_data']['mean SOC 5-20 %']=round(float((m.rows*m.mean_bias_predicted_minus_measured_V).sum()/m.rows.sum()),2)
k=[x for x in out['bands'] if x['SOC']=='15->5'][0];k=k['kWh_per_pct_meas']/k['kWh_per_pct_model']
def end(V,G,S0,E,acc,T=None,on=10.):                       # same formula as predict.soc_end, with the energy per SOC point and the acceleration loss as arguments
    P=float(p.wheel(V,G))/p.REF[V]['eta']+p.AUX;tc=20/V*3600;ts=max((S0-on)*E/P*3600,0);ts=min(ts,T+1.) if T else ts
    return S0-(P*tc-p.PG*(tc-ts-1.15))/3600/E-acc
out['climb_with_measured_energy_per_pct']=dict(note='formula, not a simulation: energy per SOC point raised by the 15->5 % ratio; the SOC-based start is then reached later')
for n,V,G,S0 in(('A',100,6.,15.02),('B',120,4.,15.02)):
    a=p.REF[V]['acc'];x=[end(V,G,S0,p.E,a),end(V,G,S0,p.E,a,60)];y=[end(V,G,S0,p.E*k,a/k),end(V,G,S0,p.E*k,a/k,60)]
    out['climb_with_measured_energy_per_pct'][n]=dict(SOC10=[round(x[0],2),round(y[0],2)],SOC10_H35T60=[round(x[1],2),round(y[1],2)],shift=[round(y[0]-x[0],2),round(y[1]-x[1],2)],gain=[round(x[1]-x[0],2),round(y[1]-y[0],2)])
(H/'LOWSOC_ENERGY.json').write_text(json.dumps(out,indent=1));print(json.dumps(out,indent=1))
