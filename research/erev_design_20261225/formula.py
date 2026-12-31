"""Design formula for the start rule of a constant-output series EREV on a sustained climb (energy balance, no simulation).
P = Pw/eta + Paux ; e = C*U/1e5 [kWh per SOC point] ; the generator gives Pg after t_start + t_d
SOC_end = S0 - (P*t_climb - Pg*(t_climb - t_start - t_d))/3600/e - d_acc
SOC start rule: t_start = (S0 - S_on)*e/P ; wheel rule: t_start = T + 2 s (threshold crossing at the foot of the climb)
Constants: C = 167.79 Ah, U = 325 V (typical pack voltage at 5-15 % SOC, not fitted), Pg = 26 kW, Paux = 0.4 kW, t_d = 5.5 s (0.5 s delay + half of the 10 s ramp).
CORRECTION 2026-12-31: t_d = 5.5 s is wrong (the 10 s minimum running time was misread as the ramp). The model needs 0.5 s + 26 kW / 20 kW/s, equivalent delay 1.15 s. This file is kept as registered; the corrected version is ../erev_supplement_20261231/predict.py.
Pw, eta and d_acc come from one V8 climb per speed, so agreement with those same climbs is not an independent check."""
C,U,PG,AUX,TD=167.79,325.,26.,.4,5.5;E=C*U/1e5
REF={100:dict(Pw=45.23,G=6.,eta=45.23/47.83,acc=.33),120:dict(Pw=47.32,G=4.,eta=47.32/50.73,acc=.385)}
M=1877.67*9.81
def wheel_kW(V,G):return REF[V]['Pw']+M*(G-REF[V]['G'])/100*V/3.6/1000
def soc_end(V,G,S0,km,on=None,T=None,Pw=None):
    r=REF[V];P=(Pw or wheel_kW(V,G))/r['eta']+AUX;tc=km/V*3600
    ts=min(max((S0-on)*E/P*3600,0) if on is not None else 1e9,T+2 if T is not None else 1e9)
    return S0-(P*tc-PG*max(tc-ts-TD,0))/3600/E-r['acc'],ts
def critical_wheel_kW(V,S0,km,on=10.,floor=5.):
    a,b=20.,70.
    for _ in range(60):
        m=(a+b)/2
        if soc_end(V,0,S0,km,on=on,Pw=m)[0]>floor:a=m
        else:b=m
    return a
def balance_wheel_kW(V):return (PG-AUX)*REF[V]['eta']
