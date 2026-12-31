"""Answers to the questions an examiner would ask about the thesis (independent reading of 2026-12-31). Calculations only; no CRUISE M run is replaced.
 1 load of steady driving from the motor + inverter loss map (the climb efficiency must not be used for level driving)
 2 climbs met during charge-sustaining operation, and the start SOC that is enough for every entry SOC
 3 cost of that start SOC in WLTC electric range (RANGE.json)
 4 the reference road (AZ-68) at entry SOC 15 %
 5 how the limits move when the SOC floor is 4, 5 or 6 %
 6 the closed-form results against a model that integrates the SOC with SOC-dependent voltage and resistance
 7 small checks quoted in the text
Usage: python examiner_checks.py  -> EXAMINER_CHECKS.json"""
import sys,json
from pathlib import Path
import numpy as np,pandas as pd
from scipy.interpolate import RegularGridInterpolator
from scipy.optimize import brentq
sys.dont_write_bytecode=True
H=Path(__file__).resolve().parent;R=H.parent;sys.path.insert(0,str(R/'erev_supplement_20261231'))
import predict as p
J=lambda f:json.loads((R/f).read_text());V8='erev_v8_20261224/results/';DS='erev_design_20261225/results/';out={};r2=lambda x,n=2:round(float(x),n)
E,PG,AUX=p.E,p.PG,p.AUX;S0=15.02;CASE={'A':(100,6.),'B':(120,4.),'C':(100,5.6)};TD=1.15
# 1 ---------------------------------------------------------------- steady load from the loss map
m=pd.read_csv(R/'erev_v8_20261224/LOSS_MAP.csv').pivot(index='rpm',columns='torque_Nm',values='new_motor_inverter_loss_kW').bfill()   # 8 empty cells at 0 rpm, regeneration
L=RegularGridInterpolator((m.index.to_numpy(),m.columns.to_numpy()),m.to_numpy());RW,GR=.323,7.05
def load(V,G=0.,rw=RW,wheel=None,aux=AUX):
    P=float(p.wheel(V,G)) if wheel is None else wheel;w=V/3.6/rw*GR;return P+float(L((w*30/np.pi,P*1000/w)))+aux
bev=lambda V:(126.33*V/3.6+.557775*V*V/3.6+.033456276*V**3/3.6)/1000
out['load_from_loss_map_kW']={**{f'{c}: {V} km/h {G} %':dict(wheel=r2(p.wheel(V,G)),load=r2(load(V,G)),used_in_formula=r2(float(p.wheel(V,G))/p.REF[V]['eta']+AUX)) for c,(V,G) in CASE.items()},'BEV level 105 km/h (CRUISE M 18.07)':r2(load(105.0,wheel=bev(105.0))),
    **{f'level {V} km/h':dict(wheel=r2(p.wheel(V,0.)),load=r2(load(V)),battery=r2(load(V)-PG)) for V in(100,110,120,131.3)}}
a=load(131.3)-PG;out['level_131.3']=dict(battery_kW=r2(a),min_per_SOC_point=r2(E/a*60,1),min_10_to_5=r2(5*E/a*60,0),km_10_to_5=r2(5*E/a*131.3,0))
out['level_speed_held_by_generator_kmh']=r2(brentq(lambda V:load(V)-PG,100,140),0)
out['wheel_kW_held_by_generator']={V:r2(brentq(lambda P:load(V,wheel=P)-PG,10,40),1) for V in(80,100,120)}
out['wheel_radius_0.314_effect_kW']={c:r2(load(V,G,.314)-load(V,G)) for c,(V,G) in CASE.items()}
# 2, 3 ------------------------------------------------------------- start SOC that is enough whatever the entry SOC (generator on from the foot of the climb at the start SOC)
P={c:float(p.wheel(V,G))/p.REF[V]['eta']+AUX for c,(V,G) in CASE.items()};acc={c:p.REF[CASE[c][0]]['acc'] for c in CASE};tc=lambda c,km:km/CASE[c][0]*3600
end=lambda c,s,km,on=10.,T=None:float(p.soc_end(CASE[c][0],CASE[c][1],s,km,on=on,**({'T':T} if T else {}))[0])
SR={c:J(V8+f)['SOC_climb_start'] for c,f in(('A','P_100_6_S10.json'),('B','P_120_4_S10.json'))}
def enough(c,km,floor=5.):
    "smallest start SOC with SOC_end >= floor for an entry at that SOC; a higher entry SOC always ends higher"
    return floor+acc[c]+(P[c]*tc(c,km)-PG*(tc(c,km)-TD))/3600/E
RG=J('erev_thesis_20261231/RANGE.json')['WLTC'];cur=RG['curve_km'];xs=np.array([float(k) for k in cur]);rng=lambda s:float(np.interp(s,xs,[cur[k] for k in cur]))
def cost(c,km):
    s=max(round(enough(c,km),1),10.);k=rng(s);return dict(start_SOC=s,WLTC_km=r2(k,1),lost_km=r2(rng(10)-k,1),lost_pct=r2((1-k/rng(10))*100,1))
out['start_SOC_enough']={c:{km:cost(c,km) for km in(12,15,20,25,30,40)} for c in 'AB'}
need=lambda c,km,**k:brentq(lambda s:end(c,s,km,**k)-5,5,99)
out['charge_sustaining_10_15']={c:dict(entry_needed_with_wheel=r2(need(c,20,T=60),1),share_of_band=r2((15-need(c,20,T=60))/5*100,0),end_SOC_with_wheel_from_10=r2(end(c,10,20,T=60)),end_SOC_start13_5_from_13_5=r2(end(c,13.5,20,on=13.5))) for c in 'AB'}
def length(c,s,**k):
    try:return r2(brentq(lambda km:end(c,s,km,**k)-5,.5,150),0)
    except ValueError:return None
out['longest_climb_km_keeping_5pct']={c:{s:{n:length(c,s,**k) for n,k in(('SOC10',{}),('SOC15',dict(on=15.)),('SOC10+H35T60',dict(T=60)))} for s in(15,20,25,30)} for c in 'AB'}
out['11km_climb_from_15']={c:[r2(end(c,S0,11),1),r2(end(c,S0,11,T=60),1),r2(end(c,S0,11,on=15.),1)] for c in 'AB'}
out['gain_vs_length_A']={km:r2(end('A',S0,km,T=60)-end('A',S0,km)) for km in(8,10,15,20,25)}
# 4 ---------------------------------------------------------------- reference road, constant 100 km/h
o={}
for n,k in(('SOC10',{}),('SOC15',dict(on=15.,off=20.)),('SOC10+H35T60',dict(H=35.))):
    s,tw,tg,_=p.drive(15.,**k);o[n]=dict(summit=r2(s),after_10s_accel=r2(s-acc['A']),wheel_condition_s=None if tw is None else r2(tw,0))
x,h=p.road.altitude();i=(x[:-1]>=2000)&(x[:-1]<2000+p.road.SUMMIT);o['rise_m']=r2(np.diff(h)[i].sum(),0);o['mean_wheel_kW']=r2(np.average([max(float(p.wheel(100,g)),0) for g in np.diff(h)[i]/np.diff(x)[i]*100],weights=np.diff(x)[i]),1);o['condition_A_rise_m']=r2(20000*np.sin(np.arctan(.06)),0)
def crit(V,s0,km,floor=5.):
    G=brentq(lambda g:p.soc_end(V,g,s0,km,on=10.)[0]-floor,0,14);return float(p.wheel(V,G))
o['critical_wheel_kW_18.4km']=r2(crit(100,15.,18.4),1);out['AZ68_entry15']=o
# 5 ---------------------------------------------------------------- SOC floor
def tmax(c,floor):return tc(c,20)-TD-1.-(P[c]*tc(c,20)-3600*E*(SR[c]-floor-acc[c]))/PG
out['floor']={f:dict(T_max_s={c:r2(tmax(c,f),0) for c in 'AB'},critical_wheel_kW={V:r2(crit(V,15.,20,f),1) for V in(100,120)}) for f in(4,5,6)}
# 6 ---------------------------------------------------------------- integrated model
Uoc=lambda s:322.397+1.29836*s-.0184756*s*s+.000143235*s**3;Ri=lambda s:.0806969-.000281326*s+1.66726e-6*s*s;Q=167.79
def integ(c,s0,km,on=10.,T=None,dt=.1,log=False,Pc=None):
    s,t,tg,te=float(s0),0.,None,tc(c,km);Pc=Pc or P[c];tr=[]
    while t<te-1e-9:
        if tg is None and (s<=on or (T and t>=T+1.)):tg=t
        g=0. if tg is None else PG*min(1,max(0,(t-tg-.5)/1.3));w=(Pc-g)*1000;u,r=Uoc(s),Ri(s);I=(u-np.sqrt(u*u-4*r*w))/2/r
        if log:tr.append((t,s,I,u-r*I,g,r))
        s-=I*dt/36/Q;t+=dt
    return (s,np.array(tr)) if log else s
runs=[('A','SOC10',{},V8+'P_100_6_S10.json'),('A','SOC10+H35T60',dict(T=60),V8+'P_100_6_S10W35.json'),('A','SOC15',dict(on=15.),DS+'DS_P_100_6_SOC15.json'),('B','SOC10',{},V8+'P_120_4_S10.json'),('B','SOC10+H35T60',dict(T=60),V8+'P_120_4_S10W35.json'),('B','SOC15',dict(on=15.),DS+'DS_P_120_4_SOC15.json'),('C','SOC10+H35T60',dict(T=60),DS+'DS_P_100_G56_H35_T60.json'),('C','SOC10+H45T60',{},DS+'DS_P_100_G56_H45_T60.json')]
z=[];da={}
for c,n,k,f in runs:
    j=J(f);a=integ(c,j['SOC_climb_start'],20,**k);z.append(dict(case=c,rule=n,integrated=r2(a,3),cruise_m_end_of_climb=r2(j['SOC_before_accel'],3),diff=r2(a-j['SOC_before_accel'],3)))
out['integrated_model_end_of_climb']=dict(rows=z,max_abs_diff=max(abs(x['diff']) for x in z))
F=lambda c,s,km,**k:integ(c,s,km,dt=.5,**k)-acc[c]
out['integrated_model']=dict(same_result_entry_SOC={c:r2(brentq(lambda s:F(c,s,20,on=15.)-F(c,s,20,T=60),15.2,19),1) for c in 'AB'},
    needed_entry_SOC={c:{km:{n:r2(brentq(lambda s:F(c,s,km,**k)-5,6,60),1) for n,k in(('SOC10',{}),('SOC15',dict(on=15.)),('SOC10+H35T60',dict(T=60)))} for km in(20,30,40)} for c in 'AB'},
    formula_needed_entry_SOC={c:{km:{n:r2(need(c,km,**k),1) for n,k in(('SOC10',{}),('SOC15',dict(on=15.)),('SOC10+H35T60',dict(T=60)))} for km in(20,30,40)} for c in 'AB'},
    entry20_A=[r2(F('A',20,20)),r2(F('A',20,20,on=15.)),r2(F('A',20,20,T=60))],T_max_s={c:r2(brentq(lambda T:F(c,SR[c],20,T=T)-5,20,400),0) for c in 'AB'},
    start_SOC_enough={c:{km:r2(brentq(lambda s:F(c,s,km,on=99.)-5,6,60),1) for km in(20,30,40)} for c in 'AB'})
# 7 ---------------------------------------------------------------- small checks
s=J('erev_thesis_20261231/CALC.json')['sensitivity'];ent=[k for k in s['A'] if k.startswith('entry')];out['gain_range']={c:dict(load_mass_generator_battery_length=[min(v[3] for k,v in s[c].items() if k not in ent),max(v[3] for k,v in s[c].items() if k not in ent)],entry_SOC_pm1=[min(s[c][k][3] for k in ent),max(s[c][k][3] for k in ent)]) for c in 'AB'}
a,b=J(V8+'P_100_6_S10.json')['SOC_after_accel'],J(DS+'DS_P_100_G56_H45_T60.json')['SOC_after_accel'];w=[float(p.wheel(100,g)) for g in(6.,5.6)];out['critical_wheel_from_runs_kW']=r2(w[1]+(5-b)*(w[1]-w[0])/(b-a),1)
_,x=integ('A',S0,20,log=True);_,y=integ('A',S0,20,T=60,log=True);I=lambda t,g:t[(t[:,4]>=25.9)==g,2].mean();D=lambda t,g:(t[:,2]*t[:,5])[(t[:,4]>=25.9)==g].mean()
los=lambda t:float((t[:,2]**2*t[:,5]).sum()*.1/3.6e6);out['why_gain_exceeds_energy']=dict(battery_A_without_and_with_generator=[r2(I(x,False),0),r2(I(x,True),0)],ohmic_drop_V=[r2(D(x,False),1),r2(D(x,True),1)],ohmic_loss_kWh=[r2(los(x),3),r2(los(y),3)],ohmic_loss_saved_as_SOC=r2((los(x)-los(y))/E),gain_integrated=r2(y[-1,1]-x[-1,1]))
(H/'EXAMINER_CHECKS.json').write_text(json.dumps(out,ensure_ascii=False,indent=1));print(json.dumps(out,ensure_ascii=False,indent=1))
