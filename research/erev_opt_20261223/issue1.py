from opt_build import *
P=[(100,4,5.2,4.982,False),(100,4,5.3,5.054,True),(120,4,9.4,4.993,False),(120,4,9.5,5.047,True),(120,6,15.7,4.965,False),(120,6,15.8,5.042,True)]
L=[]
for V,G,on,e,ok in P:
    c=issue(f'O_{V}_{G}_{str(on).replace(".","p")}',V,G,on,round(on+3,1));c.update(cap=26.,parallel=3,predicted_end_SOC=e,expected_SOC_floor_ok=ok);L.append(c);print(c)
json.dump(dict(frozen='2026-12-23, before any of these cases was run',status='direction approved by the user 2026-12-23; advisor approval pending',
 objective='minimise generator terminal energy over 0-720 s',constraints=['SOC>=5% over 120-720 s','no speed shortfall >=2 km/h for 1 s','no wheel power shortfall >1 kW for 0.1 s'],
 decision='engine start SOC threshold, 0.1 %p grid, initial SOC 16%, 26 kW, stop SOC = start + 3 %p',
 optimality_test='adjacent pair: lower threshold must violate SOC 5%, upper must satisfy every constraint; otherwise the predicted optimum is rejected and reported as such',
 prediction_accuracy_test='|end SOC actual - predicted| <= 0.05 %p',scope='mission duration assumed known; same pack model used by prediction and CRUISE M, so this is not vehicle validation',cases=L),open(OUT/'OPT_PHASE1.json','w'),indent=1)
