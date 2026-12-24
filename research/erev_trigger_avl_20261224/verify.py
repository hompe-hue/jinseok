"""Offline integrity test against committed controller template. Never runs AVL."""
from prepare import *
import ast
rows=plan()
assert len({x['job'] for x in rows})==len(rows)==64
assert sum(x['action']=='RUN' for x in rows)==61
code=next(ast.literal_eval(n.value) for n in ast.parse((V8/'code/v7_build.py').read_text(encoding='utf8')).body if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','')=='CODE')
for row in rows:
    c=sources[row['source']]
    src=code.format(on=10.,off=15.,pth=c['pth_W'],prel=c['pth_W']-5000.,conf=60.)
    xml='<x><str>'+html.escape(src,quote=False)+'</str></x>'
    new=ET.fromstring(replace(xml,c,row['kW'],row['seconds']))[0].text
    h=row['kW']*1000 or 1e9
    assert f's1_wheel > {float(h)}' in new and f's1_wheel < {float(h-5000)}' in new
    assert re.findall(r'y\[9\] \+ 0.000000001 >= ([0-9.]+)',new)==[str(float(row['seconds'] or 60)),'60.0']
    if row['action']=='REVIEW_V8':
        r=read(V8/'results'/(c['case']+'.json'))
        assert r['valid'] and r['case']==c['case']
if '--write' in sys.argv:
    with (ROOT/'queue.csv').open('x',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
with (ROOT/'queue.csv').open(encoding='utf8') as f:assert list(csv.DictReader(f))==[{k:str(v) for k,v in x.items()} for x in rows]
print('64 rows, 61 new, 3 V8 reviews, template OK. No PC projects tested.')
import tempfile,contextlib,io
with tempfile.TemporaryDirectory() as temp:
    path=Path(temp)
    row=rows[0];name=row['source'];c=sources[name];orig=c['sha256']
    src=code.format(on=10.,off=15.,pth=c['pth_W'],prel=c['pth_W']-5000.,conf=60.)
    f=path/(name+'.proj')
    with zipfile.ZipFile(f,'x') as z:
        z.writestr('project.xml','<x><str>'+html.escape(src,quote=False)+'</str></x>')
        z.writestr('marker','untouched')
    c['sha256']=sha(f)
    with contextlib.redirect_stdout(io.StringIO()):issue(row,path,path)
    with zipfile.ZipFile(path/(row['job']+'.proj')) as z:assert z.read('marker')==b'untouched'
    try:issue(row,path,path)
    except FileExistsError:pass
    else:raise AssertionError('overwrite')
    assert sha(f)==c['sha256']
    c['sha256']=orig
print('Synthetic ZIP round trip and no overwrite OK')
