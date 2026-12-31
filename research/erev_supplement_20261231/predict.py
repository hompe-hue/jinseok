"""Predictions made before running. Energy balance from ../erev_design_20261225/formula.py, extended with extra auxiliary load, extra mass and a varying grade.
Correction (2026-12-31, before any supplement run): the generator model waits 0.5 s and then ramps at 20 kW/s, so 26 kW is reached 1.8 s after the request and the equivalent
delay is 0.5 + 26/20/2 = 1.15 s. The earlier formula used 5.5 s because the 10 s minimum running time had been misread as the ramp time, and it put the wheel start at T + 2 s
although the threshold is crossed 0.6 to 0.8 s after the foot of the climb (T + 1 s is used now). The simulations were never affected. td=5.5, lag=2 gives the old values."""
import sys,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'erev_design_20261225'));sys.path.insert(0,str(Path(__file__).resolve().parent))
from formula import C,U,PG,AUX,E,REF
import road
M0=1877.6704;A0=134.954285;B,CC=.557775,.033456276;g=9.80665
def wheel(V,G,dm=0.):
    "steady wheel power [kW] from the road-load coefficients of the model; the constant term is scaled by mass"
    m=M0+dm;return (A0*m/M0+B*V+CC*V*V+m*g*np.sin(np.arctan(G/100)))*V/3.6/1000
def soc_end(V,G,S0,km,on=None,T=None,daux=0.,dm=0.,acc=True,td=1.15,lag=1.):
    r=REF[V];P=wheel(V,G,dm)/r['eta']+AUX+daux;tc=km/V*3600
    ts=min(max((S0-on)*E/P*3600,0) if on is not None else 1e9,T+lag if T is not None else 1e9)
    d=r['acc'] if acc else 0.
    if acc and dm:d*=(M0+dm)/M0            # acceleration and grade work scale with mass
    if acc and daux:d+=daux*10/3600/E
    return S0-(P*tc-PG*max(tc-ts-td,0))/3600/E-d,ts,P
def drive(S0,on=10.,off=15.,H=None,T=60.,V=100.,dt=.05):
    "point model along the real road at constant speed; returns SOC at the summit, first wheel-latch time and first start time after the foot"
    x,h=road.altitude();gr=np.diff(h)/np.diff(x);v=V/3.6;eta=REF[100]['eta'];s,t,S=2000.,0.,S0;soc=whl=False;a=b=tg=tw=None;tr=[]
    while s<2000+road.SUMMIT:
        k=min(np.searchsorted(x,s,side='right')-1,len(gr)-1);P=max(wheel(V,gr[k]*100),0)
        if H:
            if P>H:
                a=t if a is None else a
                if not whl and t-a>=T:whl=True;tw=t if tw is None else tw
            else:a=None
            if whl and P<H-5:
                b=t if b is None else b
                if t-b>=60:whl=False
            else:b=None
        soc=True if S<=on else (False if S>=off else soc);req=soc or whl
        if req and tg is None:tg=t
        S-=(P/eta+AUX-(0 if not req else PG*min(1,max(0,(t-tg-.5)/1.3))))*dt/3600/E;tr.append((t,s-2000,P,S));s+=v*dt;t+=dt
    return S,tw,tg,np.array(tr)
