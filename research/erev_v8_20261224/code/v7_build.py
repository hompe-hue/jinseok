"""V7 thesis cases: Bolt EV + Volt L3A/MGA virtual series EREV, SOC start + sustained wheel-power start."""
import re,json,hashlib,base64,html,sys
from copy import copy
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import xml.etree.ElementTree as E,numpy as np,pandas as pd
SRC=Path('/mnt/user-data/uploads/CRUISEM/EREV_Cases_20261223/E_100_4_S1.proj')
OUT=Path('/mnt/user-data/outputs/EREV_V7_20261223');PC='C:/CRUISEM/EREV_V7_20261223/'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
X=ZipFile(SRC).read('project.xml').decode()
enc=lambda v,t='<f8':base64.b64encode(np.asarray(v,t).tobytes()).decode()
def setarr(s,oid,old,new,t='f8'):
    p=re.compile(r'(<numpy_array id="'+oid+r'" dtype="&lt;'+t+r'" dim=")(\d+)(" coding="base64">)([^<]*)(</numpy_array>)');m=p.findall(s);assert len(m)==1,oid
    if old is not None:assert np.array_equal(np.frombuffer(base64.b64decode(m[0][3]),'<'+t),old),oid
    return p.sub(lambda k:k[1]+str(len(new))+k[3]+enc(new,'<'+t)+k[5],s)
def one(s,a,b,n=1):assert s.count(a)==n,(a,s.count(a));return s.replace(a,b)
def amount(s,oid,old,new):
    i=s.index(f'<object type="act.units.Amount" id="{oid}">');j=s.index('</object>',i);b=s[i:j];return s[:i]+one(b,f'<num>{old}</num>',f'<num>{new}</num>')+s[j:]
FMU=dict(path=PC+'EREV_Request26_MS12000.fmu',guid='{7b0c6f9e-26a0-4d0e-9a55-12000c260001}')
def make_fmu():
    s=Path('/mnt/user-data/uploads/CRUISEM/EREV_Request26_MS720.fmu');d=OUT/'EREV_Request26_MS12000.fmu'
    with ZipFile(s) as a,ZipFile(d,'w',ZIP_DEFLATED) as z:
        for i in a.infolist():
            b=a.read(i)
            if i.filename=='modelDescription.xml':
                t=b.decode();t=one(t,'{c98a6c50-5372-4fab-bf13-31f268e159d0}',FMU['guid']);t=one(t,'stopTime="720.002"','stopTime="12000.002"');b=t.encode()
            z.writestr(copy(i),b)
    FMU['sha256']=sha(d)
CODE='''/* V7: SOC start (ON<={on}, OFF>={off}) OR sustained wheel power.
   Wheel start: net wheel request > {pth} W continuously {conf} s.
   Wheel release: below {prel} W continuously {conf} s.
   Current signals only. FMU retains 0.5 s start delay, 10 s ON / 5 s OFF. */
double s1_omega = fabs(a[7]);
double s1_torque = max(0.0, a[5]) * 0.01 * fabs(a[6]);
double s1_wheel = max(0.0, s1_torque * s1_omega
    - 0.11216699300839997 * s1_omega * a[8] * 7.05 / 0.323);
if (realTime <= 0.0)
{{
    y[7] = 0.0;
    y[8] = 0.0;
    y[9] = -1.0;
}}
else
{{
    if (a[4] <= {on}) y[7] = 1.0;
    else if (a[4] >= {off}) y[7] = 0.0;
    if (y[8] < 0.5)
    {{
        if (s1_wheel > {pth})
        {{
            if (y[9] < 0.0) y[9] = realTime;
            if (realTime - y[9] + 0.000000001 >= {conf}) {{ y[8] = 1.0; y[9] = -1.0; }}
        }}
        else y[9] = -1.0;
    }}
    else
    {{
        if (s1_wheel < {prel})
        {{
            if (y[9] < 0.0) y[9] = realTime;
            if (realTime - y[9] + 0.000000001 >= {conf}) {{ y[8] = 0.0; y[9] = -1.0; }}
        }}
        else y[9] = -1.0;
    }}
}}
'''
ORIG=html.unescape(X[X.rfind('<str>',0,X.index('/* Original S1'))+5:X.index('</str>',X.index('/* Original S1'))])
TAIL=ORIG[ORIG.index('y[0] = ((y[7]'):]
A0=126.329494
def issue(name,t,v,soc,on,off,pth,T,alt=((0,2000,40000),(0,0,0)),genset=120.,every=500,cap=167.79):
    x=X;t=np.asarray(t,float);v=np.asarray(v,float);n=len(t);assert len(v)==n and t[-1]>=T
    x=setarr(x,'40669',[0,50,720],t)
    for o in('40674','40690','40694'):x=setarr(x,o,[0,100,100],v)
    x=setarr(x,'40678',[1,1,1],[1]*n,'i8');x=setarr(x,'40682',[0,0,0],[0]*n);x=setarr(x,'40686',[1,1,0],[1]*(n-1)+[0],'i8')
    x=setarr(x,'42786',[0,2000,40000],alt[0]);x=setarr(x,'42791',[0,0,1520],alt[1])
    x=amount(x,'79183','720.0',float(T));x=one(x,'<num>720.002</num>','<num>12000.002</num>')
    for o in('51245','51821'):x=amount(x,o,'16.0',float(soc))
    if cap!=180:
        for o in('51215','51791'):x=amount(x,o,'60.0',round(cap/3,6))
    if genset:
        x=amount(x,'39493','132.6704',round(132.6704+genset,4))
        k=(1757.6704+genset)/1757.6704;x=amount(x,'39418','126.329494',round(A0*k,6))
        i=x.index('<str>gross_weight</str>');j=x.index('</object>',i);x=x[:i]+one(x[i:j],'1757.6704',str(round(1757.6704+genset,4)))+x[j:]
    i=x.index('id="79185"');j=x.index('<str>output_after_every_3d</str>',i);x=x[:i]+one(x[i:j],'<num>5</num>',f'<num>{every}</num>')+x[j:]
    code=CODE.format(on=float(on),off=float(off),pth=float(pth),prel=float(pth)-5000.,conf=60.0)+TAIL
    a=X.rfind('<str>',0,X.index('/* Original S1'))+5;b=X.index('</str>',a);x=one(x,X[a:b],html.escape(code,quote=False))
    x=one(x,'C:/CRUISEM/EREV_Request26_MS720.fmu',FMU['path'],3);x=one(x,'{c98a6c50-5372-4fab-bf13-31f268e159d0}',FMU['guid'])
    E.fromstring(x);p=OUT/(name+'.proj')
    with ZipFile(SRC) as s,ZipFile(p,'w',ZIP_DEFLATED) as d:
        d.comment=s.comment
        for i in s.infolist():d.writestr(copy(i),x.encode() if i.filename=='project.xml' else s.read(i))
    return dict(case=name,soc0=soc,on=on,off=off,pth_W=pth,T=T,genset_kg=genset,cap_Ah=cap,every=every,sha256=sha(p))

FUEL=dict(g_per_kWh_net_DC=275.82,start_g=0.9,density_g_per_L=748.0,engine_rpm=3000,engine_Nm=98,mga_rpm=6000,mga_Nm=-48.02,point_net_kW=25.959,
 source='L3A: Castellano & Cammalleri 2021 Fig.4 (digitised, LHV 43 MJ/kg assumed); MGA/TPIM-A: Yadav Fig.3.14/3.16, 406 V generating quadrant (digitised); starts: about 1.2 mL per warm start of a 1.5 L engine',
 limits='warm steady point, no cold start; ramps use the same specific fuel; applied to the generated energy after each run, not by a CRUISE M engine block')
