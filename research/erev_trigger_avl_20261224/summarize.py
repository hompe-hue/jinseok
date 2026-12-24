"""Grid summary from results/*.json. Applies the pre-fixed screening rule in README section 3. No simulation."""
import json,csv
from pathlib import Path
D=Path(__file__).resolve().parent;R={x['job']:x for x in(json.loads(p.read_text(encoding='utf8')) for p in(D/'results').glob('TR_*.json'))}
def combos():
    out=[]
    order=[(35,60)]+[(h,t) for t in(60,30,15,90) for h in(25,30,35,40,45) if (h,t)!=(35,60)]
    for i,(h,t) in enumerate(order):
        d,a,b=[R.get(f'TR_{r}_W{h}_T{t}') for r in('D_WLTC','P_100_6','P_120_4')]
        if not(d and a and b):continue
        out.append(dict(order=i,kW=h,seconds=t,WLTC_latch_count=d['wheel_latch_ON_count'],WLTC_latch_first_s=d['wheel_latch_first_ON_s'],WLTC_starts=d['starts'],
          SOC_after_100_6=a['SOC_after_accel'],SOC_after_120_4=b['SOC_after_accel'],latch_100_6_s=a['wheel_latch_first_ON_s'],latch_120_4_s=b['wheel_latch_first_ON_s'],
          latch_before_climb=bool(a['wheel_latch_first_ON_s']<97 or b['wheel_latch_first_ON_s']<85),fuel_P_sum_g=a['fuel_est_g']+b['fuel_est_g'],min_end_SOC=min(a['SOC_end'],b['SOC_end']),
          feasible=d['goal_met'] and a['goal_met'] and b['goal_met']))
    return out
def select(c):
    f=[x for x in c if x['feasible']];return min(f,key=lambda x:(round(x['fuel_P_sum_g'],6),-x['min_end_SOC'],x['order'])) if f else None
if __name__=='__main__':
    c=combos()
    with(D/'GRID.csv').open('w',newline='',encoding='utf8') as f:w=csv.DictWriter(f,fieldnames=list(c[0]),lineterminator='\n');w.writeheader();w.writerows(c)
    for x in sorted(c,key=lambda x:(x['seconds'],x['kW'])):print(x['seconds'],x['kW'],'WLTC',x['WLTC_latch_count'],'SOC',round(x['SOC_after_100_6'],2),round(x['SOC_after_120_4'],2),'latch',x['latch_100_6_s'],x['latch_120_4_s'],'fuel',round(x['fuel_P_sum_g'],1),x['feasible'])
    print(len(c),'of 20 combinations; selected',select(c))
