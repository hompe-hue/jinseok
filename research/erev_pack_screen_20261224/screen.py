"""Exploratory pack size screen. No AVL execution. Python 3.10+, stdlib."""
from pathlib import Path
import csv,json,math
here=Path(__file__).resolve().parent
v=here.parent/'erev_v8_20261224'
def read(f):return json.loads(f.read_text(encoding='utf8'))
def result(n):return read(v/'results'/(n+'.json'))
curves=read(here.parent/'erev_cases_20261223/PACK_INPUTS.json')['curves']
def curve(key,s):
    c=curves[key]
    assert 0<=s<100 and len(c["value"])==101
    i=int(s)
    return c['value'][i]+(s-i)*(c['value'][i+1]-c['value'][i])
def u(s):return curve('IdleVoltage',s)
def r(s):return curve('OhmicResistanceDischarge',s)
def amps(kw,s,f):
    return 2000*kw/(u(s)+math.sqrt(u(s)**2-4000*kw*r(s)/f))
def save(n,rows):
    with (here/n).open('w',newline='',encoding='utf8') as h:
        w=csv.DictWriter(h,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)
Q=167.79
e=sum((u(i)+u(i+1))/2 for i in range(5,15))*Q/100000
rows=[];bounds=[]
for route,T in [('120_4',600),('100_6',720)]:
    p=result('P_'+route+'_S10W35')
    c=result('C_'+route+'_S10')
    assert p['valid'] and c['valid'] and p['gen_kW_during_accel']==26
    L=c['load_climb_kW']
    delay=p['gen_start_s_after_climb']
    # Estimate constant battery terminal kW during the acceleration from observed SOC change.
    mid=(p['SOC_after_accel']+p['SOC_before_accel'])/2
    I=36*Q*(p['SOC_before_accel']-p['SOC_after_accel'])/10
    A=(u(mid)-I*r(mid))*I/1000
    assert 0<A<p['battery_peak_kW']
    for k in curves.values(): assert all(abs(a-i)<1e-8 for i,a in enumerate(k["soc_percent"]))
    def entry(f,lag,extra=0,dt=1,start=5,direction=1):
        s=start
        phases=[(10,A),(T-lag,L-26+extra),(lag,L+extra)]
        for sec,kw in (phases if direction==1 else phases[::-1]):
            if not sec:continue
            n=math.ceil(sec/dt)
            h=direction*sec/n/(36*Q*f)
            for _ in range(n):
                s+=h*amps(kw,s+h*amps(kw,s,f)/2,f)
        return s
    for f in [1,.95,.9,.85,2/3]:
        out=entry(f,delay)
        assert abs(entry(f,delay,dt=.25)-out)<1e-5
        end=entry(f,delay,start=15,direction=-1) if out<15 else None
        peak=amps(p['battery_peak_kW'],5,f)
        latest=None
        if entry(f,0)<=15:
            lo,hi=0,T
            for _ in range(23):
                z=(lo+hi)/2
                if entry(f,z)<=15:lo=z
                else:hi=z
            latest=lo
        rows.append(dict(route=route,fraction=f,latest_full_gen_s=latest,Ah=Q*f,energy_15to5_OCV_kWh=e*f,climb_load_kW=L,
            min_bat_climb_only_ideal_kWh=(L-26)*T/3600,assumed_accel_bat_kW=A,lag_s=delay,
            required_entry_pct=out,required_entry_no_delay_pct=entry(f,0),
            end_if_pass_at15_pct=end,peak_at5_pack_A=peak,peak_at5_C=peak/(Q*f),
            peak_at5_terminal_V=u(5)-peak*r(5)/f,peak_at5_loss_kW=peak**2*r(5)/f/1000,
            replay_at_V8_actual_entry_pct=entry(f,delay,start=p['SOC_climb_start'],direction=-1) if f==1 else None,
            V8_end_pct=p['SOC_after_accel'] if f==1 else None))
    for lag in (delay,0):
        for extra in (-1,0,1):
            lo,hi=.65,1.20
            assert entry(lo,lag,extra)>15>entry(hi,lag,extra)
            for i in range(24):
                x=(lo+hi)/2
                if entry(x,lag,extra)>15:lo=x
                else:hi=x
            bounds.append(dict(route=route,lag_s=lag,climb_load_shift_kW=extra,min_equiv_fraction=hi,max_cut_pct=100*(1-hi)))
save('screen.csv',rows);save('boundary.csv',bounds)
