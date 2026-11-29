# 066 global 2 ms correction — batch 2 complete, actual run pending

Date: 2026-11-29 KST. This batch follows committed actual signal audit 5b258e5a23557387f07d6a2de61cb22b882d4ce3. Do not repeat the completed physical signal audit or previous generator stationary tests. Do not mark the original <=2 ms gate as passed yet.

Next actual execution: **BEV_066_DriveSignalGate_30s_Global2ms.proj**, 30 s once, REEV_MBE → Cycle Run → ANL61905060. Existing slot contains the 066 speed trace. If a native <=2 ms export from the old Job exists, use it instead of rerunning; interpolated 10 ms CSV is inadmissible.

Source SHA-256: 4048cfc65ce59ea3a708d304bd8623257cd8e9bae62dd60a50b8a90cf3e6b67a. Corrected SHA-256: **5761583ce9f5e3a11a8c026ef0783260056335c3131169e9a13c7eead20fb75f**.

Five field changes only: REEV_MBE Global synchronization 0.01→0.002 s; Global solver auto→fixed, fixed/initial step 0.01→0.002 s, max step 10→2 ms. CRC, unique IDs/backward references and full XML structure equality after reverting these five fields passed. Independent property audit: 1453 cruise property occurrences unchanged; only global SolverSettings 79207 and DomainSynchronization 79174 changed. All physical maps, speed trace, SOC, C functions and wiring preserved. No Signal Decoupling. Actual AVL load/runtime still PENDING.

Downloadable files (all saves succeeded):

- [Corrected PROJ](https://chatgpt.com/library?file_id=libfile_d16a20ad1ec88191bf562a6a444d0ebb&account_id=personal)
- [Correction package: PROJ, instructions, builder, QA](https://chatgpt.com/library?file_id=libfile_510b09cba4b48191ad5706b112204a2b&account_id=personal)
- [Actual audit: all five original CSVs, pasted log, aligned trace, temporal statistics, code, results](https://chatgpt.com/library?file_id=libfile_7d019ec20df48191a92bea24b31d35ee&account_id=personal)

User-provided logs report simulation and all result writes successful; 27 warnings recorded. Algebraic loops remain relevant for future generator ON/limit transitions, t=0 friction values recover, MFD Thermal warnings concern result diagram ports. Full interpretation stays in the batch 1 report.

Completed: original actual run audit and time-setting cause, corrected copy creation/offline QA, durable downloads, GitHub artifacts. Next: same-Job native BMS/Vehicle/RangeExtender/FL/FR exports and Job Log from corrected run → original gate checks → sustained-high-load boundary validation → S0–S4 comparisons. Statistical scope and 15% BEV accuracy target are unchanged. Do not resume superseded engine-delay or 067 battery-recalibration paths.

One additional 30-second run is currently requested to close the known logging condition. Remaining entire-study simulation count is not fixed until the sustained-load scenario matrix is evaluated. There is no remote control of the user's Windows CRUISE M from this workspace; analysis has not executed the new PROJ.

Code and instructions: [START_HERE_KO.md](../research/erev_066_dense_fix_20261129/START_HERE_KO.md). Batch 1: [actual signal checkpoint](EREV_066_ACTUAL_SIGNAL_GATE_20261129.md).
