"""Prepare first two of the existing fifteen cases: same mission, S0 vs S2."""
from pathlib import Path
from zipfile import ZipFile
from copy import copy,deepcopy
import base64,hashlib,json,re
import xml.etree.ElementTree as E
import numpy as np

ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'outputs/erev_soc_pair_20261207';OUT.mkdir(parents=True,exist_ok=True)
SRC=ROOT/'outputs/erev_h3_r2_20261207/EREV_H3R2_ParserFix540.proj';FMU=ROOT/'outputs/erev_h3_r2_20261207/EREV_Request26_H3R1.fmu'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(SRC)=='007edd30bdf44d134e1edf75cfa81b22f630867d4c029c20c23dccc4efc644b6'
assert sha(FMU)=='a9d24a2e63a63d5cb4292060c306e4b64323981e2a3a0cc5720d73e3b727b347'
with ZipFile(SRC) as z:xml=z.read('project.xml').decode()
def canonical(n):return (n.tag,tuple(sorted(n.attrib.items())),n.text.strip() if n.text else '',tuple(canonical(x) for x in n))
def span(s,oid,tag):
 m=re.search(r'<'+tag+r'\b[^>]*\bid="'+oid+r'"[^>]*>',s);assert m;depth=1
 for t in re.finditer(r'</?'+tag+r'\b[^>]*>',s[m.end():]):
  depth+=-1 if t.group().startswith('</') else int(not t.group().endswith('/>'))
  if depth==0:return m.start(),m.end()+t.end()
 raise ValueError(oid)
def replace(s,n):
 a,b=span(s,n.get('id'),n.tag);return s[:a]+E.tostring(n,encoding='unicode')+s[b:]

def build(label,on,off):
 tree=E.fromstring(xml);idx={n.get('id'):n for n in tree.iter() if n.get('id') and n.tag!='ref'}
 def f(n):
  if n.tag=='ref':n=idx[n.get('id')]
  d=n.find('dict') if n.tag=='object' else n
  return {k.text:v for k,v in zip(d[::2],d[1::2])}
 ch=f(idx['35085']);interface=ch['Request Interface'];monitor=ch['Generator Monitor'];fmu=ch['Electrical FMU 1'];top=idx['76296']
 approved=[interface,monitor,fmu,top,idx['79183'],idx['40669'],idx['42786'],idx['42791']]
 old={n.get('id'):deepcopy(n) for n in approved};next_id=max(map(int,idx))+1
 def clone(n):
  nonlocal next_id
  n=deepcopy(n);mapping={}
  for x in n.iter():
   if x.get('id') and x.tag!='ref':mapping[x.get('id')]=str(next_id);next_id+=1
  for x in n.iter():
   if x.get('id') in mapping:x.set('id',mapping[x.get('id')])
  idx.update({x.get('id'):x for x in n.iter() if x.get('id') and x.tag!='ref'});return n
 def add(d,k,v):
  key=E.Element('str');key.text=k;d.extend([key,v])
 ft=next(t for t in f(interface)['_topos'] if 'Protection OFF' in f(f(t)['_ports']));fp=f(ft)['_ports'];fm=f(fp)
 mt=next(t for t in f(monitor)['_topos'] if 'State' in f(f(t)['_ports']));mp=f(mt)['_ports'];mm=f(mp)
 bt=next(t for t in f(ch['BMS Monitor'])['_topos'] if 'SoC' in f(f(t)['_ports']));bp=f(f(bt)['_ports'])
 soc_unit=f(f(bp['SoC'])['data'])['unit'].find('str').text;assert soc_unit=='dimensionless~percent'
 for container,template,name,stc in [(fp,fm['Bus Voltage'],'SOC Actual','IN_PORT_4'),(fp,fm['Protection OFF'],'EMS SOC Actual','OUT_PORT_6'),(mp,mm['State'],'EMS SOC Actual','IN_PORT_15')]:
  port=clone(template);d=f(port)['data'];f(d)['unit'].find('str').text=soc_unit;f(d)['stc_name'].text=stc;add(container,name,port)
 connections=f(top)['_conn_list'];template=next(n for n in connections if f(n)['role1'].text=='Request Interface' and f(n)['role2'].text=='Generator Monitor')
 new_wires=[('BMS ECM','SoC Average','Request Interface','SOC Actual'),('Request Interface','EMS SOC Actual','Generator Monitor','EMS SOC Actual')]
 for values in new_wires:
  wire=clone(template)
  for k,v in zip(['role1','port1','role2','port2'],values):f(wire)[k].text=v
  connections.append(wire)
 props=f(f(interface)['_props']);code=f(props['c_function'])['function_editor']
 body=f'''/* {label}: established SOC-only hysteresis, current SOC in percent.
   Initial OFF matches the original electric-drive initialization.
   Between the thresholds, retain the preceding request output. */
double ems_sample_coordinate = realTime / 0.002;
if (realTime <= 0.0)
    y[0] = 0.0;
else if (a[4] <= {on:.1f})
    y[0] = 1.0;
else if (a[4] >= {off:.1f})
    y[0] = 0.0;
y[1] = a[0] + a[1];
y[2] = min(fabs(a[2]), 160.0 * max(0.0, a[3]));
y[3] = 0.0;
y[4] = realTime;
y[5] = ems_sample_coordinate;
y[6] = a[4];
'''
 code.text=body
 assert f(idx['79183'])['value'].text=='540.0';f(idx['79183'])['value'].text='720.0'
 arrays={'40669':[0.,50.,720.],'42786':[0.,2000.,40000.],'42791':[0.,0.,1520.]}
 for oid,values in arrays.items():
  n=idx[oid];assert n.get('dim')=='3';n.text=base64.b64encode(np.asarray(values,dtype=n.get('dtype')).tobytes()).decode()
 paths=[n for n in fmu.iter('str') if n.text=='C:/CRUISEM/EREV_Request26_H3R1.fmu'];assert len(paths)==3
 for n in paths:n.text='C:/CRUISEM/EREV_Request26_MS720.fmu'
 exp=f(f(f(fmu)['_props'])['fmu_info'])['default_experiment'];f(exp)['stop_time'].text='720.002'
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
 # Explicit type/index checks for all three new ports before serialization.
 for role,port,expected in [(interface,'SOC Actual','IN'),(interface,'EMS SOC Actual','OUT'),(monitor,'EMS SOC Actual','IN')]:
  pp=next(f(f(t)['_ports'])[port] for t in f(role)['_topos'] if port in f(f(t)['_ports']))
  assert f(f(pp)['data'])['direction'].find('str').text==expected
 target=OUT/f'EREV_Grade4_120_{label}_720s.proj'
 with ZipFile(SRC) as src,ZipFile(target,'w') as dst:
  dst.comment=src.comment
  for info in src.infolist():dst.writestr(copy(info),edited.encode() if info.filename=='project.xml' else src.read(info))
 with ZipFile(target) as z:assert z.testzip() is None
 (OUT/f'REQUEST_{label}.c').write_text(body)
 return {'strategy':label,'ON_pct':on,'OFF_pct':off,'file':target.name,'project_sha256':sha(target),'semantic_reversion':'PASS','new_data_connections':new_wires,'SOC_unit':soc_unit,'mission_scalar_array_changes':{'end_s':720,'velocity_time_s':[0,50,720],'altitude_distance_m':[0,2000,40000],'altitude_m':[0,0,1520]},'actual_AVL_run':'NOT_RUN'}

reports=[build('S0',6.,8.),build('S2',15.,18.)]
newfmu=OUT/'EREV_Request26_MS720.fmu'
with ZipFile(FMU) as old:
 md=old.read('modelDescription.xml');new,count=re.subn(rb'(<DefaultExperiment\b[^>]*\bstopTime=")540\.002(")',rb'\g<1>720.002\2',md);assert count==1
 with ZipFile(newfmu,'w') as z:
  z.comment=old.comment
  for info in old.infolist():z.writestr(copy(info),new if info.filename=='modelDescription.xml' else old.read(info))
 with ZipFile(newfmu) as z:assert z.testzip() is None and [n for n in z.namelist() if z.read(n)!=old.read(n)]==['modelDescription.xml']
qa={'status':'SOC_PAIR_STATIC_READY_ACTUAL_PENDING','source_R2_project_sha256':sha(SRC),'source_R2_numeric_status':'Actual original30/30 accepted before this stage','variants':reports,'new_FMU_sha256':sha(newfmu),'FMU_change':'Only DefaultExperiment.stopTime540.002->720.002; DLL/SO/source byte-identical','mission_reference':'Existing120kmh4pct10min candidate;0..120s approach/settling and120..720s sustained600s','road_extension_reason':'Original20km endpoint would be exceeded by720s at120kmh; extend same4pct slope to40km, not a new gradient','original_CASE_name':'ANL61905060 preserved','research_case_count':'two of existing fifteen, no extra coupling test','new_CRUISE_runs':0}
(OUT/'BUILD_QA.json').write_text(json.dumps(qa,ensure_ascii=False,indent=2)+'\n');print(json.dumps({'status':qa['status'],'files':[x['file'] for x in reports],'FMU_sha256':sha(newfmu)},ensure_ascii=False))
