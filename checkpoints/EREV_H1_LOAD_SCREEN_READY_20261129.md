# Next actual run: H1 flat/grade generator-OFF load screen

2026-11-29 KST. This preparation follows committed 066 2 ms actual gate PASS e65b044bd3f003668f11102f5559304391a45d2a. Do not repeat the 066 logging gate or prior generator stationary benches.

Completed this batch: isolated H1 PROJ, target speed/altitude input CSVs, predeclared window criteria/evaluator, offline geometric references, archive CRC/ID/reference/exact-change QA and independent semantic property audit. Actual AVL load/run and H1 measured results remain **PENDING**. The evaluator rejects the old actual 30-second 066 dataset; no fabricated H1 pass exists.

**Next execution: BEV_H1_120_Flat_Grade4_OFF_120s.proj, 120 seconds once.** REEV_MBE → Cycle Run → ANL61905060. Profile display label H1_120_Flat_Grade4_OFF. Speed ramps 0→120 km/h over 0–50 s and stays 120 through 120 s. The existing active Cycle Run Environment 42596 already uses Altitude mode; distance/altitude table is (0 m,0 m), (2000 m,0 m), (6000 m,160 m). Slope dh/ds=.04 after 2 km. Confirm actual component road-gradient convention from outputs/physical uplift; do not call it a measured road.

Evaluation windows: flat 70–80 s, grade 100–120 s, accepted only if actual distance is in the intended region, speed error ±1 km/h for >=95% samples, temporal speed SD <=.25 km/h, |time-weighted mean acceleration|<=.02 m/s², >=95% existing pre-limit reconstruction qualification. Grade mechanical-power uplift sanity band ±10% around geometric reference is a separate internal load check, not a replacement for the existing 15% BEV real-data energy target. Criteria are fixed before the actual H1 run.

Retained exact 2 ms global step/synchronization and output every step. No physical maps, SOC, C functions, wiring, auxiliary load or solver settings changed. Generator OFF retained. No added EREV mass, no Signal Decoupling. Nine serialized arrays, end time and descriptive profile name are the only edits. Semantic changes are VelocityProfileTime 40662, profile.General 40699, environment.Altitude 42779, SimulationTime 79180 and nested EndTimeSelection 79182; all other property occurrences remain unchanged.

Current source weight fields: curb 1625 kg + absolute additional load 132.6704 kg =1757.6704 kg, gross field1757.6704 kg. No further +120 kg. Radius323 mm, ratio7.05 and saved roadload coefficients retained. Offline steady wheel reference22.5011 kW flat plus22.9641 kW gravity at geometric tan(theta)=.04; these are not actual DC observations. Replace the old assumed49.908 kW demand only after actual H1 window checks pass.

Downloads, all saves succeeded:

- [Next H1 PROJ](https://chatgpt.com/library?file_id=libfile_0765ebc67f448191a157d42accbd157b&account_id=personal)
- [H1 full package: PROJ, instructions, inputs, builder, evaluator, offline QA](https://chatgpt.com/library?file_id=libfile_45f671ba03e481918bd011531fb115cc&account_id=personal)
- [Completed actual 066 2 ms audit, all original CSVs, aligned trace and temporal statistics](https://chatgpt.com/library?file_id=libfile_b3d12bd06cf08191a34be823ca258573&account_id=personal)

Next PROJ SHA-256 **acb7bef451273d6907b61be11d5be84f88044c592b33a6384ddb82da198f5d6f**. Source Global2ms PROJ SHA-2565761583ce9f5e3a11a8c026ef0783260056335c3131169e9a13c7eead20fb75f.

Capture the same Job's BMS/Vehicle/RangeExtender/FL/FR original 2-row-header native exports and Job Log; preserve saved executed PROJ or EFM when possible. Correct FR identity and new H1 target-speed trace are explicit import checks. Total actual 2 ms output expected60001 rows for0–120s, with final acceptance based on native max gap.

Next after H1 actual analysis: plant-demand selection → sustained-load energy/power boundary validation → representative missions and S0–S4 comparison. High-SOC120s load observations do not prove low-SOC endurance, generator-ON performance, fuel economy, thermal limits or strategy superiority. Immediate requested run count1; complete-study count depends on the validated load scenarios and is not yet fixed.

Instructions: [START_HERE_KO.md](../research/erev_h1_screen_20261129/START_HERE_KO.md). Completed gate: [066 PASS](EREV_066_2MS_ACTUAL_PASS_20261129.md). Older engine-delay-focused and067 recalibration paths remain superseded.
