"""TR job analysis. Reads one finished CRUISE M job (no CSV export, no AVL call) and applies the V8 functions unchanged.
Needs the V8 code folder, the two V8 protocols and the raw job folder; paths are arguments. Nothing here replaces a CRUISE M run."""
import sys,json,hashlib,re,html
from pathlib import Path
import numpy as np
def longest_run(t,w,th):
    best=0.;runs=[];s=None
    for i in range(len(t)):
        if w[i]>th:
            if s is None:s=t[i] if i==0 else float(np.interp(th,[w[i-1],w[i]],[t[i-1],t[i]]))
        elif s is not None:
            e=float(np.interp(-th,[-w[i-1],-w[i]],[t[i-1],t[i]]));runs.append((s,e));s=None
    if s is not None:runs.append((s,float(t[-1])))
    return runs
def analyze(row,root,work,tmpl=None):
    sys.path.insert(0,str(work));import v8_read,v8_proc,v8_over
    job=row['job'];src=row['source'];reuse=row['action']!='RUN';folder=src if reuse else job
    v8_read.ROOT=str(root)+'/{}/REEV_MBE.Cycle_Run.ANL61905060/'
    H=row['kW']*1000. or 1e9;T=float(row['seconds'] or 60);cyc=src.startswith('D_')
    c=dict((v8_proc.CA if cyc else v8_over.CO)[src]);c.update(case=folder,pth_W=H);(v8_proc.CA if cyc else v8_over.CO)[folder]=c
    d=v8_read.trace(folder);r0=v8_proc.proc(folder) if cyc else v8_over.over(folder)
    t=d.t.to_numpy();w=d.wheel.to_numpy();pg=d.Pgen.to_numpy()/1000;x=d.x.to_numpy();s=d.soc.to_numpy();dt=float(np.median(np.diff(t)))
    first=lambda m:(int(np.flatnonzero(m)[0]) if m.any() else None);tt=lambda i:None if i is None else float(t[i])
    ip=first(d.reqP.to_numpy()>.5);iss=first(d.reqS.to_numpy()>.5);ig=first(pg>.05);i25=first(pg>=25)
    runs=longest_run(t,w,H);long_=max([b-a for a,b in runs],default=0.);cand=[a+T for a,b in runs if b-a>=T-dt]
    pred=min(cand) if cand else None
    ok=(ip is None and long_<T+2*dt) or (ip is not None and pred is not None and abs(t[ip]-pred)<=2*dt+.1)
    checks=dict(r0['checks']);checks['wheel_latch_ON_time_matches_rule']=bool(ok);checks['initial_SOC_row']=abs(s[0]-row['soc0'])<1e-4;checks['end_time_row']=abs(t[-1]-row['end_s'])<1e-6
    log=open(v8_read.ROOT.format(folder)+'log/cruise.log',errors='replace').read()
    warns=[re.sub(r'\s+',' ',q)[:200] for q in log.splitlines() if q.startswith('[warning]')]
    kinds={}
    for q in warns:
        k=re.sub(r'\[warning\]\[(.*?)\]','',q);k=re.sub(r'[-+]?\d[\d.e+-]*','#',k).strip()[:120];kinds[k]=kinds.get(k,0)+1
    load=v8_read.load(v8_read.ROOT.format(folder)+'results')
    if 'Electric power (Range Extender/Generator)' in load[0]:
        try:
            _,p,u,_=load[1]('Electric power (Range Extender/Generator)');re_max=float(np.abs(p).max());checks['native_range_extender_off']=re_max<1.
        except FileNotFoundError:re_max=None
    asix=Path(v8_read.ROOT.format(folder))/'input/model.asix'
    if asix.is_file():
        m=[html.unescape(q) for q in re.findall(r'<main_code t="string" v="([^"]*s1_wheel[^"]*)"',asix.read_text(encoding='utf8',errors='replace'))];m=[q for q in m if 'realTime' in q and 'y[9]' in q]
        n=r'([0-9.]+)\s*\)';got=[float(re.search(r'if\s*\(s1_wheel\s*'+k+r'\s*'+n,m[0])[1]) for k in '><']+[float(q) for q in re.findall(r'if\s*\(realTime\s*-\s*y\[9\][^)]*?>=\s*'+n,m[0])]
        checks['executed_input_has_H_and_T']=len(m)==1 and got==[H,H-5000.,T,60.]
    elif not reuse:checks['executed_input_has_H_and_T']=False
    st=float(d.starts.max());gk=float(d.Egen.iloc[-1]/3.6e6);FU=v8_proc.FU
    out=dict(seq=row['seq'],job=job,source=src,new_run=not reuse,route=src.rsplit('_',1)[0],kW=row['kW'],seconds=row['seconds'],end_s=row['end_s'],soc0=row['soc0'],sample_s=dt,
     wheel_latch_first_ON_s=tt(ip),wheel_latch_ON_count=int((np.diff(d.reqP.to_numpy())>.5).sum()),wheel_latch_ON_total_s=float(((d.reqP>.5)*dt).sum()),
     soc_latch_first_ON_s=tt(iss),generation_first_s=tt(ig),generation_first_km=None if ig is None else float(x[ig]-x[0]),distance_observed_km=float(x[-1]-x[0]),SOC_at_first_generation=None if ig is None else float(s[ig]),
     generation_26kW_reached_s=tt(i25),generation_time_s=float((pg>.05).sum()*dt),generation_kWh=gk,starts=st,
     SOC_end=float(s[-1]),SOC_min=float(s.min()),fuel_est_g=FU['g_per_kWh_net_DC']*gk+FU['start_g']*st,longest_wheel_over_H_s=long_,wheel_over_H_predicted_ON_s=pred,longest_over_25kW_s=max([b-a for a,b in longest_run(t,w,25e3)],default=0.),wheel_max_kW=float(w.max()/1000),battery_discharge_max_kW=float(-d.Pbat.min()/1000 if abs(d.Pbat).max()>1e3 else -d.Pbat.min()))
    if cyc:out.update({k:r0[k] for k in('load_kWh','Wh_per_km','dOCV_kWh','fuel_corr_g','L100_corr','speed_outside_2mph_1s_share','rtf')});out['goal']='wheel latch never ON';out['goal_met']=ip is None
    else:
        out.update({k:r0[k] for k in('SOC_climb_start','climb_km_at_accel','SOC_before_accel','SOC_after_accel','gen_start_s_after_climb','SOC5_min_after_climb','battery_peak_kW','load_peak_kW','speed_reached','speed_dev_max','speed_ok')})
        out['native_wheel_first_over_25kW_s']=tt(first(w>25e3));out['goal']='SOC>=5 % at end of acceleration and target speed followed';out['goal_met']=bool(r0['pass'])
    out['checks']={k:bool(v) for k,v in checks.items()};out['valid']=all(out['checks'].values());out['log_warnings_by_kind']=kinds
    base=Path(v8_read.ROOT.format(folder));out['raw_sha256']={str(p.relative_to(base)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(base.rglob('*')) if p.is_file()}
    return out,d
