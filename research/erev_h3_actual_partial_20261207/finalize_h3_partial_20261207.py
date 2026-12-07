from pathlib import Path
import ctypes as C,json,shutil,subprocess,hashlib
from zipfile import ZipFile,ZIP_DEFLATED
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[1];out=ROOT/'outputs/erev_h3_actual_partial_20261207';proto=ROOT/'outputs/erev_h3_coupled_20261205'
r=json.loads((out/'PARTIAL_RESULT.json').read_text());d=pd.read_csv(out/'ALIGNED_MONITOR_DIAGNOSTIC_TRACE.csv')
assert r['available_checks_total']==20 and r['available_checks_passed']==19 and r['pending_count']==10
assert [k for k,v in r['available_frozen_checks'].items() if not v]==['clock_request100_to535']

# A mechanism reproduction, not an assertion about AVL's proprietary time loop.
diagnostics=out/'diagnostics';diagnostics.mkdir(exist_ok=True)
wrapper='#include <math.h>\n#define min fmin\n#define max fmax\nvoid evaluate(double*a,double*y,double realTime){\n'+(proto/'REQUEST_INTERFACE.c').read_text()+'\n}\n'
(diagnostics/'REQUEST_INTERFACE_WRAPPER.c').write_text(wrapper)
subprocess.run(['gcc','-shared','-fPIC','-O2',str(diagnostics/'REQUEST_INTERFACE_WRAPPER.c'),'-lm','-o',str(diagnostics/'request_clock.so')],check=True)
fn=C.CDLL(str((diagnostics/'request_clock.so').resolve())).evaluate;fn.argtypes=[C.POINTER(C.c_double),C.POINTER(C.c_double),C.c_double]
a=(C.c_double*4)(49000,400,50000,350);y=(C.c_double*4)();tt=0.;rows=[]
for i in range(270001):
 if i in [49999,50000,50001,267499,267500,267501]:
  fn(a,y,tt);rows.append({'index':i,'nominal_time_s':i*.002,'accumulated_time_s':tt,'error_s':tt-i*.002,'compiled_request_ON':float(y[0]),'ideal_nominal_request_ON':float(100<=i*.002<535)})
 tt+=.002
pd.DataFrame(rows).to_csv(diagnostics/'FLOATING_CLOCK_REPRODUCTION.csv',index=False)
g=pd.read_csv(out/'inputs/Generator.csv',header=0,skiprows=[1]);time=g.Time.to_numpy();request=g['In/Request ON (Generator Monitor)'].to_numpy();expected=((time>=100)&(time<535)).astype(float);bad=np.flatnonzero(request!=expected)
assert np.array_equal(time[bad],[100.])
edge_report={'strict_frozen_gate':'FAIL, retained','mismatches':[{'export_time_s':float(time[i]),'expected_request':float(expected[i]),'observed_request':float(request[i])} for i in bad],'observed_first_ON_s':float(time[np.flatnonzero(request>0)[0]]),'observed_first_OFF_after_ON_s':float(time[np.flatnonzero((time>100.01)&(request==0))[0]]),'record_step_s':.01,'issued_component_and_sync_step_s':.002,'interpretation':'Single boundary mismatch is compatible with communication/output quantization and floating-point clock evaluation; actual kernel timing is not independently established. No clock tolerance or frozen criteria were changed.','compiled_C_accumulated_time_example':rows,'next_evidence':'same-Job physical FMU Plus export, current Job Log and executed saved PROJ/EFM; retain this strict failure and separate any later justified protocol erratum'}
(out/'REQUEST_EDGE_REVIEW.json').write_text(json.dumps(edge_report,ensure_ascii=False,indent=2)+'\n')

fig,ax=plt.subplots(2,2,figsize=(11,7.5),constrained_layout=True)
ax[0,0].plot(d.time_s,d.motor_aux_DC_kW,label='Motor + auxiliary DC');ax[0,0].plot(d.time_s,d.generator_monitor_kW,label='Generator Monitor');ax[0,0].plot(d.time_s,d.battery_discharge_kW,label='Battery discharge');ax[0,0].set_ylabel('Power (kW)');ax[0,0].legend(fontsize=8)
ax[0,1].plot(d.time_s,d.SOC_pct,label='H3 supplied BMS');ax[0,1].plot(d.time_s,d.H2_SOC_pct,'--',label='H2 OFF reference');ax[0,1].set_ylabel('SOC (%)');ax[0,1].legend(fontsize=8)
m=(time>=99.98)&(time<=100.03);ax[1,0].step(time[m],expected[m],where='post',label='Frozen ideal clock');ax[1,0].step(time[m],request[m],where='post',ls='--',label='Recorded request');ax[1,0].scatter([100],[0],color='red',zorder=5,label='Strict mismatch');ax[1,0].set_ylim(-.1,1.2);ax[1,0].set_ylabel('ON request');ax[1,0].legend(fontsize=8)
ax[1,1].plot(d.time_s,d.monitor_based_DC_balance_kW*1000);ax[1,1].set_ylabel('Monitor-based DC residual (W)')
for a in ax.flat:a.set_xlabel('Time (s)');a.grid(alpha=.25)
fig.suptitle('H3 partial review: physical FMU Plus export pending')
fig.savefig(out/'H3_PARTIAL_REVIEW.png',dpi=170);fig.savefig(out/'H3_PARTIAL_REVIEW.pdf');plt.close(fig)
stats=pd.read_csv(out/'WINDOW_STATISTICS.csv');q=stats[stats.window=='steady_ON'].set_index('channel');energy=r['energy_kWh'];dg=r['diagnostics']
doc=f'''# H3 실제 제출6CSV 부분 검토 — 2026-12-07

**전체 합격 아님. 사전 확인 가능20개 중19개 통과, 요청경계1개 불일치 유지, 물리 FMU Plus 의존10개 항목은 자료 미수신으로 보류.**

원본6개는 모두0–540초·10ms·54,001행이고 시간축이 정확히 일치한다. 숫자 유한성·컴포넌트명·단위 검사를 통과했다. GitHub 최신a047637df77464d263bcd857f805f39fe47ab5d7의 evaluate_h3.py와 로컬 동결본 바이트를 대조했다. 평가기 SHA-256은3875fcb8a233c8774fab50b9df522cb7e7be907dc7f0bceb878891f64807016f다. 원 평가기·PROJ·FMU·맵·전략을 변경하지 않았다.

## 수치 결과와 경계
| 항목 | 결과 |
|---|---:|
| 정상창103–534초 발전 모니터 평균±표본SD | {q.loc['generator_monitor','mean']:.6f} ± {q.loc['generator_monitor','sample_sd_ddof1']:.6f} kW |
| 같은 창 배터리 단자 방전 평균±표본SD | {q.loc['battery_discharge','mean']:.6f} ± {q.loc['battery_discharge','sample_sd_ddof1']:.6f} kW |
| 같은 창 모터+보조DC 평균±표본SD | {q.loc['total_motor_aux_DC','mean']:.6f} ± {q.loc['total_motor_aux_DC','sample_sd_ddof1']:.6f} kW |
| 같은 창 실제속도 평균±표본SD | {q.loc['actual_speed','mean']:.6f} ± {q.loc['actual_speed','sample_sd_ddof1']:.6f} km/h |
| SOC 시작→종료 | 16.000000 → {r['SOC_start_end_pct'][1]:.6f}% |
| H2 발전OFF 종료SOC | {r['SOC_end_H2_pct']:.6f}% |
| H3−H2 종료SOC 차이 | +{r['SOC_end_difference_from_H2_pp']:.6f} percentage points |
| H3 배터리 단자 방전 / H2 참조 | {energy['battery_terminal_discharge']:.9f} / {energy['H2_terminal_discharge']:.9f} kWh |
| 발전 모니터 누적생성량 | {dg['reported_generation_kWh']:.9f} kWh |
| 모니터 기반 최대 DC수지 잔차 | {dg['maximum_monitor_based_DC_balance_kW']:.9f} kW |
| 배터리 I²R / OCV 감소 | {energy['battery_I2R']:.9f} / {energy['OCV_draw']:.9f} kWh |
| 배터리 단자+I²R−OCV 잔차 | {energy['closure']:.9f} kWh |

정상창43,101개 표본의 평균/SD는 한 실행의 시간 변동이다. 독립 반복시험 수나 유의성으로 쓰지 않는다. H2 대비SOC 차이는 현재 제출 BMS와 기존 참조의 비교이며, 실행PROJ 미확보 상태에서 다른 변경요인이 없었다고 독립 입증한 것은 아니다. 발전량을 에너지 소비 절감 또는 연비 개선으로 곧바로 표현하지 않는다. 전력원이 배터리에서 발전원으로 분담됐다는 관측과 연료/변환손실 포함 시스템 효율은 별도다.

## 사전 요청경계 조건의 불일치
`clock_request100_to535`의 정확일치 검사는100.00초 **한 표본**에서 기대1, 기록0으로 실패했다. 최초ON 기록은100.01초다. OFF는535.00초에0으로 기록되어 해당 요청경계는 일치했다. 시작상태 기록100.01초, RAMP100.51초, RUN101.81초, STOPPING535.01초, OFF535.53초다. 이것은10ms 기록상 최초 표본시각이며2ms 내부 전이시각을 그대로 확정하는 값은 아니다.

원래 안내문은 통신·기록 양자화를 명시했으나 사전 코드의 요청경계 검사는 이상적시각과 정확일치를 요구했다. 따라서 평가구현과 기록시각 해석의 정합성을 점검할 필요가 있다. 2ms를 반복 가산한 이진 부동소수점 시각과 실제 요청 C코드를 별도 컴파일하면100초 명목시각이100보다 약간 작아 ON이 다음 스텝으로 넘어가고535초는535보다 커 OFF가 일치하는 양상을 재현할 수 있다. 이 예시는 가능한 원인을 보여주며 AVL 커널이 같은 누적 방식을 썼음을 증명하지 않는다. Job Log/실행 저장본 없이 단정하지 않는다.

**원래 FAIL을 PASS로 바꾸지 않았다.** 전체 파형을 이동시키거나 경계100초를 사후 변경하지 않았다. 허용시간을 새로 정해 기존 합격으로 소급 처리하지도 않았다. 향후 명시적 평가 오류 정정이 필요하면 원판정·정정근거·버전을 별도 보존하고 같은 자료 재판정인지 새 실행인지 구분해야 한다.

## FMU Plus 누락으로 보류한 내용
Generator Monitor에는Generated W, Terminal Power W, Terminal Current A가 존재하지만, 이는 현재 요청된 Electrical FMU 1/Plus 물리 결과 CSV와 같은 자료가 아니다. 모니터 전력에 근거한 DC수지 최대잔차는약49.97W이고 파형RMSE는{dg['monitor_profile_RMSE_kW']:.9f}kW다. 이 진단은 정합성을 지지하지만 사전 물리 단자 경계 검증을 대신하지 않는다.

동일 Job의 **Electrical FMU 1 → Plus → Current, Potential, Power, Energy**, 전체0–540초10ms 원본 CSV가 필요하다. 실제 단자 CSV를 모니터로 만들어 채우지 않았고, H2/과거 정차Plus 자료를 합치지 않았다. 원래7파일 평가기는 원본 그대로 보존되어 있다. 실제 Plus 입수 전에는H3_COUPLED_NUMERIC_PASS를 만들지 않는다.

## 파일 동일성과 실행 출처
현재FL/FR 휠CSV는 각각 과거H2 원본과 SHA-256이 동일하다. 동일 미션과 제한되지 않는 구동 요구에서 발전원만 바뀌면 기계 출력이 동일할 수 있으므로 이 사실만으로 잘못된 결과라고 단정하지 않는다. 다만 같은Job 출처임을해시·시간축만으로 증명하지 못한다. BMS·Vehicle·RangeExtender는 H2와다른 파일이다. 신규 Job Log 및 실행 후 저장PROJ/EFM으로 계산 식별자·실행조건을 연결해야 한다. 과거066로그는 사용하지 않는다.

## 실행 횟수와 다음 시작점
- 이번 H3 실제Job1회 제출로 접수, 전체 합격확정0회, 기존Job판정보류1건.
- S0–S4 주비교 완료0/15, 기본 신규실행15회 남음. H3가 기존 결과로 완료되면 그대로15회다.
- 현재 계획의 미완료 판정 항목은16건(H3보류1+미실행비교15). 이를 앞으로16회 새로 실행해야 한다고 해석하지 않는다.
- 현재 H3 재실행 요구는0회. 먼저 기존Job의 누락CSV/로그/실행저장본을 확보한다. 재실행 필요성은 아직 확인되지 않았다. 내보내기/재첨부/오프라인 원인 검토는 신규0회.
- 민감도/확장/실패보완은 조건부 미집행이며 확정 총횟수에 합산하지 않는다.

**다음 시작점:** 이 H3 기존Job의 Plus CSV·Job Log·실행저장본 입수 → 물리단자 경계와 요청경계시각검토 → 판정·commit. 해당 단계가 완료되기 전 다음 번호의전략 주행 프로젝트를 실행하지 않는다. 기존H2·066·정차보호/충전/재기동은 반복하지 않는다. 연료 및 S0–S4 유효성은 이번부분결과의 검증 범위 밖이다.

## 재현 및 보존
inputs/에 제출6개 원본, protocol/에 동결평가기·제원·H2참조·발급H3PROJ/FMU를 보존했다. 원본입력해시는INPUT_MANIFEST.json, 모든파일은SHA256SUMS.txt 참조. 분석코드analyze_h3_partial_20261207.py는 동결평가기의 원래 검사식(AST)을 그대로 가져와 실제Plus에 의존하지 않는 항목만 평가한다. pending을false나true로 대체하지 않는다. 모니터로만 계산한 진단은 별도키와 trace로 구분한다.
'''
(out/'RESULT_KO.md').write_text(doc)
(out/'protocol').mkdir(exist_ok=True)
for n in ['evaluate_h3.py','evaluate_h1.py','TEST_DEFINITION.json','PACK_INPUTS.json','REFERENCE_ONLY.json','H2_BASELINE_TRACE.csv','BUILD_QA.json','EREV_H3_26kW_Coupled_540s.proj','EREV_Request26.fmu','REQUEST_INTERFACE.c']:shutil.copy2(proto/n,out/'protocol'/n)
for n in ['analyze_h3_partial_20261207.py','finalize_h3_partial_20261207.py']:shutil.copy2(ROOT/'audit_scripts'/n,out/n)
shutil.copy2(ROOT/'outputs/h3_partial_dec07_analysis.log',out/'analysis.log')
hashes=[]
for p in sorted(out.rglob('*')):
 if p.is_file() and p.name!='SHA256SUMS.txt':hashes.append(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+str(p.relative_to(out)))
(out/'SHA256SUMS.txt').write_text('\n'.join(hashes)+'\n')
archive=ROOT/'outputs/EREV_H3_Partial_Review_20261207.zip'
with ZipFile(archive,'w',ZIP_DEFLATED) as z:
 for p in sorted(out.rglob('*')):
  if p.is_file():z.write(p,p.relative_to(out))
with ZipFile(archive) as z:assert z.testzip() is None
print(json.dumps({'status':r['status'],'archive':str(archive),'bytes':archive.stat().st_size,'files':len(hashes)+1,'strict_failed':'clock_request100_to535','all_pass':False},ensure_ascii=False))
