"""General-C equivalence test; deliberately makes no AVL parser-pass claim."""
from pathlib import Path
import ctypes as C,json,subprocess
import numpy as np,pandas as pd
ROOT=Path(__file__).resolve().parents[1];out=ROOT/'outputs/erev_h3_r2_20261207';d=out/'offline';d.mkdir(exist_ok=True)
a=(out/'REQUEST_INTERFACE_R1_REJECTED.c').read_text();b=(out/'REQUEST_INTERFACE_R2.c').read_text()
source='#include <math.h>\n#define min fmin\n#define max fmax\nvoid r1(double*a,double*y,double realTime){\n'+a+'\n}\nvoid r2(double*a,double*y,double realTime){\n'+b+'''
}
void scan(double*rows,long n){
 double x[4]={49000,400,-70000,350},a[6],b[6],t=0;
 for(long k=0;k<n;++k){
  r1(x,a,t);r2(x,b,t);
  rows[k*8]=k*.002;rows[k*8+1]=t;rows[k*8+2]=a[0];rows[k*8+3]=b[0];
  rows[k*8+4]=(a[0]==b[0]&&a[1]==b[1]&&a[2]==b[2]&&a[3]==b[3]);
  rows[k*8+5]=b[4];rows[k*8+6]=b[5];
  rows[k*8+7]=(k*.002>=100.&&k*.002<535.)?1:0;
  t+=.002;
 }
}
'''
(d/'EQUIVALENCE_WRAPPER.c').write_text(source);so=d/'equivalence.so'
subprocess.run(['gcc','-shared','-fPIC','-O2',str(d/'EQUIVALENCE_WRAPPER.c'),'-lm','-o',str(so)],check=True)
lib=C.CDLL(str(so.resolve()));lib.scan.argtypes=[C.POINTER(C.c_double),C.c_long]
v=np.zeros((270001,8));lib.scan(v.ctypes.data_as(C.POINTER(C.c_double)),len(v))
pd.DataFrame(v,columns=['nominal_time_s','accumulated_time_s','R1_request','R2_request','control_outputs0to3_identical','observed_realTime','observed_raw_step_coordinate','frozen_ideal_request']).to_csv(out/'OFFLINE_EQUIVALENCE_TRACE.csv',index=False,float_format='%.17g')
checks={'all_control_outputs_identical_to_R1':bool((v[:,4]==1).all()),'all_R2_requests_match_frozen_ideal_on_native_grid':bool(np.array_equal(v[:,3],v[:,7])),'realTime_observer_unchanged':bool(np.array_equal(v[:,5],v[:,1])),'raw_step_observer_exact_expression':bool(np.array_equal(v[:,6],v[:,1]/.002))}
fx=lib.r1;fy=lib.r2
for f in [fx,fy]:f.argtypes=[C.POINTER(C.c_double),C.POINTER(C.c_double),C.c_double]
x=(C.c_double*4)(49000,400,-70000,350);ya=(C.c_double*6)();yb=(C.c_double*6)()
for t in [0,99.998,99.999,100,100.002,534.998,534.999,535,540]:
 for eps in [-1e-8,0,1e-8]:
  if t+eps<0:continue
  fx(x,ya,t+eps);fy(x,yb,t+eps);assert list(ya)[:4]==list(yb)[:4]
checks['boundary_and_roundoff_control_equivalence']=True
report={'status':'OFFLINE_EQUIVALENCE_PASS_AVL_PARSE_PENDING','checks':checks,'samples':len(v),'R2_frozen_native_request_mismatches':int((v[:,3]!=v[:,7]).sum()),'R1_to_R2_control_differences':int((v[:,4]!=1).sum()),'observer_change':'y5 raw double coordinate, no integer cast; observation only','limitations':'GCC checks arithmetic, not CRUISE C-subset syntax. Actual AVL parse and full30-gate run remain pending.','new_CRUISE_jobs':0}
(out/'MATH_QA.json').write_text(json.dumps(report,indent=2)+'\n');assert all(checks.values());print(report['status'])
