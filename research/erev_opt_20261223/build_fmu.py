import subprocess,shutil,zipfile,hashlib,uuid,json
from pathlib import Path
src=Path('sources/EREV_Request26.c').read_text();md=Path('modelDescription.xml').read_text();O=Path('/mnt/user-data/outputs/EREV_Opt_20261223')
info={}
z0=zipfile.ZipFile('/mnt/user-data/uploads/CRUISEM/EREV_Request26_MS720.fmu');print([i.filename for i in z0.infolist()])
for kw,tag in((26000,'26p0'),(35000,'35p0'),(35500,'35p5')):
    assert src.count('smaller(26000.0,')==1;s=src.replace('smaller(26000.0,',f'smaller({kw}.0,')
    g='{'+str(uuid.uuid5(uuid.NAMESPACE_URL,f'erev-opt-20261223-{tag}-1020'))+'}'
    assert md.count('c98a6c50-5372-4fab-bf13-31f268e159d0')==1 and md.count('720.002')==1 and md.count('26 kW')==1
    m=md.replace('{c98a6c50-5372-4fab-bf13-31f268e159d0}',g).replace('720.002','1020.002').replace('26 kW',f'{kw/1000:g} kW')
    d=Path('/tmp/b_'+tag);shutil.rmtree(d,ignore_errors=True);(d/'binaries/win64').mkdir(parents=True);(d/'binaries/linux64').mkdir(parents=True);(d/'sources').mkdir()
    (d/'sources/EREV_Request26.c').write_text(s);(d/'modelDescription.xml').write_text(m)
    if kw==26000:shutil.copy('binaries/win64/EREV_Request26.dll',d/'binaries/win64');shutil.copy('binaries/linux64/EREV_Request26.so',d/'binaries/linux64')
    else:
        subprocess.run(['python3','-m','ziglang','cc','-target','x86_64-windows-gnu','-O2','-shared','-s','-o',str(d/'binaries/win64/EREV_Request26.dll'),str(d/'sources/EREV_Request26.c')],check=True)
        subprocess.run(['gcc','-O2','-shared','-fPIC','-o',str(d/'binaries/linux64/EREV_Request26.so'),str(d/'sources/EREV_Request26.c')],check=True)
    f=O/f'EREV_Request{tag}_MS1020.fmu'
    with zipfile.ZipFile(f,'w',zipfile.ZIP_DEFLATED) as z:
        for i in z0.infolist():
            if not i.filename.endswith('/'):z.write(d/i.filename,i.filename)
    info[tag]=dict(guid=g,path='C:/CRUISEM/EREV_Opt_20261223/'+f.name,cap=kw/1000,sha256=hashlib.sha256(f.read_bytes()).hexdigest())
json.dump(info,open('/home/claude/work/fmu2.json','w'),indent=1);print(json.dumps(info,indent=1))
