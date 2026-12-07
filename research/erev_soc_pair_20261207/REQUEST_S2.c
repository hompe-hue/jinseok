/* S2: established SOC-only hysteresis, current SOC in percent.
   Initial OFF matches the original electric-drive initialization.
   Between the thresholds, retain the preceding request output. */
double ems_sample_coordinate = realTime / 0.002;
if (realTime <= 0.0)
    y[0] = 0.0;
else if (a[4] <= 15.0)
    y[0] = 1.0;
else if (a[4] >= 18.0)
    y[0] = 0.0;
y[1] = a[0] + a[1];
y[2] = min(fabs(a[2]), 160.0 * max(0.0, a[3]));
y[3] = 0.0;
y[4] = realTime;
y[5] = ems_sample_coordinate;
y[6] = a[4];
