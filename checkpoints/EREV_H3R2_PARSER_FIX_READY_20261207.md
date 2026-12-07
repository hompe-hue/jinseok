# H3R2 파서 구문 보완 준비 완료 — 2026-12-07

직전 실패검토7dc4829f7380ec933c00c3669276b5e310711fb3을 승계한다. R1은10:37:09 실제초기화에서 long 선언파서오류로종료했다. 일반C검사를AVL파서검증으로대체한것이부족했음을기록했다. R1은다시실행하지않는다. 기존H3 29/30과R1실패를보존하고새H3연구조건/전략단계로넘어가지않았다.

## 보완 및 검증
PROJ의 Request Interface 함수본문 하나만 변경했다. long/정수캐스트/L접미사/double캐스트를제거하고기존double/산술/비교/조건식만사용한다. R1의양수정수경계판정 trunc(z+0.5)>=N과 z+0.5>=N의동등성으로제어판정을보존했다.새수학함수없음.수정전후270,001개누적2ms시각에서제어출력0–3차이0개,명목요청불일치0개를확인했다.

관측 y5는 realTime/0.002의원시double좌표다.같은Request Clock Index 포트이름을유지하되반올림정수가아니므로해석을구분한다.관측전용이며제어되먹임없다. 전체본문되돌림시R1전체의미구조와동일하고ID/참조/CRC검사를통과했다. FMU는이전R1과바이트까지같다.물리/미션/솔버/기동·램프/요청100-535초/원래30항목평가기·기준은변경하지않았다.

**이 검증은일반C의연산동등성 및구조검사이며실제AVL파서통과는아직확인전이다.** 기존발급VCA코드의double사용예를근거로선택했으나R2의실제확인은새실행에서한다. R2를30/30또는실행완료로표현하지않는다.

## 다음실행
EREV_H3R2_ParserFix540.proj를열고REEV_MBE/Cycle Run/ANL61905060,540초1회. 계산2ms/기록10ms54,001행/초기SOC16%/목표120kmh/4%경사/26kW유지. FMU는동일 C:/CRUISEM/EREV_Request26_H3R1.fmu이므로이미복사했다면그대로사용하며ZIP에도동봉했다.원래모델FMU로대체하지않는다.

정상완료시같은새Job의 BMS/Vehicle/RangeExtender/Wheel_FL/Wheel_FR/Generator15채널/FMU_Plus CSV7개와Job Log,가능하면실행PROJ/EFM. 초기화오류면CSV를위해반복실행하지말고로그만보존한다. 실패R1의전체CSV를요구하지않는다.

## 횟수
원래H3 540초완료1회/29of30유지. R1초기화실패시도1회별도,완료0회. R2실제0회. 필요한성공보완은여전히1회이며S0–S4완료0/15.남은기본성공예정16회=R2보완1+전략15로유지,실패시도로연구조건수를늘리지않는다.민감도/확장등은조건부별도다.

## 파일
[R2 PROJ](https://chatgpt.com/library?file_id=libfile_e8521a54bb6081918b36fdd384e6087b&account_id=personal)

[동일FMU·PROJ·실행안내·실패로그·동결평가·검증코드/traceZIP](https://chatgpt.com/library?file_id=libfile_8f87d9a13c648191aee2811f27d327ca&account_id=personal)

PROJ SHA256: 007edd30bdf44d134e1edf75cfa81b22f630867d4c029c20c23dccc4efc644b6

FMU SHA256: a9d24a2e63a63d5cb4292060c306e4b64323981e2a3a0cc5720d73e3b727b347

ZIP SHA256: f070a1d069c690ae297ad37a81449c9ac05a2ee487e5ea8ee8ae0a4a0f438fb8

다음시작점은R2의실제실행결과다. R1파서실패를수치검증실패/물리성능으로혼동하지않는다. 상세안내research/erev_h3_r2_20261207/START_HERE_KO.md.
