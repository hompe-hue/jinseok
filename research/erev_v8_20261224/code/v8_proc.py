from v8_read import *;import sys
OUT=Path('/mnt/user-data/outputs/EREV_V8_20261223');P=json.load(open(OUT/'MAIN_PROTOCOL.json'));CA={c['case']:c for c in P['cases']};FU=P['fuel']
pk=json.load(open('proto2/PACK_INPUTS.json'))['curves'];ov=np.array(pk['IdleVoltage']['value']);rr=np.array(pk['OhmicResistanceDischarge']['value']);S=np.arange(101.)
def ocvE(a,b,cap=167.79):x=np.linspace(b,a,4001);return np.trapezoid(np.interp(x,S,ov),x)/100*cap/1000
def cross(t,y,lv):
    i=np.flatnonzero(y<=lv);return None if not len(i) else float(np.interp(lv,[y[i[0]],y[i[0]-1]],[t[i[0]],t[i[0]-1]]))
def proc(n):
    c=CA[n];d=trace(n);l=logok(n);t=d.t.to_numpy();pb=-d.Pbat.to_numpy();pg=d.Pgen.to_numpy()/1000;ld=(d.Pmot+d.Paux).to_numpy()
    ck={'log_written_no_error':l['written'] and l['errors']==0,'end_time':abs(t[-1]-c['T'])<1e-6,'initial_SOC':abs(d.soc[0]-c['soc0'])<1e-4,'DC_balance_0p1kW':np.abs(pb+pg-ld).max()<=.1,
        'OCV_R_voltage_0p5V':np.abs(d.U-(np.interp(d.soc,S,ov)+d.I*np.interp(d.soc,S,rr))).max()<=.5,'SOC_in_0_100':d.soc.min()>0,'source_cap':pg.max()<=26.1}
    # SOC latch. The sample-by-sample replay is kept only as a number: with 1 s output it misses threshold crossings between samples.
    lat=np.zeros(len(t));
    for i in range(1,len(t)):lat[i]=1. if d.soc[i]<=c['on'] else (0. if d.soc[i]>=c['off'] else lat[i-1])
    replay_mismatch=int((lat!=d.reqS.to_numpy()).sum())
    q=d.reqS.to_numpy();s_=d.soc.to_numpy();tol=.1;ok=True
    for i in np.flatnonzero(np.diff(q)):
        th=c['on'] if q[i+1]>.5 else c['off'];ok&=min(abs(s_[i]-th),abs(s_[i+1]-th))<tol
    off=q<.5;ok&=not (s_[1:][off[1:]&off[:-1]]<c['on']-tol).any();ok&=not (s_[1:][~off[1:]&~off[:-1]]>c['off']+tol).any()
    ck['SOC_latch_switches_at_threshold_0p1']=bool(ok);ck['request_is_OR']=bool((((d.reqS>=.5)|(d.reqP>=.5)).astype(float)==d.req).all())
    r=dict(case=n,latch_replay_mismatch_samples=replay_mismatch,kind=c['kind'],on=c['on'],pth_kW=c['pth_W']/1000 if c['pth_W']<1e8 else None,starts=float(d.starts.max()),SOC_start=float(d.soc[0]),SOC_end=float(d.soc.iloc[-1]),gen_kWh=float(d.Egen.iloc[-1]/3.6e6),wheel_latch_ever=bool(d.reqP.max()>.5),rtf=l['rtf'])
    r['fuel_g']=r['gen_kWh']*FU['g_per_kWh_net_DC']+r['starts']*FU['start_g'];r['km']=float(d.x.iloc[-1]);r['load_kWh']=float(np.trapezoid(ld,t)/3600)
    if c['kind']=='climb':
        i=int(np.argmax(d.grade.to_numpy()>c['G']*.5));tc=t[i];t5=cross(t,d.soc.to_numpy(),5.);m=(t>=tc+30)&(t<=(t5 or t[-1]))
        ck['speed_held_2kmh']=(d.vd-d.v)[m].max()<2;ck['grade_applied']=abs(d.grade[m]-c['G']).max()<.05
        g=np.flatnonzero(pg>25);r.update(climb_s=float(tc),SOC_climb=float(d.soc[i]),SOC5_s=t5,hold_min=None if t5 is None else (t5-tc)/60,hold_km=None if t5 is None else float(np.interp(t5,t,d.x)-d.x[i]),gen_start_s=float(t[g[0]]) if len(g) else None,SOC_gen_start=float(d.soc[g[0]]) if len(g) else None,load_climb_kW=float(ld[m].mean()),wheel_climb_kW=float(d.wheel[m].mean()/1000),pred_hold_min=(c['pred_SOC5_s']-c['pred_climb'][0])/60)
        r['hold_after_threshold_min']=None if t5 is None or not len(g) else (t5-t[g[0]])/60
    else:
        dE=ocvE(c['soc0'],r['SOC_end']);g=np.arange(t[0],t[-1]+.01,.1);T_=np.interp(g,t,d.vd.to_numpy());from scipy.ndimage import maximum_filter1d as mx,minimum_filter1d as mn
        out=float(((d.v>np.interp(t,g,mx(T_,21))+3.2187)|(d.v<np.interp(t,g,mn(T_,21))-3.2187)).mean());ck['speed_within_2mph_1s']=out<.01
        r.update(speed_outside_2mph_1s_share=out,speed_share_over_3p2_no_time_tolerance=float((np.abs(d.vd-d.v)>3.2).mean()),Wh_per_km=r['load_kWh']/r['km']*1000,dOCV_kWh=float(dE),wheel_60s_max_kW=float(d.wheel.rolling(60).mean().max()/1000),max_speed_dev=float(np.abs(d.vd-d.v).max()))
        r['fuel_corr_g']=r['fuel_g']+dE/.97*FU['g_per_kWh_net_DC'];r['L100_raw']=r['fuel_g']/748/r['km']*100;r['L100_corr']=r['fuel_corr_g']/748/r['km']*100
    r['checks']={k:bool(v) for k,v in ck.items()};r['valid']=all(r['checks'].values())
    Path('v8res').mkdir(exist_ok=True);json.dump(r,open(f'v8res/{n}.json','w'),indent=1);d.to_csv(f'v8res/{n}.csv.gz',index=False);return r
if __name__=='__main__':
    for n in sys.argv[1:]:
        r=proc(n);print({k:(round(v,3) if isinstance(v,float) else v) for k,v in r.items() if k!='checks'});print('FAILED:',[k for k,v in r['checks'].items() if not v])
