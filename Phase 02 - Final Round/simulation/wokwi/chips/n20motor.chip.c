// One Pololu VNH5019 carrier + a 12 V N20 encoder gear motor, for Wokwi - GuardianBot v4.5
// Inputs as on the VNH5019: INA = 1, INB = 0 -> forward; INA = 0, INB = 1 -> reverse; INA = INB -> brake.
// PWM high = drive, PWM low = low-side on (the motor brakes: slow decay). The chip measures the PWM duty every
// 1 ms, runs a first-order motor model (rated no-load rpm at 12 V, slower with load) and outputs the hall encoder
// in quadrature on ENC_A / ENC_B (forward: A leads B, the way mega_body.ino counts up). CS gives 0.14 V per A
// (rough current model). Prints the wheel speed when it changes.
// The rated rpm of the team's 12 V N20s is not measured yet: set "rpm" to the N20 tester's no-load value.
#include "wokwi-api.h"
#include <stdio.h>
#include <stdlib.h>
#include <math.h>

typedef struct {
  pin_t pwm, ina, inb, cs, a, b;
  uint32_t a_vbat, a_load, a_cpr, a_rev, a_rpm;
  timer_t ctl, edge;
  uint64_t last_ns, hi, win0;
  bool lpwm, edge_on;
  double rpm, printed;
  int64_t pos;
  int id;
  uint32_t ticks;
} chip_t;

static int nchips = 0;

static void account(chip_t *c, uint64_t now) {
  if (c->lpwm) c->hi += now - c->last_ns;
  c->last_ns = now;
}
static void on_pwm(void *u, pin_t pin, uint32_t value) {
  chip_t *c = u;
  (void)pin;
  account(c, get_sim_nanos());
  c->lpwm = value;
}

static void write_enc(chip_t *c) {
  static const uint8_t A[4] = {0, 1, 1, 0}, B[4] = {0, 0, 1, 1};
  int k = (int)(c->pos & 3);
  pin_write(c->a, A[k]);
  pin_write(c->b, B[k]);
}

static double counts_per_s(chip_t *c) {
  double cps = c->rpm / 60.0 * attr_read(c->a_cpr);
  return attr_read(c->a_rev) ? -cps : cps;
}

static void on_edge(void *u) {
  chip_t *c = u;
  double cps = counts_per_s(c);
  if (fabs(cps) < 2.0) { c->edge_on = false; return; }
  c->pos += cps > 0 ? 1 : -1;
  write_enc(c);
  timer_start_ns(c->edge, (uint64_t)(1e9 / fabs(cps)), false);
}

static void on_ctl(void *u) {
  chip_t *c = u;
  uint64_t now = get_sim_nanos();
  account(c, now);
  double win = (double)(now - c->win0);
  double duty = win > 0 ? c->hi / win : c->lpwm;
  c->hi = 0;
  c->win0 = now;
  int ina = pin_read(c->ina), inb = pin_read(c->inb);
  double vbat = attr_read(c->a_vbat) / 10.0, load = attr_read(c->a_load) / 100.0;
  double rated = attr_read(c->a_rpm);
  bool brake = (ina == inb);
  double v = brake ? 0.0 : (ina ? 1.0 : -1.0) * duty * vbat;
  double target = rated * v / 12.0 * (1.0 - 0.6 * load);
  double tau = brake ? 0.010 : 0.040;                  // seconds: PWM-off brakes the motor (slow decay)
  c->rpm += (target - c->rpm) * (0.001 / tau);
  if (fabs(c->rpm) < 0.5 && fabs(target) < 0.5) c->rpm = 0;
  double amps = brake ? 0.0 : (0.04 + 0.6 * load) * duty;
  pin_dac_write(c->cs, (float)(0.14 * amps));
  if (!c->edge_on && fabs(counts_per_s(c)) >= 2.0) { c->edge_on = true; timer_start(c->edge, 50, false); }
  if (++c->ticks % 250 == 0 && fabs(c->rpm - c->printed) > 5) {
    printf("motor %d: %.0f rpm (%.2f m/s on a 43 mm wheel), duty %.2f, INA %d INB %d%s\n", c->id, c->rpm,
           c->rpm / 60.0 * 3.14159 * 0.043, duty, ina, inb, brake ? " (brake)" : "");
    c->printed = c->rpm;
  }
}

void chip_init(void) {
  chip_t *c = calloc(1, sizeof(chip_t));
  c->id = ++nchips;
  c->pwm = pin_init("PWM", INPUT_PULLDOWN); c->ina = pin_init("INA", INPUT_PULLDOWN); c->inb = pin_init("INB", INPUT_PULLDOWN);
  c->cs = pin_init("CS", ANALOG);
  c->a = pin_init("ENC_A", OUTPUT_LOW); c->b = pin_init("ENC_B", OUTPUT_LOW);
  c->a_vbat = attr_init("vbat_dV", 120); c->a_load = attr_init("load", 20);
  c->a_cpr = attr_init("cpr", 2800); c->a_rev = attr_init("reverse", 0); c->a_rpm = attr_init("rpm", 300);
  c->lpwm = pin_read(c->pwm);
  c->last_ns = c->win0 = get_sim_nanos();
  pin_watch_config_t w1 = { .user_data = c, .edge = BOTH, .pin_change = on_pwm };
  pin_watch(c->pwm, &w1);
  timer_config_t t1 = { .user_data = c, .callback = on_ctl };
  c->ctl = timer_init(&t1);
  timer_config_t t2 = { .user_data = c, .callback = on_edge };
  c->edge = timer_init(&t2);
  timer_start(c->ctl, 1000, true);
}
