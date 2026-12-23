"""Reconcile published summaries, not raw traces. Python 3.10+, standard library."""
from pathlib import Path
import json, csv, hashlib, math, bisect
out = Path(__file__).resolve().parent
base = out.parent / 'erev_cases_20261223'
def read(f):
    return json.loads(f.read_text(encoding='utf8'))
def write(name, rows):
    with (out/name).open('w', encoding='utf8', newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
p=read(base/'PACK_INPUTS.json')
Q=p['pack_capacity_Ah']
def curve(k,x):
    c=p['curves'][k]
    a,b=c['soc_percent'],c['value']
    assert a[0]<=x<=a[-1]
    i=max(1,bisect.bisect_left(a,x))
    return b[i-1]+(x-a[i-1])*(b[i]-b[i-1])/(a[i]-a[i-1])
def U(x):
    return curve('IdleVoltage',x)
def energy(a,b):
    knots=[a]+[v for v in p['curves']['IdleVoltage']['soc_percent'] if a<v<b]+[b]
    return sum((U(x)+U(y))*(y-x)/2 for x,y in zip(knots,knots[1:]))*Q/100000
def root(fun,target):
    a,b=5.,40.
    assert fun(a)<=target<=fun(b)
    for _ in range(45):
        mid=(a+b)/2
        if fun(mid)<target: a=mid
        else: b=mid
    return (a+b)/2
def entry(load,t):
    # Integrate discharge duration from 5% to candidate entry SOC, midpoint quadrature.
    w=(load-26)*1000
    assert w>0
    def seconds(x):
        u=U(x)
        return 36*Q*(u+math.sqrt(u*u-4*w*curve('OhmicResistanceDischarge',x)))/(2*w)
    def calc(dx):
        x,s=5.,0.
        while True:
            dt=seconds(x+dx/2)*dx
            if s+dt>=t: return x+dx*(t-s)/dt
            s+=dt
            x+=dx
    v=calc(.001)
    assert abs(v-calc(.002))<1e-5
    return v
def first(event):
    return None if event is None else event['first_time_s']
rows=[]
bounds=[]
avail=energy(5,16)
for v,g,lim in [(100,4,'M0'),(120,4,'M0'),(120,6,'M0'),(120,4,'LimA')]:
    group=[]
    for j in range(5):
        key=f'E_{v}_{g}_S{j}'+('_LimA' if lim=='LimA' else '')
        legacy=key=='E_120_4_S2'
        f=base.parent/'erev_s2_actual_20261207/RESULT.json' if legacy else base/'results'/(key+'_RESULT.json')
        r=read(f)
        checks=r['integrity_checks']
        assert r['status']=='VALID_RESEARCH_CASE' and all(checks.values()) and r['strategy']==f'S{j}'
        assert len(checks)==(22 if legacy else 23)
        a,b=r['initial_end_SOC_pct']
        assert abs(a-16)<1e-5 and abs(energy(b,a)-r['OCV_draw_kWh'])<1e-6
        m=r['mission_outcome']
        e=r['phase_energy']['whole']
        gen,bat,load=[e[k+'_terminal_kWh'] for k in ('generator','battery','load')]
        assert abs(gen+bat-load)<.001 and abs(bat+r['I2R_kWh']-energy(b,a))<=.02
        s={} if legacy else read(base/'results'/(key+'_SUMMARY.json'))
        if s:
            assert s['case']==key and s['limit']==('A' if lim=='LimA' else lim) and not s['failed']
            for k,z in [('SOC_end',b),('gen_kWh',gen),('bat_kWh',bat),('load_kWh',load),('starts',r['starts'])]:
                assert abs(s[k]-z)<1e-7
        line=dict(case=key,checks=len(checks),mission_ok=r['mission_goal_all_satisfied'],reserve_ok=m['SOC_reserve5_satisfied_entire_main'],end_pct=b,hit5_s=m['SOC5_reference_time_s'],starts=r['starts'],gen_kWh=gen,load_kWh=load,OCV_draw_kWh=r['OCV_draw_kWh'],loss_kWh=r['I2R_kWh'],speed_event_s=first(m['persistent_speed_failure_atleast2kmh_1s']),wheel_event_s=first(m['goal_reference_wheel_shortfall_over1kW_0p1s']),wheel_samples_s=s.get('short_s'),vmin_kmh=s.get('v_min'),dc_coverage=m['qualified_DC_main_coverage_fraction'],result_sha256=hashlib.sha256(f.read_bytes()).hexdigest())
        group.append(line)
        if j==2 and lim=='M0':
            phase=r['phase_energy']
            kw=phase['sustained']['load_terminal_kWh']*6
            assert abs(phase['sustained']['generator_terminal_kWh']*6-26)<.001
            for t in ([600,900] if g==6 else [600]):
                d=phase['approach']['load_terminal_kWh']+kw*t/3600
                cap=26*(120+t)/3600
                bounds.append(dict(kmh=v,grade_pct=g,sustained_s=t,load_basis='extrapolated' if t>600 else 'reported',avg_main_kW=kw,load_total_kWh=d,available_OCV_kWh=avail,source_ceiling_kWh=cap,optimistic_margin_kWh=avail+cap-d,min_avg_gen_kW=max(0,d-avail)*3600/(120+t),min_initial_pct_lossless=root(lambda x:energy(5,x),max(0,d-cap)),required_at120_pct_OCV_R=entry(kw,t),S2_at120_ideal_pct=root(lambda x:energy(5,x),avail-phase['approach']['battery_terminal_kWh']),max_sustained_s_lossless=(avail+26*120/3600-phase['approach']['load_terminal_kWh'])*3600/(kw-26)))
    best=min((x['gen_kWh'] for x in group if x['mission_ok'] is True),default=None)
    for x in group:
        x['gap_to_feasible_min_kWh']=x['gen_kWh']-best if x['mission_ok'] is True else None
    rows+=group
assert sum(x['mission_ok'] is True for x in rows[:15])==8
assert sum(x['mission_ok'] is True for x in rows[15:])==3
assert all(x['speed_event_s']==x['wheel_event_s']==None for x in rows[:15])
write('CASE_AUDIT.csv',rows)
write('BOUNDARIES.csv',bounds)
