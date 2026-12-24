import os,sys,json;os.chdir('/home/claude/work');sys.path.insert(0,'/home/claude/work')
from v8_proc import *
from scipy.ndimage import maximum_filter1d as mx,minimum_filter1d as mn
PO=json.load(open('/mnt/user-data/outputs/EREV_V8_20261223/OVERTAKE_PROTOCOL.json'));CO={c['case']:c for c in PO['cases']}
def over(n):
    c=CO[n];d=trace(n);l=logok(n);t=d.t.to_numpy();s=d.soc.to_numpy();pb=-d.Pbat.to_numpy();pg=d.Pgen.to_numpy()/1000;ld=(d.Pmot+d.Paux).to_numpy()
    i=int(np.argmax(d.grade.to_numpy()>c['G']*.5));ts,te=c['t_accel_start'],c['t_accel_end'];at=lambda y,x:float(np.interp(x,t,y))
    g=np.arange(t[0],t[-1]+.01,.1);T=np.interp(g,t,d.vd.to_numpy());out=(d.v.to_numpy()>np.interp(t,g,mx(T,21))+3.2187)|(d.v.to_numpy()<np.interp(t,g,mn(T,21))-3.2187)
    a=(t>=ts)&(t<=te+1);w=(d.PwFL+d.PwFR).to_numpy()/1000;t5=cross(t,s,5.);x=d.x.to_numpy();gg=np.flatnonzero(pg>25)
    ck={'log':l['written'] and l['errors']==0,'end':abs(t[-1]-c['T'])<1e-6,'soc0':abs(s[0]-c['soc0'])<1e-4,'balance':float(np.abs(pb+pg-ld).max())<=.1,'request_OR':bool((((d.reqS>=.5)|(d.reqP>=.5)).astype(float)==d.req).all()),'source_cap':pg.max()<=26.1}
    r=dict(case=n,SOC_climb_start=s[i],climb_km_at_accel=at(x,ts)-x[i],SOC_before_accel=at(s,ts),SOC_after_accel=at(s,te),gen_start_s_after_climb=float(t[gg[0]]-t[i]) if len(gg) else None,SOC5_min_after_climb=None if t5 is None else (t5-t[i])/60,
      battery_peak_kW=float(pb[a].max()),load_peak_kW=float(ld[a].max()),gen_kW_during_accel=float(pg[a].mean()),battery_energy_accel_SOC=at(s,ts)-at(s,te),available_kW_model=float(d.Pavail[a].min()),speed_reached=float(d.v[a].max()),speed_dev_max=float(np.abs(d.vd-d.v)[a].max()),speed_ok=not bool(out[a].any()),gen_kWh=float(d.Egen.iloc[-1]/3.6e6),checks={k:bool(v) for k,v in ck.items()})
    r['pass']=bool(r['SOC_after_accel']>=5 and r['speed_ok']);r['valid']=all(r['checks'].values());r={k:(float(v) if isinstance(v,np.floating) else v) for k,v in r.items()}
    json.dump(r,open(f'v8res/{n}.json','w'),indent=1);d.to_csv(f'v8res/{n}.csv.gz',index=False);print({k:(round(v,3) if isinstance(v,float) else v) for k,v in r.items()});return r
