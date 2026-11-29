# Latest next run: H2 SOC16 reserve boundary, generator OFF, 540 s

2026-11-29 KST. Follows committed actual H1R1 PASS7cc9bd09a44bd6b2187c9b2df949e64c864b8062. H1R1 load/path selection and0662ms gate are complete; do not repeat them.

Actual accepted H1R1: source/applied grade4%, signed grade resistance~-688.923N; mean total DC25.523262kW flat,49.250523kW uphill. The km-to-m altitude interpretation is recorded without altering raw CSVs or tolerances. Five native inputs, figures, traces, mean/temporal SD and code are durable below. No new Job Log or executed PROJ/EFM accompanied the input receipt, so exact run hash linkage is unverified.

**Next actual execution: BEV_H2_SOC16_Grade4_OFF_540s.proj,540seconds once**, REEV_MBE→Cycle Run→ANL61905060. Both modules startSOC16%; target0→120km/h over0–50s and120 thereafter; same connected4% grade after2km. Altitude table extends to20km/720m to preserve slope through the longer mission. GeneratorOFF, aux.4kW, mass, all maps/curves/control functions and grade observers retained. No artificial SOC5% cutoff or force-limiting change.

Integration and synchronization remain2ms. H2 LONG-MISSION result output is explicitly every5steps =10ms, expected54001 rows to keep CSV size near the previous120s runs. This is a new slow reserve/1s speed-event logging design; it does not relax the already completed H1R1 native2ms gate. Actual export max gap must be<=10ms. Same five CSV exports plus Job Log requested; preserve executed saved PROJ/EFM if possible.

Offline forecast using actual H1R1 approach0–120s and constant49.2505227kW extension, saved25°C OCV/R and180Ah predicts SOC5% at**503.648695s from simulation start**, end540s SOC~4.1244%. Reference OCV draw6.613507kWh = terminal6.384024 + I²R.229483kWh. Half maximum-step change shifts crossing by<1e-6s; energy closure checked. Source cell curves from both modules exactly map to forecast pack curves. H1R1 actual coulomb-inferred capacity180.00046Ah confirms high-SOC internal capacity; high-SOC OCV/R voltage residual max.003412V. These are saved-model calculations, not actual low-SOC observations.

Predeclared evaluation: observed SOC5% time vs forecast<=15s, SOC trajectory RMSE<=.25%p until reference, measured-SOC/current OCV/R voltage consistency max.5V, OCV/terminal/I²R energy closure<=.02kWh. Retain electrical/mechanical checks and grade-path observations. Actual performance failure is separately defined fromt100 as target underspeed>1km/h persisting>=1s. SOC5% is a research reserve reference, not physical speed failure or a forced cutoff. No observed speed event through end is censored, not unlimited capability. If power/speed limits precede referenceSOC, record that before accepting energy-only explanation.

LowSOC16→5 is outside prior real-data validation SOC~64–93%. H2 is internal model-boundary verification and cannot be called real-car low-SOC validation. Existing BEV real-data energy target15% is unchanged; temporal SD is not repeated-trial uncertainty. GeneratorON integration/fuel/S0–S4 comparison remain later work.

Completed offline QA: source hash/ZIP CRC/unique IDs/backward refs/full reversion structure, independent semantic comparison with only8 intended property occurrences changed (two module initial conditions, target timing/display name, altitude extension, simulation/end time, output cadence), original actual H1R1 rejected as wrong mission by H2 evaluator. **Actual AVL H2 load/run and positive evaluation PENDING.**

Verified durable downloads:

- [Next H2 PROJ](https://chatgpt.com/library?file_id=libfile_592a4ef684a0819193136878fd2930ff&account_id=personal)
- [H2 package: project, forecast traces/input, builder, evaluator, instructions and QA](https://chatgpt.com/library?file_id=libfile_9600301d187c81918b3feee809310d79&account_id=personal)
- [Accepted H1R1 originals, analysis, plots and code](https://chatgpt.com/library?file_id=libfile_3419803a1b088191990bd60ed278f51c&account_id=personal)

H2 SHA-256 **c45dd500068e79cefb41ec4ec60735663c759bd5a87c34e9bbec3870d479f806**. Source H1R1 SHA65c7ad634cd8da0467697a6ea332ff56bee1268a967e8418dd428f4143ed1806.

Next starting point: H2 actual540s native exports→check reserve crossing and separate power/speed boundary→26kW coupled generator/mission preparation→S0–S4 comparisons. Immediate requested run count1; complete-study count depends on validated mission matrix and is not fixed. Preserve every completed/failed earlier checkpoint; do not resume superseded battery recalibration or engine-delay-focused thesis paths.

[H2 instructions](../research/erev_h2_boundary_20261129/START_HERE_KO.md) · [actual H1R1 PASS](EREV_H1R1_ACTUAL_LOAD_PASS_20261129.md).
