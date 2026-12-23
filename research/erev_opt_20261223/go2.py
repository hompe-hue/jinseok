import sys,json;sys.path[:0]=['/home/claude/work','/home/claude/work/proto2']
import process as p,re;import evaluate_opt as eo;import pandas as pd
from pathlib import Path
def judge(res,c,out=None):
    n=c['case'];p.exports(res,f'cases/{n}/exports')
    r=eo.evaluate(Path(f'cases/{n}/exports'),'O',Path(f'cases/{n}/result'),float(c['V']),float(c['G']),'M0',c['on'],c['off'],c['T'],c['cap'],c['parallel'])
    tr=pd.read_csv(f'cases/{n}/result/ALIGNED_TRACE.csv');m=tr.time_s>=120;o=r['mission_outcome'];q=tr.request_ON.diff()>0
    s=dict(case=n,on=c['on'],status=r['status'],failed=[k for k,v in r['integrity_checks'].items() if not v],goal=r['mission_goal_all_satisfied'],SOC_end=r['initial_end_SOC_pct'][1],predicted=c.get('predicted_end_SOC'),SOC5_s=o['SOC5_reference_time_s'],start_s=float(tr.time_s[q].iloc[0]) if q.any() else None,starts=r['starts'],gen_kWh=r['phase_energy']['whole']['generator_terminal_kWh'],load_kWh=r['phase_energy']['whole']['load_terminal_kWh'],v_min=float(tr.actual_speed_kmh[m].min()),short_max_kW=float(tr.wheel_shortfall_kW[m].max()))
    json.dump(s,open(f'cases/{n}/SUMMARY.json','w'),indent=1);return s
if __name__=='__main__':
    C={c['case']:c for f in Path('/mnt/user-data/outputs/EREV_Opt_20261223').glob('OPT_PHASE*.json') for c in json.load(open(f))['cases']}
    for n in sys.argv[1:]:
        B=f'/mnt/user-data/uploads/CRUISEM/EREV_Opt_20261223/simulation/{n}/REEV_MBE.Cycle_Run.ANL61905060/'
        s=judge(B+'results',C[n]);print({k:(round(v,4) if isinstance(v,float) else v) for k,v in s.items()});L=open(B+'log/cruise.log',errors='replace').read();print('log ok','Result writing successful' in L,'errors',len(re.findall(r'^\[error',L,re.M)))
