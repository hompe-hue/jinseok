"""Expose real Environment outputs, wire the external vehicle grade and observe both ends."""
from copy import copy,deepcopy
from pathlib import Path
from hashlib import sha256
from xml.etree import ElementTree as ET
from zipfile import ZipFile
import argparse,json,re

SOURCE_SHA='acb7bef451273d6907b61be11d5be84f88044c592b33a6384ddb82da198f5d6f'
OBSERVATIONS=[
 ('Road Inclination Source','Cycle Run','Road inclination','dimensionless~percent'),
 ('Road Gradient Actual','Vehicle','Road gradient Out','dimensionless~percent'),
 ('Inclination Resistance Force','Vehicle','Resistance force - inclination','force~N'),
 ('Road Altitude Source','Cycle Run','Road altitude','length~m'),
]

def fields(n):
 d=n.find('dict') if n.tag=='object' else n
 return {k.text:v for k,v in zip(d[::2],d[1::2])}

def span(xml,oid,kind='object'):
 start=re.search(r'<'+kind+r'\b[^>]*\bid="'+oid+r'"[^>]*>',xml);assert start
 depth=1
 for tag in re.finditer(r'</?'+kind+r'\b[^>]*>',xml[start.end():]):
  depth+=-1 if tag.group().startswith('</') else int(not tag.group().endswith('/>'))
  if depth==0:return start.start(),start.end()+tag.end()
 raise ValueError(oid)

def append(xml,oid,kind,additions):
 start,end=span(xml,oid,kind);close=xml.rfind('</'+kind+'>',start,end);assert close>=start
 return xml[:close]+'\n'+''.join(ET.tostring(x,encoding='unicode')+'\n' for x in additions)+xml[close:]

def structure(root):
 return [(n.tag,n.attrib,n.text if n.text and n.text.strip() else None,
          n.tail if n.tail and n.tail.strip() else None) for n in root.iter()]

def build(source,target):
 assert sha256(source.read_bytes()).hexdigest()==SOURCE_SHA
 with ZipFile(source) as old:
  assert old.testzip() is None
  xml=old.read('project.xml').decode();root=ET.fromstring(xml)
  nodes={n.get('id'):n for n in root.iter() if n.get('id') and n.tag!='ref'}
  assert fields(nodes['39245'])['road_gradient_from_data_bus'].tag=='false'
  assert fields(nodes['42831'])['road_slope_selection'].find('str').text=='altitude'
  assert fields(nodes['35085'])['Cycle Run'].get('id')=='40649'
  assert fields(nodes['40650'])['Environment'].get('id')=='42596'
  for name in ['Road inclination','Road altitude']:assert name in fields(nodes['42853'])
  assert 'Road gradient' in fields(nodes['39660'])
  assert all(name in fields(nodes['39518']) for name in ['Road gradient Out','Resistance force - inclination'])
  next_id=max(map(int,nodes))+1
  def clone(original):
   nonlocal next_id
   n=deepcopy(original);mapping={}
   for x in n.iter():
    if x.get('id') and x.tag!='ref':mapping[x.get('id')]=str(next_id);next_id+=1
   for x in n.iter():
    if x.get('id') in mapping:x.set('id',mapping[x.get('id')])
   return n
  additions={}
  def stage(oid,items):additions.setdefault(oid,[]).extend(items)
  cycle_ports=fields(nodes['43231'])
  for label,group in [('Road inclination','dimensionless'),('Road altitude','length')]:
   assert label not in cycle_ports
   exposed=clone(nodes['43232']);data=fields(fields(exposed)['data'])
   assert data['direction'].find('str').text=='OUT'
   data['unit_group'].find('str').text=group
   key=ET.Element('str');key.text=label;stage('43231',[key,exposed])
   connection=clone(nodes['43414']);v=fields(connection)
   assert v['role1'].tag=='none' and v['role2'].text=='Environment'
   v['port1'].text=label;v['port2'].text=label
   stage(fields(nodes['43198'])['_conn_list'].get('id'),[connection])
  monitor_ports=fields(nodes['68785']);start_index=len(monitor_ports)
  all_units={n.findtext('str') for n in root.findall('.//compose[@type="act.units.Unit"]')}
  for index,(label,role,port,unit) in enumerate(OBSERVATIONS,start=start_index):
   assert label not in monitor_ports and unit in all_units
   n=clone(nodes['68807']);data=fields(fields(n)['data'])
   data['unit'].find('str').text=unit;data['stc_name'].text=f'IN_PORT_{index}'
   key=ET.Element('str');key.text=label;stage('68785',[key,n])
  graph_changes={}
  for top,wire_template in [('70341','71970'),('76296','77739')]:
   container=fields(nodes[top])['_conn_list'];oid=container.get('id')
   original=[fields(n) for n in container if n.tag=='object']
   assert not any((w['role1'].text=='Vehicle' and w['port1'].text=='Road gradient') or
                  (w['role2'].text=='Vehicle' and w['port2'].text=='Road gradient') for w in original)
   connections=[('Cycle Run','Road inclination','Vehicle','Road gradient')]
   connections += [(role,port,'BMS Monitor',label) for label,role,port,_ in OBSERVATIONS]
   for role1,port1,role2,port2 in connections:
    n=clone(nodes[wire_template]);v=fields(n)
    for k,value in [('role1',role1),('port1',port1),('role2',role2),('port2',port2)]:v[k].text=value
    stage(oid,[n])
   graph_changes[top]=connections
  edited=xml
  for oid,items in additions.items():edited=append(edited,oid,nodes[oid].tag,items)
  start,end=span(edited,'39245');part=edited[start:end]
  part,count=re.subn(r'(<str>road_gradient_from_data_bus</str>\s*)<false\s*/>',lambda m:m[1]+'<true/>',part);assert count==1
  edited=edited[:start]+part+edited[end:]
  check=ET.fromstring(edited);idx={n.get('id'):n for n in check.iter() if n.get('id') and n.tag!='ref'}
  seen=set()
  for n in check.iter():
   oid=n.get('id')
   if n.tag=='ref':assert oid in seen,('Unresolved/forward',oid)
   elif oid is not None:assert oid not in seen;seen.add(oid)
  # Actual graph and unit assertions, not just archive syntax.
  for top in graph_changes:
   wires=[fields(n) for n in fields(idx[top])['_conn_list'] if n.tag=='object']
   matches=[w for w in wires if w['role1'].text=='Cycle Run' and w['port1'].text=='Road inclination' and w['role2'].text=='Vehicle' and w['port2'].text=='Road gradient']
   assert len(matches)==1
  assert fields(idx['39245'])['road_gradient_from_data_bus'].tag=='true'
  for oid,items in additions.items():del idx[oid][-len(items):]
  fields(idx['39245'])['road_gradient_from_data_bus'].tag='false'
  assert structure(check)==structure(root),'Unexpected structural edits'
  target.parent.mkdir(parents=True,exist_ok=True)
  with ZipFile(target,'w') as new:
   new.comment=old.comment
   for entry in old.infolist():new.writestr(copy(entry),edited.encode() if entry.filename=='project.xml' else old.read(entry))
  with ZipFile(target) as new:
   assert new.testzip() is None
   assert old.namelist()==new.namelist()
   assert [n for n in old.namelist() if old.read(n)!=new.read(n)]==['project.xml']
 report={'source_sha256':SOURCE_SHA,'project_sha256':sha256(target.read_bytes()).hexdigest(),
  'CRC_ids_references_and_full_structure_after_reversion':'PASS',
  'vehicle_external_gradient_enabled':True,'cycle_exposed_outputs':['Road inclination','Road altitude'],
  'internal_exposure_connections_added':2,'active_and_template_System_connections_added':10,
  'monitor_channels_added':OBSERVATIONS,'source_and_vehicle_gradient_unit':'dimensionless~no',
  'monitor_gradient_unit':'dimensionless~percent','gradient_value_rule':'0.04 ratio -> 4 percent display; no hard-coded new gradient function.',
  'container_addition_counts':{oid:len(items) for oid,items in additions.items()},
  'preserved':'120s speed/altitude profiles, 2ms solver/synchronization/output, all C functions/maps/physical parameters/SOC, auxiliary .4kW and generator OFF.',
  'runtime':'PENDING_ACTUAL_AVL_LOAD_AND_RUN'}
 (target.parent/'BUILD_QA.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps({k:report[k] for k in ['project_sha256','CRC_ids_references_and_full_structure_after_reversion','runtime']}))

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('target',type=Path)
 a=p.parse_args();build(a.source,a.target)
