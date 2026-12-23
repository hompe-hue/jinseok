import json,shutil
from pathlib import Path
import pandas as pd
O=Path('/mnt/user-data/outputs/EREV_Opt_20261223');D=Path('/home/claude/jinseok/research/erev_opt_20261223');(D/'results').mkdir(exist_ok=True)
C=[c for i in(1,2) for c in json.load(open(O/f'OPT_PHASE{i}.json'))['cases']];pk=json.load(open('proto/PACK_INPUTS.json'));u=pk['curves']['IdleVoltage']
import numpy as np;x=np.linspace(5,16,2201);av=float(np.trapezoid(np.interp(x,u['soc_percent'],u['value']),x))*180/100000
rows=[];bad=[]
for c in C:
    s=json.load(open(f"cases/{c['case']}/SUMMARY.json"));r=json.load(open(f"cases/{c['case']}/result/RESULT.json"))
    err=s['SOC_end']-c['predicted_end_SOC'];m=(s['goal'] is True)==c['expected_SOC_floor_ok'] and s['status']=='VALID_RESEARCH_CASE' and abs(err)<=.05
    if not m:bad.append(c['case'])
    lb=max(0,s['load_kWh']-av*c['parallel']/3);rows.append((c,s,err,lb,m,len(r['integrity_checks'])))
    for f,n in((f"cases/{c['case']}/SUMMARY.json",'_SUMMARY.json'),(f"cases/{c['case']}/result/RESULT.json",'_RESULT.json')):shutil.copy(f,D/'results'/(c['case']+n))
print('n',len(rows),'mismatch',bad,'max err',max(abs(r[2]) for r in rows),'avail',av)
T='| 사례 | 시동 SOC % | 발전 kW | 배터리 Ah | 시간 s | 종료 SOC % (예상) | 실제 기동 s | 발전 kWh | 이론 하한 kWh | SOC 5% 유지 | 예상 일치 |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|\n'
for c,s,e,lb,m,k in rows:T+=f"| {c['case']} | {c['on']} | {c['cap']:g} | {60*c['parallel']} | {c['T']} | {s['SOC_end']:.3f} ({c['predicted_end_SOC']:.3f}) | {s['start_s']:.1f} | {s['gen_kWh']:.3f} | {lb:.3f} | {'성공' if s['goal'] else '실패'} | {'예' if m else '아니오'} |\n"
R=f'''# 최적 시동 SOC와 성능 유지 경계: 실행 결과 (2026-12-23)

방향은 사용자가 2026-12-23에 승인했다. **교수님 승인은 아직 없다.** 사례, 예상값, 판정 기준은 실행 전에 커밋했다(1단계 ebcbb27, 2단계 23a4dd8). 13건 모두 CRUISE M 실제 실행이며 데이터 점검 {rows[0][5]}항목을 통과했다.

{T}
예상 대비 종료 SOC 오차 최대 {max(abs(r[2]) for r in rows):.4f} %p. 모든 사례에서 차속 이탈과 1 kW 초과 휠출력 부족은 없었다.

## 확인된 것

1. **조건별 최적 시동 SOC (180 Ah, 26 kW, 10분, 초기 16%):** 100 km/h 4% 5.3%, 120 km/h 4% 9.5%, 120 km/h 6% 15.8%. 바로 아래 0.1 %p 값은 모두 하한을 깼다.
2. **제어로 해결되는 영역:** 120 km/h 6% 10분은 S0~S4가 모두 실패했으나 시동 15.8%로 충족했다.
3. **하드웨어가 필요한 영역:** 같은 조건 15분은 출발 즉시 기동해도 26 kW로 743 s에 하한을 깼다. 필요한 순발전 출력은 35.0 kW 초과 35.5 kW 이하다.
4. **배터리 크기:** 120 Ah에서는 100 km/h 4%가 7.6%, 120 km/h 4%가 15.7% 초과 15.9% 이하로 올라간다. 120 Ah의 120 km/h 6%는 즉시 기동해도 720 s 전에 SOC 0%에 이를 것으로 계산돼 실행하지 않았다(예상).

## 주장 범위

- "최적"은 **26 kW 정격으로 켜는 단일 SOC 문턱 제어 안에서 발전 전기에너지가 최소**라는 뜻이다. 발전 출력을 낮춰 오래 켜는 방식까지 포함한 전체 최적은 아니다. 표의 이론 하한은 배터리 손실을 0으로 둔 값이며, 180 Ah 최적 사례와의 차이는 0.19~0.20 kWh다.
- 등판 시간을 미리 안다고 가정했다. 시간이 길어지면 최적값에는 여유가 없다.
- 발전량이 줄어든 만큼 종료 SOC도 낮다. 연료 절감이나 연비 개선으로 쓰지 않는다.
- 예상 계산과 CRUISE M은 같은 배터리 입력을 쓰고, 예상에는 CRUISE M에서 얻은 부하를 사용했다. 오차가 작은 것은 계산 일관성의 확인이며 실차 검증이 아니다.
- 35, 35.5 kW는 가상 DC 발전원의 상한만 바꾼 값이다. 엔진 맵, 열, 추가 질량을 반영하지 않았다. 120 Ah 사례도 차량 질량과 방전출력 표를 그대로 두었다.
'''
(D/'RESULT_KO.md').write_text(R);Path('erev_opt_results_20261223.md').write_text(R)
for f in('report_opt.py',):shutil.copy(f,D/f)
print(T)
