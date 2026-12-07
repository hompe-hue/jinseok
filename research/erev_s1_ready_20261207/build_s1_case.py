"""Prepare original S1 at35kW/30kW/1s; no hardware or mission edits."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from copy import deepcopy,copy
import xml.etree.ElementTree as E
import re,json,hashlib,shutil,sys,ctypes,subprocess
import numpy as np,pandas as pd
ROOT=Path(__file__).resolve().parents[1];P=ROOT/'outputs/erev_soc_pair_20261207';O=ROOT/'outputs/erev_s1_ready_20261207';O.mkdir(exist_ok=True)
SRC=P/'EREV_Grade4_120_S0_720s.proj';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(SRC)=='f39da0f922f5df4ff7bc960fe2d329b89cdbb052c46297a2aea26b6bd736ca7f'
with ZipFile(SRC) as z:xml=z.read('project.xml').decode()
t=E.fromstring(xml);idx={n.get('id'):n for n in t.iter() if n.get('id') and n.tag!='ref'}
def f(n):
 if n.tag=='ref':n=idx[n.get('id')]
 d=n.find('dict') if n.tag=='object' else n
 return {k.text:v for k,v in zip(d[::2],d[1::2])}
def canonical(n):return (n.tag,tuple(sorted(n.attrib.items())),n.text.strip() if n.text else '',tuple(canonical(x) for x in n))
def span(s,oid,tag):
 m=re.search(r'<'+tag+r'\b[^>]*\bid="'+oid+r'"[^>]*>',s);assert m;depth=1
 for a in re.finditer(r'</?'+tag+r'\b[^>]*>',s[m.end():]):
  depth+=-1 if a.group().startswith('</') else int(not a.group().endswith('/>'))
  if depth==0:return m.start(),m.end()+a.end()
 raise ValueError(oid)
def replace(s,n):
 a,b=span(s,n.get('id'),n.tag);return s[:a]+E.tostring(n,encoding='unicode')+s[b:]
c=f(idx['35085']);interface=c['Request Interface'];monitor=c['Generator Monitor'];top=idx['76296'];approved=[interface,monitor,top]
old={n.get('id'):deepcopy(n) for n in approved};next_id=max(map(int,idx))+1
def clone(n):
 global next_id
 n=deepcopy(n);mapping={}
 for x in n.iter():
  if x.get('id') and x.tag!='ref':mapping[x.get('id')]=str(next_id);next_id+=1
 for x in n.iter():
  if x.get('id') in mapping:x.set('id',mapping[x.get('id')])
 return n
def add(d,k,v):
 x=E.Element('str');x.text=k;d.extend([x,v])
def ports(role,name):return next(f(x)['_ports'] for x in f(role)['_topos'] if name in f(f(x)['_ports']))
fp=ports(interface,'Bus Voltage');fm=f(fp);mp=ports(monitor,'State');mm=f(mp)
bms=f(ports(c['BMS Monitor'],'Drive Load In'));vehicle=f(ports(c['Vehicle'],'Acceleration Out'))
def unit(port):return f(f(port)['data'])['unit'].find('str').text
inputs=[('Drive Load Prelimit','E-Drive Control','E-Motor Load Signal',unit(bms['Drive Load In'])),('Motor Torque Maximum','E-Motor','Maximum torque motor',unit(bms['Motor Torque Max'])),('Motor Angular Speed','E-Motor','Speed',unit(bms['Motor Speed'])),('Vehicle Long Acceleration','Vehicle','Acceleration Out',unit(vehicle['Acceleration Out']))]
outs=[('SOC Request','dimensionless~no'),('Power Request','dimensionless~no'),('S1 Low Since s',unit(fm['Request Clock Actual s'])),('Prelimit Wheel Request W','power~W'),('EMS Long Acceleration',inputs[3][3]),('EMS Drive Load',inputs[0][3]),('EMS Motor Torque Max',inputs[1][3]),('EMS Motor Speed',inputs[2][3])]
for k,(name,_,_,u) in enumerate(inputs,5):
 p=clone(fm['Bus Voltage']);d=f(p)['data'];f(d)['unit'].find('str').text=u;f(d)['stc_name'].text=f'IN_PORT_{k}';add(fp,name,p)
for k,(name,u) in enumerate(outs,7):
 p=clone(fm['Protection OFF']);d=f(p)['data'];f(d)['unit'].find('str').text=u;f(d)['stc_name'].text=f'OUT_PORT_{k}';add(fp,name,p)
 p=clone(mm['State']);d=f(p)['data'];f(d)['unit'].find('str').text=u;f(d)['stc_name'].text=f'IN_PORT_{k+9}';add(mp,name,p)
con=f(top)['_conn_list'];template=next(n for n in con if f(n)['role1'].text=='Request Interface' and f(n)['role2'].text=='Generator Monitor');wires=[]
for name,role,source,u in inputs:wires.append((role,source,'Request Interface',name))
for name,u in outs:wires.append(('Request Interface',name,'Generator Monitor',name))
for values in wires:
 wire=clone(template)
 for k,v in zip(['role1','port1','role2','port2'],values):f(wire)[k].text=v
 con.append(wire)
Jmotor=float(f(f(f(c['E-Motor'])['_props'])['mass_properties'])['moment_of_inertia'].find('dict/num').text)
Jfront=sum(float(f(f(f(c[n])['_props'])['mass_properties'])['moment_of_inertia'].find('dict/num').text) for n in ['Wheel FL','Wheel FR'])
assert Jmotor==.041748 and Jfront==3.5
for name in ['Wheel FL','Wheel FR']:
 props=f(f(c[name])['_props']);radius=f(props['dynamic_rolling_radius__constant_'])['dynamic_rolling_radius'];assert f(radius)['value'].text=='323.0' and f(radius)['unit'].find('str').text=='length~mm'
 assert f(props['settings'])['slip'].find('str').text=='deactivated'
for name,key in [('Final Drive','mass_properties_in_out'),('Differential','mass_properties')]:
 for value in f(f(f(c[name])['_props'])[key]).values():assert float(f(value)['value'].text)==0
ratio=f(f(f(c['Final Drive'])['_props'])['transmission_ratio'])['transmission_ratio'];assert float(f(ratio)['value'].text)==7.05
assert f(f(f(c['Final Drive'])['_props'])['losses'])['efficiency'].find('dict/num').text=='1.0'
assert f(f(f(c['Differential'])['_props'])['settings'])['transmission_loss'].find('str').text=='deactivated'
jeq=Jmotor+Jfront/7.05**2
body=f'''/* Original S1: SOC6/8 OR current prelimit net wheel request>35kW.
   Power release: below30kW continuously1s. FMU retains10sON/5sOFF.
   Forward no-slip M0: ratio7.05,radius0.323m,zero gear inertias/loss.
   Net wheel request subtracts CURRENT rotor/front-wheel kinetic power.
   It uses current load, speed and actual acceleration, not future data. */
double s1_omega = fabs(a[7]);
double s1_torque = max(0.0, a[5]) * 0.01 * fabs(a[6]);
double s1_wheel = max(0.0, s1_torque * s1_omega
    - {jeq:.17g} * s1_omega * a[8] * 7.05 / 0.323);
if (realTime <= 0.0)
{{
    y[7] = 0.0;
    y[8] = 0.0;
    y[9] = -1.0;
}}
else
{{
    if (a[4] <= 6.0) y[7] = 1.0;
    else if (a[4] >= 8.0) y[7] = 0.0;
    if (s1_wheel > 35000.0)
    {{
        y[8] = 1.0;
        y[9] = -1.0;
    }}
    else if ((s1_wheel < 30000.0) && (y[8] >= 0.5))
    {{
        if (y[9] < 0.0) y[9] = realTime;
        if (realTime - y[9] + 0.000000001 >= 1.0) y[8] = 0.0;
    }}
    else y[9] = -1.0;
}}
y[0] = ((y[7] >= 0.5) || (y[8] >= 0.5)) ? 1.0 : 0.0;
y[1] = a[0] + a[1];
y[2] = min(fabs(a[2]), 160.0 * max(0.0, a[3]));
y[3] = 0.0;
y[4] = realTime;
y[5] = realTime / 0.002;
y[6] = a[4];
y[10] = s1_wheel;
y[11] = a[8];
y[12] = a[5];
y[13] = a[6];
y[14] = a[7];
'''
f(f(f(interface)['_props'])['c_function'])['function_editor'].text=body
edited=xml
for n in approved:edited=replace(edited,n)
checked=E.fromstring(edited);ci={n.get('id'):n for n in checked.iter() if n.get('id') and n.tag!='ref'};seen=set()
for n in checked.iter():
 oid=n.get('id')
 if n.tag=='ref':assert oid in seen
 elif oid:assert oid not in seen;seen.add(oid)
for oid,original in old.items():
 parent=next(n for n in checked.iter() if ci[oid] in list(n));parent[list(parent).index(ci[oid])]=original
assert canonical(checked)==canonical(E.fromstring(xml))
target=O/'EREV_Grade4_120_S1_720s.proj'
with ZipFile(SRC) as src,ZipFile(target,'w') as dst:
 dst.comment=src.comment
 for info in src.infolist():dst.writestr(copy(info),edited.encode() if info.filename=='project.xml' else src.read(info))
with ZipFile(target) as z:assert z.testzip() is None
(O/'REQUEST_S1.c').write_text(body)
shutil.copy2(P/'EREV_Request26_MS720.fmu',O/'EREV_Request26_MS720.fmu')
# General C fixtures validate logic only, not AVL's restricted C parser.
wrapper='#include <math.h>\n#define min(a,b) fmin(a,b)\n#define max(a,b) fmax(a,b)\nvoid step(double realTime,double a[9],double y[15]){\n'+body+'}\n'
(O/'controller_test_wrapper.c').write_text(wrapper)
subprocess.run(['gcc','-shared','-fPIC','-O2',str(O/'controller_test_wrapper.c'),'-lm','-o',str(O/'controller_test.so')],check=True)
lib=ctypes.CDLL(str(O/'controller_test.so'));lib.step.argtypes=[ctypes.c_double,np.ctypeslib.ndpointer(dtype=np.float64,shape=(9,)),np.ctypeslib.ndpointer(dtype=np.float64,shape=(15,))]
a=np.array([0.,400.,50000.,350.,16.,0.,360.,100.,0.]);y=np.zeros(15)
def step(time,power,soc=16):
 a[4]=soc;a[5]=power/(360*100)*100;lib.step(time,a,y);return y.copy()
assert step(0,40000)[0]==0
assert step(.002,35000)[8]==0
assert step(.004,35000.1)[8]==1
assert step(.006,30000)[8]==1 and y[9]<0
assert step(.008,29999)[8]==1
assert step(1.006,29999)[8]==1
assert step(1.008,29999)[8]==0
assert step(1.010,0,6)[7]==1
assert step(1.012,0,7)[0]==1
assert step(1.014,0,8)[0]==0
assert step(1.016,36000,7)[7]==0 and y[8]==1
step(1.018,0,7);step(2.018,0,7);assert y[0]==0
# Existing real S0 traces supply offline current inputs; finite differences are
# for offline mapping audit only and are NOT in the issued live controller.
sys.path.insert(0,str(P));from evaluate_h1 import read
base=ROOT/'outputs/erev_s0_actual_20261207/exports'
b,_=read(base/'BMS.csv','BMS Monitor');v,_=read(base/'Vehicle.csv','Vehicle Monitor');fl,_=read(base/'Wheel_FL.csv','Wheel FL');fr,_=read(base/'Wheel_FR.csv','Wheel FR')
time=b.Time.to_numpy();acc=np.gradient(v['Actual Velocity'].to_numpy()/3.6,time)
pw=np.maximum(0,b['Drive Load In'].to_numpy()*.01*b['Motor Torque Max'].to_numpy()*b['Motor Speed'].to_numpy()-jeq*b['Motor Speed'].to_numpy()*acc*7.05/.323)/1000
wheel=-(fl['Mechanical/Static power']+fr['Mechanical/Static power']).to_numpy()/1000
mask=(time>.1)&(b['Drive Load In'].to_numpy()>0)&(abs(b['Drive Load In']-b['Drive Load Out']).to_numpy()<1e-8)
err=abs(pw[mask]-wheel[mask]);assert np.quantile(err,.99)<.02 and err.max()<.21
pd.DataFrame({'time_s':time,'current_kinematic_prelimit_netwheel_kW':pw,'actual_netwheel_kW':wheel,'accel_finite_difference_offline_m_s2':acc}).to_csv(O/'OFFLINE_MAPPING_AUDIT.csv',index=False)
qa={'status':'S1_STATIC_READY_ACTUAL_PENDING','source_S0_project_sha256':sha(SRC),'project_sha256':sha(target),'FMU_sha256':sha(O/'EREV_Request26_MS720.fmu'),'hardware_and_mission_unchanged_semantic_reversion':'PASS','changes_only':['Request Interface ports and C body','Generator Monitor eight observation inputs','12 data bus observation/control wires'],'input_count':9,'output_count':15,'Generator_monitor_channels':24,'inputs':inputs,'new_observer_outputs':outs,'C_fixture_coverage':['initial_OFF','strict35kW_ON','strict30kW_OFF_boundary','continuous1s_release','independent_SOC6to8_latch','power_request_does_not_contaminate_SOC_latch'],'C_parser_scope':'General GCC only; existing double/if/fabs/min/max syntax, no long/casts; actual AVL execution pending','guide':'Version2 guide pages13–14; ON35kW,OFF below30kW1s,SOC6/8 andFMUminON10/OFF5 preserved; no new threshold calibration','mapping':'Current torque request before E-Motor current limit, subtract current rotating kinetic power; net front wheel-to-vehicle boundary, not DC and not postlimit power','equivalent_rotating_inertia_kgm2':jeq,'valid_mapping_domain':'forward straight no-slip traction, fixed radius0.323,ratio7.05,lossless/zero-inertia finaldrive,differential loss deactivated,front inertias1.75each,motor0.041748','offline_mapping_p99_error_kW':float(np.quantile(err,.99)),'offline_mapping_max_error_kW':float(err.max()),'offline_first35kW_s':float(time[np.flatnonzero(pw>35)[0]]),'offline_error_scope':'10ms recorded traces use finite-difference acceleration for audit; issued model uses live Vehicle Acceleration Out, no finite difference/no future data','count':'Still2of15 complete,13remaining; next S1 is one ofexisting15,not a separate pilot','actual_AVL':'NOT_RUN'}
(O/'BUILD_QA.json').write_text(json.dumps(qa,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(qa,ensure_ascii=False,indent=2))
