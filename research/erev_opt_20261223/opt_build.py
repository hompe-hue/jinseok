import re,json,hashlib,base64,sys
from copy import copy
from pathlib import Path
from zipfile import ZipFile
import xml.etree.ElementTree as E,numpy as np
U=Path('/mnt/user-data/uploads/CRUISEM');sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
S0=U/'EREV_SOC_Pair_120_Grade4_720s_20261207/EREV_Grade4_120_S0_720s.proj.1.backup';assert sha(S0).startswith('f39da0f922f5df4f')
OUT=Path('/mnt/user-data/outputs/EREV_Opt_20261223');OUT.mkdir(parents=True,exist_ok=True)
enc=lambda v:base64.b64encode(np.asarray(v,'<f8').tobytes()).decode()
def setarr(s,oid,old,new):
    p=re.compile(r'(<numpy_array id="'+oid+r'" dtype="&lt;f8" dim="\d+" coding="base64">)([^<]*)(</numpy_array>)');m=p.findall(s);assert len(m)==1
    assert np.array_equal(np.frombuffer(base64.b64decode(m[0][1]),'<f8'),old),oid;return p.sub(lambda k:k[1]+enc(new)+k[3],s)
def one(s,a,b):assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
X=ZipFile(S0).read('project.xml').decode()
def issue(name,V,G,on,off,T=720,fmu=None,extra=None):
    x=X
    if V!=120:
        for o in('40674','40690','40694'):x=setarr(x,o,[0,120,120],[0,V,V])
    if G!=4:x=setarr(x,'42791',[0,0,1520],[0,0,38000*G/100])
    x=one(x,'/* S0: established','/* O: SOC threshold');x=one(x,'a[4] &lt;= 6.0',f'a[4] &lt;= {on}');x=one(x,'a[4] &gt;= 8.0',f'a[4] &gt;= {off}')
    if T!=720:
        for o in('40669',):x=setarr(x,o,[0,50,720],[0,50,T])
        i=x.index('<object type="act.units.Amount" id="79183">');j=x.index('</object>',i);b=x[i:j];x=x[:i]+one(b,'<num>720.0</num>',f'<num>{T}.0</num>')+x[j:]
    if fmu:
        path,guid=fmu;assert x.count('C:/CRUISEM/EREV_Request26_MS720.fmu')==3;x=x.replace('C:/CRUISEM/EREV_Request26_MS720.fmu',path);x=one(x,'{c98a6c50-5372-4fab-bf13-31f268e159d0}',guid)
    if extra:x=extra(x)
    E.fromstring(x);p=OUT/(name+'.proj')
    with ZipFile(S0) as s,ZipFile(p,'w') as d:
        d.comment=s.comment
        for i in s.infolist():d.writestr(copy(i),x.encode() if i.filename=='project.xml' else s.read(i))
    assert ZipFile(p).testzip() is None
    return dict(case=name,V=V,G=G,on=on,off=off,T=T,sha256=sha(p))
