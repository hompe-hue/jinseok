"""Compile both real C bodies and test the fixed-grid clock without AVL claims."""
from pathlib import Path
import ctypes as C,json,subprocess,argparse
import numpy as np,pandas as pd
ROOT=Path(__file__).resolve().parents[1];parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,default=ROOT/'outputs/erev_h3_r1_20261207');args=parser.parse_args();out=args.out;work=out/'offline_clock';work.mkdir(exist_ok=True)
old=(out/'REQUEST_INTERFACE_ORIGINAL.c').read_text();new=(out/'REQUEST_INTERFACE_R1.c').read_text()
wrapper='''#include <math.h>
#define min fmin
#define max fmax
void original(double*a,double*y,double realTime){
'''+old+'\n}\nvoid repaired(double*a,double*y,double realTime){\n'+new+'''
}
void scan(double *rows,long n,double dt){
    double a[4]={49000.,400.,-70000.,350.},o[4],p[6],nom[6];
    double t=0.;
    for(long k=0;k<n;++k){
        double tn=k*dt;
        original(a,o,t); repaired(a,p,t); repaired(a,nom,tn);
        rows[k*10+0]=tn;rows[k*10+1]=t;rows[k*10+2]=o[0];
        rows[k*10+3]=p[0];rows[k*10+4]=nom[0];
        rows[k*10+5]=(tn>=100. && tn<535.)?1.:0.;
        rows[k*10+6]=(o[1]==p[1]&&o[2]==p[2]&&o[3]==p[3]);
        rows[k*10+7]=t-tn;rows[k*10+8]=p[4];rows[k*10+9]=p[5];
        t+=dt;
    }
}
'''
(work/'CLOCK_WRAPPER.c').write_text(wrapper)
binary=work/'clock_test.so';subprocess.run(['gcc','-shared','-fPIC','-O2',str(work/'CLOCK_WRAPPER.c'),'-lm','-o',str(binary)],check=True)
lib=C.CDLL(str(binary.resolve()));scan=lib.scan;scan.argtypes=[C.POINTER(C.c_double),C.c_long,C.c_double]
values=np.zeros((270001,10));scan(values.ctypes.data_as(C.POINTER(C.c_double)),len(values),.002)
cols=['nominal_time_s','accumulated_time_s','original_accumulated_request','repaired_accumulated_request','repaired_nominal_request','frozen_nominal_expected_request','other_three_outputs_identical','accumulation_error_s','observed_internal_time_s','observed_nominal_step_index']
pd.DataFrame(values,columns=cols).to_csv(out/'OFFLINE_CLOCK_TRACE.csv',index=False,float_format='%.17g')
checks={'repaired_nominal_matches_all_frozen_request_samples':bool(np.array_equal(values[:,4],values[:,5])),'repaired_accumulated_matches_all_frozen_request_samples':bool(np.array_equal(values[:,3],values[:,5])),'load_charge_protection_outputs_unchanged':bool((values[:,6]==1).all()),'zero_before100':bool((values[values[:,0]<100,3]==0).all()),'zero_at_and_after535':bool((values[values[:,0]>=535,3]==0).all())}
checks['observer_time_is_exact_input']=bool(np.array_equal(values[:,8],values[:,1]));checks['observer_index_matches_fixed_grid']=bool(np.array_equal(values[:,9],np.arange(len(values))))
f=lib.repaired;f.argtypes=[C.POINTER(C.c_double),C.POINTER(C.c_double),C.c_double];a=(C.c_double*4)(49000,400,-70000,350);y=(C.c_double*6)()
for nominal in [0,99.998,100,100.002,534.998,535,535.002,540]:
 for epsilon in [-1e-8,0,1e-8]:
  if nominal+epsilon<0:continue
  f(a,y,nominal+epsilon);assert y[0]==float(100<=nominal<535)
checks['compiled_edge_roundoff_examples_plus_minus_1e_minus8_s']=True
report={'status':'OFFLINE_COMPILED_CLOCK_PASS' if all(checks.values()) else 'CLOCK_REVIEW_REQUIRED','checks':checks,'samples':len(values),'fixed_step_s':.002,'original_accumulated_mismatch_count':int((values[:,2]!=values[:,5]).sum()),'repaired_accumulated_mismatch_count':int((values[:,3]!=values[:,5]).sum()),'original_mismatch_nominal_times_s':values[values[:,2]!=values[:,5],0].tolist(),'maximum_accumulated_time_error_s':float(abs(values[:,7]).max()),'scope':'Linux compiled C-body clock fixtures only. Actual CRUISE output scheduling, model load and R1 thirty-gate acceptance remain untested. Original real29/30 result unchanged.','new_CRUISE_jobs':0}
(out/'CLOCK_QA.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');assert all(checks.values());print(json.dumps({k:report[k] for k in ['status','original_accumulated_mismatch_count','repaired_accumulated_mismatch_count']},ensure_ascii=False))
