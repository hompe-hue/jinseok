import json,glob,shutil,os,sys
from pathlib import Path
R=Path('/home/claude/jinseok');D=R/'research/erev_cases_20261223';D.mkdir(exist_ok=True);(D/'results').mkdir(exist_ok=True)
W=Path('/home/claude/work');O=Path('/mnt/user-data/outputs/EREV_Cases_20261223')
for n in('CASES.json','evaluate_case.py','evaluate_h1.py','TEST_DEFINITION.json','REFERENCE_ONLY.json','PACK_INPUTS.json','EDU_Q1_LOSS_NODES.csv','tables.json','SHA256SUMS.txt'):shutil.copy2(O/n,D/n)
(D/'code').mkdir(exist_ok=True)
for n in('build_all.py','build_case.py','s3.c.tpl','decode.py','process.py','test_s3.py','units.json','heads.json','handoff.py'):shutil.copy2(W/n,D/'code'/n)
order=[f'E_{v}_{s}' for v in('120_4','100_4','120_6') for s in('S0','S1','S2','S3','S4')]+[f'E_120_4_{s}_LimA' for s in('S0','S1','S2','S3','S4')]
S={}
for n in order:
    p=W/f'cases/{n}/SUMMARY.json'
    if p.exists():
        S[n]=json.loads(p.read_text());shutil.copy2(p,D/'results'/(n+'_SUMMARY.json'));shutil.copy2(W/f'cases/{n}/result/RESULT.json',D/'results'/(n+'_RESULT.json'))
s2=json.load(open('/home/claude/hompe-hue/jinseok/research/erev_s2_actual_20261207/RESULT.json'))
S.setdefault('E_120_4_S2',dict(status=s2['status'],SOC_end=s2['initial_end_SOC_pct'][1],SOC5_s=None,starts=1,gen_kWh=4.645643,v_min=None,short_s=0,short_max_kW=0,failed=[]))
def table(names):
    L=['| 사례 | 상태 | 종료 SOC % | SOC 5% 도달 s | 기동 | 발전 kWh | 최저 차속 km/h (120 s 이후) | 휠출력 부족 s (>1 kW) | 최대 부족 kW |','|---|---|---:|---:|---:|---:|---:|---:|---:|']
    for n in names:
        s=S.get(n)
        if not s:L.append(f'| {n} | 미실행 | | | | | | | |');continue
        f=lambda x,k:'-' if x is None else f'{x:.{k}f}'
        L.append(f"| {n} | {'통과' if s['status']=='VALID_RESEARCH_CASE' else '검토 필요: '+', '.join(s['failed'])} | {s['SOC_end']:.3f} | {f(s['SOC5_s'],1)} | {s['starts']:.0f} | {s['gen_kWh']:.3f} | {f(s['v_min'],2)} | {f(s['short_s'],1)} | {f(s['short_max_kW'],1)} |")
    return '\n'.join(L)
core=order[:15];lim=order[15:];nc=sum(n in S for n in core);nl=sum(n in S for n in lim)
todo=[n for n in order if n not in S]
extra=(W/'handoff_extra.md').read_text() if (W/'handoff_extra.md').exists() else ''
T=f'''# EREV 전략 비교 인계 기록 (Claude → 다음 작업자) · 2026-12-23

**이 문서가 가장 최신이다.** `EREV_CURRENT.md`(2/15건, 다음 S1)는 이 작업 이전의 기록이다. 먼저 이 문서를 읽고 이어서 진행한다.

**원계획 {nc}/15건, 저SOC 출력 제한 민감도 {nl}/5건 완료.** 남은 사례: {', '.join(todo) if todo else '없음'}

## 결과

원계획 15건 (기존 배터리 조건 M0, 초기 SOC 16%, 720 s, 0~120 s 접근, 이후 지속)

{table(core)}

저SOC 출력 제한 민감도 5건 (LimA, **가정이며 실측이 아님**)

{table(lim)}

{extra}
## 사용자 지시 (2026-12-23)

- 남은 시뮬레이션은 사용자에게 묻지 않고 이어서 모두 실행한다. 프로젝트 파일도 작업자가 직접 만든다.
- 다음 학기(2027-1학기)가 마지막 학기다. 2026-1학기 일정으로 추정하면 예비심사는 4월 20일경, 본심사는 6월 15일경이다. 공지는 2월 말 예상이며 확인이 필요하다.
- 중간보고서 제출과 예비심사 자격은 모두 충족했다. 외국어 요건은 2026-09-01부로 폐지됐다.

## 실행 방법

1. 프로젝트는 PC의 `C:\\CRUISEM\\EREV_Cases_20261223\\<사례>.proj`에 있다. 해시는 [CASES.json](../research/erev_cases_20261223/CASES.json)에 있다. E_120_4_S1은 `C:\\CRUISEM\\S1_20261223`, E_100_4_S0은 `C:\\CRUISEM\\EREV_Grade4_100_S0_20261223`에 있다.
2. CRUISE M에서 Ctrl+O로 열고 Simulations 탭에서 Cycle Run / ANL61905060 / 720 s를 확인한 뒤 Run을 1회 누른다. 약 2분 걸린다.
3. **Results 화면에서 CSV를 내보낼 필요가 없다.** `simulation\\<사례>\\REEV_MBE.Cycle_Run.ANL61905060\\results`의 `results.ppd`와 `.bin`을 [decode.py](../research/erev_cases_20261223/code/decode.py)로 직접 읽는다. 기존 S0의 내보낸 CSV와 상대오차 1e-13 이내로 일치함을 확인했다.
4. [process.py](../research/erev_cases_20261223/code/process.py)의 `go(results폴더, 사례, 전략, 속도, 경사, 'M0' 또는 'A')`가 판정한다. 판정 기준은 결과를 보기 전에 확정했다. 결과를 보고 임계값이나 기준을 바꾸지 않는다.
5. 이미 실행한 사례를 다시 실행하지 않는다. `simulation` 폴더를 먼저 확인한다.

## 알아야 할 판단

- **S3 규칙**은 지침서 v2 14쪽을 그대로 구현했다. 필터 0.2 s, 차분 0.2 s, 기울기 0~100 kW/s, 예측 1.8 s, 여유 5 kW. 발전 출력은 자체 지령에서 추정하며 실제 발전원과 500 W 이내인지 검사한다.
- 배터리 가용출력이 M0에서 SOC 3%에도 약 150 kW이므로 S3와 S4의 예측 기동은 M0에서 발동하지 않는다.
- **LimA**는 `min(기존 표, 530 A × min(1, SOC/30) × 단자전압)`이다. 2026-10-17 발표자료에 있던 가정이다. 본 결과와 섞지 않고 민감도로만 쓴다. 교수님 승인은 아직 받지 않았다.
- 120 km/h·6%의 목표는 15분이지만 물리 종료는 720 s로 두었다. SOC가 0%에 도달해 솔버가 실패할 위험을 피하기 위해서다. 15분 완주 여부는 SOC 5% 도달 시각으로 판정한다.
- 차량 질량 1,757.67 kg에는 발전계 추가 질량이 없다. +120 kg 민감도는 아직 만들지 않았다.
- GPT가 만든 `EREV_Grade4_100_S0_DRAFT.proj`는 목표 속도가 120 km/h로 남아 있어 쓰지 않았다. 파일은 보존했다.
- 2026-12-07의 S1 첫 시도는 AVL 라이선스 서버 오류로 실패했다. 모델 문제가 아니다.
- 원시 결과 바이너리와 `.proj`는 용량과 AVL 라이선스 확인 문제로 저장소에 올리지 않았다. PC에 있다.
- `audit.py`의 집계표(EREV_CURRENT)에는 반영하지 않았다. 해당 검사기는 7개 원본 CSV와 S1 전용 묶음을 요구한다.

## 다음 연구 작업

1. (완료) 원계획 15건과 LimA 5건 실행과 판정
2. LimA 제한 강도 2~3단계의 오프라인 경계 계산, 대표 조건만 CRUISE M으로 확인
3. S1과 S2를 구분하는 조건 설계(저SOC에서 저부하·고부하 혼합). 기준을 먼저 확정한 뒤 실행
4. 교수님께 실험 구성과 출력 제한 가정의 승인 요청. 발전계 질량 +120 kg 민감도 포함 여부도 함께 결정
5. 결과 장 작성 (서론, 선행연구, 모델링, BEV 검증 장은 추가 실행 없이 작성 가능)
'''
(R/'checkpoints/EREV_HANDOFF_LATEST.md').write_text(T)
p=R/'README.md';s=p.read_text();mark='> **2026-12-23 최신 인계:**'
line=f'{mark} [전략 비교 진행 상황과 이어서 할 일](checkpoints/EREV_HANDOFF_LATEST.md) · 원계획 {nc}/15건, 출력 제한 민감도 {nl}/5건 완료. 아래 현황보다 이 문서를 먼저 읽습니다.\n\n'
L=s.split('\n');L=[l for l in L if not l.startswith(mark)];s='\n'.join(L);i=s.index('\n',s.index('## EREV 연구 재개'))+1;s=s[:i]+'\n'+line+s[i:].lstrip('\n') if True else s
p.write_text(s)
j=R/'checkpoints/EREV_CURRENT.json';q=json.loads(j.read_text());q.pop('read_first',None);q={'read_first':'checkpoints/EREV_HANDOFF_LATEST.md supersedes next/accepted below (S1 already executed 2026-12-23 17:19)',**q};j.write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n')
print(nc,nl,todo)
