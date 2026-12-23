"""Build one mission variant from the issued, already accepted S0/S2 projects. Only the target speed changes."""
import sys,re,json,hashlib,base64,shutil
from copy import copy,deepcopy
from pathlib import Path
from zipfile import ZipFile
import xml.etree.ElementTree as E,numpy as np,pandas as pd
U=Path('/mnt/user-data/uploads/CRUISEM');REPO=Path('/home/claude/hompe-hue/jinseok/research/erev_soc_pair_20261207')
SRC=U/'EREV_SOC_Pair_120_Grade4_720s_20261207/EREV_Grade4_120_S0_720s.proj.1.backup'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(SRC)=='f39da0f922f5df4ff7bc960fe2d329b89cdbb052c46297a2aea26b6bd736ca7f'
FMU=U/'EREV_Request26_MS720.fmu';assert sha(FMU)=='2190a29d3ce0d6f19843db5282f1ed7ffb6783b1f25182731b0446f8586cc625'
V=100.;NAME='EREV_Grade4_100_S0_720s';OUT=Path('/mnt/user-data/outputs/EREV_Grade4_100_S0_20261223');P=OUT/'protocol'
shutil.rmtree(OUT,ignore_errors=True);P.mkdir(parents=True)
with ZipFile(SRC) as z:xml=z.read('project.xml').decode()
enc=lambda v:base64.b64encode(np.asarray(v,'<f8').tobytes()).decode()
new=xml
for oid in('40674','40690','40694'):
    pat=re.compile(r'(<numpy_array id="'+oid+r'" dtype="&lt;f8" dim="3" coding="base64">)([^<]*)(</numpy_array>)')
    m=pat.findall(new);assert len(m)==1 and m[0][1].strip()==enc([0,120,120])
    new=pat.sub(lambda k:k[1]+enc([0,V,V])+k[3],new)
# reversal: restoring the three arrays must give back the byte-identical source
back=new
for oid in('40674','40690','40694'):back=back.replace('id="'+oid+'" dtype="&lt;f8" dim="3" coding="base64">'+enc([0,V,V]),'id="'+oid+'" dtype="&lt;f8" dim="3" coding="base64">'+enc([0,120,120]))
assert back==xml
E.fromstring(new);assert new.count('C:/CRUISEM/EREV_Request26_MS720.fmu')==3
target=OUT/(NAME+'.proj')
with ZipFile(SRC) as s,ZipFile(target,'w') as d:
    d.comment=s.comment
    for i in s.infolist():d.writestr(copy(i),new.encode() if i.filename=='project.xml' else s.read(i))
with ZipFile(target) as z:assert z.testzip() is None
shutil.copy2(FMU,OUT/FMU.name)
# protocol: same criteria, mission target only
for n in('evaluate_soc_case.py','TEST_DEFINITION.json'):shutil.copy2(REPO/n,P/n)
for n in('evaluate_h1.py','EDU_Q1_LOSS_NODES.csv','PACK_INPUTS.json','REFERENCE_ONLY.json'):shutil.copy2('proto/'+n,P/n)
c=(P/'evaluate_soc_case.py').read_text();old="np.interp(t,[0,50,720],[0,120,120])";assert c.count(old)==1
(P/'evaluate_soc_case.py').write_text(c.replace(old,"np.interp(t,[0,50,720],[0,100,100])"))
d=json.loads((P/'TEST_DEFINITION.json').read_text());d['target_kmh']=[0,V,V];d['mission']='100kmh4pct10min candidate';d['frozen_before_actual_cases']='2026-12-23'
d['source_input_reference']='Offline goal wheel power at 100 km/h from REFERENCE_ONLY road load, source mass and 4% grade; not provided to the controller'
d['research_count']='one of existing15; valid execution can have failed mission goal'
(P/'TEST_DEFINITION.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
r=json.loads((P/'REFERENCE_ONLY.json').read_text());a,b,c2=r['roadload_N_coeff_at_kmh'];m=r['source_mass_fields_kg']['curb_plus_absolute_load'];g=r['g_m_s2']
def wheel(vk,grade):return (a+b*vk+c2*vk*vk+m*g*np.sin(np.arctan(grade)))*vk/3.6/1000
old=pd.read_csv('proto/MISSION_REFERENCE.csv');assert abs(old.goal_wheel_to_vehicle_kW[20000:].mean()-wheel(120,.04))<1e-4  # same formula reproduces the 120 km/h reference
t=old.time_s.to_numpy();v=np.interp(t,[0,50,720],[0,V,V]);x=np.r_[0,np.cumsum((v[1:]+v[:-1])/7.2*np.diff(t))];acc=np.where(t<50,V/3.6/50,0)
W=wheel(v,np.where(x>2000,.04,0))+m*acc*v/3600
pd.DataFrame({'time_s':t,'goal_wheel_to_vehicle_kW':W}).to_csv(P/'MISSION_REFERENCE.csv',index=False)
print('grade entry s',t[np.argmax(x>2000)],'final km',x[-1]/1000,'steady wheel kW',W[-1])
files=sorted(p for p in OUT.rglob('*') if p.is_file())
(OUT/'BUILD_QA.json').write_text(json.dumps({'case':NAME,'source_sha256':sha(SRC),'project_sha256':sha(target),'only_change':'VelocityProfileTime velocity columns [0,120,120] -> [0,100,100] km/h','semantic_reversion':'BYTE_IDENTICAL','strategy':'S0 SOC 6/8 unchanged','CRUISE_M_runs':0,'files':{str(p.relative_to(OUT)):sha(p) for p in files}},indent=2)+'\n')
print(sha(target));print((OUT/'BUILD_QA.json').read_text()[:500])
