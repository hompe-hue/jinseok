"""Validate raw component identity and cadence before channel-name normalization."""
import argparse,csv,hashlib,json,re
from pathlib import Path
import numpy as np

SOURCES=[
 ('bms 수정.csv','bms.csv','BMS Monitor','libfile_42a084ca18288191a26abf5fcfaeeb5b'),
 ('vehicle monitor in 수정.csv','vehicle monitor in.csv','Vehicle Monitor','libfile_efcdb7ddc500819191def933b0660275'),
 ('range extender 수정.csv','range extender.csv','Range Extender Monitor','libfile_6cc8e3fb46bc8191a0d230b566c56c1f'),
 ('Wheel FL Mechanical 수정.csv','Wheel FL Mechanical.csv','Wheel FL','libfile_4e86b5141d1c8191b227291ada27a193'),
 ('Wheel FR Mechanical 수정.csv','Wheel FR Mechanical.csv','Wheel FR','libfile_53a7c14995488191b9f4fb0d472226bc'),
]

def inspect(path):
 with path.open(encoding='utf-8-sig',newline='') as stream:
  reader=csv.reader(stream);header=next(reader);units=next(reader);rows=list(reader)
 assert len(header)==len(units) and all(len(row)==len(header) for row in rows)
 numeric=np.asarray(rows,dtype=float);assert np.isfinite(numeric).all()
 t=numeric[:,0];dt=np.diff(t)
 assert (dt>0).all()
 components=sorted({re.search(r' \(([^()]*)\)$',name).group(1) for name in header[1:]})
 return {'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'bytes':path.stat().st_size,
         'rows':len(t),'start_s':float(t[0]),'end_s':float(t[-1]),
         'dt_min_s':float(dt.min()),'dt_max_s':float(dt.max()),
         'components_from_original_headers':components,'original_header':header,'original_units':units},t

def audit(new_folder,old_folder,out):
 reports=[];time_axes=[]
 for new_name,old_name,expected,lib_id in SOURCES:
  new=new_folder/new_name;old=old_folder/old_name
  result,t=inspect(new);time_axes.append(t)
  old_meta,_=inspect(old)
  result.update({'uploaded_name':new_name,'expected_component':expected,
                 'library_file_id':lib_id,'prior_uploaded_name':old_name,
                 'prior_sha256':old_meta['sha256'],
                 'exactly_equal_to_prior_bytes':new.read_bytes()==old.read_bytes(),
                 'component_identity_matches':result['components_from_original_headers']==[expected],
                 'native_cadence_at_most_2ms':result['dt_max_s']<=.00200001,
                 'full_30s_window':bool(abs(t[0])<1e-9 and abs(t[-1]-30)<1e-9)})
  reports.append(result)
 checks={'identical_native_time_axes':all(np.array_equal(time_axes[0],t) for t in time_axes[1:]),
         'all_full_30s':all(r['full_30s_window'] for r in reports),
         'all_native_cadence_at_most_2ms':all(r['native_cadence_at_most_2ms'] for r in reports),
         'all_component_identities_match':all(r['component_identity_matches'] for r in reports)}
 result={'status':'RECEIPT_REVIEW_BLOCKED_CADENCE_AND_FR_IDENTITY','checks':checks,
         'exact_duplicate_count':sum(r['exactly_equal_to_prior_bytes'] for r in reports),
         'files':reports,'new_log_run_start_local':'2026-11-29 20:11:27',
         'log_run_completed_and_results_written':True,
         'log_to_CSV_job_identity':'UNVERIFIED: pasted log has no per-CSV job identifier or step size.',
         'interpretation':'Four byte-identical prior exports and all 10 ms samples; FR-named upload contains Wheel RL. Do not treat this as new 2 ms validation.',
         'next_action':'Select the results for the 20:11:27 job and inspect native BMS timestamps before any further simulation; obtain executed snapshot to inspect active settings if only 10 ms records exist.'}
 out.mkdir(parents=True,exist_ok=True)
 (out/'RESULT.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps({'status':result['status'],'checks':checks,'exact_duplicate_count':result['exact_duplicate_count']},ensure_ascii=False,indent=2))

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('new_folder',type=Path);p.add_argument('old_folder',type=Path);p.add_argument('out',type=Path)
 a=p.parse_args();audit(a.new_folder,a.old_folder,a.out)
