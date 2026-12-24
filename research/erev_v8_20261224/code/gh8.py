"""Write the V8 record and the latest handoff into the public repo from result files only."""
import json,shutil,numpy as np,pandas as pd,sys
from pathlib import Path
R=Path('/home/claude/jinseok');D=R/'research/erev_v8_20261224';(D/'code').mkdir(parents=True,exist_ok=True);(D/'results').mkdir(exist_ok=True)
W=Path('/home/claude/work');O=Path('/mnt/user-data/outputs/EREV_V8_20261223')
CK=R/'checkpoints';old=CK/'EREV_HANDOFF_20261223_BEFORE_V8.md'
if not old.exists():shutil.copy2(CK/'EREV_HANDOFF_LATEST.md',old)
for n in('VALIDATION_PROTOCOL.json','MAIN_PROTOCOL.json','OVERTAKE_PROTOCOL.json'):shutil.copy2(O/n,D/n)
for n in('v7_build.py','v8_read.py','v8_proc.py','v8_over.py','decode.py','gh8.py'):shutil.copy2(W/n,D/'code'/n)
m=np.load(W/'map/motor_inverter_v2.npz')
pd.DataFrame(dict(rpm=np.r_[m['r1'],m['r2']],torque_Nm=np.r_[m['t1'],m['t2']],old_EPA_EDU_loss_kW=np.r_[m['l1'],m['l2']],new_motor_inverter_loss_kW=np.r_[m['n1'],m['n2']])).round(5).to_csv(D/'LOSS_MAP.csv',index=False)
val=json.load(open(W/'v8val.json')) if (W/'v8val.json').exists() else []
json.dump(val,open(D/'results/VALIDATION.json','w'),indent=1,ensure_ascii=False)
MP=json.load(open(O/'MAIN_PROTOCOL.json'));res={}
for c in MP['cases']:
    p=W/f"v8res/{c['case']}.json"
    if p.exists():res[c['case']]=json.load(open(p));shutil.copy2(p,D/'results'/p.name)
f=lambda x,k=1:'-' if x is None else f'{x:.{k}f}'
V='\n'.join(f"| {v['name']} | {v['old']} | {v['new']:+.1f} % | {'통과' if abs(v['new'])<=10 else '미달'} |" for v in val)
C='\n'.join(f"| {n} | {'정상' if r['valid'] else '확인 필요'} | {f(r.get('hold_min'))} | {f(r.get('gen_start_s'),0)} | {f(r.get('SOC_gen_start'))} | {f(r['gen_kWh'],2)} | {f(r['load_climb_kW'])} |" for n,r in res.items() if r['kind']=='climb')
Y='\n'.join(f"| {n} | {'정상' if r['valid'] else '확인 필요'} | {f(r['Wh_per_km'])} | {f(r['L100_corr'],2)} | {r['starts']:.0f} | {'예' if r['wheel_latch_ever'] else '아니오'} | {f(r['wheel_60s_max_kW'])} |" for n,r in res.items() if r['kind']=='cycle')
J=lambda p:json.load(open(W/p));es=[r for r in J('v8_entry_soc.json') if 'km' in r];ev=J('v8_ev_range.json')
(D/'figures').mkdir(exist_ok=True)
for p in (W/'fig').glob('fig_*.png'):shutil.copy2(p,D/'figures'/p.name)
for n in('v8_entry_soc.json','v8_ev_range.json','v8val_066seg.json'):shutil.copy2(W/n,D/'results'/n)
ES='\n'.join(f"| {r['V']} km/h {r['G']} % | {r['km']} km ({r['minutes']:.0f}분) | {r['S10']} | {r['S10W35']} | {r['S30']} |" for r in es)
EV='\n'.join(f"| {k} | {v['S10']:.0f} | {v['S30']:.0f} | {v['S50']:.0f} |" for k,v in ev.items())
OV=[J(f"v8res/{c['case']}.json") for c in json.load(open(O/'OVERTAKE_PROTOCOL.json'))['cases']]
for r in OV:json.dump(r,open(D/'results'/(r['case']+'.json'),'w'),indent=1)
OT='\n'.join(f"| {r['case']} | {r['SOC_climb_start']:.1f} | {r['SOC_before_accel']:.1f} | {r['SOC_after_accel']:.1f} | {r['battery_peak_kW']:.0f} | {'도달' if r['speed_ok'] else '미달'} | {'합격' if r['pass'] else '불합격'} |" for r in OV)
todo=[c['case'] for c in MP['cases'] if c['case'] not in res]
extra=(W/'handoff8_extra.md').read_text() if (W/'handoff8_extra.md').exists() else ''
T=f'''# EREV 연구 인계 기록 (최신) · 2026-12-24

**이 문서가 가장 최신이다.** 이전 방향(최적 시동 SOC, S0~S4 비교)의 기록은 [이전 인계](EREV_HANDOFF_20261223_BEFORE_V8.md)에 그대로 보존했다. 이전 결과는 이전 손실 맵과 180 Ah 배터리로 얻은 값이라 아래 결과와 섞어 쓰지 않는다.

진행: 모델 검증 {len(val)}/6건, 본 시뮬레이션 {len(res)}/{len(MP['cases'])}건 완료. 남은 사례: {', '.join(todo) if todo else '없음'}

## 1. 확정한 연구 방향

가제: 휠 요구 파워 기반 발전 시동 제어를 적용한 직렬형 EREV의 고부하 주행 지속 성능 연구

- 시동 규칙: SOC가 기준 이하이거나, 휠파워가 임계점을 60초 연속 넘으면 발전 시작. 발전은 26 kW 정출력. 정지는 SOC 기준 +5 %p, 휠파워는 임계점 -5 kW 미만 60초.
- 증명하려는 것: (1) 휠파워 시동이 고부하 유지 시간을 늘린다. (2) 공식 사이클에서는 작동하지 않아 연비와 전기 주행거리가 그대로다. (3) SOC가 이미 시동 기준에 가까우면 효과가 없다.
- 사용자는 동의했다. 지도교수 확인은 아직이다.
- 기여로 쓰지 않는 것: 출력 기준 시동 자체, SOC별 임계점 자체, EREV 적용 자체, CRUISE M 사용 자체, "최초"라는 표현.

## 2. 차량 모델

- 차체, 모터, 배터리: 2017 Bolt EV 공개 자료. 배터리 167.79 Ah(ANL 65번 충전 시험), 96직렬 3병렬.
- 발전계: Volt 2세대 L3A 1.5 L 엔진과 MGA 발전기. 추가 질량 120 kg(BMW i3 발전기 유무 차이). EREV 질량 1,877.67 kg.
- 연료: 275.82 g/kWh(순 DC), 시동 1회 0.9 g. 운전점이 하나로 고정돼 있어 CRUISE M이 낸 발전 에너지와 시동 횟수에 곱해 구한다. CRUISE M 엔진 블록(2.0 L 예제)은 꺼져 있고 결과에 쓰지 않는다.
- 회사 내부 자료는 쓰지 않았다.

### 구동계 손실 맵 수정 (2026-12-23)

EPA EDU 맵은 기어와 반축 손실까지 포함한다. 그런데 차량 관성주행으로 구한 도로부하 계수에도 같은 기계 손실이 이미 들어 있어 두 번 계산됐다. SAE 2022-01-0678(2017 Bolt 모델)의 방식대로 모터 단독 맵(EPA MOTO, GM 2016 논문 기반)과 인버터 맵(같은 SAE 논문 Fig. 5를 디지털화)으로 바꿨다. 실측에 맞춘 보정계수는 없다. 맵 값은 [LOSS_MAP.csv](../research/erev_v8_20261224/LOSS_MAP.csv).

## 3. 실차(ANL D3) 비교

기준은 실행 전에 정한 순 DC 에너지 또는 정속 전력 오차 ±10 %다. 결과를 본 뒤 바꾸지 않았다.

| 시험 | 수정 전 | 수정 후 | 판정 |
|---|---:|---:|---|
{V}

{extra}
## 4. 본 시뮬레이션

### 고부하 (평지 접근 후 경사 진입, SOC 5 %까지 버틴 시간)

이름 읽는 법: C_속도_경사_S시동SOC(W휠파워 임계점). S는 SOC 60 %에서, L은 13 %에서 출발.

| 사례 | 검사 | 유지 시간 분 | 발전 시작 s | 그때 SOC % | 발전 kWh | 등판 DC 부하 kW |
|---|---|---:|---:|---:|---:|---:|
{C or '| 아직 없음 | | | | | | |'}

### 공식 사이클 (시동 SOC +0.5 %p에서 출발, 휠파워 임계점 25 kW)

| 사례 | 검사 | Wh/km | 연비 L/100 km (SOC 보정) | 시동 횟수 | 휠파워 시동 작동 | 60초 평균 휠파워 최대 kW |
|---|---|---:|---:|---:|---|---:|
{Y or '| 아직 없음 | | | | | | |'}

### 등판을 끝내는 데 필요한 진입 SOC (%)

CRUISE M 등판 기록의 SOC 감소 속도로 계산했다. 직접 실행한 유지 시간을 0.1분 안팎으로 재현한다.

| 조건 | 등판 길이 | SOC 10 % 시동 | + 휠파워 35 kW | SOC 30 % 시동 |
|---|---|---:|---:|---:|
{ES}

### 시동 SOC별 전기 주행거리 (km, 100 %에서 시작, CRUISE M 전비로 계산)

| 사이클 | SOC 10 % | SOC 30 % | SOC 50 % |
|---|---:|---:|---:|
{EV}

휠파워 시동은 공식 사이클에서 작동하지 않으므로 SOC 10 % 시동의 전기 주행거리가 그대로다.

### 20 km 등판 후 추월 가속 (주 결과로 쓸 것)

등판 시작 SOC 15 %, 20 km 등판 뒤 같은 경사에서 10초 동안 +20 km/h. 합격 기준은 실행 전에 고정했다: 가속이 끝날 때 SOC 5 % 이상이고 목표 속도 추종.

| 사례 | 등판 시작 SOC | 추월 직전 SOC | 추월 직후 SOC | 배터리 최대 kW | 목표 속도 | 판정 |
|---|---:|---:|---:|---:|---|---|
{OT}

- 순간 출력(추월)은 배터리의 최대 출력 문제이고, 연속 출력(등판)은 남은 에너지 문제다. 휠파워 시동은 60초 조건 때문에 추월 자체를 돕지 않는다. 등판 중 SOC를 지켜 그 뒤 추월할 여유를 남긴다.
- 불합격 사례도 모델에서는 목표 속도에 도달했다. 모델에 저SOC 출력 저하가 없기 때문이다. 불합격은 SOC 하한 기준으로 판정한 것이며, 실제로 속도가 떨어진다는 결과가 아니다.
- SOC 15 %는 효과가 나타나는 구간에서 고른 조건이다. 진입 SOC가 약 17 % 이상이면 두 방식 모두 20 km를 마치고, 약 13.5 % 이하이면 둘 다 부족하다.
- 70~80분 유지 시간은 전략의 한계를 비교하는 참고값으로만 쓴다.

### 해석과 주의

- 유지 시간 증가폭(예: 39.1 → 72.9분)은 SOC 약 59 %에서 등판을 시작해 1시간 넘게 오르는 조건이다. 실제 도로에는 없는 길이이므로 이 값만 앞세우지 않는다.
- 20 km 등판에서는 필요한 진입 SOC가 2~3 %p 줄고, 40 km에서는 약 10~12 %p 준다. 10 km 이하에서는 차이가 없다.
- 진입 SOC가 30 % 이하이면 SOC 30 % 시동이 휠파워 시동보다 약 1분 길게 버틴다(60초 확인 시간 때문). 대신 SOC 30 % 시동은 전기 주행거리가 약 20 % 짧다. 휠파워 시동의 장점은 전기 주행거리를 줄이지 않고 비슷한 등판 성능을 얻는 것이다.
- 대가가 있다. 배터리가 충분해 끝까지 오를 수 있는 등판에서도 발전하므로 연료를 쓴다. 20 km 등판에서 120 km/h 4 % 약 1.4 L, 100 km/h 6 % 약 1.8 L다. 그만큼 등판 뒤 SOC는 7~8 %p 높게 남는다.
- 임계점은 60초 평균이 아니라 60초 연속 초과로 판정한다. WLTC에서 연속 초과 시간은 25 kW 31초, 20 kW 82초다. 따라서 이 차량에서는 20 kW면 WLTC에서 작동한다. 등판 휠파워는 45.2 kW와 47.3 kW라서 25~45 kW 사이의 임계점은 두 등판에서 같은 결과를 낸다(등판이 시작되면 휠파워가 한 번에 올라가기 때문). 이 부분은 신호 분석이며 25 kW와 45 kW 등판을 따로 실행하지는 않았다.
- SOC 5 % 아래와 저SOC 배터리 출력 저하는 이 모델로 검증되지 않는다.

그림: `research/erev_v8_20261224/figures/`

## 5. 이어서 할 때

- 프로젝트는 PC의 `C:\\CRUISEM\\EREV_V8_20261223\\<사례>.proj`에 있다. 해시는 [MAIN_PROTOCOL.json](../research/erev_v8_20261224/MAIN_PROTOCOL.json). `.proj`와 원본 결과는 AVL 라이선스 때문에 올리지 않는다.
- CRUISE M에서 파일을 열고 Simulations 탭의 Run을 누른다. 결과 CSV 내보내기는 필요 없다. `code/v8_read.py`가 결과 파일을 직접 읽는다.
- 출력 간격은 3D 출력 간격 이하여야 한다. 1초 출력은 두 값을 모두 500으로 둔다.
- 결과를 본 뒤 조건, 기준, 손실 맵을 바꾸지 않는다. 예상과 다른 결과도 그대로 남긴다.

## 6. 다른 검토자(GPT)가 확인해 주면 좋은 점

1. 손실 맵 교체가 맞는가. 도로부하에 모터 무부하 끌림까지 포함된다고 보면 아직 일부가 겹칠 수 있다. 이 때문에 남은 오차가 과대 쪽일 가능성이 있다(가설).
2. 인버터 맵은 실제 Bolt가 아니라 논문 저자가 비슷한 IGBT 모듈로 계산한 값이다.
3. 휠 반경은 323 mm(논문값)를 썼고, ANL 신호로 역산하면 약 314 mm다.
4. 고부하 비교의 추가 하중 1,024 N은 같은 시험의 실측에서 왔으므로, 그 결과는 효율과 손실의 확인이지 완전히 독립된 검증이 아니다.
5. 휠파워가 60초 이상 지속될 때만 시동하는 조건에서, 공식 사이클 결과가 임계점에 민감하지 않은지.
6. 선행연구: 徐严 외 2023(南京理工大学学报)은 EREV에서 SOC와 출력 임계점을 함께 쓴 가장 가까운 연구다. 원문 확인이 남아 있다.
'''
(CK/'EREV_HANDOFF_LATEST.md').write_text(T);(D/'README.md').write_text('# EREV V8 (2026-12-24)\n\n설명과 결과는 [최신 인계 문서](../../checkpoints/EREV_HANDOFF_LATEST.md)에 있다. 이 폴더에는 실행 조건, 손실 맵, 코드, 사례별 결과 요약이 있다.\n')
s=(R/'README.md').read_text().split('\n');i=next(k for k,l in enumerate(s) if l.startswith('> **2026-12-2') and '최신 인계' in l)
s[i]=f'> **2026-12-24 최신 인계:** [휠파워 시동 연구 진행 상황과 이어서 할 일](checkpoints/EREV_HANDOFF_LATEST.md) · 모델 검증 {len(val)}/6건, 본 시뮬레이션 {len(res)}/{len(MP["cases"])}건 완료. 아래 현황보다 이 문서를 먼저 읽습니다.'
(R/'README.md').write_text('\n'.join(s));print('val',len(val),'main',len(res))
