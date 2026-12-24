"""V8 summary review. No AVL calls. Run with Python 3.10+ without -O."""
from pathlib import Path
import json,statistics as st,hashlib,sys
here=Path(__file__).resolve().parent
base=Path(sys.argv[1]) if len(sys.argv)>1 else here.parent/'erev_v8_20261224'
def read(p): return json.loads((base/p).read_text(encoding='utf8'))
main,over,val=[read(k+'_PROTOCOL.json') for k in ('MAIN','OVERTAKE','VALIDATION')]
assert len({a['loss_map']['sha256'] for a in (main,over,val)})==1
def cases(protocol):
    data={}
    for c in protocol['cases']:
        name=c['case']
        r=read('results/'+name+'.json')
        assert r['case']==name and r['valid'] and all(r['checks'].values()) and name not in data
        data[name]=r
    return data
m,p=cases(main),cases(over)
cy={k:v for k,v in m.items() if k.startswith('D_')}
assert len(m)==24 and len(p)==4 and len(cy)==12
assert all(r['pth_kW']==25 and not r['wheel_latch_ever'] for r in cy.values())
v=read('results/VALIDATION.json')
assert len(v)==len(val['cases'])==6 and all(abs(i['new'])<=10 for i in v)
fuel=over['fuel']
out=dict(validation_pct=[x['new'] for x in v],main_valid=len(m),additional_valid=len(p),
    cycle_power_latch_hits=sum(i['wheel_latch_ever'] for i in cy.values()),
    SOC_replay_disagreements={k:i['latch_replay_mismatch_samples'] for k,i in cy.items() if i['latch_replay_mismatch_samples']},
    protocol_map_hash=main['loss_map']['sha256'],rounded_csv_hash=hashlib.sha256((base/'LOSS_MAP.csv').read_bytes()).hexdigest(),
    drive4_mean_pct=st.mean(i['new'] for i in v[2:]),drive4_sample_sd_pp=st.stdev(i['new'] for i in v[2:]),
    radius_rpm_relative_pct=(323/314-1)*100,pairs={})
for route in ['120_4','100_6']:
    a,b=[p['P_'+route+'_S10'+suffix] for suffix in ('','W35')]
    assert abs(a['SOC_climb_start']-b['SOC_climb_start'])<1e-6
    for x in (a,b):
        assert x['speed_ok'] and x['pass']==(x['SOC_after_accel']>=5 and x['speed_ok'])
    low,early=[m['C_'+route+'_L10'+suffix] for suffix in ('','W35')]
    delta=b['gen_kWh']-a['gen_kWh']
    # Equal number of starts assumed. Add 0.9 g / 748 g/L for each extra start.
    liters=delta*fuel['g_per_kWh_net_DC']/fuel['density_g_per_L']
    # Interpolation to identify a comparator only. >25 kW crossing is later than the request.
    approx=a['SOC_climb_start']-(a['SOC_climb_start']-10)*b['gen_start_s_after_climb']/a['gen_start_s_after_climb']
    out['pairs'][route]=dict(entry_pct=a['SOC_climb_start'],pre_pct=[x['SOC_before_accel'] for x in (a,b)],
        post_pct=[x['SOC_after_accel'] for x in (a,b)],post_delta_pp=b['SOC_after_accel']-a['SOC_after_accel'],
        W35_margin_pp=b['SOC_after_accel']-5,accel_draw_pp=[x['SOC_before_accel']-x['SOC_after_accel'] for x in (a,b)],
        gen_mean_accel_window_kW=[x['gen_kW_during_accel'] for x in (a,b)],
        delta_whole_run_gen_kWh=delta,delta_fuel_L_if_equal_starts=liters,additional_L_per_retained_pp=liters/(b['SOC_after_accel']-a['SOC_after_accel']),
        above25kW_s_after_grade=[x['gen_start_s_after_climb'] for x in (a,b)],approx_fixed_comparator_pct=approx,
        low_entry_pct=low['SOC_climb'],low_entry_gain_s=60*(early['hold_min']-low['hold_min']))
(here/'metrics.json').write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
