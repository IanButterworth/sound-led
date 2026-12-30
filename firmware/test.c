// Closed loop: analog front end and shared supply model driving the real level code.
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include "dsp.h"
#define OS 16
static double gauss(void) { double u = (rand()+1.0)/(RAND_MAX+2.0), v = rand()/(double)RAND_MAX; return sqrt(-2*log(u))*cos(6.2831853*v); }
typedef struct { double peak, quiet, fade; int stuck; double sag; } res_t;
// rs: supply resistance one board appears to see when all boards on the wire flash together
static res_t run(double spl, double rs, double psrr_db, double hz, double micdb) {
    config_t c = { NOMINAL_LG94, 50, 50, 200 };
    dc = (int32_t)512 << 9; energy = 0; env = 0;
    double fs = 19531.0*OS, dt = 1/fs, k = pow(10, -psrr_db/20);
    double vp = 12, vmic = 3.3, vref = 1.65, hp1 = 0, hp2 = 0, lp = 0, led = 0;
    double a = 7.94e-3*sqrt(2)*pow(10, (spl+micdb-94)/20);
    double vbus0 = 12 - 0.004*rs; vp = vbus0;
    res_t r = {0}; long N = (long)(3.0*fs); int n = 0; double p1 = 0, p2 = 0; r.fade = -1;
    for (long i = 0; i < N; i++) {
        double t = i*dt, on = (t > 1 && t < 1.5);
        vp += dt/((rs+10)*5e-6)*(vbus0 - rs*0.0065*led - vp);
        double v33 = 3.3 + k*(vp - vbus0) - 5*0.5e-3*led;   // 5 ohm regulator output, 0.5 mA LED base drive
        vmic += dt/(1000*6e-6)*(v33 - 0.12e-3*1000 - vmic);
        vref += dt/(50e3*1e-6)*(v33/2 - vref);
        double m = 3.2e-3*vmic + on*a*sin(6.2831853*hz*t);
        if (!i) p1 = m;
        hp1 += (m - p1); hp1 -= dt/(100e3*100e-9)*hp1; p1 = m;
        hp2 += (hp1 - p2); hp2 -= dt/(2000*1e-6)*hp2; p2 = hp1;
        lp += dt*6.2831853*16e3*(50*hp2 + hp1 - lp);
        if (i % OS == 0) {
            double o = vref + lp + 0.6e-3*gauss();
            if (o < .02) o = .02;
            if (o > v33-.02) o = v33-.02;
            dsp_sample((uint16_t)(o/v33*1024));
            if (++n == BLOCK) {
                n = 0; led = dsp_block(energy, &c)/65535.0; energy = 0;
                if (t < .3) led = 0;
                if (t > .6 && t < 1 && led > r.quiet) r.quiet = led;
                if (t > 1.1 && t < 1.5 && led > r.peak) r.peak = led;
                if (t > 1.5 && r.fade < 0 && led < .1*r.peak) r.fade = t - 1.5;
                if (t > 2.6 && led > .02) r.stuck = 1;
                if (12 - vp > r.sag) r.sag = 12 - vp;
            }
        }
    }
    return r;
}
int main(void) {
    puts("LED drive vs loudness, stiff supply (1 kHz):");
    for (int s = 45; s <= 105; s += 5) { res_t r = run(s, 0.5, 44, 1000, 0); printf("  %3d dB  %5.1f %%  fade %3.0f ms\n", s, 100*r.peak, 1000*r.fade); }
    puts("shared supply, all boards flashing together:");
    int bad = 0;
    for (int p = 44; p >= 24; p -= 10) for (int q = 0; q < 5; q++) {
        double rs = (double[]){10,110,250,500,800}[q]; int st = 0; double sag = 0, quiet = 0;
        for (int s = 60; s <= 100; s += 10) { res_t r = run(s, rs, p, 1000, 3); st |= r.stuck; if (r.sag > sag) sag = r.sag; if (r.quiet > quiet) quiet = r.quiet; }
        printf("  PSRR %d dB  %4.0f ohm  sag %.2f V  %s  idle %.1f %%\n", p, rs, sag, st ? "STUCK ON" : "ok", 100*quiet);
        bad |= st;
    }
    return bad;
}
