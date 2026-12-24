"""Prepare one local copy only. No AVL calls or uploads. Python 3.10+."""
import argparse, csv, hashlib, html, json, re, sys, zipfile
from copy import copy
from pathlib import Path
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parent
V8=ROOT.parent/'erev_v8_20261224'
def read(p):return json.loads(p.read_text(encoding='utf8'))
sources={c['case']:c for n in ('MAIN','OVERTAKE') for c in read(V8/(n+'_PROTOCOL.json'))['cases']}
def plan():
    rows=[]
    def add(route,h,t,stage):
        d=route.startswith('D_')
        src=route+('_S10W25' if d else '_S10W35')
        c=sources[src]
        reuse=(h,t)==(c['pth_W']//1000,60)
        job='TR_'+route+('_SOC' if not h else f'_W{h}_T{t}')
        rows.append(dict(seq=len(rows)+1,stage=stage,job=job,source=src,action='REVIEW_V8' if reuse else 'RUN',kW=h,seconds=t,end_s=c['T'],soc0=c['soc0'],sha256_source=c['sha256']))
    for route in ['D_WLTC','D_US06','D_FTP75','D_HWFET']:add(route,0,0,'BASE')
    for h,t in [(35,60)]+[(h,t) for t in [60,30,15,90] for h in [25,30,35,40,45] if (h,t)!=(35,60)]:
        for route in ['D_WLTC','P_100_6','P_120_4']:add(route,h,t,'GRID')
    return rows
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def replace(xml,c,h,t):
    # Replace only the wheel latch comparisons. Keep original release timer fixed at 60 s.
    old=c['pth_W']
    docs=list(re.finditer(r'<str>([^<]*s1_wheel[^<]*)</str>',xml))
    docs=[m for m in docs if 'realTime' in m[1] and 'y[9]' in m[1]]
    if len(docs)!=1:raise ValueError('Inspect Request Interface XML manually: expected one function')
    m=docs[0]; code=html.unescape(m[1])
    def change(s,pat,expected,new):
        ms=list(re.finditer(pat,s))
        if len(ms)!=1 or float(ms[0][1])!=expected:raise ValueError('Unexpected source expression: '+pat)
        a,b=ms[0].span(1)
        return s[:a]+str(float(new))+s[b:]
    num=r'([0-9.]+)\s*\)'
    threshold=h*1000 if h else 1e9
    code=change(code,r'if\s*\(s1_wheel\s*>\s*'+num,old,threshold)
    code=change(code,r'if\s*\(s1_wheel\s*<\s*'+num,old-5000,threshold-5000)
    timer=r'if\s*\(realTime\s*-\s*y\[9\][^)]*?>=\s*'+num
    timers=list(re.finditer(timer,code))
    if len(timers)!=2 or any(float(u[1])!=60 for u in timers):raise ValueError('Inspect timers')
    a,b=timers[0].span(1)
    if 'y[8] = 1.0' not in code[b:timers[1].start()]:raise ValueError('ON timer order')
    code=code[:a]+str(float(t or 60))+code[b:]
    code=re.sub(r'/\* V7: SOC start.*?\*/',f'/* TR ON > {threshold} W for {t or 60} s, release < {threshold-5000} W for 60 s */',code,count=1,flags=re.S)
    result=xml[:m.start(1)]+html.escape(code,quote=False)+xml[m.end(1):]
    ET.fromstring(result)
    return result
def issue(row,src,dst):
    if row['action']!='RUN':raise ValueError('Existing V8 case: review original only')
    f=src/(row['source']+'.proj');c=sources[row['source']]
    if sha(f)!=c['sha256']:raise ValueError('V8 source hash differs, locate verified original')
    dst.mkdir(exist_ok=True,parents=True)
    target=dst/(row['job']+'.proj')
    with zipfile.ZipFile(f) as z:
        if z.namelist().count('project.xml')!=1:raise ValueError('project.xml')
        xml=replace(z.read('project.xml').decode('utf8'),c,row['kW'],row['seconds'])
        with zipfile.ZipFile(target,'x') as out:
            out.comment=z.comment
            for ent in z.infolist():out.writestr(copy(ent),xml.encode() if ent.filename=='project.xml' else z.read(ent))
    with zipfile.ZipFile(target) as check:
        if check.testzip() or check.read('project.xml')!=xml.encode():raise ValueError('archive check')
    print(json.dumps(dict(job=row['job'],sha256=sha(target),source_sha256=c['sha256'],status='PREPARED_ONLY')))
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('case',help='1-64 or D_FTP75/D_HWFET/D_US06 with --selected H T')
    ap.add_argument('--selected',nargs=2,type=int)
    ap.add_argument('--src',type=Path,default=Path('C:/CRUISEM/EREV_V8_20261223'))
    ap.add_argument('--dst',type=Path,default=Path('C:/CRUISEM/EREV_TR_20261224'))
    a=ap.parse_args()
    if a.selected:
        h,t=a.selected
        if a.case not in ('D_FTP75','D_HWFET','D_US06'):ap.error('holdout cycle')
        row=next(x for x in plan() if x['stage']=='GRID' and x['source'].startswith('D_WLTC') and (x['kW'],x['seconds'])==(h,t))
        for k in ('source','job'):row[k]=row[k].replace('D_WLTC',a.case)
    else:
        if not 1<=int(a.case)<=64:ap.error('seq')
        row=plan()[int(a.case)-1]
    issue(row,a.src,a.dst)
if __name__=='__main__':main()
