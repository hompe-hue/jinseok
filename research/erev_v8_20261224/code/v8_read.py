"""Read a V7 CRUISE M result folder and run the integrity checks that apply to every case."""
import re,json,numpy as np,pandas as pd
from pathlib import Path
from decode import load
ROOT='/mnt/user-data/uploads/CRUISEM/EREV_V8_20261223/simulation/{}/REEV_MBE.Cycle_Run.ANL61905060/'
def trace(name):
    c,get=load(ROOT.format(name)+'results');o={}
    def g(k):
        kk=[q for q in c if q.split('/',1)[-1].startswith(k+' (') or q.startswith(k+' (')];assert len(kk)==1,(k,kk);t,x,u,y=get(kk[0]);o.setdefault('t',t);assert len(t)==len(o['t']);return x,y
    out={}
    for k,q in dict(soc='SoC',Pbat='Power',I='Current',U='Voltage',Pmot='Motor DC Actual',Paux='Consumer Power Total',grade='Road Gradient Actual',Fgrade='Inclination Resistance Force',Pavail='Discharge Available').items():
        kk=f'In/{q} (BMS Monitor)';t,x,u,y=get(kk);o['t']=t;out[k]=x;out.setdefault('units',{})[k]=(u,y)
    for k,q in dict(v='Actual Velocity',vd='Desired Velocity',x='Distance').items():t,x,u,y=get(f'In/{q} (Vehicle Monitor)');out[k]=x;out['units'][k]=(u,y)
    for k,q in dict(Pgen='Generated W',Egen='Generated Energy J',req='Request ON',reqP='Power Request',reqS='SOC Request',wheel='Prelimit Wheel Request W',starts='Start Count',Pload='Load W').items():t,x,u,y=get(f'In/{q} (Generator Monitor)');out[k]=x;out['units'][k]=(u,y)
    for k in('FL','FR'):t,x,u,y=get(f'Mechanical/Static power (Wheel {k})');out['Pw'+k]=x;out['units']['Pw'+k]=(u,y)
    un=out.pop('units');d=pd.DataFrame(out);d.insert(0,'t',np.round(o['t'],6));d.attrs['units']=un;return d
def logok(name):
    s=open(ROOT.format(name)+'log/cruise.log',errors='replace').read();return dict(written='Result writing successful' in s,errors=len(re.findall(r'^\[(?:error|fatal)',s,re.M)),rtf=float(re.findall(r'Average real-time factor: ([\d.]+)',s)[-1]))
