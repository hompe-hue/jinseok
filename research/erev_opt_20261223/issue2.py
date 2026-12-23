from opt_build import *
F=json.load(open('fmu2.json'));L=[]
def two(x):
    a='<str>number_of_cell_rows</str>\n<num>3</num>';assert x.count(a)==2;return x.replace(a,a.replace('>3<','>2<'))
def stop(x):return one(x,'<num>720.002</num>','<num>1020.002</num>')
for tag,e,ok in(('26p0',.282,False),('35p0',4.816,False),('35p5',5.064,True)):
    f=F[tag];c=issue(f'L_120_6_15min_{tag}kW',120,6,16.0,19.0,1020,(f['path'],f['guid']),stop);c.update(cap=f['cap'],parallel=3,predicted_end_SOC=e,expected_SOC_floor_ok=ok);L.append(c)
for V,on,e,ok in((100,7.5,4.994,False),(100,7.6,5.067,True),(120,15.7,4.904,False),(120,15.9,None,True)):
    c=issue(f'B2P_{V}_4_{str(on).replace(".","p")}',V,4,on,round(on+3,1),extra=two);c.update(cap=26.,parallel=2,predicted_end_SOC=e,expected_SOC_floor_ok=ok);L.append(c)
import sys;sys.path.insert(0,'dir')
from phase2 import loop,load
L[-1]['predicted_end_SOC']=loop(load(120,4),15.9,18.9,26,2/3)['end']
for c in L:print(c['case'],c['predicted_end_SOC'],c['expected_SOC_floor_ok'])
json.dump(dict(frozen='2026-12-23, before any of these cases was run',L_series='120 km/h 6% held to 1020 s, engine requested from the start (SOC<=16): largest supply the source can give. Which net generator power keeps SOC>=5%? Bracket 35.0/35.5 kW; 26 kW must fail',
 B2P_series='battery 96s2P (120 Ah) instead of 96s3P (180 Ah), vehicle mass, discharge power table and all other inputs unchanged; start-SOC bracket as in phase 1',
 not_run='2P at 120 km/h 6%: SOC is predicted to reach 0% before 720 s even with immediate start',
 criteria='same constraints as OPT_PHASE1.json; |end SOC actual - predicted| <= 0.05 %p',
 limits='generator power scaled only by the cap of the virtual DC source; no engine map, thermal limit or added mass',fmu=F,cases=L),open(OUT/'OPT_PHASE2.json','w'),indent=1)
