"""Make the 15 supplement projects from verified projects. Only the listed inputs change; every changed line is printed and stored.
usage: build.py <V8 projects> <DS projects> <V8 FMU> <output folder>"""
import sys,json,re,html,base64,hashlib
from copy import copy
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import numpy as np
D=Path(__file__).resolve().parent;sys.path.insert(0,str(D));import road
V8,DS,FMU,OUT=map(Path,sys.argv[1:5]);OUT.mkdir(parents=True,exist_ok=True);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def one(s,a,b,n=1):
    assert s.count(a)==n,(a,s.count(a));return s.replace(a,b)
enc=lambda v,t:base64.b64encode(np.asarray(v,'<'+t).tobytes()).decode()
def setarr(s,oid,old,new,t='f8'):
    p=re.compile(r'(<numpy_array id="'+oid+r'" dtype="&lt;'+t+r'" dim=")(\d+)(" coding="base64">)([^<]*)(</numpy_array>)');m=p.findall(s);assert len(m)==1,oid
    if old is not None:assert np.array_equal(np.frombuffer(base64.b64decode(m[0][3]),'<'+t),old),oid
    return p.sub(lambda k:k[1]+str(len(new))+k[3]+enc(new,t)+k[5],s)
def getarr(s,oid,t='f8'):
    m=re.search(r'<numpy_array id="'+oid+r'" dtype="&lt;'+t+r'" dim="\d+" coding="base64">([^<]*)<',s);return np.frombuffer(base64.b64decode(m[1]),'<'+t)
def amount(s,oid,old,new):
    i=s.index(f'<object type="act.units.Amount" id="{oid}">');j=s.index('</object>',i);b=s[i:j];return s[:i]+one(b,f'<num>{old}</num>',f'<num>{new}</num>')+s[j:]
def rule(x,on0,on,H0,H):
    m=[m for m in re.finditer(r'<str>([^<]*s1_wheel[^<]*)</str>',x) if 'realTime' in m[1] and 'y[9]' in m[1]];assert len(m)==1;m=m[0];q=html.unescape(m[1])
    f=lambda v:f'{float(v)}'
    if on!=on0:
        q=one(q,f'if (a[4] <= {f(on0)}) y[7] = 1.0;',f'if (a[4] <= {f(on)}) y[7] = 1.0;');q=one(q,f'else if (a[4] >= {f(on0+5)}) y[7] = 0.0;',f'else if (a[4] >= {f(200 if on<0 else on+5)}) y[7] = 0.0;');q=one(q,f'(ON<={f(on0)}, OFF>={f(on0+5)})',f'(ON<={f(on)}, OFF>={f(200 if on<0 else on+5)})')
    if H!=H0:
        a0,a=H0*1000. or 1e9,H*1000. or 1e9;q=one(q,f'if (s1_wheel > {f(a0)})',f'if (s1_wheel > {f(a)})');q=one(q,f'if (s1_wheel < {f(a0-5000)})',f'if (s1_wheel < {f(a-5000)})');q=one(q,f'request > {f(a0)} W',f'request > {f(a)} W');q=one(q,f'below {f(a0-5000)} W',f'below {f(a-5000)} W')
    return x[:m.start(1)]+html.escape(q,quote=False)+x[m.end(1):]
P=json.loads((D/'PROTOCOL.json').read_text(encoding='utf8'))
for c in P['cases']:
    f=(DS if c['source'].startswith('DS_') else V8)/(c['source']+'.proj');c['source_sha256']=sha(f);e=c['change']
    with ZipFile(f) as z:
        x=x0=z.read('project.xml').decode()
        x=rule(x,c['source_on'],c['on'],c['source_H_kW'],c['H_kW'])
        if 'soc0' in e:
            for o in('51245','51821'):x=amount(x,o,float(e['soc0'][0]),float(e['soc0'][1]))
        if 'aux_kW' in e:x=amount(x,'70093',*e['aux_kW'])
        if 'payload_kg' in e:
            a,b=e['payload_kg'];x=amount(x,'39493',a,b);x=amount(x,'39418',*e['road_load_A_N']);i=x.index('<str>gross_weight</str>');j=x.index('</object>',i);x=x[:i]+one(x[i:j],f"<num>{e['gross_kg'][0]}</num>",f"<num>{e['gross_kg'][1]}</num>")+x[j:]
        if 'road' in e:
            d,h=road.altitude();x=setarr(x,'42786',[0,2000,400000],d);x=setarr(x,'42791',[0,0,23880],h)
            for o in('40674','40690','40694'):x=setarr(x,o,[0,100,100,120,120],[0,100,100,100,100])
        if 'repeat_WLTC' in e:
            n=e['repeat_WLTC'];t0=getarr(x,'40669');v0=getarr(x,'40674');assert len(t0)==5401 and np.array_equal(v0[:1800],v0[1800:3600]);N=1800*n+1
            v=np.r_[np.tile(v0[:1800],n),v0[5400]];x=setarr(x,'40669',None,np.arange(N,dtype=float))
            for o in('40674','40690','40694'):x=setarr(x,o,None,v)
            x=setarr(x,'40678',None,np.ones(N,int),'i8');x=setarr(x,'40682',None,np.zeros(N));x=setarr(x,'40686',None,np.r_[np.ones(N-1,int),0],'i8')
            x=amount(x,'79183','5400.0',float(1800*n));x=one(x,'<num>12000.002</num>','<num>36000.002</num>')
            g='{7b0c6f9e-26a0-4d0e-9a55-36000c260001}';x=one(x,'{7b0c6f9e-26a0-4d0e-9a55-12000c260001}',g);x=one(x,'C:/CRUISEM/EREV_V8_20261223/EREV_Request26_MS12000.fmu','C:/CRUISEM/EREV_SU_20261231/EREV_Request26_MS36000.fmu',3)
            q=OUT/'EREV_Request26_MS36000.fmu'
            with ZipFile(FMU) as a,ZipFile(q,'w',ZIP_DEFLATED) as b:
                for i in a.infolist():
                    w=a.read(i)
                    if i.filename=='modelDescription.xml':w=one(one(w.decode(),'{7b0c6f9e-26a0-4d0e-9a55-12000c260001}',g),'stopTime="12000.002"','stopTime="36000.002"').encode()
                    b.writestr(copy(i),w)
            c['fmu_sha256']=sha(q)
        t=OUT/(c['job']+'.proj');t.unlink(missing_ok=True)
        with ZipFile(t,'x',ZIP_DEFLATED) as o:
            o.comment=z.comment
            for i in z.infolist():o.writestr(copy(i),x.encode() if i.filename=='project.xml' else z.read(i))
    a,b=[re.sub('>','>\n',v).split('\n') for v in(x0,x)];assert len(a)==len(b);ch=[(p.strip(),r.strip()) for p,r in zip(a,b) if p!=r]
    c['project_sha256']=sha(t);c['changed_lines']=len(ch);print(c['seq'],c['job'],len(ch))
    for p,r in ch:print('    ',p[:70].replace('\n',' '),'->',r[:70].replace('\n',' '))
(D/'PROTOCOL.json').write_text(json.dumps(P,indent=1,ensure_ascii=False)+'\n',encoding='utf8')
