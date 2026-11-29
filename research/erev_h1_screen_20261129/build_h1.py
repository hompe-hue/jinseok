"""Build one generator-OFF flat/altitude-grade load-screen from the issued 2 ms file."""
from copy import copy
from pathlib import Path
from hashlib import sha256
from xml.etree import ElementTree as ET
from zipfile import ZipFile
import argparse,base64,json,re
import numpy as np

SOURCE_SHA='5761583ce9f5e3a11a8c026ef0783260056335c3131169e9a13c7eead20fb75f'
ARRAYS={
 '40669':[0.,50.,120.], '40674':[0.,120.,120.],
 '40678':[1,1,1], '40682':[0.,0.,0.], '40686':[1,1,0],
 '40690':[0.,120.,120.], '40694':[0.,120.,120.],
 '42786':[0.,2000.,6000.], '42791':[0.,0.,160.],
}

def fields(n):
 d=n.find('dict') if n.tag=='object' else n
 return {k.text:v for k,v in zip(d[::2],d[1::2])}

def span(xml,oid):
 start=re.search(r'<object\b[^>]*\bid="'+oid+r'"[^>]*>',xml);assert start
 depth=1
 for tag in re.finditer(r'</?object\b[^>]*>',xml[start.end():]):
  depth+= -1 if tag.group().startswith('</') else int(not tag.group().endswith('/>'))
  if depth==0:return start.start(),start.end()+tag.end()
 raise ValueError(oid)

def structure(root):
 return [(n.tag,n.attrib,n.text if n.text and n.text.strip() else None,
          n.tail if n.tail and n.tail.strip() else None) for n in root.iter()]

def build(source,target):
 assert sha256(source.read_bytes()).hexdigest()==SOURCE_SHA
 with ZipFile(source) as old:
  assert old.testzip() is None
  text=old.read('project.xml').decode();original=ET.fromstring(text)
  nodes={n.get('id'):n for n in original.iter() if n.get('id') and n.tag!='ref'}
  # System.Cycle Run is a shared reference to element 40649, NOT the FLA environment.
  assert fields(nodes['35085'])['Cycle Run'].get('id')=='40649'
  assert fields(nodes['40650'])['Environment'].get('id')=='42596'
  assert fields(nodes['42831'])['road_slope_selection'].find('str').text=='altitude'
  assert fields(nodes['39245'])['road_gradient_from_data_bus'].tag=='false'
  assert fields(nodes['79175'])['value'].text=='0.002'
  assert fields(nodes['79207'])['time_step_type'].find('str').text=='fixed'
  assert fields(nodes['79208'])['value'].text=='0.002'
  assert fields(nodes['79185'])['output_after_every'].text=='1'
  for oid,values in ARRAYS.items():
   n=nodes[oid];assert n.tag=='numpy_array'
   dtype=np.dtype(n.get('dtype'));values=np.asarray(values,dtype=dtype)
   pattern=r'(<numpy_array\b[^>]*\bid="'+oid+r'"[^>]*>)(.*?)(</numpy_array>)'
   match=re.search(pattern,text,re.S);assert match
   opening,count=re.subn(r'\bdim="[^"]*"','dim="3"',match[1]);assert count==1
   encoded=base64.b64encode(values.tobytes()).decode()
   text=text[:match.start()]+opening+encoded+match[3]+text[match.end():]
  start,end=span(text,'79183');frag=text[start:end]
  frag,count=re.subn(r'(<str>value</str>\s*<num>)30\.0(</num>)',lambda m:m[1]+'120.0'+m[2],frag);assert count==1
  text=text[:start]+frag+text[end:]
  # Rename the profile's descriptive label only; the existing case binding is retained.
  start,end=span(text,'40699');frag=text[start:end]
  assert '<str>C2_CAL_61905060</str>' in frag
  frag=frag.replace('<str>C2_CAL_61905060</str>','<str>H1_120_Flat_Grade4_OFF</str>')
  text=text[:start]+frag+text[end:]
  final=ET.fromstring(text);idx={n.get('id'):n for n in final.iter() if n.get('id') and n.tag!='ref'}
  seen=set()
  for n in final.iter():
   oid=n.get('id')
   if n.tag=='ref':assert oid in seen
   elif oid is not None:assert oid not in seen;seen.add(oid)
  for oid,values in ARRAYS.items():
   n=idx[oid];actual=np.frombuffer(base64.b64decode(n.text),dtype=n.get('dtype'))
   assert np.array_equal(actual,np.asarray(values,dtype=n.get('dtype')))
   n.attrib.clear();n.attrib.update(nodes[oid].attrib);n.text=nodes[oid].text
  assert fields(idx['79183'])['value'].text=='120.0';fields(idx['79183'])['value'].text='30.0'
  assert fields(idx['40699'])['name'].text=='H1_120_Flat_Grade4_OFF';fields(idx['40699'])['name'].text='C2_CAL_61905060'
  assert structure(final)==structure(original),'Unexpected XML change beyond nine arrays and two scalar fields'
  target.parent.mkdir(parents=True,exist_ok=True)
  with ZipFile(target,'w') as new:
   new.comment=old.comment
   for entry in old.infolist():new.writestr(copy(entry),text.encode() if entry.filename=='project.xml' else old.read(entry))
  with ZipFile(target) as new:
   assert new.testzip() is None
   assert new.namelist()==old.namelist()
   assert [n for n in old.namelist() if old.read(n)!=new.read(n)]==['project.xml']
 report={'source_sha256':SOURCE_SHA,'project_sha256':sha256(target.read_bytes()).hexdigest(),
         'CRC_unique_ID_backward_reference_and_full_reversion_structure_checks':'PASS',
         'edits':{'serialized_arrays':ARRAYS,'end_s':[30,120],'profile_display_name':'H1_120_Flat_Grade4_OFF'},
         'active_cycle_environment_id':'42596','slope_mode_already_altitude_preserved':True,
         'global_step_and_sync_s':.002,'output_every_steps':1,'expected_native_rows':60001,
         'preserved':'C functions, battery SOC, physical maps/parameters, roadload, auxiliary load, wiring, generator OFF, all solver settings.',
         'runtime':'PENDING_ACTUAL_CRUISE_M_LOAD_AND_RUN'}
 (target.parent/'BUILD_QA.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps({k:report[k] for k in ['project_sha256','CRC_unique_ID_backward_reference_and_full_reversion_structure_checks','runtime']}))

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('target',type=Path)
 a=p.parse_args();build(a.source,a.target)
