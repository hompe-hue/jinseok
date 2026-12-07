from pathlib import Path
import json,shutil,py_compile
ROOT=Path(__file__).resolve().parents[1];P=ROOT/'outputs/erev_soc_pair_20261207';O=ROOT/'outputs/erev_s1_ready_20261207';Q=O/'protocol';Q.mkdir(exist_ok=True)
for n in ['evaluate_h1.py','PACK_INPUTS.json','REFERENCE_ONLY.json','EDU_Q1_LOSS_NODES.csv','MISSION_REFERENCE.csv']:shutil.copy2(P/n,Q/n)
definition=json.loads((P/'TEST_DEFINITION.json').read_text());definition['strategies']['S1']=[6,8]
definition['S1_power_request']={'ON_strictly_over_W':35000,'OFF_strictly_below_W':30000,'OFF_continuous_s':1,'minimum_source_ON_OFF_s':[10,5],'observer_release_time_tolerance_s':.012,'observer_release_tolerance_basis':'10ms export +2ms communication; hidden steps cannot be timed exactly from10ms exports','no_posthoc_threshold_selection':True,'wheel_boundary':'Current-kinematic front net wheel-to-vehicle request from pre-current-limit torque minus current rotating inertia; straight forward no-slip M0 only','mapping_validation_max_kW':.25,'mapping_validation_p99_kW':.025,'mapping_tolerance_basis':'Frozen before S1 run; old S0 10ms finite-difference mapping max0.19905/p990.01113; allow native timing and derivative sampling; not real vehicle accuracy','signal_input_alignment':'within adjacent native BMS sample envelope plus1e-6 after0.02s','accel_velocity_integral_max_m_s':.05}
(Q/'TEST_DEFINITION.json').write_text(json.dumps(definition,ensure_ascii=False,indent=2)+'\n')
s=(P/'evaluate_soc_case.py').read_text()
at=' pg=-p[\'Plus/Power\']'
block=''' expected_soc=expected.copy()
 expected=np.where((expected_soc>=.5)|(g['Power Request'].to_numpy()>=.5),1.,0.)
'''
assert s.count(at)==1;s=s.replace(at,block+at)
at=" for label,w,units in [('FL',fl,data[3][1]),('FR',fr,data[4][1])]:"
block=''' # S1 observer checks are additional, frozen before its actual case.
 for name,unit in [('SOC Request','-'),('Power Request','-'),('S1 Low Since s','s'),('Prelimit Wheel Request W','W'),('EMS Long Acceleration','m/s^2'),('EMS Drive Load','%'),('EMS Motor Torque Max','N.m'),('EMS Motor Speed','rad/s')]:
  got=data[5][1][name].strip()
  assert got==unit or (name=='EMS Long Acceleration' and got in ['m/s2','m/s²']),(name,got,unit)
 pw=g['Prelimit Wheel Request W'].to_numpy();pl=g['Power Request'].to_numpy();since=g['S1 Low Since s'].to_numpy();release_tol=definition['S1_power_request']['observer_release_time_tolerance_s']
 power_checks=[]
 for i in range(len(t)):
  prev=pl[i-1] if i else 0.
  if clock[i]<=0:ok=pl[i]==0 and since[i]==-1
  elif pw[i]>35000:ok=pl[i]==1 and since[i]==-1
  elif pw[i]>=30000:ok=pl[i]==prev and since[i]==-1
  elif prev==1:
   if pl[i]==1:ok=since[i]>=0 and -1e-9<=clock[i]-since[i]<1+release_tol
   else:ok=pl[i]==0 and since[i-1]>=0 and 1-release_tol<=clock[i]-since[i-1]<=1+release_tol
  else:ok=pl[i]==0
  power_checks.append(ok)
 checks['S1_power_latch_OFF1s_with_native_sampling_tolerance']=bool(all(power_checks))
 checks['S1_SOC_latch_separate_from_power']=bool(np.array_equal(g['SOC Request'],expected_soc))
 checks['S1_power_latch_binary']=bool(np.isin(pl,[0,1]).all())
 m=t>=.02
 for observed,reference_key in [('EMS Drive Load','Drive Load In'),('EMS Motor Torque Max','Motor Torque Max'),('EMS Motor Speed','Motor Speed')]:
  z=b[reference_key].to_numpy();low=np.minimum.reduce([z,np.r_[z[0],z[:-1]],np.r_[z[1:],z[-1]]]);high=np.maximum.reduce([z,np.r_[z[0],z[:-1]],np.r_[z[1:],z[-1]]]);x=g[observed].to_numpy()
  checks['S1_source_alignment_'+observed]=bool(((x[m]>=low[m]-1e-6)&(x[m]<=high[m]+1e-6)).all())
 reconstructed=np.maximum(0,np.maximum(0,g['EMS Drive Load'].to_numpy())*.01*abs(g['EMS Motor Torque Max'].to_numpy())*abs(g['EMS Motor Speed'].to_numpy())-(.041748+3.5/7.05**2)*abs(g['EMS Motor Speed'].to_numpy())*g['EMS Long Acceleration'].to_numpy()*7.05/.323)
 checks['S1_observed_wheel_request_formula_W']=bool(np.max(abs(pw-reconstructed))<=1e-5)
 unconstrained=(t>.1)&(b['Drive Load In'].to_numpy()>0)&(abs(b['Drive Load In']-b['Drive Load Out']).to_numpy()<1e-8)
 mapping_err=abs(pw[unconstrained]/1000-wheel[unconstrained]);assert unconstrained.any()
 checks['S1_wheel_boundary_matches_unlimited_physics_max']=bool(mapping_err.max()<=definition['S1_power_request']['mapping_validation_max_kW'])
 checks['S1_wheel_boundary_matches_unlimited_physics_p99']=bool(np.quantile(mapping_err,.99)<=definition['S1_power_request']['mapping_validation_p99_kW'])
 acceleration=g['EMS Long Acceleration'].to_numpy();speed=v['Actual Velocity'].to_numpy()/3.6
 integrated=np.r_[0,np.cumsum((acceleration[1:]+acceleration[:-1])*.5*np.diff(t))]
 checks['S1_live_acceleration_integral_matches_vehicle']=bool(np.max(abs(integrated-(speed-speed[0])))<=definition['S1_power_request']['accel_velocity_integral_max_m_s'])
'''
assert s.count(at)==1;s=s.replace(at,block+at)
s=s.replace("choices=['S0','S2']","choices=['S1']")
s=s.replace('exact_hysteresis_from_observed_input','S1_SOC_OR_validated_power_request')
s=s.replace("'forecast_scope':'Separate offline predictions; no post-fit correction of actual traces'","'S1_mapping_metrics':{'qualified_unlimited_rows':int(unconstrained.sum()),'max_error_kW':float(mapping_err.max()),'p99_error_kW':float(np.quantile(mapping_err,.99))},'forecast_scope':'Separate offline predictions; no post-fit correction of actual traces'")
(Q/'evaluate_s1_case.py').write_text(s);py_compile.compile(str(Q/'evaluate_s1_case.py'),doraise=True)
print('S1 evaluator frozen; original S0/S2 evaluator unchanged')
