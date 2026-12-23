import sys,re,json,csv,shutil;sys.path[:0]=['/home/claude/work','/home/claude/work/proto']
from decode import *;import evaluate_case as ev
umap={'power~kW':'kW'}
def exports(res,out):
    c,get=load(res);out=Path(out);shutil.rmtree(out,ignore_errors=True);out.mkdir(parents=True)
    M=json.load(open('/home/claude/work/units.json'));H=json.load(open('/home/claude/work/heads.json'))
    for n,cols in H.items():
        if n=='Generator':cols=sorted(k for k in c if k.endswith('(Generator Monitor)'))
        fr={};us=['s']
        for a in cols:
            t,x,bu,yu=get(a)
            if not fr:fr['Time']=np.round(t,6)
            fr[a]=x;us.append('m' if yu=='length~m' else M.get(bu+'|'+yu,{'acceleration~m_s2':'m/s^2','dimensionless~no':'-'}.get(yu,yu.split('~')[-1])))
        with open(out/(n+'.csv'),'w',newline='') as f:
            w=csv.writer(f,lineterminator='\n');w.writerow(['Time']+cols);w.writerow(us);pd.DataFrame(fr).to_csv(f,index=False,header=False)
def go(res,name,strat,V,G,lim):
    exports(res,f'cases/{name}/exports');r=ev.evaluate(Path(f'cases/{name}/exports'),strat,Path(f'cases/{name}/result'),V,G,lim)
    bad=[k for k,v in r['integrity_checks'].items() if not v];o=r['mission_outcome']
    tr=pd.read_csv(f'cases/{name}/result/ALIGNED_TRACE.csv');m=tr.time_s>=120
    s=dict(case=name,strategy=strat,V=V,G=G,limit=lim,status=r['status'],failed=bad,checks=len(r['integrity_checks']),SOC_end=r['initial_end_SOC_pct'][1],SOC5_s=o['SOC5_reference_time_s'],starts=r['starts'],gen_kWh=r['phase_energy']['whole']['generator_terminal_kWh'],bat_kWh=r['phase_energy']['whole']['battery_terminal_kWh'],load_kWh=r['phase_energy']['whole']['load_terminal_kWh'],
      v_min=float(tr.actual_speed_kmh[m].min()),speed_fail=o['persistent_speed_failure_atleast2kmh_1s'],wheel_short=o['goal_reference_wheel_shortfall_over1kW_0p1s'],short_s=float((tr.wheel_shortfall_kW[m]>1).sum()*.01),short_max_kW=float(tr.wheel_shortfall_kW[m].max()),I2R=r['I2R_kWh'],OCV=r['OCV_draw_kWh'])
    json.dump(s,open(f'cases/{name}/SUMMARY.json','w'),indent=1);return s
