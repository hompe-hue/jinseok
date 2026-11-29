# 066 actual 30-second signal audit — batch 1 complete

Date: 2026-11-29 KST. Parent main: cf4ce9ca9e30935a1653b6f56bc4f979ffa1ea9f.

Completed and reproduced: five synchronous exports (3001 samples each, 0–30 s, 10 ms), nine generator-OFF channels, battery/motor/auxiliary DC closure, Q1 requested-power checks, FL/FR mechanical port signs and wheel rotational storage, pasted Job Log interpretation, issued project global settings audit. Detail: [RESULT_KO.md](../research/erev_066_gate_actual_20261129/RESULT_KO.md).

Original <=2 ms native output criterion FAILED and remains pending. No new actual CRUISE M runs performed. Main research remains sustained high-load performance-maintenance boundaries and SOC-reserve/generator-intervention S0–S4 comparison.

Corrections carried forward: Consumer Power Total = auxiliary branch (0.4 kW here), total observed DC = Motor DC Actual + Consumer Power Total. Do not replace pre-limit demand with observed post-limit consumption. Positive wheel Dynamic power and negative Static power differ by wheel rotational storage. Time-sample SD is not repeated-trial SD. Source-archive global synchronization and global solver were 0.01 s; the 1 ms template belonged to the cooling domain. Previous issuance adjusted output cadence only.

Raw CSV sources are durable original user uploads:

- [BMS](https://chatgpt.com/library?file_id=libfile_0a4f783d9ad08191adf76eeab240b1b8&account_id=personal)
- [Vehicle](https://chatgpt.com/library?file_id=libfile_2f0e96c4fd44819195aab3693c3ce60c&account_id=personal)
- [Range Extender](https://chatgpt.com/library?file_id=libfile_50f6194ff760819183342c56723b0c78&account_id=personal)
- [Wheel FL](https://chatgpt.com/library?file_id=libfile_a317e996d5948191a08f3ca306bcc821&account_id=personal)
- [Wheel FR](https://chatgpt.com/library?file_id=libfile_bea8f1d9e5748191a703645e263cdb41&account_id=personal)

Hashes and normalized filenames: research/erev_066_gate_actual_20261129/RESULT.json. Full analysis bundle created locally: outputs/EREV_066_Actual_Gate_20261129.zip; durable delivery ID will be recorded with the following correction batch. Raw trace remains in that bundle; reproducible scripts and small summaries are committed here.

Next starting point AFTER this commit: create and offline-validate a new copy with explicit global 2 ms step and synchronization. No arbitrary Signal Decoupling insertion, no physical-map or strategy changes, no altered gate criteria. Prefer native same-Job re-export if <=2 ms exists; otherwise the corrected 30-second run is the next required simulation. Executed saved PROJ/EFM identity is unprovided.
