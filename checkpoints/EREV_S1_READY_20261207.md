# S1 준비 완료·다음 실제 720초 — 2026-12-07

직전 ff264eaba5ef6dc98f00a0fae452bd9eb04a1e64의 S2 실제22/22와 S0/S2 저장량 비교를 완료·검증·commit한 뒤 준비했다. S0/S2재실행없음. **실제2/15완료,13회남음. 다음S1유효사례완료시12회남음.** 민감도/확장조건부미활성.

## 다음 실제 실행
**EREV_Grade4_120_S1_720s.proj,End time720초 1회.** REEV_MBE/Cycle Run/ANL61905060. 공통EREV_Request26_MS720.fmu는C:/CRUISEM/경로이며직전과동일해시. 동일M0·초기SOC16·보조0.4kW·26kW·120kmh·2km이후4%·계산2ms·기록10ms·준비120초+지속600초유지.

동일Job BMS/Vehicle/RangeExtender/Wheel FL Mechanical/Wheel FR Mechanical/Generator Monitor/FMU Plus CSV7개와JobLog. 각72,001행0–720초. **Generator Monitor24채널+Time=25열**이며기존16개만내보내새관측8개를누락하지않는다. 실행저장PROJ/EFM도가능하면보존. S0/S2누락로그는기존Job에서보완하고그목적재실행없음.

## 원래 S1 규칙 재확인
원실행지침v2(20261006)13–14쪽을직접조회했다. SOC6/8독립보호층 OR 현재제한전휠요구35kW초과ON,파워OFF는30kW미만1초연속. 최소ON10/OFF5및기존발전지연·램프는FMU가유지. 파워상태와SOC상태를분리했다. 임계값35는기존기본비교값이며별도20/35/50/65보정최적화완료가아니다. 원문SOC5%방지표현은후속합의한예비량평가로적용,강제정지추가없음.

## 신호 경계
현재전류제한전Load/Tmax/모터속도와현재Vehicle Acceleration Out을사용한다. J_eq=0.041748+3.5/7.05², Pwheel_req=max(0,Treq*abs(omega)−J_eq*abs(omega)*a*7.05/0.323)W. 실제 M0에서앞휠각1.75kgm²·반경323mm·슬립OFF,감속기효율1/관성0,차동손실OFF/관성0을검사했다. 저장효율0.97은비활성이라곱하지않는다. 현재회전가속에드는운동에너지율을제외한앞휠→차체순요구다. 제한후출력이나DC전력을35에대입하지않았다. 현재운동상태에서의제한전토크요구환산이지미래비제한가속궤적이아니다.

새관측SOC Request/Power Request/S1 Low Since s/Prelimit Wheel Request W/EMS Long Acceleration/EMS Drive Load/EMS Motor Torque Max/EMS Motor Speed. 실제CSV에서추가판정. 신호경계의유효영역은현M0전진직진·슬립OFF이며다른기어/손실/슬립/관성변경시재도출필요.

## 사전검증·판정동결
프로젝트CRC/참조순서/의미되돌림PASS,변경은RequestInterface/Monitor/12데이터연결만. FMU/물리미션동일. 일반C로엄격문턱/1초유지/독립SOC층검사PASS이나AVL실행구문확인전이다. 기존S0 10ms기록오프라인대조p990.011129kW,max0.199051kW. 실제제어기는실시간가속도를읽고,오프라인차분/미래파일은연결하지않는다.

판정기는protocol/evaluate_s1_case.py로분리동결,원S0/S2판정기는해시그대로다. 기존미션·DC·휠·SOC기준유지에SOC/파워OR·OFF1초·관측입력·휠수식·가속도검사를추가했다. 기록10ms+통신2ms로해제관측허용12ms사전명시. 경계환산사전허용최대0.25kW/p990.025kW는신호검사이며실차정확도가아니다. 결과를본뒤맞추지않는다. 컴파일C의오프라인10ms출력으로타이머관측판정을검산했다.

오프라인C+동일FMI+저장OCV/R 2ms720초선별PASS. 예상요청33.676ON/52.384OFF/85.702ON,기동2회,종료SOC8.220329%. 이는기존S0부하·운동상태재생의단순배터리선별이며실제AVL/차량·열·BMS해석이아니다. SOC0.5%선별은수치위험확인일뿐OEM하한/강제차단아님. 실제연구실적으로세지않는다.

[다음S1 PROJ·동일FMU·실행안내·동결판정·근거·오프라인기록](https://chatgpt.com/library?file_id=libfile_e277b6d57a9081918400f7c1f2d2c209&account_id=personal)
ZIP SHA256 943d8927e6dc1734280ee0481aa496768f710a477417463dd7345dfc75a51142
PROJ SHA256 337ca4039fd7866fca6c7b1758d867a5e5ec4536fb76a7b09723433bf4b4399c
FMU SHA256 2190a29d3ce0d6f19843db5282f1ed7ffb6783b1f25182731b0446f8586cc625

[실제S2원본·S0비교](https://chatgpt.com/library?file_id=libfile_2ec55ba8b0988191ab566fb1db419897&account_id=personal)
상세research/erev_s1_ready_20261207/START_HERE_KO.md. 다음시작점:S1실제CSV검증. S3/S4/나머지미션발급완료로표현하지않음.
