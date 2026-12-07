"""Offline compiled S1 + unchanged FMI source, saved OCV/R battery screen."""
from pathlib import Path
from zipfile import ZipFile
import ctypes as C,json,sys
import numpy as np,pandas as pd
ROOT=Path(__file__).resolve().parents[1];O=ROOT/'outputs/erev_s1_ready_20261207';P=ROOT/'outputs/erev_soc_pair_20261207'
sys.path.insert(0,str(P));from evaluate_h1 import read
R=ROOT/'outputs/erev_s0_actual_20261207/exports';b,_=read(R/'BMS.csv','BMS Monitor');v,_=read(R/'Vehicle.csv','Vehicle Monitor')
pack=json.loads((P/'PACK_INPUTS.json').read_text());uc=pack['curves']['IdleVoltage'];rc=pack['curves']['OhmicResistanceDischarge'];cap=pack['pack_capacity_Ah']
t=np.arange(360001)*.002;native=b.Time.to_numpy();interp=lambda x:np.interp(t,native,x)
load=interp((b['Motor DC Actual']+b['Consumer Power Total']).to_numpy())*1000
drive=interp(b['Drive Load In']);tmax=interp(b['Motor Torque Max']);omega=interp(b['Motor Speed']);acc=interp(np.gradient(v['Actual Velocity'].to_numpy()/3.6,native))
controller=C.CDLL(str(O/'controller_test.so'));controller.step.argtypes=[C.c_double,np.ctypeslib.ndpointer(dtype=np.float64,shape=(9,)),np.ctypeslib.ndpointer(dtype=np.float64,shape=(15,))]
with ZipFile(O/'EREV_Request26_MS720.fmu') as z:z.extract('binaries/linux64/EREV_Request26.so',O/'offline_binary')
lib=C.CDLL(str(O/'offline_binary/binaries/linux64/EREV_Request26.so'));libc=C.CDLL(None)
class Callbacks(C.Structure):_fields_=[(x,C.c_void_p) for x in ['logger','allocateMemory','freeMemory','stepFinished','environment']]
cb=Callbacks(None,C.cast(libc.calloc,C.c_void_p).value,C.cast(libc.free,C.c_void_p).value,None,None)
lib.fmi2Instantiate.argtypes=[C.c_char_p,C.c_int,C.c_char_p,C.c_char_p,C.POINTER(Callbacks),C.c_int,C.c_int];lib.fmi2Instantiate.restype=C.c_void_p
lib.fmi2SetupExperiment.argtypes=[C.c_void_p,C.c_int,C.c_double,C.c_double,C.c_int,C.c_double]
for n in ['fmi2EnterInitializationMode','fmi2ExitInitializationMode','fmi2FreeInstance']:getattr(lib,n).argtypes=[C.c_void_p]
for n in ['fmi2GetReal','fmi2SetReal']:getattr(lib,n).argtypes=[C.c_void_p,C.POINTER(C.c_uint),C.c_size_t,C.POINTER(C.c_double)]
lib.fmi2DoStep.argtypes=[C.c_void_p,C.c_double,C.c_double,C.c_int]
c=lib.fmi2Instantiate(b'S1_OFFLINE_PREFLIGHT',1,b'{c98a6c50-5372-4fab-bf13-31f268e159d0}',b'',C.byref(cb),0,0);assert c
assert lib.fmi2SetupExperiment(c,0,0,0,1,720)==0 and lib.fmi2EnterInitializationMode(c)==0 and lib.fmi2ExitInitializationMode(c)==0
refs=(C.c_uint*5)(0,4,5,6,7);vals=(C.c_double*5)();orefs=(C.c_uint*3)(2,9,10);ov=(C.c_double*3)()
a=np.zeros(9);y=np.zeros(15);soc=16.;voltage=float(np.interp(soc,uc['soc_percent'],uc['value']));rows=[];previous_req=0.;changes=[]
for k in range(len(t)-1):
 a[:]=[load[k]-400,400,70000,voltage,soc,drive[k],tmax[k],omega[k],acc[k]];controller.step(float(t[k]),a,y)
 if y[0]!=previous_req:changes.append({'time_s':float(t[k]),'request':float(y[0]),'SOC_pct':soc,'prelimit_netwheel_kW':float(y[10]/1000)});previous_req=y[0]
 if k%5==0:rows.append([t[k],soc,y[0],y[7],y[8],y[10]/1000,ov[0]/1000,ov[2],y[9]])
 vals[:]=[voltage,y[0],load[k],160*voltage,0]
 assert lib.fmi2SetReal(c,refs,5,vals)==0 and lib.fmi2DoStep(c,float(t[k]),.002,1)==0 and lib.fmi2GetReal(c,orefs,3,ov)==0
 U=float(np.interp(soc,uc['soc_percent'],uc['value']));res=float(np.interp(soc,rc['soc_percent'],rc['value']));pb=load[k]-ov[0];disc=U*U-4*res*pb;assert disc>0
 current=2*pb/(U+np.sqrt(disc));soc-=current*.002/(36*cap);voltage=U-current*res
rows.append([720,soc,y[0],y[7],y[8],y[10]/1000,ov[0]/1000,ov[2],y[9]]);lib.fmi2FreeInstance(c)
trace=pd.DataFrame(rows,columns=['time_s','SOC_offline_pct','request_ON','SOC_request','power_request','prelimit_netwheel_offline_kW','generation_offline_kW','start_count','power_low_since_s']);trace.to_csv(O/'OFFLINE_REPLAY_S1.csv',index=False)
assert trace.SOC_offline_pct.min()>.5 and np.isfinite(trace.to_numpy()).all() and ov[2]>=1
qa={'status':'OFFLINE_S1_SCREEN_PASS','compiled_controller_and_FMI':'complete720s fixed2ms without FMI errors','predicted_end_SOC_pct':soc,'predicted_min_SOC_pct':float(trace.SOC_offline_pct.min()),'predicted_starts':float(ov[2]),'request_changes':changes,'scope':'Offline replay, NOT AVL vehicle execution and NOT a research case. Saved S0 same-mission DC/load/speed interpolated at2ms; OCV/R discharge table used also during possible brief charge, Euler coulomb step2ms. No driver, thermal, motor or full battery dynamics solved. Actual controller uses live Vehicle Acceleration Out; finite-difference S0 acceleration is only the offline audit input. No replay file is connected to the issued controller.','safety_screen':'Forecast minimumSOC>0.5 is issuance screen only, not OEM lower limit or model forced stop.','new_CRUISE_jobs':0}
(O/'PREFLIGHT_QA.json').write_text(json.dumps(qa,ensure_ascii=False,indent=2)+'\n');print(json.dumps(qa,ensure_ascii=False,indent=2))
