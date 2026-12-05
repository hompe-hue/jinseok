/* H3 coupling gate: same H2 vehicle, one controlled source interval. Powers W. */
y[0] = (realTime >= 100.0 && realTime < 535.0) ? 1.0 : 0.0;
y[1] = a[0] + a[1];
/* Existing model current ceiling; not an OEM-identified BMS value. */
y[2] = min(fabs(a[2]), 160.0 * max(0.0, a[3]));
y[3] = 0.0; /* No injected external fault; existing FMU voltage guard retained. */
