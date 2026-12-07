#include <math.h>
#define min(a,b) fmin(a,b)
#define max(a,b) fmax(a,b)
void step(double realTime,double a[9],double y[15]){
/* Original S1: SOC6/8 OR current prelimit net wheel request>35kW.
   Power release: below30kW continuously1s. FMU retains10sON/5sOFF.
   Forward no-slip M0: ratio7.05,radius0.323m,zero gear inertias/loss.
   Net wheel request subtracts CURRENT rotor/front-wheel kinetic power.
   It uses current load, speed and actual acceleration, not future data. */
double s1_omega = fabs(a[7]);
double s1_torque = max(0.0, a[5]) * 0.01 * fabs(a[6]);
double s1_wheel = max(0.0, s1_torque * s1_omega
    - 0.11216699300839997 * s1_omega * a[8] * 7.05 / 0.323);
if (realTime <= 0.0)
{
    y[7] = 0.0;
    y[8] = 0.0;
    y[9] = -1.0;
}
else
{
    if (a[4] <= 6.0) y[7] = 1.0;
    else if (a[4] >= 8.0) y[7] = 0.0;
    if (s1_wheel > 35000.0)
    {
        y[8] = 1.0;
        y[9] = -1.0;
    }
    else if ((s1_wheel < 30000.0) && (y[8] >= 0.5))
    {
        if (y[9] < 0.0) y[9] = realTime;
        if (realTime - y[9] + 0.000000001 >= 1.0) y[8] = 0.0;
    }
    else y[9] = -1.0;
}
y[0] = ((y[7] >= 0.5) || (y[8] >= 0.5)) ? 1.0 : 0.0;
y[1] = a[0] + a[1];
y[2] = min(fabs(a[2]), 160.0 * max(0.0, a[3]));
y[3] = 0.0;
y[4] = realTime;
y[5] = realTime / 0.002;
y[6] = a[4];
y[10] = s1_wheel;
y[11] = a[8];
y[12] = a[5];
y[13] = a[6];
y[14] = a[7];
}
