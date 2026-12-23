import sys;sys.path.insert(0,'dir')
from opt import *
# closed-loop SOC-threshold sim, 0.1 s, FMU delay .5 s, ramp 20
def loop(L,on,off,Pg=26):
    s=16.;st=0;tl=None;g=0.;out=[];mn=16;E=0;ts=None
    for i,l in enumerate(L):
        t=i*dt
        if not st and s<=on: st=1;tl=t;ts=(t,s) if ts is None else ts
        elif st and s>=off: st=0
        tgt=Pg if st and t-tl>=.5 else 0
        g=min(tgt,g+20*dt) if tgt>g else max(tgt,g-50*dt)
        u=np.interp(s,Us,Uv);r=np.interp(s,Rs,Rv);P=(l-g)*1000
        I=2*P/(u+np.sqrt(u*u-4*r*P));s-=I*dt/3600/Q*100;mn=min(mn,s);E+=g*dt/3600
    return dict(start=ts,end=round(s,3),min=round(mn,3),gen=round(E,3))
for v,g,ths in((100,4,(5.1,5.2,5.3,5.4)),(120,4,(9.2,9.3,9.4,9.5,9.6)),(120,6,(15.6,15.7,15.8,15.9))):
    t=pd.read_csv(f'cases/E_{v}_{g}_S0/result/ALIGNED_TRACE.csv').iloc[:72000];L=t.load_kW.values.reshape(-1,10).mean(1)
    for th in ths:print(v,g,th,loop(L,th,th+3))
    print('  known: S0',loop(L,6,8),'S2',loop(L,15,18))
