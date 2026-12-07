"""Fix the H3 test clock and FMU experiment metadata, preserving all physics/gates."""
from pathlib import Path
from copy import copy,deepcopy
from zipfile import ZipFile
import xml.etree.ElementTree as E
import argparse,hashlib,json,re

ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--source-project',type=Path,default=ROOT/'outputs/erev_h3_coupled_20261205/EREV_H3_26kW_Coupled_540s.proj');p.add_argument('--source-fmu',type=Path,default=ROOT/'outputs/erev_h3_coupled_20261205/EREV_Request26.fmu');p.add_argument('--evaluator',type=Path,default=ROOT/'outputs/erev_h3_coupled_20261205/evaluate_h3.py');p.add_argument('--out',type=Path,default=ROOT/'outputs/erev_h3_r1_20261207');args=p.parse_args()
out=args.out;out.mkdir(parents=True,exist_ok=True);source=args.source_project;source_fmu=args.source_fmu
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(source)=='3f244acbe71ac50dd9ec721ed6ec245c19d63386f2f900dc2dfaba5df1462b62'
assert digest(source_fmu)=='6cca9fd6f20595387df9924d27dfccc9540efa712409664667477002571d6294'
with ZipFile(source) as z:xml=z.read('project.xml').decode()
tree=E.fromstring(xml);idx={n.get('id'):n for n in tree.iter() if n.get('id') and n.tag!='ref'}
def fields(n):
 if n.tag=='ref':n=idx[n.get('id')]
 d=n.find('dict') if n.tag=='object' else n
 return {k.text:v for k,v in zip(d[::2],d[1::2])}
def canonical(n):return (n.tag,tuple(sorted(n.attrib.items())),n.text.strip() if n.text else '',tuple(canonical(x) for x in n))
def span(s,oid):
 m=re.search(r'<object\b[^>]*\bid="'+oid+r'"[^>]*>',s);assert m;depth=1
 for tag in re.finditer(r'</?object\b[^>]*>',s[m.end():]):
  depth+=-1 if tag.group().startswith('</') else int(not tag.group().endswith('/>'))
  if depth==0:return m.start(),m.end()+tag.end()
 raise ValueError(oid)
def replace(s,n):
 a,b=span(s,n.get('id'));return s[:a]+E.tostring(n,encoding='unicode')+s[b:]
children=fields(idx['35085']);interface=children['Request Interface'];fmu=children['Electrical FMU 1'];monitor=children['Generator Monitor'];system_top=idx['76296']
original_objects={n.get('id'):deepcopy(n) for n in [interface,fmu,monitor,system_top]}
next_id=max(map(int,idx))+1
def clone(n):
 global next_id
 n=deepcopy(n);mapping={}
 for x in n.iter():
  if x.get('id') and x.tag!='ref':mapping[x.get('id')]=str(next_id);next_id+=1
 for x in n.iter():
  if x.get('id') in mapping:x.set('id',mapping[x.get('id')])
 idx.update({x.get('id'):x for x in n.iter() if x.get('id') and x.tag!='ref'})
 return n
def add(container,name,node):
 key=E.Element('str');key.text=name;container.extend([key,node])
props=fields(fields(interface)['_props']);code=fields(props['c_function'])['function_editor'];old_code=code.text;assert not code.get('coding')
old_line='y[0] = (realTime >= 100.0 && realTime < 535.0) ? 1.0 : 0.0;';assert old_code.count(old_line)==1
new_line='''/* This isolated H3 test uses the preserved fixed 2 ms communication grid.
   Round its nominal nonnegative sample index to remove floating-point drift.
   50000 * 0.002 = 100 s; 267500 * 0.002 = 535 s. */
long h3_sample_index = (long)(realTime / 0.002 + 0.5);
y[0] = (h3_sample_index >= 50000L && h3_sample_index < 267500L) ? 1.0 : 0.0;'''
code.text=old_code.replace(old_line,new_line)+'''\n/* Observation only: expose the internal test clock without feeding it back. */
y[4] = realTime;
y[5] = (double)h3_sample_index;
''';new_code=code.text
# Two clock observers make any remaining output-order/clock issue inspectable.
ft=next(tp for tp in fields(interface)['_topos'] if 'Protection OFF' in fields(fields(tp)['_ports']))
fp=fields(ft)['_ports'];fpmap=fields(fp)
mt=next(tp for tp in fields(monitor)['_topos'] if 'State' in fields(fields(tp)['_ports']))
mp=fields(mt)['_ports'];mpmap=fields(mp)
observers=[('Request Clock Actual s','time~s'),('Request Clock Index','no_unit~none')]
connections=fields(system_top)['_conn_list'];assert connections.tag!='ref'
wire_template=next(n for n in connections if fields(n)['role1'].text=='Request Interface' and fields(n)['role2'].text=='Generator Monitor')
for k,(name,unit) in enumerate(observers):
 for container,template,port_index,direction in [(fp,fpmap['Protection OFF'],4+k,'OUT'),(mp,mpmap['State'],13+k,'IN')]:
  port=clone(template);pdata=fields(port)['data'];fields(pdata)['unit'].find('str').text=unit;fields(pdata)['stc_name'].text=f'{direction}_PORT_{port_index}'
  assert fields(pdata)['direction'].find('str').text==direction
  add(container,name,port)
 wire=clone(wire_template)
 for key,value in [('role1','Request Interface'),('port1',name),('role2','Generator Monitor'),('port2',name)]:fields(wire)[key].text=value
 connections.append(wire)
# A one-communication-step metadata guard avoids classifying roundoff at the
# actual540s mission endpoint as a beyond-stop event. It does not extend mission.
fmuprops=fields(fields(fmu)['_props']);experiment=fields(fields(fmuprops['fmu_info'])['default_experiment']);old_cached_stop=experiment['stop_time'].text;assert old_cached_stop=='540.0'
experiment['stop_time'].text='540.002'
old_path='C:/CRUISEM/EREV_Request26.fmu';new_path='C:/CRUISEM/EREV_Request26_H3R1.fmu'
path_nodes=[n for n in fmu.iter('str') if n.text==old_path];assert len(path_nodes)==3
for n in path_nodes:n.text=new_path
edited=xml
for component in [interface,fmu,monitor,system_top]:edited=replace(edited,component)
new_tree=E.fromstring(edited);newidx={n.get('id'):n for n in new_tree.iter() if n.get('id') and n.tag!='ref'}
seen=set()
for n in new_tree.iter():
 i=n.get('id')
 if n.tag=='ref':assert i in seen
 elif i:assert i not in seen;seen.add(i)
target=out/'EREV_H3R1_ClockStop540.proj'
with ZipFile(source) as old,ZipFile(target,'w') as new:
 new.comment=old.comment
 for info in old.infolist():new.writestr(copy(info),edited.encode() if info.filename=='project.xml' else old.read(info))
with ZipFile(source) as old,ZipFile(target) as new:
 assert new.testzip() is None
 assert [n for n in old.namelist() if old.read(n)!=new.read(n)]==['project.xml']
# Revert the approved components and new observer connections, then compare all
# original IDs, values, references and model content against the source.
for oid,original in original_objects.items():
 parent=next(n for n in new_tree.iter() if newidx[oid] in list(n));parent[list(parent).index(newidx[oid])]=original
assert canonical(new_tree)==canonical(E.fromstring(xml)),'Unapproved semantic project change'

new_fmu=out/'EREV_Request26_H3R1.fmu'
with ZipFile(source_fmu) as old:
 old_md=old.read('modelDescription.xml');m=E.fromstring(old_md)
 exp=m.find('DefaultExperiment');assert exp.get('stopTime')=='16' and exp.get('stepSize')=='0.002'
 new_md,n=re.subn(rb'(<DefaultExperiment\b[^>]*\bstopTime=")16(")',rb'\g<1>540.002\2',old_md);assert n==1
 parsed=E.fromstring(new_md);parsed.find('DefaultExperiment').set('stopTime','16');assert canonical(parsed)==canonical(m)
 with ZipFile(new_fmu,'w') as new:
  new.comment=old.comment
  for info in old.infolist():new.writestr(copy(info),new_md if info.filename=='modelDescription.xml' else old.read(info))
 with ZipFile(new_fmu) as new:
  assert new.testzip() is None
  assert [n for n in old.namelist() if old.read(n)!=new.read(n)]==['modelDescription.xml']
  unchanged={n:hashlib.sha256(new.read(n)).hexdigest() for n in new.namelist() if n!='modelDescription.xml'}
assert hashlib.sha256(args.evaluator.read_bytes()).hexdigest()=='3875fcb8a233c8774fab50b9df522cb7e7be907dc7f0bceb878891f64807016f'
(out/'REQUEST_INTERFACE_R1.c').write_text(new_code)
(out/'REQUEST_INTERFACE_ORIGINAL.c').write_text(old_code)
qa={'status':'H3R1_STATIC_REPAIR_PASS_ACTUAL_PENDING','source_project_sha256':digest(source),'candidate_project_sha256':digest(target),'source_FMU_sha256':digest(source_fmu),'candidate_FMU_sha256':digest(new_fmu),'project_semantic_changes':['Isolated H3 Request Interface y0 clock: fixed2ms rounded index; same100/535s edges','FMU file reference and two cached path copies to unique new H3R1 filename','Cached FMU default stop540.002s, one2ms guard beyond mission540s','Two observation-only C outputs and Generator Monitor inputs/wires expose actual realTime and nominal step index'],'observers':[x[0] for x in observers],'FMU_semantic_changes':['DefaultExperiment.stopTime16->540.002; no other metadata change'],'unchanged_binary_source_hashes':unchanged,'complete_project_semantic_reversion':'PASS','FMU_metadata_reversion_and_all_other_entries_byte_identity':'PASS','ID_reference_and_CRC':'PASS','physical_mission_end_s':540,'nominal_on_off_s':[100,535],'fixed_sync_s':.002,'native_logging_s':.01,'full_frozen_evaluator_sha256':'3875fcb8a233c8774fab50b9df522cb7e7be907dc7f0bceb878891f64807016f','original_actual_result':'29/30 FAIL retained, not relabelled','candidate_actual_result':'NOT_RUN','new_CRUISE_jobs_in_this_build':0}
(out/'BUILD_QA.json').write_text(json.dumps(qa,ensure_ascii=False,indent=2)+'\n');print(json.dumps({'status':qa['status'],'project_sha256':qa['candidate_project_sha256'],'fmu_sha256':qa['candidate_FMU_sha256']},ensure_ascii=False))
