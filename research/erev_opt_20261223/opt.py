import json,numpy as np,pandas as pd
p=json.load(open('/home/claude/jinseok/research/erev_cases_20261223/PACK_INPUTS.json'));Q=p['pack_capacity_Ah'];c=p['curves']
f=lambda k:(np.array(c[k]['soc_percent']),np.array(c[k]['value']))
Us,Uv=f('IdleVoltage');Rs,Rv=f('OhmicResistanceDischarge')
dt=.1
def sim(L,G,s=16.):
    S=np.empty(len(L)+1);S[0]=s
    for i,(l,g) in enumerate(zip(L,G)):
        u=np.interp(s,Us,Uv);r=np.interp(s,Rs,Rv);P=(l-g)*1000
        I=2*P/(u+np.sqrt(max(u*u-4*r*P,0)));s-=I*dt/3600/Q*100;S[i+1]=s
    return S
def gen(n,t0,Pg=26):
    t=np.arange(n)*dt+dt/2;return np.clip((t-t0-.5)*20,0,Pg)
if __name__=='__main__':
    for v,g in((100,4),(120,4),(120,6)):
        for s in('S0','S1','S2','S4'):
            import os
            fn=f'cases/E_{v}_{g}_{s}/result/ALIGNED_TRACE.csv'
            if not os.path.exists(fn):continue
            t=pd.read_csv(fn).iloc[:72000];b=lambda x:x.values.reshape(-1,10).mean(1)
            L=b(t.load_kW);S=sim(L,b(t.generation_kW));print(v,g,s,'check end SOC model %.3f actual %.3f'%(S[-1],pd.read_csv(fn).SOC_pct.iloc[-1]))
        n=len(L)
        S=sim(L,gen(n,0));print('  start t=0: end %.3f min %.3f gen %.3f'%(S[-1],S.min(),gen(n,0).sum()*dt/3600))
        if S.min()<5:continue
        a,b_=0,720
        for _ in range(30):
            m=(a+b_)/2
            if sim(L,gen(n,m))[-1]>=5:a=m
            else:b_=m
        S=sim(L,gen(n,a));print('  LATEST start %.1fs at SOC %.2f, gen %.3f, end %.3f min %.3f'%(a,S[int(a/dt)],gen(n,a).sum()*dt/3600,S[-1],S.min()))
        if g==6:
            for T in(700,720,800,900):
                L2=np.r_[L,np.full(int(300/dt),L[-1000:].mean())];S=sim(L2,gen(len(L2),0));k=np.argmax(S<5)
            print('  max sustained after 120s with t=0 start: %.0fs'%(k*dt-120))
            for Pg in(30,35,36,38):
                S=sim(L2,gen(len(L2),0,Pg));print('   15min Pg',Pg,'end %.2f'%S[-1])
