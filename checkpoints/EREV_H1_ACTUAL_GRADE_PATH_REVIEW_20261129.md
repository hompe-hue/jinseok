# H1 actual receipt: physical checks PASS, grade-load check FAIL

2026-11-29 KST. Parent main 6daed671d48a71946dab9d3e959a9a8fcd9a1d98.

Completed actual H1 evaluation using the preregistered evaluator unchanged: five original exports, 60001 rows each,0–120s,2ms, correct component labels, same native time axes. Generator-OFF nine channels, DC residual3.9271e-6kW, wheel Tomega/storage and both speed/region/reconstruction window checks pass. Grade mechanical uplift check FAILS and stays FAIL: observed0.136541kW versus22.964114kW expected, -99.4054%. Do not use this as a successful4% uphill mission.

Planned flat70–80s mean observed DC25.523262kW, temporal SD.044124kW; planned grade100–120s25.663326kW, temporal SD.002323kW. Late wheel power is explained by the saved flat roadload plus translational/rear-rotation inertia with mean residual~-1.19e-6kW. Preserve the planned failed-window labels; no post-hoc grade pass and no repeat-trial SD interpretation.

Issued H1 archive acb7bef451273d6907b61be11d5be84f88044c592b33a6384ddb82da198f5d6f has altitude table but Vehicle road_gradient_from_data_bus=false, no exposed Cycle Run Road inclination port, and neither active nor template System has a wire into Vehicle.Road gradient. The source Environment.Road inclination and Vehicle input both use dimensionless~no. Vehicle.Road gradient Out and Resistance force - inclination outputs exist. This missing explicit path is consistent with actual no-grade work; no executed saved PROJ/EFM or new Job Log was provided, so exact run byte identity is unverified.

Details and all raw Library source IDs/hashes: research/erev_h1_actual_20261129/RESULT_KO.md, SOURCE_MANIFEST.json. Full local native-data/trace bundle is prepared with durable delivery to be recorded by the next correction batch. Previous0662ms gate remains complete; no additional066 gate runs requested. Prior BEV15% criterion is unchanged.

Next stage AFTER this commit: build a new H1 correction from the issued H1 archive. Expose and wire Environment.Road inclination -> Vehicle external Road gradient, enable its bus flag, and add readonly BMS channels for source inclination, applied vehicle gradient, inclination resistance force and source altitude. Preserve speed/altitude profiles, duration120s,2ms, SOC, all maps, mass, aux and generator OFF. Do not guess a new C-function gradient or change criteria to hide the failure. Actual corrected H1 load/run remains pending; no boundary-validation or S0–S4 run results exist yet.
