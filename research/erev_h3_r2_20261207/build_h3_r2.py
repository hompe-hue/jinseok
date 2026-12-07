"""Remove unsupported integer syntax; do not change the H3 experiment or gates."""
from pathlib import Path
from zipfile import ZipFile
from copy import copy
import xml.etree.ElementTree as E
import argparse,base64,hashlib,json,re,shutil

ROOT=Path(__file__).resolve().parents[1];p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=ROOT/'outputs/erev_h3_r1_20261207/EREV_H3R1_ClockStop540.proj');p.add_argument('--fmu',type=Path,default=ROOT/'outputs/erev_h3_r1_20261207/EREV_Request26_H3R1.fmu');p.add_argument('--out',type=Path,default=ROOT/'outputs/erev_h3_r2_20261207');args=p.parse_args();out=args.out;out.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(args.source)=='982635b2e7faefaaccbcedd5dd0afbc0ac0fad4a12adbb7bd078f51fcb811510'
assert sha(args.fmu)=='a9d24a2e63a63d5cb4292060c306e4b64323981e2a3a0cc5720d73e3b727b347'
with ZipFile(args.source) as z:original=z.read('project.xml').decode()
tree=E.fromstring(original);idx={n.get('id'):n for n in tree.iter() if n.get('id') and n.tag!='ref'}
def fields(n):
 if n.tag=='ref':n=idx[n.get('id')]
 d=n.find('dict') if n.tag=='object' else n
 return {k.text:v for k,v in zip(d[::2],d[1::2])}
def canonical(n):return(n.tag,tuple(sorted(n.attrib.items())),n.text.strip() if n.text else '',tuple(canonical(x) for x in n))
interface=fields(idx['35085'])['Request Interface'];props=fields(fields(interface)['_props']);function=props['c_function'];code=fields(function)['function_editor'];before=code.text
assert 'long h3_sample_index = (long)' in before and '50000L' in before and '(double)h3_sample_index' in before
after='''/* H3R2: fixed 2 ms test clock using the existing AVL double syntax.
   For positive integer N, trunc(z+0.5)>=N iff z+0.5>=N.
   Thus the R1 ON/OFF decisions are preserved without integer types/casts.
   50000 * 0.002 = 100 s; 267500 * 0.002 = 535 s. */
double h3_sample_index = realTime / 0.002;
y[0] = ((h3_sample_index + 0.5) >= 50000.0 &&
        (h3_sample_index + 0.5) < 267500.0) ? 1.0 : 0.0;
y[1] = a[0] + a[1];
y[2] = min(fabs(a[2]), 160.0 * max(0.0, a[3]));
y[3] = 0.0;
/* Observation only: raw double clock coordinate, not a rounded integer. */
y[4] = realTime;
y[5] = h3_sample_index;
'''
code.text=after
oid=function.get('id');m=re.search(r'<object\b[^>]*\bid="'+oid+r'"[^>]*>',original);assert m;depth=1
for token in re.finditer(r'</?object\b[^>]*>',original[m.end():]):
 depth+=-1 if token.group().startswith('</') else int(not token.group().endswith('/>'))
 if depth==0:end=m.end()+token.end();break
edited=original[:m.start()]+E.tostring(function,encoding='unicode')+original[end:]
candidate=E.fromstring(edited);ci={n.get('id'):n for n in candidate.iter() if n.get('id') and n.tag!='ref'}
seen=set()
for n in candidate.iter():
 i=n.get('id')
 if n.tag=='ref':assert i in seen
 elif i:assert i not in seen;seen.add(i)
cc=fields(ci[oid])['function_editor'];assert cc.text==after;cc.text=before
assert canonical(candidate)==canonical(E.fromstring(original)),'Change beyond the one function body'
target=out/'EREV_H3R2_ParserFix540.proj'
with ZipFile(args.source) as source,ZipFile(target,'w') as dest:
 dest.comment=source.comment
 for info in source.infolist():dest.writestr(copy(info),edited.encode() if info.filename=='project.xml' else source.read(info))
with ZipFile(args.source) as source,ZipFile(target) as dest:
 assert dest.testzip() is None and [n for n in source.namelist() if source.read(n)!=dest.read(n)]==['project.xml']
shutil.copy2(args.fmu,out/args.fmu.name);assert sha(out/args.fmu.name)==sha(args.fmu)
(out/'REQUEST_INTERFACE_R1_REJECTED.c').write_text(before);(out/'REQUEST_INTERFACE_R2.c').write_text(after)
# Existing syntax evidence is not a substitute for executing AVL's parser.
examples=[]
for n in E.fromstring(original).iter('str'):
 try:s=base64.b64decode(n.text).decode() if n.get('coding')=='base64' else n.text or ''
 except (ValueError,UnicodeDecodeError):continue
 if 'double den = max(1.0, v);' in s:examples.append(s)
assert examples
(out/'EXISTING_DOUBLE_SYNTAX_EXAMPLE.c').write_text(examples[0])
body=re.sub(r'/\*.*?\*/','',after,flags=re.S)
assert not re.search(r'\blong\b|\bint\b|\(\s*(?:double|long|int)\s*\)|\d[Ll]\b|\bfloor\s*\(',body)
report={'status':'R2_SINGLE_BODY_STATIC_REPAIR_PASS_AVL_PARSE_PENDING','source_R1_project_sha256':sha(args.source),'candidate_project_sha256':sha(target),'unchanged_FMU_sha256':sha(args.fmu),'project_semantic_change':'Only Request Interface c_function.function_editor body; all other IDs/references/values reversion-identical','removed_syntax':['long declaration','long cast','L integer constant suffix','double cast'],'used_syntax':'double declaration, real arithmetic, comparisons, && and ternary; no new math function','control_semantics':'R1 integer-threshold decision is algebraically equivalent for nonnegative 0..540s clock domain','observation_semantics':'y5 now raw double step coordinate realTime/0.002; same port name and units, no feedback','FMU_mission_solver_maps_ports_evaluator':'UNCHANGED_FROM_R1','actual_AVL_parser':'NOT_RUN; previous general-C checks were not sufficient proof','existing_double_example_scope':'Issued vehicle controller already uses double den = max(...); supports the choice but does not certify R2 parsing','native_R1_failure':'retained','new_CRUISE_jobs':0}
(out/'BUILD_QA.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps({'status':report['status'],'project_sha256':report['candidate_project_sha256']}))
