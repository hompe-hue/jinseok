"""Make the four projects from the verified V8 projects. Only the SOC thresholds, the wheel threshold or the road altitude value change."""
import sys,json,re,html,base64,struct,zipfile,hashlib
from copy import copy
from pathlib import Path
D=Path(__file__).resolve().parent;src,dst=map(Path,sys.argv[1:3]);dst.mkdir(parents=True,exist_ok=True)
P=json.loads((D/'PROTOCOL.json').read_text(encoding='utf8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def one(s,a,b):
    assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
for c in P['cases']:
    f=src/(c['source']+'.proj');assert sha(f)==c['source_sha256']
    with zipfile.ZipFile(f) as z:
        x=x0=z.read('project.xml').decode()
        m=[m for m in re.finditer(r'<str>([^<]*s1_wheel[^<]*)</str>',x) if 'realTime' in m[1] and 'y[9]' in m[1]];assert len(m)==1;m=m[0];q=html.unescape(m[1])
        if c['on']!=10:
            q=one(q,'if (a[4] <= 10.0) y[7] = 1.0;',f"if (a[4] <= {c['on']:.1f}) y[7] = 1.0;");q=one(q,'else if (a[4] >= 15.0) y[7] = 0.0;',f"else if (a[4] >= {c['off']:.1f}) y[7] = 0.0;");q=one(q,'(ON<=10.0, OFF>=15.0)',f"(ON<={c['on']:.1f}, OFF>={c['off']:.1f})")
        if c['H_kW'] and c['H_kW']!=35:
            a,b=c['H_kW']*1000.,c['H_kW']*1000.-5000;q=one(q,'if (s1_wheel > 35000.0)',f'if (s1_wheel > {a})');q=one(q,'if (s1_wheel < 30000.0)',f'if (s1_wheel < {b})');q=one(q,'request > 35000.0 W',f'request > {a} W');q=one(q,'below 30000.0 W',f'below {b} W')
        x=x[:m.start(1)]+html.escape(q,quote=False)+x[m.end(1):]
        if c['G']!=c['source_G']:
            enc=lambda g:base64.b64encode(struct.pack('<3d',0.,0.,round(398000*g/100,6))).decode()
            i=x.index('cruise.props.tasks.environment.Inclination');i0=x.rfind('<str>inclination</str>',0,i);k=x.index('road_slope_selection',i);seg=x[i0:k];x=x[:i0]+one(seg,enc(c['source_G']),enc(c['G']))+x[k:]
        t=dst/(c['job']+'.proj')
        with zipfile.ZipFile(t,'x') as o:
            o.comment=z.comment
            for e in z.infolist():o.writestr(copy(e),x.encode() if e.filename=='project.xml' else z.read(e))
    a,b=[re.sub('>','>\n',v).split('\n') for v in(x0,x)];assert len(a)==len(b);ch=[(p.strip(),r.strip()) for p,r in zip(a,b) if p!=r]
    c['project_sha256']=sha(t);c['changed_lines']=len(ch);print(c['job'],len(ch));[print('   ',p[:90],'->',r[:90]) for p,r in ch]
(D/'PROTOCOL.json').write_text(json.dumps(P,indent=1,ensure_ascii=False)+'\n',encoding='utf8')
