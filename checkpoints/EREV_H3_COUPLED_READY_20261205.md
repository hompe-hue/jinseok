# H3 26kW 주행 결합 검증 실행 준비 완료 — 2026-12-05

직전 완료 f1dd1a2e407d25dd33ec14942de121b1ac863c6c: H2 실제 CSV 수치 검증 PASS. SOC5%504.633212초, 지속 차속미달540초까지 없음. 이 완료 단계는 재수행하지 않는다.

## 이번 완료 범위
H2 차량 원본에 기존 CRUISE 정차 검증을 통과한 요청형 EREV_Request26.fmu를 이식했다. 본래 Range Extender는 OFF 유지. 새 FMU/Request Interface/Generator Monitor 3개 역할, HV Bus/Ground 단자2개와 신호 연결을 추가했고 발전 전류/전력 집계2개를 교체했다. 기존 물리·배터리·질량·보조0.4kW·도로4%·제어·솔버는 보존했다. 전체 추가를 되돌리면 H2 전체 의미 구조와 일치한다.

추가/교체 데이터 연결23개 포트·방향 및 선행/누락참조·중복ID를 검사했다. 배포된 출발 파일로 재생성한 PROJ가 바이트까지 동일하다. 새 요청 C 함수를 컴파일해100/535초 경계·부하·충전 상한을 확인했다. Linux 원본 FMU에 명시540초 실험을 설정해270,001개2ms 입력 재생 통과, 원 파형 RMSE3.671707W. 해당 재생은 버스/차량 연립해를 풀지 않은 오프라인 진단이며 실제 H3 결과로 집계하지 않는다.

## 실제 실행 대기
EREV_H3_26kW_Coupled_540s.proj / ANL61905060, 종료540초, 계산2ms/기록10ms, 초기SOC16%, 0→120km/h50초 후 유지, 거리2km 이후4%. 발전 요청100–535초. 26kW, 지연0.5s, 상승20kW/s, 하강50kW/s, 최소ON10/OFF5를 유지한다. 103–534초 정상창. FMU경로 C:/CRUISEM/EREV_Request26.fmu, 동봉 파일 사용.

동일 Job의 BMS, Vehicle, RangeExtender, Wheel_FL, Wheel_FR, Generator Monitor, FMU Plus CSV7개와 이번 Job Log 및 실행 저장PROJ/EFM 확보. 0–540초 원시10ms54,001행·원래 단위/채널 헤더 보존. 사전 평가기 evaluate_h3.py 동결. 실제 로드·수렴·H3 전기수지·연료는 아직 미검증이다. 과거066로그를 대체 사용하지 않는다.

## 횟수
이번 준비의 실제 CRUISE Job0회. 다음 H3 별도1회 + S0–S4 3미션×5전략15회 = 현재 기본 예정16회. H3가 통과하면 핵심15회가 남는다. S0–S4 완료0/15. H3는 clock요청으로 전략과 달라 중복 차감하지 않는다. 후보 민감도6/확장6 및 실패 보완은 조건부 미집행으로 기본16에 더하지 않는다. 논문 종료까지 확정 총횟수는 아니다.

## 파일과 해시
[실행 PROJ](https://chatgpt.com/library?file_id=libfile_446e50f864608191988f2892c70dc1a6&account_id=personal)

[FMU·PROJ·사전판정·출발원본·코드·진단trace·로그 전체 ZIP](https://chatgpt.com/library?file_id=libfile_6546dfbe20bc819187ddccf74b983ba4&account_id=personal)

PROJ SHA-256: 3f244acbe71ac50dd9ec721ed6ec245c19d63386f2f900dc2dfaba5df1462b62

FMU SHA-256: 6cca9fd6f20595387df9924d27dfccc9540efa712409664667477002571d6294

ZIP SHA-256: 04f5b3e7b4d9993190feed4080232ad392a26f9a5ab30d4c10ab7a25fd726c97

## 다음 시작점 및 연구 제한
다음 시작점은 H3의 실제 CRUISE M 실행 결과 수령과 동결 수치판정이다. 통과·commit 후에만 다음 전략 주행 준비 단계로 간다. H2/066/정차 보호·충전 제한·재기동은 반복하지 않는다. 기존 배터리 가용출력이 부하를 충분히 넘는 구간에서 S3 이득을 만들기 위해 맵을 임의로 줄이지 않는다. SOC 예비량과 차속 성능 상실을 분리한다. 연료는 온간맵 지원영역·실행 전압과406V 자료의 차이·과도/저부하 미산정 구간을 후속 감사하며 완전 연료검증으로 주장하지 않는다.
