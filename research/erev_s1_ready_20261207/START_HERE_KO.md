# 다음 실제 실행: S1 720초 1회

S0/S2 실제 검증은각22/22통과했고기본2/15완료·13회남음이다. 이번S1은그13회중1개다. S0/S2를다시실행하지 않는다.

1. `EREV_Grade4_120_S1_720s.proj`를 CRUISE M R2025.2.0에서 연다.
2. 공통 `EREV_Request26_MS720.fmu` 경로는 C:/CRUISEM/EREV_Request26_MS720.fmu. 직전S0/S2와동일해시이며새DLL설치가아니다.
3. REEV_MBE / Cycle Run / ANL61905060 실행, End time **720초**. 계산2ms·기록10ms유지.0–120초준비+120–720초지속600초다.초기SOC16/목표120kmh/2km이후4%/보조0.4kW/발전순DC26kW등물리조건동일.
4. 같은Job의BMS/Vehicle/RangeExtender/Wheel FL Mechanical/Wheel FR Mechanical/Generator Monitor/FMU Plus CSV7개와Job Log를확보한다. 각72,001행,Generator Monitor는**24채널+Time(25열)**이다. 직전16채널설정을재사용해새관측8개를누락하지않는다. 가능하면실행후저장PROJ또는results/REEV_MBE.efm도보존한다. S0/S2누락로그는기존Job에서추가확보하고재실행하지않는다.

## 원래 S1 제어
원실행지침v2의13–14쪽을재확인했다. SOC6/8%독립보호층 OR 현재제한전휠요구35kW초과. 파워요청은30kW미만이1초연속지속할때해제한다. 발전원최소ON10초/OFF5초·지연0.5초·상승20/하강50kW/s는기존FMU가유지한다. 별도SOC와파워상태를두어파워기동이SOC히스테리시스를오염시키지않게했다. 기준35kW는기존기본비교값을유지한것이며20/35/50/65중최적화완료를주장하지않는다. 과거문서의SOC5%방지는현재합의한예비량평가기준으로적용하며5%강제정지를추가하지않았다.

## 제한전 휠 요구의 구현 경계
동일한M0직진·전진·슬립비활성조건에서 E-Drive Control의E-Motor Load Signal(전류제한전), E-Motor의Maximum torque motor/Speed, Vehicle의Acceleration Out을현재값으로읽는다.

Treq=max(0,Load[%])*0.01*abs(Tmax)
J_eq=0.041748+(1.75+1.75)/7.05^2 kgm²
Pwheel_req=max(0,Treq*abs(omega)-J_eq*abs(omega)*a_long*7.05/0.323) W

감속기효율1·관성0,차동기어손실비활성·관성0이므로현재회전가속에필요한모터/앞휠의회전운동에너지증가율을제외한앞휠→차체순기계요구로통일했다. 물리사양을바꾼것이아니다. 0.97이라는저장차동효율숫자가있어도손실설정이비활성이므로곱하지않는다. 실제제한후휠출력이나DC부하를35kW에직접대입하지않는다. 이식은현재운동상태에서의제한전토크요구환산이지미래의비제한가속궤적·실차센서값이아니다. 다른기어/슬립/회전관성/손실모드로바꾸면재도출해야한다.

새관측8개는SOC Request/Power Request/S1 Low Since s/Prelimit Wheel Request W/EMS Long Acceleration/EMS Drive Load/EMS Motor Torque Max/EMS Motor Speed다. 원래16채널도유지했다. 이후실제CSV에서기준입력·수식·히스테리시스·휠경계를함께확인한다.

## 준비 검증과 한계
프로젝트구조·참조순서·CRC·기존모델의미되돌림검사를통과했다. 변경은Request Interface/Generator Monitor/12개데이터연결뿐이며미션·차량·배터리·솔버·FMU바이너리는동일하다. 일반C로경계/타이머/독립SOC상태를검사했고긴시간오프라인FMI/OCV-R안전선별을수행했다. 이것은실제AVL실행성공이아니므로이번S1실제실행이필요하다.

실행전동결판정기는protocol/evaluate_s1_case.py다. 원래S0/S2판정기는수정하지않았다. 10ms표본은2ms제어사건을모두기록하지못하므로1초해제관측허용폭은12ms로사전명시했다. 추가휠경계오차기준0.25kW최대/0.025kW99백분위는기존S0기록사전대조에근거한신호동일성검사이며실차정확도기준이아니다. 실제결과를본뒤기준을바꾸지않는다.

오프라인예상은PREFLIGHT_QA.json에별도기록했다. 기록S0부하·운동상태를다시입력한2msC/FMI+OCV/R계산이며차량·열·BMS전체동역학을푼것이아니다. 실제컨트롤러에는OFFLINE파일/미래값을연결하지않는다. SOC0.5%안전선별은발급전수치종료위험확인일뿐OEM한계·강제차단이아니다.

평가재현: `python protocol/evaluate_s1_case.py S1 exports result` (BMS.csv,Vehicle.csv,RangeExtender.csv,Wheel_FL.csv,Wheel_FR.csv,Generator.csv,FMU_Plus.csv로사본정규화). 실패한미션목표와자료/제어무효를구분한다. 기본남은횟수13,S1유효자료수령시12.연료/등자원연비비교는아직미평가다.
