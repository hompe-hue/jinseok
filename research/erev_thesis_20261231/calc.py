"""Every calculated (not simulated) number used in the thesis, in one place.
Inputs: committed CRUISE M result summaries, the corrected design formula (../erev_supplement_20261231/predict.py) and the battery regression.
Nothing here replaces a CRUISE M run: each block says which runs it uses or extends. Usage: python calc.py  -> CALC.json"""
import sys,json,csv
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
H=Path(__file__).resolve().parent;R=H.parent;sys.path.insert(0,str(R/'erev_supplement_20261231'))
import predict as p
J=lambda f:json.loads((R/f).read_text());V8='erev_v8_20261224/results/';DS='erev_design_20261225/results/';out={}
E,PG,AUX,M0=p.E,p.PG,p.AUX,p.M0
end=lambda *a,**k:float(p.soc_end(*a,**k)[0])
# 1. formula against every climb run
runs=[('A','SOC10',100,6,dict(on=10),V8+'P_100_6_S10.json','calibration'),('A','SOC10+H35T60',100,6,dict(on=10,T=60),V8+'P_100_6_S10W35.json','check'),('A','SOC15',100,6,dict(on=15),DS+'DS_P_100_6_SOC15.json','check'),
('B','SOC10',120,4,dict(on=10),V8+'P_120_4_S10.json','calibration'),('B','SOC10+H35T60',120,4,dict(on=10,T=60),V8+'P_120_4_S10W35.json','check'),('B','SOC15',120,4,dict(on=15),DS+'DS_P_120_4_SOC15.json','check'),
('C','SOC10+H35T60',100,5.6,dict(on=10,T=60),DS+'DS_P_100_G56_H35_T60.json','check'),('C','SOC10+H45T60',100,5.6,dict(on=10),DS+'DS_P_100_G56_H45_T60.json','check')]
S0={}
out['formula_check']=[]
for c,n,V,G,k,f,u in runs:
    j=J(f);S0[V]=j['SOC_climb_start'];s=end(V,G,S0[V],20.,**k)
    out['formula_check'].append(dict(case=c,rule=n,formula=round(s,3),cruise_m=round(j['SOC_after_accel'],3),diff=round(s-j['SOC_after_accel'],3),use=u))
g=list(csv.DictReader(open(R/'erev_trigger_avl_20261224/GRID.csv')));d=[];early=0
foot={100:95.4,120:83.3}                                        # s, start of the climb in the runs
for r in g:
    for V,G,k,l in((100,6,'SOC_after_100_6','latch_100_6_s'),(120,4,'SOC_after_120_4','latch_120_4_s')):
        if float(r[l])<foot[V]:early+=1;continue                 # started during the run-up: outside the formula's assumption
        d.append(end(V,G,S0[V],20.,on=10,T=float(r['seconds']))-float(r[k]))
out['grid_check']=dict(n=len(d),started_before_climb=early,max_abs_diff=round(float(np.abs(d).max()),3))
# 2. limits of T and H
def tmax(V,G,s0,km=20.,floor=5.):
    P=float(p.wheel(V,G))/p.REF[V]['eta']+AUX;tc=km/V*3600;return tc-1.15-1.-(P*tc-3600*E*(s0-floor-p.REF[V]['acc']))/PG
out['T_max_s']={'A':round(tmax(100,6,S0[100]),1),'B':round(tmax(120,4,S0[120]),1)}
out['T_max_from_runs_s']={}
for k in('100_6','120_4'):
    o=[]
    for h in('25','30','35','40','45'):
        a,b=[next(float(r['SOC_after_'+k]) for r in g if r['kW']==h and r['seconds']==t) for t in('60','90')];o.append(round(60+(a-5)/((a-b)/30),1))
    out['T_max_from_runs_s'][k]=o
def crit(V,s0,km,on=10.,floor=5.):
    a,b=0.,14.
    for _ in range(60):
        m=(a+b)/2;a,b=(m,b) if end(V,m,s0,km,on=on)>floor else (a,m)
    return float(p.wheel(V,a)),a
out['critical_wheel_kW']={V:{km:[round(x,2) for x in crit(V,15.,km)] for km in(10,15,20,25,29,30,34,40)} for V in(100,120)}
out['critical_wheel_kW_entry_as_run']={V:round(crit(V,S0[V],20)[0],2) for V in(100,120)}
out['flat_wheel_kW']={V:round(float(p.wheel(V,0.)),2) for V in(80,100,110,120,130,131.3,140)}
out['grade_at_35kW']={V:round((35-float(p.wheel(V,0.)))/((float(p.wheel(V,1.))-float(p.wheel(V,0.)))),2) for V in(80,100,110,120,130)}
out['load_flat_120_kW']=round(float(p.wheel(120,0.))/p.REF[120]['eta']+AUX,2);out['wheel_kW_held_by_generator']={V:round((PG-AUX)*p.REF[V]['eta'],1) for V in(100,120)}
# 3. entry SOC, climb length, equal margin
rules={'SOC10':dict(on=10),'SOC15':dict(on=15),'SOC10+H35T60':dict(on=10,T=60),'SOC30':dict(on=30)}
def need(V,G,km,**k):
    a,b=5.,100.
    for _ in range(60):
        m=(a+b)/2;a,b=(m,b) if end(V,G,m,km,**k)<5 else (a,m)
    return b
case={'A':(100,6),'B':(120,4)}
out['entry_SOC']={c:{s:{n:round(end(V,G,s,20.,**k),2) for n,k in rules.items()} for s in(13,14,15,16,17,18,20,22,25,30)} for c,(V,G) in case.items()}
out['needed_entry_SOC']={c:{km:{n:round(need(V,G,km,**k),2) for n,k in rules.items()} for km in(5,10,11,12,15,20,25,30,40)} for c,(V,G) in case.items()}
out['same_result_entry_SOC']={}
for c,(V,G) in case.items():
    a,b=15.,20.
    for _ in range(60):
        m=(a+b)/2;a,b=(m,b) if end(V,G,m,20.,on=15)>end(V,G,m,20.,on=10,T=60) else (a,m)
    out['same_result_entry_SOC'][c]=round(a,2)
drop={c:float((p.wheel(V,G)/p.REF[V]['eta']+AUX)*61/3600/E) for c,(V,G) in case.items()};out['SOC_used_before_wheel_start']={c:round(x,3) for c,x in drop.items()}
# 4. electric range: computed by range_from_trace.py from the load history of the cycle runs
RG=json.loads((H/'RANGE.json').read_text());out['electric_range_km']={c:RG[c]['range_km'] for c in RG};w=RG['WLTC']['range_km'];out['km_per_SOC_point_WLTC']=round((w['10']-w['15'])/5,2)
# 5. sensitivity of case A and B at the entry SOC of the runs
def sens(V,G):
    b=dict(V=V,G=G,S0=S0[V],km=20.,Pf=1.,PG=PG,E=E,daux=0.,dm=0.,late=0.)
    def one(q,**k):
        r=p.REF[V];P=float(p.wheel(V,q['G'],q['dm']))/r['eta']*q['Pf']+AUX+q['daux'];tc=q['km']/V*3600
        ts=min(max((q['S0']-k['on'])*q['E']/P*3600,0),k['T']+1. if 'T' in k else 1e9)
        a=r['acc']*E/q['E']*q['Pf']*(M0+q['dm'])/M0+q['daux']*10/3600/q['E']+(PG-q['PG'])*10/3600/q['E']
        return q['S0']-(P*tc-q['PG']*max(tc-ts-1.15-q['late'],0))/3600/q['E']-a
    v={'base':{},'aux +3 kW':dict(daux=3.),'payload +300 kg':dict(dm=300.),'drive power +5 %':dict(Pf=1.05),'drive power -5 %':dict(Pf=.95),'grade +0.5 %p':dict(G=G+.5),'grade -0.5 %p':dict(G=G-.5),'generator 24 kW':dict(PG=24.),'generator 28 kW':dict(PG=28.),
    'capacity -10 %':dict(E=.9*E),'rated output 60 s late':dict(late=60.),'entry SOC +1 %p':dict(S0=S0[V]+1),'entry SOC -1 %p':dict(S0=S0[V]-1),'genset mass +60 kg':dict(dm=60.),'genset mass -60 kg':dict(dm=-60.),'climb 15 km':dict(km=15.),'climb 25 km':dict(km=25.)}
    o={}
    for n,c in v.items():
        q={**b,**c};x=[one(q,on=10),one(q,on=10,T=60),one(q,on=15)];o[n]=[round(y,2) for y in x]+[round(x[1]-x[0],2)]
    return o
out['sensitivity']={'columns':['SOC10','SOC10+H35T60','SOC15','gain'],**{c:sens(*case[c]) for c in case}}
# 6. upper limit of T under the same changes, and the battery drain of flat driving at the WLTC top speed
def tmax_sens(V,G):
    b=dict(V=V,G=G,S0=S0[V],km=20.,Pf=1.,PG=PG,E=E,daux=0.,dm=0.,late=0.);o={}
    for n,c in dict({'base':{},'aux +1 kW':dict(daux=1.),'aux +2 kW':dict(daux=2.),'aux +3 kW':dict(daux=3.),'payload +100 kg':dict(dm=100.),'payload +300 kg':dict(dm=300.),'drive power +5 %':dict(Pf=1.05),'drive power -5 %':dict(Pf=.95),'grade +0.5 %p':dict(G=G+.5),'grade -0.5 %p':dict(G=G-.5),'generator 24 kW':dict(PG=24.),'generator 28 kW':dict(PG=28.),
        'capacity -10 %':dict(E=.9*E),'rated output 60 s late':dict(late=60.),'entry SOC 16 %':dict(S0=16.),'entry SOC 14 %':dict(S0=14.),'climb 15 km':dict(km=15.),'climb 25 km':dict(km=25.)}).items():
        q={**b,**c};r=p.REF[V];P=float(p.wheel(V,q['G'],q['dm']))/r['eta']*q['Pf']+AUX+q['daux'];tc=q['km']/V*3600
        a=r['acc']*E/q['E']*q['Pf']*(M0+q['dm'])/M0+q['daux']*10/3600/q['E']+(PG-q['PG'])*10/3600/q['E']
        o[n]=round(tc-1.15-q['late']-1.-(P*tc-3600*q['E']*(q['S0']-5.-a))/q['PG'],0)
    return o
out['T_max_sensitivity_s']={c:tmax_sens(*case[c]) for c in case}
P_=float(p.wheel(131.3,0.))/p.REF[120]['eta']+AUX;out['flat_131.3']={'load_kW':round(P_,1),'battery_kW':round(P_-PG,1),'min_per_SOC_point':round(E/(P_-PG)*60,1)}
P_=float(p.wheel(120,0.))/p.REF[120]['eta']+AUX;out['flat_120']={'load_kW':round(P_,2)}
(H/'CALC.json').write_text(json.dumps(out,ensure_ascii=False,indent=1));print(json.dumps(out,ensure_ascii=False,indent=1))
