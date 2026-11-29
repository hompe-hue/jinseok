"""Inspect the exact issued archive, not the unprovided executed snapshot."""
import hashlib,json,sys
from pathlib import Path
import numpy as np
from audit_dis80_semantic import SavedProject
from evaluate import read

project_path,out=map(Path,sys.argv[1:])
sha=hashlib.sha256(project_path.read_bytes()).hexdigest()
assert sha=='4048cfc65ce59ea3a708d304bd8623257cd8e9bae62dd60a50b8a90cf3e6b67a'
p=SavedProject(project_path)
global_props=p.fields(p.index['79172'])
assert p.resolve(global_props['solver_settings']).get('id')=='79207'
assert p.resolve(global_props['synchronization_time']).get('id')=='79174'
sync=p.decode(p.index['79174'])
solver=p.decode(p.index['79207'])
profile=[col[2] for col in p.arrays_under(p.index['40662'])]
vehicle,_=read(out/'inputs/Vehicle.csv',())
error=float(abs(np.interp(vehicle.Time,profile[0],profile[1])-vehicle['Desired Velocity']).max())
functions=[]
for n in p.root.iter('str'):
    s=p.decode(n)
    if len(s)>200 and ('#define i_cons_1' in s or '#define soc_actual_in' in s): functions.append(s)
(out/'ISSUED_PROJECT_FUNCTIONS.txt').write_text('\n\n'.join(functions)+'\n')
result={'issued_project_sha256':sha,'zip_CRC':'PASS','global_synchronization':sync,
        'global_solver':solver,'template_cooling_solver_id':'78964',
        'template_cooling_solver':p.decode(p.index['78964']),
        'output_settings':p.decode(p.index['79185']),
        'max_abs_target_trace_vs_embedded_066_kmh':error,
        'identity_limit':'Issued archive inspected; executed saved PROJ/EFM was not provided.'}
(out/'ISSUED_PROJECT_AUDIT.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'issued_project_CRC':'PASS','profile_max_error_kmh':error,'sync_s':p.amount(p.index['79174'],'synchronization_time')},ensure_ascii=False))
