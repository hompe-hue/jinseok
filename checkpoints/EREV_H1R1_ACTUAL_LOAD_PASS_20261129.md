# H1R1 actual load-screen PASS — batch complete

2026-11-29 KST. Parent main368e6a8caabfa8afb18c89fb98f22995cb8667bb.

All five native revised3 CSVs:0–120s,60001 rows,2ms, correct FL/FR/BMS/Vehicle/RangeExtender source labels and same timestamps. Original H1 and added gradient-path criteria all pass. Source and applied grade ~4.00000008%, signed resistance force-688.923433N; altitude19.784–46.427m during100–120s. Original grade wheel-uplift tolerance retained: observed23.221077kW vs reference22.964114kW, +1.118975%. DC maximum residual3.9271e-6kW; full mechanical residual including roadload/inertia/gravity below.0001kW in evaluation windows.

Observed total DC time means: flat70–80s25.523262kW (temporal sample SD.044124kW); grade100–120s49.250523kW (SD.072392kW). Conditional arithmetic with26kW net generation: flat+.476738kW margin and grade23.250523kW battery contribution. Generator was OFF: no generator-ON/SOC-maintenance/fuel claim.

One compatibility adaptation only: CSV Road Altitude Source was km, while issued evaluator accepted m only. Original guard failure and evaluator preserved; new analysis copy converts km to m in memory with1000 factor. Original CSVs, physical.1m tolerance and all prior criteria unchanged. Force retains raw negative sign and magnitude is checked independently of uphill wheel work. No repeat simulation needed for units.

Current files/source Library IDs/hashes, numerical results, scripts and window statistics: research/erev_h1r1_actual_20261129/. Full package of originals, traces and png/svg/pdf figures is prepared locally and delivery ID will be recorded by following preparation batch. No new Job Log or executed PROJ/EFM was supplied; exact job/archive hash linkage not established. Actual path/load observations stand on the new exported channels. Earlier H1 grade failure remains preserved, not reclassified as PASS.

This closes the H1R1 load selection stage. Do not request another same H1R1 run or repeat066/old generator benches. Next stage AFTER this commit: use actual49.250523kW grade demand and measured approach trace with saved OCV/R/180Ah to design generator-OFF low-SOC boundary verification. Separate SOC5% reference crossing from true speed failure; lowSOC numerical model consistency is not real-car validation (outside prior64–93% window). Keep existing15% BEV error target and temporal-vs-repeat SD interpretation. Preserve all pending26kW generator-in-vehicle/S0–S4 comparisons for later actual stages.
