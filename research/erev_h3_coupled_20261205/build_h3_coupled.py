"""Graft the already tested request FMU onto the frozen H2 vehicle.

Only new source/interface/monitor roles, source wires and two accounting wires
change. Existing vehicle physics and OFF native range extender are preserved.
"""
from pathlib import Path
from copy import deepcopy,copy
from zipfile import ZipFile
import xml.etree.ElementTree as E
import hashlib,json,re,base64,argparse

ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--h2',type=Path,default=ROOT/'recovered_h2_protocol/BEV_H2_SOC16_Grade4_OFF_540s.proj');p.add_argument('--donor',type=Path,default=ROOT/'recovered_generator_protocol/EREV_Request26_Restart_Profile20s.proj');p.add_argument('--fmu',type=Path,default=ROOT/'recovered_generator_protocol/EREV_Request26.fmu');p.add_argument('--output',type=Path,default=ROOT/'outputs/erev_h3_coupled_20261205');a=p.parse_args()
OUT=a.output
OUT.mkdir(parents=True,exist_ok=True)
H2=a.h2
DONOR=a.donor
FMU=a.fmu
assert hashlib.sha256(H2.read_bytes()).hexdigest()=='c45dd500068e79cefb41ec4ec60735663c759bd5a87c34e9bbec3870d479f806'
assert hashlib.sha256(DONOR.read_bytes()).hexdigest()=='88a52de6fb54cdd655a9c04949deea79f8f3edbc1c6bb3715345f522b66cbb19'
assert hashlib.sha256(FMU.read_bytes()).hexdigest()=='6cca9fd6f20595387df9924d27dfccc9540efa712409664667477002571d6294'
with ZipFile(H2) as z:original=z.read('project.xml').decode()
with ZipFile(DONOR) as z:donor_xml=z.read('project.xml').decode()
base=E.fromstring(original);donor=E.fromstring(donor_xml)
def index(r):return {n.get('id'):n for n in r.iter() if n.get('id') and n.tag!='ref'}
bi=index(base);di=index(donor)
def fields(n,idx):
 if n.tag=='ref':n=idx[n.get('id')]
 d=n.find('dict') if n.tag=='object' else n
 return {k.text:v for k,v in zip(d[::2],d[1::2])}
def add(d,k,v):
 key=E.Element('str');key.text=k;d.extend([key,v])
def canonical(n):
 return (n.tag,tuple(sorted((k,v) for k,v in n.attrib.items() if k!='id')),n.text.strip() if n.text else '',tuple(canonical(x) for x in n))
def span(xml,oid):
 m=re.search(r'<(object|dict|list|tuple|set)\b[^>]*\bid="'+oid+r'"[^>]*>',xml);assert m
 depth=1
 for t in re.finditer(r'</?'+m[1]+r'\b[^>]*>',xml[m.end():]):
  depth+=-1 if t.group().startswith('</') else int(not t.group().endswith('/>'))
  if depth==0:return m.start(),m.end()+t.end()
 raise ValueError(oid)
def replace(xml,oid,n):
 a,b=span(xml,oid);return xml[:a]+E.tostring(n,encoding='unicode')+xml[b:]

children=deepcopy(bi['35085']);top=deepcopy(bi['76296'])
visible=fields(top,bi)['_visroles'];donor_visible=fields(di['76957'],di)['_visroles']
dv=fields(donor_visible,di)
names=['Electrical FMU 1','Request Interface','Generator Monitor']
source_objects=[di[i] for i in ['76793','83859','84116']]
source_roles=[dv[n] for n in names]
wires=[]
donor_connections=fields(di['76957'],di)['_conn_list']
if donor_connections.tag=='ref':donor_connections=di[donor_connections.get('id')]
for n in donor_connections:
 if n.tag!='object':continue
 f=fields(n,di)
 if f.get('role2') is not None and f['role2'].text in names:wires.append(n)
assert len(wires)==23 # two electrical terminals, eight input wires, thirteen monitors
items=source_objects+source_roles+wires
owned={n.get('id') for item in items for n in item.iter() if n.get('id') and n.tag!='ref'}
mapping={old:str(max(map(int,bi))+1+i) for i,old in enumerate(sorted(owned,key=int))}
external={n.get('id') for item in items for n in item.iter('ref')}-owned
external_mapping={'35577':'35081','35916':'35420'}
for old in sorted(external,key=int):
 if old in external_mapping:continue
 n=di[old];c=canonical(n)
 candidates=[i for i,x in bi.items() if x.tag==n.tag and x.get('type')==n.get('type') and canonical(x)==c]
 assert candidates,('Unresolved donor dependency',old,n.get('type'))
 preferred=str(int(old)-496)
 external_mapping[old]=preferred if preferred in candidates else min(candidates,key=int)
assert external_mapping.keys()>=external
mapping.update(external_mapping)
def graft(n):
 n=deepcopy(n)
 for x in n.iter():
  if x.get('id'):x.set('id',mapping[x.get('id')])
 return n
for name,obj in zip(names,source_objects):add(children,name,graft(obj))
for name,role in zip(names,source_roles):add(visible,name,graft(role))
grafted_idx={**bi,**index(children)}
fmu_props=fields(fields(fields(children,bi)['Electrical FMU 1'],grafted_idx)['_props'],grafted_idx)
experiment=fields(fields(fmu_props['fmu_info'],grafted_idx)['default_experiment'],grafted_idx)
experiment['stop_time'].text='540.0'
conn=fields(top,bi)['_conn_list']
assert conn.tag!='ref'
rewired=[]
for n in conn:
 if n.tag!='object':continue
 f=fields(n,bi)
 target=(f.get('role2').text,f.get('port2').text)
 if target==('Vehicle Current Analysis','Generator Current'):
  assert f['role1'].text=='Range Extender';f['role1'].text='Electrical FMU 1';f['port1'].text='I_terminal_A';rewired.append(n.get('id'))
 if target==('BMS ECM','Generator Power'):
  assert f['role1'].text=='Range Extender';f['role1'].text='Electrical FMU 1';f['port1'].text='P_terminal_W';rewired.append(n.get('id'))
assert set(rewired)=={'77372','78018'}
for n in wires:conn.append(graft(n))

# Replace only the donor bench's clock request. FMU current sign/charging cap unchanged.
interface=fields(children,bi)['Request Interface']
gi=index(interface)
def find_code(component,idx):
 props=fields(fields(component,idx)['_props'],idx)
 return fields(props['c_function'],idx)['function_editor']
code=find_code(interface,{**bi,**gi})
old_code=base64.b64decode(code.text).decode() if code.get('coding')=='base64' else code.text
assert 'realTime >= 12.0' in old_code
new_code='''/* H3 coupling gate: same H2 vehicle, one controlled source interval. Powers W. */
y[0] = (realTime >= 100.0 && realTime < 535.0) ? 1.0 : 0.0;
y[1] = a[0] + a[1];
/* Existing model current ceiling; not an OEM-identified BMS value. */
y[2] = min(fabs(a[2]), 160.0 * max(0.0, a[3]));
y[3] = 0.0; /* No injected external fault; existing FMU voltage guard retained. */
'''
code.attrib.pop('coding',None);code.text=new_code
edited=replace(original,'35085',children);edited=replace(edited,'76296',top)
check=E.fromstring(edited);ci=index(check)
seen=set()
for n in check.iter():
 oid=n.get('id')
 if n.tag=='ref':assert oid in seen,('forward/dangling reference',oid)
 elif oid:assert oid not in seen,('duplicate id',oid);seen.add(oid)

# Revert the exact approved graft and compare the complete semantic XML tree.
reverted=deepcopy(check);ri=index(reverted)
for oid in ['35085','76296']:
 parent=next(p for p in reverted.iter() if ri[oid] in list(p))
 parent[list(parent).index(ri[oid])]=deepcopy(bi[oid])
assert canonical(reverted)==canonical(base),'An existing vehicle/mission/solver property changed'

# Resolve all newly added connection endpoints and serialized port direction.
newchildren=fields(ci['35085'],ci);newroles=fields(fields(ci['76296'],ci)['_visroles'],ci)
def ports_for(name):
 result={}
 elem=newchildren.get(name)
 if elem is not None:
  e=fields(elem,ci)
  for tp in e.get('_topos',[]):
   f=fields(tp,ci)
   if '_ports' in f:
    pp=fields(f['_ports'],ci)
    result.update(pp)
 # Anonymous electrical nodes exist as topology roles rather than primary children.
 role=newroles[name];f=fields(role,ci)
 if '_ports' in f:result.update(fields(f['_ports'],ci))
 return result
checked=[]
direction_checks=0
for n in fields(ci['76296'],ci)['_conn_list']:
 if n.get('id') not in {mapping[x.get('id')] for x in wires}|set(rewired):continue
 f=fields(n,ci);row=[f[k].text for k in ['role1','port1','role2','port2']]
 for role,port in [(row[0],row[1]),(row[2],row[3])]:
  assert port in ports_for(role),(role,port)
 if row[0] not in ['HV Bus','Ground']:
  for role,port,direction in [(row[0],row[1],'OUT'),(row[2],row[3],'IN')]:
   pdata=fields(ports_for(role)[port],ci)['data']
   actual=fields(pdata,ci)['direction'].find('str').text
   assert actual==direction,(role,port,actual,direction)
  direction_checks+=1
 checked.append(row)
project=OUT/'EREV_H3_26kW_Coupled_540s.proj'
with ZipFile(H2) as src,ZipFile(project,'w') as dst:
 dst.comment=src.comment
 for info in src.infolist():dst.writestr(copy(info),edited.encode() if info.filename=='project.xml' else src.read(info))
with ZipFile(project) as z:assert z.testzip() is None
(OUT/'EREV_Request26.fmu').write_bytes(FMU.read_bytes())
(OUT/'REQUEST_INTERFACE.c').write_text(new_code)
definition={'stage':'H3_vehicle_source_coupling_gate','initial_SOC_pct':16,'end_time_s':540,'integration_and_FMU_sync_s':.002,'output_step_s':.01,'expected_rows':54001,'request_on_s':100,'request_off_s':535,'startup_delay_s':.5,'rise_kW_per_s':20,'fall_kW_per_s':50,'max_net_DC_kW':26,'minimum_on_s':10,'minimum_off_s':5,'steady_window_s':[103,534],'expected_bus_balance_max_abs_kW':.1,'steady_generation_tolerance_kW':.1,'terminal_profile_RMSE_tolerance_kW':.1,'steady_speed_error_tolerance_kmh':1,'original_H2_preserved':True,'native_range_extender':'forced OFF','external_protection_request':0,'fuel':'not yet evaluated; later warm-map postprocessing only in supported domain','actual_runtime':'PENDING','count':'additional one coupling Job; core S0-S4 remaining15; no strategy comparison completed'}
(OUT/'TEST_DEFINITION.json').write_text(json.dumps(definition,indent=2)+'\n')
qa={'status':'STATIC_GRAFT_PASS_RUNTIME_PENDING','H2_source_sha256':hashlib.sha256(H2.read_bytes()).hexdigest(),'validated_request_source_project_sha256':hashlib.sha256(DONOR.read_bytes()).hexdigest(),'unchanged_FMU_sha256':hashlib.sha256(FMU.read_bytes()).hexdigest(),'output_project_sha256':hashlib.sha256(project.read_bytes()).hexdigest(),'external_dependency_mapping':external_mapping,'added_connections':checked,'rewired_aggregate_ids':rewired,'full_semantic_reversion_check':'PASS','no_duplicate_dangling_or_forward_references':'PASS','added_three_roles_only':names,'vehicle_physics_mission_road_path_all_original_code_and_solver':'PRESERVED','C_function':'only new donor request interface clock changed to100..535s','real_CRUISE_M_runs_this_build':0,'runtime':'PENDING_LOAD_CONVERGENCE_AND_EXPORTS'}
qa.update(data_connection_direction_checks=direction_checks,electrical_terminal_connections=2,cached_FMU_experiment_end_s=540,FMU_default_experiment_note='Bundled XML default16s unchanged to preserve accepted FMU hash. It is a nonbinding default; explicit project end540 and offline FMI setup/step replay are verified separately.')
(OUT/'BUILD_QA.json').write_text(json.dumps(qa,ensure_ascii=False,indent=2)+'\n')
print(qa['status'],qa['output_project_sha256'])
