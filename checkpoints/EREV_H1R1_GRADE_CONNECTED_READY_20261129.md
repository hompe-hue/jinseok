# Latest next actual run: H1R1 explicit grade path, 120 s once

2026-11-29 KST. This correction batch follows committed H1 actual review8f92fd6ad4dbdf897623b3e7b6a0ad688668669f. Previous H1 grade check remains FAILED; do not rewrite it as uphill evidence. Previous0662ms signal gate stays PASSED.

Actual H1 receipt:60001 rows per CSV at2ms for0–120s; timing/identity/DC/FL/FR checks pass. Planned flat70–80s DC mean25.523262kW with temporal SD.044124kW. Planned grade100–120s DC25.663326kW with temporal SD.002323kW. Observed wheel uplift.136541kW instead of22.964114kW; no grade gravitational work observed. Saved project path diagnosis found Vehicle external gradient flag false, no Cycle Run inclination exposure and no System wire into Vehicle.Road gradient. New log/executed snapshot not supplied; exact executed-file byte identity not claimed.

**Next run: BEV_H1R1_GradeConnected_OFF_120s.proj,120seconds once, REEV_MBE→Cycle Run→ANL61905060.** Original H1 speed/altitude/time/SOC/maps/mass/aux0.4kW/generatorOFF and2ms settings preserved. Change only Vehicle.Settings external-gradient flag plus explicit exposure/wiring/readonly observers. No new gradient C function or hard-coded4% input.

Route: Environment.Road inclination→new exposed Cycle Run.Road inclination→Vehicle.Road gradient. Vehicle road_gradient_from_data_bus=true. Internal source is dimensionless~no, target also dimensionless~no. Ratio.04 is4% only after monitor unit conversion.

Four additional BMS channels: Road Inclination Source(%), Road Gradient Actual(%), Inclination Resistance Force(N), Road Altitude Source(m). The same five native CSV exports plus Job Log are requested; BMS now has22 input channels plus Time. Preserve executed saved PROJ/EFM if possible.

Offline verification completed: ZIP CRC, unique IDs/backward refs, exact full-structure equivalence after removing additions/reverting flag, explicit graph and source/target port definitions, unique22 monitor stc names, independent property audit with1454 unchanged cruise property occurrences and Vehicle.Settings39245 as the single changed property occurrence. Original H1 evaluator retained byte-for-byte. Wrapper rejects actual old H1 data without the new observer channels. **Actual AVL loading, graph runtime and H1R1 positive evaluation are PENDING.**

Keep all original H1 window and grade-uplift tolerances. Observer-only checks are added to prove source/apply/force/altitude path operation; no relaxation of failed grade criterion. See instructions for predeclared tolerances. Force signed channel retained; magnitude checked against m*g*sin(atan(applied ratio)) and positive uphill work is checked separately by original wheel-uplift criterion.

Durable files, all saves succeeded:

- [Next H1R1 PROJ](https://chatgpt.com/library?file_id=libfile_f417602eb184819192f12e162bda110d&account_id=personal)
- [H1R1 package: project, builder, evaluators, instructions and offline QA](https://chatgpt.com/library?file_id=libfile_b24f34c7e2848191827da0049e98aafa&account_id=personal)
- [Actual H1 failure review: all five native CSVs, traces, mean/SD, code and diagnosis](https://chatgpt.com/library?file_id=libfile_081fe4dbf8e881919fc9857a5cc71381&account_id=personal)

Next project SHA-256 **65c7ad634cd8da0467697a6ea332ff56bee1268a967e8418dd428f4143ed1806**. Original H1 source hashacb7bef451273d6907b61be11d5be84f88044c592b33a6384ddb82da198f5d6f.

Completed scope: actual H1 failure analysis persisted/committed; explicit-path correction and observations ready/reviewed; artifact delivery verified. Next start: actualH1R1→grade-load condition acceptance→sustained high-load boundary validation→S0–S4 mission comparison. No boundary-validation or strategy superiority results yet. Immediate additional execution1, total-study count not fixed until load conditions pass. Do not repeat066 gate or old stationary generator benches. Preserve15% BEV real-data energy target and temporal-versus-repeat SD distinction.

[Execution instructions](../research/erev_h1r1_grade_path_20261129/START_HERE_KO.md) · [actual failure checkpoint](EREV_H1_ACTUAL_GRADE_PATH_REVIEW_20261129.md).
