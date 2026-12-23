/* @LABEL@: SOC @ON@/@OFF@ latch OR causal DC-demand forecast (guide v2 p14).
   filter 0.2s, sample 0.01s, difference window 0.2s, slope 0-100kW/s,
   horizon 1.8s = 0.5s + 26kW/(20kW/s), margin 5kW. Present and past only. */
double p_dem = max(a[0], max(0.0, a[5]) * 0.01 * fabs(a[6]) * fabs(a[7]) + a[10]) + a[1];
double p_dt = realTime - y[22];
double p_rem = 0.0;
double p_gen_h = 0.0;
double p_m = 0.0;
double p_x = 0.0;
if (realTime <= 0.0)
{
    y[7] = 0.0;
    y[8] = 0.0;
    y[16] = p_dem;
    y[17] = 0.0;
    y[18] = p_dem;
    y[19] = -1.0;
    y[20] = 0.0;
    y[21] = 0.0;
    y[22] = 0.0;
    y[23] = 0.0;
    y[24] = -5.0;
@INIT@
}
else
{
    if (a[4] <= @ON@) y[7] = 1.0;
    else if (a[4] >= @OFF@) y[7] = 0.0;
    /* own estimate of the source from its issued request: 0 off,1 start,2 run,3 stop */
    if (p_dt > 0.000001)
    {
        y[22] = realTime;
        if ((y[23] < 0.5) && (y[0] >= 0.5) && (realTime - y[24] >= 5.0 - 0.000000001))
        {
            y[23] = 1.0;
            y[24] = realTime;
        }
        else if ((y[23] > 0.5) && (y[23] < 2.5) && (y[0] < 0.5) && (realTime - y[24] >= 10.0 - 0.000000001))
        {
            y[23] = 3.0;
        }
        else if ((y[23] > 0.5) && (y[23] < 1.5) && (realTime - y[24] >= 0.5 - 0.000000001))
        {
            y[23] = 2.0;
        }
        else if ((y[23] > 1.5) && (y[23] < 2.5))
        {
            y[20] = min(26000.0, y[20] + 20000.0 * p_dt);
        }
        else if (y[23] > 2.5)
        {
            y[20] = max(0.0, y[20] - 50000.0 * p_dt);
            if (y[20] <= 0.000001)
            {
                y[20] = 0.0;
                y[23] = 0.0;
                y[24] = realTime;
            }
        }
    }
    if (realTime - y[21] >= 0.01 - 0.000001)
    {
        y[21] = realTime;
@SHIFT@
        y[25] = y[16];
        y[16] = y[16] + 0.04877057549928599 * (p_dem - y[16]);
        y[17] = min(100000.0, max(0.0, (y[16] - y[44]) / 0.2));
        y[18] = max(0.0, y[16] + 1.8 * y[17]);
        if ((y[23] > 0.5) && (y[23] < 1.5))
        {
            p_rem = max(0.0, 0.5 - (realTime - y[24]));
            p_gen_h = min(26000.0, 20000.0 * (1.8 - p_rem));
        }
        else if ((y[23] > 1.5) && (y[23] < 2.5))
        {
            p_gen_h = min(26000.0, y[20] + 36000.0);
        }
        p_m = max(0.0, y[16]) - (a[9] + y[20] - 5000.0);
        p_x = max(0.0, y[16] + p_rem * y[17]) - (a[9] + y[20] - 5000.0);
        p_m = max(p_m, p_x);
        p_x = y[18] - (a[9] + p_gen_h - 5000.0);
        y[19] = max(p_m, p_x);
        y[8] = (y[19] > 0.0) ? 1.0 : 0.0;
    }
}
y[0] = ((y[7] >= 0.5) || (y[8] >= 0.5)) ? 1.0 : 0.0;
y[1] = a[0] + a[1];
y[2] = min(fabs(a[2]), 160.0 * max(0.0, a[3]));
y[3] = 0.0;
y[4] = realTime;
y[5] = realTime / 0.002;
y[6] = a[4];
y[9] = -1.0;
y[10] = 0.0;
y[11] = a[8];
y[12] = a[5];
y[13] = a[6];
y[14] = a[7];
y[15] = p_dem;
