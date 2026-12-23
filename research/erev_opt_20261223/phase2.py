import sys;sys.path.insert(0,'dir')
import opt;from opt import *
def loop(L,on,off,Pg=26,k=1.):
    s=16.;st=0;tl=0;g=0.;mn=16;E=0;ts=None;hit=None
    for i,l in enumerate(L):
        t=i*dt
        if i>0 and not st and s<=on: st=1;tl=t;ts=(round(t,1),round(float(s),2)) if ts is None else ts
        elif st and s>=off: st=0
        tgt=Pg if st and t-tl>=.5 else 0
        g=min(tgt,g+20*dt) if tgt>g else max(tgt,g-50*dt)
        u=np.interp(s,Us,Uv);r=np.interp(s,Rs,Rv)/k;P=(l-g)*1000
        I=2*P/(u+np.sqrt(u*u-4*r*P));s-=I*dt/3600/(Q*k)*100;mn=min(mn,s);E+=g*dt/3600
        if hit is None and s<5:hit=round(t,1)
        if s<=0:return dict(start=ts,end='EMPTY',hit5=hit,t_empty=t)
    return dict(start=ts,end=round(float(s),3),hit5=hit,gen=round(E,3))
def load(v,g,T=720):
    t=pd.read_csv(f'cases/E_{v}_{g}_S0/result/ALIGNED_TRACE.csv').iloc[:72000];L=t.load_kW.values.reshape(-1,10).mean(1);return np.r_[L,np.full(int((T-720)/dt),L[-1000:].mean())]
if __name__=='__main__':
    print('15min 6%');L=load(120,6,1020)
    for Pg in(26,35,35.5,36):print(Pg,loop(L,16,19,Pg))
    print('2P 39kWh')
    for v,g in((100,4),(120,4)):
        L=load(v,g)
        for on in(16,)+((9.5,10,10.5,11) if v==100 else ()):print(v,g,on,loop(L,on,on+3,26,2/3))
