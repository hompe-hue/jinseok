"""Keep validated H1R1 physics/path; change mission, initial SOC and logging cadence."""
from copy import copy
from pathlib import Path
from hashlib import sha256
from xml.etree import ElementTree as ET
from zipfile import ZipFile
import argparse,base64,json,re
import numpy as np

SOURCE_SHA='65c7ad634cd8da0467697a6ea332ff56bee1268a967e8418dd428f4143ed1806'

def fields(n):
 d=n.find('dict') if n.tag=='object' else n
 return {k.text:v for k,v in zip(d[::2],d[1::2])}

def span(xml,oid):
 start=re.search(r'<object\b[^>]*\bid="'+oid+r'"[^>]*>',xml);assert start
 depth=1
 for tag in re.finditer(r'</?object\b[^>]*>',xml[start.end():]):
  depth+=-1 if tag.group().startswith('</') else int(not tag.group().endswith('/>'))
  if depth==0:return start.start(),start.end()+tag.end()
 raise ValueError(oid)

def structure(root):
 return [(n.tag,n.attrib,n.text if n.text and n.text.strip() else None,
          n.tail if n.tail and n.tail.strip() else None) for n in root.iter()]

def build(source,target,definition):
 assert sha256(source.read_bytes()).hexdigest()==SOURCE_SHA
 end=definition['end_time_s']
 changes={'51245':('value','92.85225410468092','16.0'),
          '51821':('value','92.85225410468092','16.0'),
          '79183':('value','120.0',str(float(end))),
          '79185':('output_after_every','1','5')}
 arrays={'40669':[0.,50.,float(end)],'42786':[0.,2000.,20000.],'42791':[0.,0.,720.]}
 with ZipFile(source) as old:
  assert old.testzip() is None
  xml=old.read('project.xml').decode();root=ET.fromstring(xml)
  nodes={n.get('id'):n for n in root.iter() if n.get('id') and n.tag!='ref'}
  assert fields(nodes['39245'])['road_gradient_from_data_bus'].tag=='true'
  assert fields(nodes['79175'])['value'].text=='0.002'
  assert fields(nodes['79208'])['value'].text=='0.002'
  assert fields(nodes['79207'])['time_step_type'].find('str').text=='fixed'
  edited=xml
  for oid,(key,before,after) in changes.items():
   assert fields(nodes[oid])[key].text==before
   start,stop=span(edited,oid);part=edited[start:stop]
   pattern=rf'(<str>{key}</str>\s*<num>){re.escape(before)}(</num>)'
   part,count=re.subn(pattern,lambda m:m[1]+after+m[2],part);assert count==1
   edited=edited[:start]+part+edited[stop:]
  for oid,values in arrays.items():
   n=nodes[oid];assert n.tag=='numpy_array' and n.get('dim')=='3'
   encoded=base64.b64encode(np.asarray(values,dtype=n.get('dtype')).tobytes()).decode()
   pattern=r'(<numpy_array\b[^>]*\bid="'+oid+r'"[^>]*>).*?(</numpy_array>)'
   edited,count=re.subn(pattern,lambda m:m[1]+encoded+m[2],edited,flags=re.S);assert count==1
  start,stop=span(edited,'40699');part=edited[start:stop]
  assert '<str>H1_120_Flat_Grade4_OFF</str>' in part
  part=part.replace('<str>H1_120_Flat_Grade4_OFF</str>','<str>H2_SOC16_Grade4_OFF</str>')
  edited=edited[:start]+part+edited[stop:]
  check=ET.fromstring(edited);idx={n.get('id'):n for n in check.iter() if n.get('id') and n.tag!='ref'}
  seen=set()
  for n in check.iter():
   oid=n.get('id')
   if n.tag=='ref':assert oid in seen
   elif oid is not None:assert oid not in seen;seen.add(oid)
  for oid,(key,before,after) in changes.items():
   assert fields(idx[oid])[key].text==after;fields(idx[oid])[key].text=before
  for oid,values in arrays.items():
   actual=np.frombuffer(base64.b64decode(idx[oid].text),dtype=idx[oid].get('dtype'))
   assert np.array_equal(actual,values);idx[oid].text=nodes[oid].text
  assert fields(idx['40699'])['name'].text=='H2_SOC16_Grade4_OFF'
  fields(idx['40699'])['name'].text='H1_120_Flat_Grade4_OFF'
  assert structure(check)==structure(root),'Unintended changes'
  with ZipFile(target,'w') as new:
   new.comment=old.comment
   for entry in old.infolist():new.writestr(copy(entry),edited.encode() if entry.filename=='project.xml' else old.read(entry))
  with ZipFile(target) as new:
   assert new.testzip() is None and new.namelist()==old.namelist()
   assert [n for n in old.namelist() if old.read(n)!=new.read(n)]==['project.xml']
 report={'source_sha256':SOURCE_SHA,'project_sha256':sha256(target.read_bytes()).hexdigest(),
  'CRC_reference_ID_and_full_reversion_structure_checks':'PASS','scalar_changes':changes,
  'array_changes':arrays,'profile_label':'H2_SOC16_Grade4_OFF','integration_step_s':.002,
  'logging_step_s':.01,'expected_rows':end*100+1,
  'preserved':'Grade source/vehicle wiring and observers; all physical maps, parameters, mass, battery curves, C functions and generator OFF. No cutoff imposed at SOC5%.',
  'runtime':'PENDING_ACTUAL_AVL_LOAD_AND_RUN'}
 (target.parent/'BUILD_QA.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps({k:report[k] for k in ['project_sha256','CRC_reference_ID_and_full_reversion_structure_checks','runtime']}))

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('target',type=Path)
 a=p.parse_args();d=json.loads(Path(__file__).with_name('TEST_DEFINITION.json').read_text());build(a.source,a.target,d)
