/* H3R2: fixed 2 ms test clock using the existing AVL double syntax.
   For positive integer N, trunc(z+0.5)>=N iff z+0.5>=N.
   Thus the R1 ON/OFF decisions are preserved without integer types/casts.
   50000 * 0.002 = 100 s; 267500 * 0.002 = 535 s. */
double h3_sample_index = realTime / 0.002;
y[0] = ((h3_sample_index + 0.5) >= 50000.0 &&
        (h3_sample_index + 0.5) < 267500.0) ? 1.0 : 0.0;
y[1] = a[0] + a[1];
y[2] = min(fabs(a[2]), 160.0 * max(0.0, a[3]));
y[3] = 0.0;
/* Observation only: raw double clock coordinate, not a rounded integer. */
y[4] = realTime;
y[5] = h3_sample_index;
