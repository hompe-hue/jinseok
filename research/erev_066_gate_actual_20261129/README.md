# 066 actual signal gate, 2026-11-29

Read RESULT_KO.md first. The original <=2 ms criterion remains pending. No new AVL runtime was executed by this analysis.

Reproduce with Python, numpy, pandas, scipy, lxml:

```bash
python evaluate.py inputs original_gate
python analyze_actual.py .
python audit_issued_project.py /path/to/BEV_066_DriveSignalGate_30s.proj .
```

Five input CSVs retain their original bytes under normalized filenames; RESULT.json has SHA-256 hashes. JobLog_user_pasted.txt preserves the user-provided text and is not an independently downloaded log. ALIGNED_TRACE.csv contains synchronous rows with no time interpolation. TIME_SAMPLE_STATISTICS.csv reports temporal means and sample standard deviations of one run, not repeatability.

The audited issued project is available at https://chatgpt.com/library?file_id=libfile_38ed9868bea88191a3fbe06b813101f4&account_id=personal . Executed saved project identity is not available. Embedded target trace agrees within 5.2e-12 km/h.

Critical signal binding: Consumer Power Total is auxiliary power (0.4 kW here). Total observed DC demand = Motor DC Actual + Consumer Power Total. Available power is capacity, not observed consumption. Pre-limit demand reconstruction retains existing quality filters.

Next checkpoint follows this batch commit: global solver/synchronization <=2 ms correction, offline archive validation, then actual 30-second gate only if no native <=2 ms export exists. No synthetic interpolation satisfies the gate.
