#include "Vtouch_apb.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ngspice/sharedspice.h>
static Vtouch_apb dut;
static int drives = 31, old = 31, cycle = 0, step = 0, ctrl = 37, score = -1,
           status = 0, flips = 0, prev = 0;
static double edge = -1, next_t = 20e-9, power = 0, last_t = 0, last_p = 0,
              rail = 1.2;
static bool bad = false;
static int message(char *msg, int, void *) {
  fprintf(stderr, "%s\n", msg);
  if (strcasestr(msg, "error:") || strcasestr(msg, "aborted"))
    bad = true;
  return 0;
}
static int stop(int, bool, bool, int, void *) {
  bad = true;
  return 0;
}
static int voltage(double *result, double t, char *name, int, void *) {
  int bit = !strcasecmp(name, "vsleep") ? 4
            : !strcasecmp(name, "vrst") ? 3
            : !strcasecmp(name, "v4")   ? 2
            : !strcasecmp(name, "v2")   ? 1
            : !strcasecmp(name, "v1")   ? 0
                                        : -1;
  if (bit < 0) {
    bad = true;
    return 1;
  }
  double x = std::clamp((t - edge) / 2e-9, 0., 1.);
  *result = rail * ((1 - x) * ((old >> bit) & 1) + x * ((drives >> bit) & 1));
  return 0;
}
static int sync_time(double t, double *dt, double, int, int, int, void *) {
  if (next_t - t > 1e-16)
    *dt = std::min(*dt, next_t - t);
  if (edge >= 0 && t - edge < 2.1e-9)
    *dt = std::min(*dt, 0.25e-9);
  return 0;
}
static int sample(pvecvaluesall vec, int, int, void *) {
  double t = -1, y = -1, pad = -1, v = 0, i = 0;
  for (int j = 0; j < vec->veccount; j++) {
    auto a = vec->vecsa[j];
    auto n = a->name;
    if (a->is_scale)
      t = a->creal;
    else if (!strcmp(n, "out"))
      y = a->creal;
    else if (!strcmp(n, "pad"))
      pad = a->creal;
    else if (!strcmp(n, "vdd"))
      v = a->creal;
    else if (!strcmp(n, "vdd#branch"))
      i = a->creal;
  }
  if (t < 0 || y == -1 || pad == -1) {
    bad = true;
    return 0;
  }
  double p = -v * i;
  power += (t - last_t) * (p + last_p) * 0.5e12;
  last_p = p;
  last_t = t;
  if (t < next_t - 1e-16)
    return 0;
  if (fabs(t - next_t) > 1e-15) {
    if (!bad)
      fprintf(stderr, "missed edge %.12g %.12g\n", t, next_t);
    bad = true;
  }
  next_t = 20e-9 * (++cycle + 1);
  dut.reset_n = cycle >= 5;
  dut.cmp_async = y > rail / 2;
  if (dut.cmp_async && !prev)
    flips++;
  prev = dut.cmp_async;
  dut.psel = cycle == 49 || cycle == 50 || step == 1 || step == 2 ||
             step == 3 || step == 4;
  dut.penable = cycle == 50 || step == 2 || step == 4;
  dut.pwrite = cycle == 49 || cycle == 50;
  dut.paddr = step <= 0 ? 0 : step < 3 ? 4 : 12;
  dut.pwdata = ctrl;
  dut.clk = 0;
  dut.eval();
  if (dut.pslverr)
    bad = true;
  if (step == 2)
    status = dut.prdata;
  if (step == 4)
    score = dut.prdata;
  dut.clk = 1;
  dut.eval();
  if (step > 0 && step < 5)
    step++;
  else if (!step && dut.irq)
    step = 1;
  int pins = (dut.sleep << 4) | (dut.discharge << 3) | dut.en_n;
  if (pins != drives) {
    edge = t;
    old = drives;
    drives = pins;
  }
  if (dut.discharge && dut.en_n != 7)
    bad = true;
  printf("%d,%.9f,%.8g,%.8g,%d,%d,%d,%.8g\n", cycle, t * 1e6, pad, y, drives,
         dut.cmp_async, dut.irq, power);
  return 0;
}
int main(int argc, char **argv) {
  if (argc != 3)
    return 2;
  ctrl = atoi(argv[1]);
  rail = atof(argv[2]);
  ngSpice_Init(
      message, nullptr, stop, sample,
      [](pvecinfoall, int, void *) { return 0; }, nullptr, nullptr);
  int id = 1;
  ngSpice_Init_Sync(voltage, nullptr, sync_time, &id, nullptr);
  char opt[] = "set ngbehavior=hsa", source[] = "source test.cir",
       run[] = "run";
  puts("cycle,time_us,pad,cmp_V,pins,cmp_bit,irq,energy_pJ");
  if (ngSpice_Command(opt) || ngSpice_Command(source) || ngSpice_Command(run))
    bad = true;
  fprintf(
      stderr,
      "FINAL cycles=%d status=%d score_q8=%d rises=%d energy_pJ=%.6f bad=%d\n",
      cycle, status, score, flips, power, bad);
  dut.final();
  return bad || score < 0 || !(status & 1) || power <= 0 ? 1 : 0;
}
