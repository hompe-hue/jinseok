import pandas as pd,numpy as np
A,B,C=126.329494,.557775,.033456276;m=1757.6704
def dc(v,g): return .4+(A+B*v+C*v*v+m*9.80665*np.sin(np.arctan(g)))*v/3.6/1000/.94
# E per %SOC calibrated ONLY on E_100_4_S0 150-250s, then blind check on others
t=pd.read_csv('../cases/E_100_4_S0/result/ALIGNED_TRACE.csv');q=t[(t.time_s>=150)&(t.time_s<250)]
E1=q.battery_discharge_kW.sum()*.01/3600/(q.SOC_pct.iloc[0]-q.SOC_pct.iloc[-1]);print('kWh per %SOC',E1)
print('load',[(v,g,round(dc(v,g/100),2)) for v,g in((100,4),(120,4),(120,6))])
Pg=26
for c,v,g,x in(('E_100_4_S0',100,4,6),('E_100_4_S2',100,4,None),('E_120_4_S0',120,4,6),('E_120_4_S1',120,4,None),('E_120_6_S0',120,6,6),('E_120_6_S1',120,6,None),('E_120_6_S2',120,6,None)):
    t=pd.read_csv(f'../cases/{c}/result/ALIGNED_TRACE.csv');s0=float(t.SOC_pct[t.time_s>=120].iloc[0]);T=600/3600;P=dc(v,g/100)
    roff=P/E1;ron=(P-Pg)/E1
    if x is None: pred=s0-ron*T
    else:
        tx=(s0-x)/roff;pred=x-ron*(T-tx)
    print(c,'pred %.3f actual %.3f err %+.3f %%p'%(pred,t.SOC_pct.iloc[-1],pred-t.SOC_pct.iloc[-1]))
print('required reserve %p above floor, by climb height (gen 26), pack scale')
for v,g in((100,4),(120,4),(120,6),(100,5)):
    for H in(300,500,800):
        T=H/(np.sin(np.arctan(g/100))*v*1000);d=dc(v,g/100)
        print(v,g,H,'min %.1f'%(T*60),[ (Eu,pg,round(max(0,d-pg)*T/Eu*100,1)) for Eu in(58,30,18) for pg in(26,40)])
print('10min',[(v,g,round((dc(v,g/100)-26)/6/E1,1)) for v,g in((100,4),(120,4),(120,6))])
