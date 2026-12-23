"""Issue every remaining comparison case from the two accepted source projects. Run once, before any result is read."""
import re,json,hashlib,base64,shutil
from copy import copy,deepcopy
from pathlib import Path
from zipfile import ZipFile
import xml.etree.ElementTree as E,numpy as np,pandas as pd
U=Path('/mnt/user-data/uploads/CRUISEM');sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
S0=U/'EREV_SOC_Pair_120_Grade4_720s_20261207/EREV_Grade4_120_S0_720s.proj.1.backup'
S1=U/'EREV_S1_120_Grade4_720s_20261207/EREV_Grade4_120_S1_720s.proj.1.backup'
assert sha(S0).startswith('f39da0f922f5df4f') and sha(S1).startswith('337ca4039fd7866f')
OUT=Path('/mnt/user-data/outputs/EREV_Cases_20261223');shutil.rmtree(OUT,ignore_errors=True);OUT.mkdir(parents=True)
enc=lambda v:base64.b64encode(np.asarray(v,'<f8').tobytes()).decode()
def canonical(n):return (n.tag,tuple(sorted(n.attrib.items())),n.text.strip() if n.text else '',tuple(canonical(x) for x in n))
def span(s,oid,tag):
    m=re.search(r'<'+tag+r'\b[^>]*\bid="'+oid+r'"[^>]*>',s);assert m;depth=1
    for t in re.finditer(r'</?'+tag+r'\b[^>]*>',s[m.end():]):
        depth+=-1 if t.group().startswith('</') else int(not t.group().endswith('/>'))
        if depth==0:return m.start(),m.end()+t.end()
def replace(s,n):
    a,b=span(s,n.get('id'),n.tag);return s[:a]+E.tostring(n,encoding='unicode')+s[b:]
TPL=Path('s3.c.tpl').read_text()
def s3body(label,on,off):
    return TPL.replace('@LABEL@',label).replace('@ON@',f'{on:.1f}').replace('@OFF@',f'{off:.1f}')\
      .replace('@INIT@','\n'.join(f'    y[{k}] = p_dem;' for k in range(25,45)))\
      .replace('@SHIFT@','\n'.join(f'        y[{k}] = y[{k-1}];' for k in range(44,25,-1)))
def derive_predictive(xml,label,on,off):
    t=E.fromstring(xml);idx={n.get('id'):n for n in t.iter() if n.get('id') and n.tag!='ref'}
    def f(n):
        if n.tag=='ref':n=idx[n.get('id')]
        d=n.find('dict') if n.tag=='object' else n
        return {k.text:v for k,v in zip(d[::2],d[1::2])}
    c=f(idx['35085']);itf=c['Request Interface'];mon=c['Generator Monitor'];top=idx['76296'];appr=[itf,mon,top]
    old={n.get('id'):deepcopy(n) for n in appr};nid=[max(map(int,idx))+1]
    def clone(n):
        n=deepcopy(n);m={}
        for x in n.iter():
            if x.get('id') and x.tag!='ref':m[x.get('id')]=str(nid[0]);nid[0]+=1
        for x in n.iter():
            if x.get('id') in m:x.set('id',m[x.get('id')])
        return n
    def add(d,k,v):
        x=E.Element('str');x.text=k;d.extend([x,v])
    ports=lambda role,name:next(f(x)['_ports'] for x in f(role)['_topos'] if name in f(f(x)['_ports']))
    fp=ports(itf,'Bus Voltage');fm=f(fp);mp=ports(mon,'State');mm=f(mp)
    for k,name in((9,'Battery Discharge Available'),(10,'Motor Loss')):
        p=clone(fm['Bus Voltage']);d=f(p)['data'];f(d)['unit'].find('str').text='power~W';f(d)['stc_name'].text=f'IN_PORT_{k}';add(fp,name,p)
    obs=[('S3 Demand W','power~W'),('S3 Filtered W','power~W'),('S3 Slope W per s','dimensionless~no'),('S3 Forecast W','power~W'),('S3 Margin W','power~W'),('S3 Source Estimate W','power~W')]
    for k,(name,u) in enumerate(obs,15):
        p=clone(fm['Protection OFF']);d=f(p)['data'];f(d)['unit'].find('str').text=u;f(d)['stc_name'].text=f'OUT_PORT_{k}';add(fp,name,p)
        p=clone(mm['State']);d=f(p)['data'];f(d)['unit'].find('str').text=u;f(d)['stc_name'].text=f'IN_PORT_{k+9}';add(mp,name,p)
    for k in range(21,45):
        p=clone(fm['Protection OFF']);d=f(p)['data'];f(d)['unit'].find('str').text='dimensionless~no';f(d)['stc_name'].text=f'OUT_PORT_{k}';add(fp,f'S3 Memory {k}',p)
    con=f(top)['_conn_list'];tm=next(n for n in con if f(n)['role1'].text=='Request Interface' and f(n)['role2'].text=='Generator Monitor')
    wires=[('BMS ECM','Max. Power Discharge','Request Interface','Battery Discharge Available'),('E-Motor','Total power loss','Request Interface','Motor Loss')]+[('Request Interface',n,'Generator Monitor',n) for n,_ in obs]
    for w in wires:
        x=clone(tm)
        for k,v in zip(['role1','port1','role2','port2'],w):f(x)[k].text=v
        con.append(x)
    f(f(f(itf)['_props'])['c_function'])['function_editor'].text=s3body(label,on,off)
    new=xml
    for n in appr:new=replace(new,n)
    chk=E.fromstring(new);ci={n.get('id'):n for n in chk.iter() if n.get('id') and n.tag!='ref'};seen=set()
    for n in chk.iter():
        o=n.get('id')
        if n.tag=='ref':assert o in seen
        elif o:assert o not in seen;seen.add(o)
    for oid,orig in old.items():
        par=next(n for n in chk.iter() if ci[oid] in list(n));par[list(par).index(ci[oid])]=orig
    assert canonical(chk)==canonical(E.fromstring(xml))
    return new
def setarr(s,oid,old,new):
    p=re.compile(r'(<numpy_array id="'+oid+r'" dtype="&lt;f8" dim="\d+" coding="base64">)([^<]*)(</numpy_array>)');m=p.findall(s);assert len(m)==1
    cur=np.frombuffer(base64.b64decode(m[0][1]),'<f8')
    if old is not None:assert np.array_equal(cur,old),(oid,cur)
    return p.sub(lambda k:k[1]+enc(new)+k[3],s),cur
x0=ZipFile(S0).read('project.xml').decode();x1=ZipFile(S1).read('project.xml').decode()
def s2(x):
    a=x.replace('/* S0: established','/* S2: established').replace('a[4] &lt;= 6.0','a[4] &lt;= 15.0').replace('a[4] &gt;= 8.0','a[4] &gt;= 18.0');assert a!=x and a.count('a[4] &lt;= 15.0')==1 and a.count('a[4] &gt;= 18.0')==1;return a
base={'S0':(S0,x0),'S1':(S1,x1),'S2':(S0,s2(x0)),'S3':(S1,derive_predictive(x1,'S3',6.,8.)),'S4':(S1,derive_predictive(x1,'S4',15.,18.))}
pack=json.loads(Path('proto/PACK_INPUTS.json').read_text());u=pack['curves']['IdleVoltage'];r=pack['curves']['OhmicResistanceDischarge'];tables={}
def issue(name,strat,V,G,limit):
    src,x=base[strat]
    if V!=120:
        for o in('40674','40690','40694'):x,_=setarr(x,o,[0,120,120],[0,V,V])
    if G!=4:x,_=setarr(x,'42791',[0,0,1520],[0,0,38000*G/100])
    _,soc=setarr(x,'68898',None,np.zeros(1));_,av=setarr(x,'68903',None,np.zeros(1));tab=av
    if limit=='A':
        I=530*np.minimum(1,soc/30);tab=np.minimum(av,I*(np.interp(soc,u['soc_percent'],u['value'])-I*np.interp(soc,r['soc_percent'],r['value']))/1000);x,_=setarr(x,'68903',av,tab)
    tables[limit or 'M0']=dict(soc=soc.tolist(),kW=tab.tolist())
    E.fromstring(x);assert x.count('C:/CRUISEM/EREV_Request26_MS720.fmu')==3
    p=OUT/(name+'.proj')
    with ZipFile(src) as s,ZipFile(p,'w') as d:
        d.comment=s.comment
        for i in s.infolist():d.writestr(copy(i),x.encode() if i.filename=='project.xml' else s.read(i))
    with ZipFile(p) as z:assert z.testzip() is None
    return dict(case=name,strategy=strat,speed_kmh=V,grade_pct=G,limit=limit or 'M0',end_s=720,source=src.name,sha256=sha(p))
L=[]
for V,G in((120,4),(100,4),(120,6)):
    for s in('S0','S1','S2','S3','S4'):
        if (V,G)==(120,4) and s in('S0','S1','S2') or (V,G,s)==(100,4,'S0'):continue
        L.append(issue(f'E_{V}_{G}_{s}',s,V,G,None))
for s in('S0','S1','S2','S3','S4'):L.append(issue(f'E_120_4_{s}_LimA',s,120,4,'A'))
json.dump(dict(issued='2026-12-23 before results',rule_note='120/6 target is 15 min; physical end kept 720 s because SOC 5% is predicted before 720 s for every strategy and model SOC reaches 0 before 1020 s',limit_A='min(existing table, 530A*min(1,SOC/30)*(OCV-I*R)); assumption recorded in the 2026-10-17 deck, NOT measured',cases=L),open(OUT/'CASES.json','w'),indent=1)
json.dump(tables,open('tables.json','w'))
for c in L:print(c['case'],c['sha256'][:12])
