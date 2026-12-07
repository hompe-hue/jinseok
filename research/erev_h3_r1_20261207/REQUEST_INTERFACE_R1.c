/* H3 coupling gate: same H2 vehicle, one controlled source interval. Powers W. */
/* This isolated H3 test uses the preserved fixed 2 ms communication grid.
   Round its nominal nonnegative sample index to remove floating-point drift.
   50000 * 0.002 = 100 s; 267500 * 0.002 = 535 s. */
long h3_sample_index = (long)(realTime / 0.002 + 0.5);
y[0] = (h3_sample_index >= 50000L && h3_sample_index < 267500L) ? 1.0 : 0.0;
y[1] = a[0] + a[1];
/* Existing model current ceiling; not an OEM-identified BMS value. */
y[2] = min(fabs(a[2]), 160.0 * max(0.0, a[3]));
y[3] = 0.0; /* No injected external fault; existing FMU voltage guard retained. */

/* Observation only: expose the internal test clock without feeding it back. */
y[4] = realTime;
y[5] = (double)h3_sample_index;
