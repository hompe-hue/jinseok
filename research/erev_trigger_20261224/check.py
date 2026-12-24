"""Python 3.10+. Optional path to V8 CSV/CSV.GZ exports. First wheel request only."""
from pathlib import Path
import csv,json,sys,math,gzip
here=Path(__file__).resolve().parent
base=here.parent/'erev_v8_20261224'
def read(f):return json.loads(f.read_text(encoding='utf8'))
def save(n,rows):
    with (here/n).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)
def detect(t,w,k,d):
    start=None
    for x,y in zip(t,w):
        if y<=k:start=None
        elif start is None:start=x
        if start is not None and x-start+1e-9>=d:return x
    return None
assert detect(range(60),[36]*60,35,60) is None
assert detect(range(61),[36]*61,35,60)==60
assert detect(range(61),[36]*30+[35]+[36]*30,35,60) is None
assert detect([0,.1,.2,.3],[36]*4,35,.3)==.3
records={}
for c in read(base/'MAIN_PROTOCOL.json')['cases']:
    name=c['case'];r=read(base/'results'/(name+'.json'))
    assert r['valid'] and r['case']==name
    records[name]=r
normal=[r for n,r in records.items() if n.startswith('D_')]
grade=[r for n,r in records.items() if n.startswith('C_') and r['pth_kW']==35]
assert len(normal)==12 and all(r['pth_kW']==25 and not r['wheel_latch_ever'] for r in normal)
assert len(grade)==4 and all(r['wheel_latch_ever'] for r in grade)
summary=[]
for r in normal+grade:
    summary.append(dict(case=r['case'],kW=r['pth_kW'],wheel_latch=r['wheel_latch_ever'],all_starts=r['starts'],max_60sample_mean_kW=r.get('wheel_60s_max_kW'),grade_mean_kW=r.get('wheel_climb_kW'),above25gen_after_grade_s=r['gen_start_s']-r['climb_s'] if r['kind']=='climb' else None))
save('observations.csv',summary)
bounds={r['route']:float(r['latest_full_gen_s']) for r in csv.DictReader((here.parent/'erev_pack_screen_20261224/screen.csv').open()) if float(r['fraction'])==1}
maxmean=max(r['wheel_60s_max_kW'] for r in normal)
grid=[]
for k in (25,30,35,40,45):
    for d in (15,30,60,90):
        grid.append(dict(kW=k,seconds=d,standard_cycles='observed_off' if (k,d)==(25,60) else ('implied_off' if d>=60 else 'need_trace'),
            grade_first_wheel_request='observed' if (k,d)==(35,60) else ('implied_on_same_trace' if k<=35 and d<=60 else 'need_trace'),
            max_consecutive_samples_bound=math.floor(60*maxmean/k) if k>maxmean else None))
save('grid.csv',grid)
print(maxmean,bounds)
if len(sys.argv)>1:
    rows=[]
    for path in sorted(Path(sys.argv[1]).glob('*.csv*')):
        n=path.name.split('.')[0]
        if n not in records:continue
        with (gzip.open if path.suffix=='.gz' else open)(path,'rt',encoding='utf-8-sig') as f:
            pairs=[(float(x['t']),float(x['wheel'])/1000) for x in csv.DictReader(f)]
        t,w=zip(*pairs)
        assert t[0]==0 and all(math.isfinite(v) and v>=0 for v in w)
        dt=t[1]-t[0]
        assert dt>0 and all(abs(y-x-dt)<1e-5 for x,y in zip(t,t[1:]))
        definition=next(c for c in read(base/'MAIN_PROTOCOL.json')['cases'] if c['case']==n)
        assert abs(t[-1]-definition['T'])<1e-5
        for q in grid:
            k,d=q['kW'],q['seconds']
            rows.append(dict(case=n,kW=k,seconds=d,dt_s=dt,first_sampled_wheel_request_s=detect(t,w,k,d)))
    if not rows:raise ValueError('No matching V8 case traces')
    save('sampled_only.csv',rows)
