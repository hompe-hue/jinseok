"""Change only global synchronization/timestep in the exact previously issued PROJ."""
from copy import copy
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET
import argparse,json,re

SOURCE_SHA='4048cfc65ce59ea3a708d304bd8623257cd8e9bae62dd60a50b8a90cf3e6b67a'
CHANGES={
    '79175':('value','0.01','0.002','global synchronization, seconds'),
    '79208':('value','0.01','0.002','global fixed timestep, seconds'),
    '79209':('value','0.01','0.002','global initial timestep, seconds'),
    '79211':('value','10.0','2.0','global maximum timestep, milliseconds'),
    '79207':('time_step_type','auto','fixed','global timestep selection'),
}

def fields(node):
    d=node.find('dict') if node.tag=='object' else node
    return {k.text:v for k,v in zip(d[::2],d[1::2])}

def span(xml,object_id):
    start=re.search(r'<object\b[^>]*\bid="'+object_id+r'"[^>]*>',xml)
    assert start
    depth=1
    for tag in re.finditer(r'</?object\b[^>]*>',xml[start.end():]):
        depth += -1 if tag.group().startswith('</') else int(not tag.group().endswith('/>'))
        if depth==0:return start.start(),start.end()+tag.end()
    raise ValueError(object_id)

def structure(root):
    return [(n.tag,n.attrib,n.text if n.text and n.text.strip() else None,
             n.tail if n.tail and n.tail.strip() else None) for n in root.iter()]

def build(source,target):
    assert sha256(source.read_bytes()).hexdigest()==SOURCE_SHA
    with ZipFile(source) as old:
        assert old.testzip() is None
        original=old.read('project.xml').decode()
        root=ET.fromstring(original)
        nodes={n.get('id'):n for n in root.iter() if n.get('id') and n.tag!='ref'}
        # Verify this is the REEV_MBE global settings block, not a cooling/domain template.
        assert fields(nodes['79172'])['solver_settings'].get('id')=='79207'
        assert fields(nodes['79172'])['synchronization_time'].get('id')=='79174'
        assert fields(nodes['79185'])['output_after_every'].text=='1'
        assert fields(nodes['79183'])['value'].text=='30.0'
        edited=original
        for oid,(key,before,after,description) in CHANGES.items():
            field=fields(nodes[oid])[key]
            if key=='time_step_type':field=field.find('str')
            assert field.text==before
            start,end=span(edited,oid);fragment=edited[start:end]
            if key=='time_step_type':
                pattern=r'(<str>time_step_type</str>\s*<compose[^>]*>\s*<str>)auto(</str>)'
            else:pattern=rf'(<str>{key}</str>\s*<num>){re.escape(before)}(</num>)'
            fragment,count=re.subn(pattern,lambda m:m[1]+after+m[2],fragment)
            assert count==1
            edited=edited[:start]+fragment+edited[end:]
        check=ET.fromstring(edited)
        idx={n.get('id'):n for n in check.iter() if n.get('id') and n.tag!='ref'}
        seen=set()
        for n in check.iter():
            oid=n.get('id')
            if n.tag=='ref':assert oid in seen
            elif oid is not None:assert oid not in seen;seen.add(oid)
        for oid,(key,before,after,_) in CHANGES.items():
            field=fields(idx[oid])[key]
            if key=='time_step_type':field=field.find('str')
            assert field.text==after
            field.text=before
        assert structure(root)==structure(check),'Unexpected structural change'
        target.parent.mkdir(parents=True,exist_ok=True)
        with ZipFile(target,'w') as new:
            new.comment=old.comment
            for entry in old.infolist():
                new.writestr(copy(entry),edited.encode() if entry.filename=='project.xml' else old.read(entry))
        with ZipFile(target) as new:
            assert new.testzip() is None
            assert old.namelist()==new.namelist()
            assert [n for n in old.namelist() if old.read(n)!=new.read(n)]==['project.xml']
    report={'source_sha256':SOURCE_SHA,'corrected_project_sha256':sha256(target.read_bytes()).hexdigest(),
            'archive_CRC':'PASS','backward_references_unique_ids':'PASS',
            'full_structure_equal_after_reverting_exact_five_fields':True,
            'changes':CHANGES,'output_every_steps':1,'end_time_s':30,
            'global_sync_s':.002,'global_fixed_step_s':.002,
            'unchanged':'All physical maps, initial SOC, speed trace, C functions, data bus wiring and domain-specific settings.',
            'runtime_status':'PENDING_ACTUAL_AVL_LOAD_AND_RUN',
            'expected_rows_if_native_2ms_inclusive':15001,
            'original_loop_warnings':'Not removed; no Signal Decoupling inserted.'}
    (target.parent/'BUILD_QA.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('target',type=Path)
    a=p.parse_args();build(a.source,a.target)
