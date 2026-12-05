"""540 s open-loop Linux FMI replay. Not a coupled CRUISE vehicle result."""
from pathlib import Path
from zipfile import ZipFile
import ctypes as C,json,subprocess,argparse
import numpy as np,pandas as pd

ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=ROOT/'outputs/erev_h3_coupled_20261205');p.add_argument('--input-trace',type=Path,default=ROOT/'outputs/erev_h2_actual_20261205/ALIGNED_TRACE.csv');args=p.parse_args()
OUT=args.output.resolve()
with ZipFile(OUT/'EREV_Request26.fmu') as z:
 z.extract('binaries/linux64/EREV_Request26.so',OUT/'offline_binary')
d=pd.read_csv(args.input_trace)
t=np.arange(270001)*.002
voltage=np.interp(t,d.time_s,d.voltage_observed_V)
load=np.interp(t,d.time_s,d.observed_total_DC_kW)*1000
lib=C.CDLL(str(OUT/'offline_binary/binaries/linux64/EREV_Request26.so'))
libc=C.CDLL(None)
class Callbacks(C.Structure):
 _fields_=[(x,C.c_void_p) for x in ['logger','allocateMemory','freeMemory','stepFinished','environment']]
cb=Callbacks(None,C.cast(libc.calloc,C.c_void_p).value,C.cast(libc.free,C.c_void_p).value,None,None)
lib.fmi2Instantiate.argtypes=[C.c_char_p,C.c_int,C.c_char_p,C.c_char_p,C.POINTER(Callbacks),C.c_int,C.c_int];lib.fmi2Instantiate.restype=C.c_void_p
lib.fmi2SetupExperiment.argtypes=[C.c_void_p,C.c_int,C.c_double,C.c_double,C.c_int,C.c_double]
for n in ['fmi2EnterInitializationMode','fmi2ExitInitializationMode','fmi2FreeInstance']:getattr(lib,n).argtypes=[C.c_void_p]
for n in ['fmi2GetReal','fmi2SetReal']:getattr(lib,n).argtypes=[C.c_void_p,C.POINTER(C.c_uint),C.c_size_t,C.POINTER(C.c_double)]
lib.fmi2DoStep.argtypes=[C.c_void_p,C.c_double,C.c_double,C.c_int]
c=lib.fmi2Instantiate(b'H3_OFFLINE_REPLAY',1,b'{c98a6c50-5372-4fab-bf13-31f268e159d0}',b'',C.byref(cb),0,0);assert c
assert lib.fmi2SetupExperiment(c,0,0,0,1,540)==0
assert lib.fmi2EnterInitializationMode(c)==0 and lib.fmi2ExitInitializationMode(c)==0
refs=(C.c_uint*5)(0,4,5,6,7);values=(C.c_double*5)();orefs=(C.c_uint*6)(2,1,9,10,14,15);ov=(C.c_double*6)()
result=np.zeros((len(t),9));result[:,0]=t
for k in range(len(t)-1):
 request=float(100<=t[k]<535);values[:]=[voltage[k],request,load[k],160*voltage[k],0]
 assert lib.fmi2SetReal(c,refs,5,values)==0
 assert lib.fmi2DoStep(c,float(t[k]),.002,1)==0
 assert lib.fmi2GetReal(c,orefs,6,ov)==0
 result[k+1,1:]=[request,voltage[k],*ov]
lib.fmi2FreeInstance(c)
columns=['time_s','held_request_on','held_voltage_V','generated_W','terminal_A','state','start_count','terminal_W','energy_J']
trace=pd.DataFrame(result,columns=columns)
trace.to_csv(OUT/'OFFLINE_FMI_REPLAY.csv',index=False)
expected=np.where(t<535,np.clip(20000*(t-100.5),0,26000),np.maximum(0,26000-50000*(t-535)))
mask=t>=103
checks={'complete_540s_without_FMI_error':True,'one_start':trace.start_count.max()==1,'steady26kW':np.max(abs(trace.generated_W[(t>=103)&(t<=534)]-26000))<1e-8,'off_before_request':np.max(trace.generated_W[t<100])==0,'off_after536s':np.max(trace.generated_W[t>=536])==0,'terminal_sign':np.max(abs(trace.generated_W+trace.terminal_W))<1e-8,'profile_RMSE_under100W':np.sqrt(np.mean((trace.generated_W-expected)**2))<100}

# Compile the exact new C Function body and exercise its request/units/cap inputs.
body=(OUT/'REQUEST_INTERFACE.c').read_text()
wrapper='#include <math.h>\n#define min fmin\n#define max fmax\nvoid evaluate(double*a,double*y,double realTime){\n'+body+'\n}\n'
(OUT/'REQUEST_INTERFACE_TEST_WRAPPER.c').write_text(wrapper)
subprocess.run(['gcc','-shared','-fPIC','-O2',str(OUT/'REQUEST_INTERFACE_TEST_WRAPPER.c'),'-lm','-o',str(OUT/'offline_binary/request_interface_test.so')],check=True)
f=C.CDLL(str(OUT/'offline_binary/request_interface_test.so')).evaluate;f.argtypes=[C.POINTER(C.c_double),C.POINTER(C.c_double),C.c_double]
a=(C.c_double*4)(49000,400,-70000,350);y=(C.c_double*4)()
for tt in [0,99.998,100,100.002,534.998,535,540]:
 f(a,y,tt);assert list(y)==[float(100<=tt<535),49400,56000,0]
checks['compiled_C_request_edges_load_sum_and_160A_charge_cap']=True
report={'status':'OFFLINE_LONG_REPLAY_PASS' if all(checks.values()) else 'OFFLINE_REPLAY_FAIL','checks':{k:bool(v) for k,v in checks.items()},'samples':len(t),'FMI_step_s':.002,'source_input':'Actual H2 voltage/load time histories linearly sampled at2ms, held across each communication step','scope':'Open-loop input replay and compiled interface only. Does not solve the vehicle/battery/DC bus; no CRUISE execution or physical performance/fuel claim.','CRUISE_jobs':0,'FMU_original_default_experiment_stop_s':16,'explicit_FMI_stop_s':540,'profile_RMSE_W':float(np.sqrt(np.mean((trace.generated_W-expected)**2)))}
(OUT/'OFFLINE_REPLAY_QA.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');assert all(checks.values());print(report['status'])
