"""Electric range from a full charge to the generator start SOC.
range(s_on) = (1/e_c) * integral from s_on to 100 % of eta_b(s) * Uoc(s) * Q/1e5 ds
e_c    drive + auxiliary energy per km of the cycle [kWh/km]
eta_b  the same load history supplied by the battery alone at SOC s: load energy / open-circuit energy (Uoc, R from the regression used in the model)
The load history (1 s samples of the CRUISE M runs D_<cycle>_S10W25) stays outside the repository; pass its folder as the argument. Writes RANGE.json.
This replaces the values of 2026-12-24 (381/302/220 km for WLTC), whose discharge efficiency could not be reproduced; the difference is 0.5 % or less."""
import sys,json
from pathlib import Path
import numpy as np,pandas as pd
U=lambda s:322.397+1.29836*s-.0184756*s**2+.000143235*s**3
R=lambda s:.0806969-.000281326*s+1.66726e-6*s**2
Q=167.79;S=np.arange(5,100.01,.5);out={}
for c in('WLTC','US06','FTP75','HWFET'):
    d=pd.read_csv(Path(sys.argv[1])/f'D_{c}_S10W25.csv.gz');P=d.Pload.to_numpy()*(1000 if abs(d.Pload).max()<1e3 else 1);t=d.t.to_numpy();E=np.trapezoid(P,t);v=d.v.to_numpy()
    km=json.loads((Path(__file__).resolve().parent.parent/f'erev_v8_20261224/results/D_{c}_S10W25.json').read_text())['km'];e=E/3.6e6/km
    eta=np.array([E/np.trapezoid(U(s)*(U(s)-np.sqrt(U(s)**2-4*R(s)*P))/2/R(s),t) for s in S]);f=eta*U(S)*Q/1e5/e
    def rng(on):x=np.linspace(on,100,4001);return float(np.trapezoid(np.interp(x,S,f),x))
    out[c]=dict(e_kWh_per_km=round(e,6),eta_b={int(s):round(float(np.interp(s,S,eta)),5) for s in range(10,101,10)},range_km={str(s):round(rng(s),1) for s in(10,13.5,15,18.5,20,23.5,28.5,30,50)},curve_km={str(s):round(rng(s),2) for s in range(10,51)})
(Path(__file__).with_name('RANGE.json')).write_text(json.dumps(out,indent=1));print(json.dumps(out,indent=1))
