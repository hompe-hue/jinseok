# H3R1 클록·FMU 종료 설정 보완 준비 완료 — 2026-12-07

직전 완료7db0386e117cc0a55ff1157b590db370823773e6의 원래H3 실제7CSV·현재로그 검토를 승계한다. 실제물리단자/DC수지는통과했지만원래정확요청경계100.00초1표본불일치로29/30을유지했다. 이전FAIL을PASS로바꾸거나평가기/허용기준을수정하지않았다. 같은H3의보완배치이며다음번호S0–S4단계로넘어가지않았다.

## 이번 완료 범위
1. 시험요청을명목고정2ms 인덱스로판정한다. 50,000스텝ON=100초,267,500스텝OFF=535초. 기준시각은유지한다. 실제C코드컴파일 후명목/누적시각270,001표본을검사해원본누적1개오차,수정0개를확인했다. 부하/충전수용/보호출력은동일하다.
2. Generator Monitor에관측전용 Request Clock Actual s / Request Clock Index를추가했다. 기존13+2=15개채널이다.제어되먹임없다. 내부realTime과기록순서를확인하도록했다.포트4개방향/인덱스를검증했다.
3. 새FMU EREV_Request26_H3R1.fmu의 DefaultExperiment stopTime은540.002초다. 540초미션끝의반올림초과를피하는한2ms스텝의메타데이터여유이며실제프로파일/Case/Endtime은540초다.프로젝트캐시도같다. DLL/SO/발전원C소스는원본과바이트까지같고FMU XML의stopTime외변경없다.원래16초경고제거는실제R1로그에서확인해야한다.
4. 새고유FMU경로 C:/CRUISEM/EREV_Request26_H3R1.fmu와관련캐시경로3개를함께수정했다.2개관측외물리배선/파라미터/미션/원래제어/26kW/0.5초/램프/최소ON-OFF/배터리/도로는그대로다. 전체의미구조되돌림·ID/참조·압축무결성·출발원본에의한바이트재생성을검증했다.

## 다음 실제 실행
**EREV_H3R1_ClockStop540.proj**, REEV_MBE/Cycle Run/ANL61905060.540초1회,계산·통신2ms,원시기록10ms54,001행,초기SOC16%,0→120km/h50초후유지,2km이후4%경사.새FMU를위고유경로에복사하고원래FMU로대체하지않는다.메타데이터여유와달리Endtime은540초유지.

같은새Job의 BMS/Vehicle/RangeExtender/Wheel_FL/Wheel_FR/Generator/FMU_Plus CSV7개(Generator15개전체채널)와새Job Log,가능하면실행PROJ/EFM을확보한다.이전09:30:03로그는R1로그가아니다.원래30항목평가기해시3875fcb8a233c8774fab50b9df522cb7e7be907dc7f0bceb878891f64807016f를그대로쓴다.새관측채널과stop16경고부재는보완감사로별도확인한다.

## 횟수 및 연구한계
현재R1실제Job0회,정적/컴파일만통과했다.원H3실제1회/29of30는과거소요로보존한다. 다음보완1회+핵심S0–S4 15회(완료0/15)=현재기본신규예정16회. R1통과시핵심15회남음.민감도/확장/추가실패보완은조건부별도,논문완료확정총횟수는아니다. 실제R1수치결과·연료·S0–S4성능을만들지않는다.원래H2/066/정차보호·충전제한·재기동시험을반복하지않는다.

## 배포
[새FMU·PROJ·실행안내·동결평가기·수정/재현코드·오프라인trace 전체ZIP](https://chatgpt.com/library?file_id=libfile_8471fa449c508191be06928daa3021a9&account_id=personal)

[새PROJ단독](https://chatgpt.com/library?file_id=libfile_83de7f7e44a08191b765f2d66a65ce26&account_id=personal) (별도새FMU필수)

PROJ SHA256: 982635b2e7faefaaccbcedd5dd0afbc0ac0fad4a12adbb7bd078f51fcb811510

FMU SHA256: a9d24a2e63a63d5cb4292060c306e4b64323981e2a3a0cc5720d73e3b727b347

ZIP SHA256: 16793b0d68127033d8b4c71ad62f99f91e6feaa1c48c65036e765eaf7e33a230

상세안내 research/erev_h3_r1_20261207/START_HERE_KO.md. 다음시작점은이R1의실제결과수령이다.원래H3를데이터누락상태로되돌리거나R1을이미실행완료로처리하지않는다.
