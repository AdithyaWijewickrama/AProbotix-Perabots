// Section 3 line following on a simulated tape (30 Dec 2026). The real brain code drives a virtual robot whose true
// pose differs from the believed one (start offset, gyro heading error, unequal wheels, motor lag). The eight line
// sensors read the tape map (LINES) at the true pose. Assumed, not measured: 20 mm tape, 0.12 s motor lag.
#include <cassert>
#include <deque>
#include <string>
#include <vector>
#include <algorithm>
#include "esp32s3_brain.ino"
uint32_t hostMillis = 0;
static std::deque<uint8_t> incoming;
static double tx, ty, th, thLast, gyro, encL_, encR_, wl, wr, gain = 1;
static float tapeHalf = 0.010f;
static std::vector<float> off; static long seenSteps, fwdSteps;
static float releaseErr; static int clawBad, releaseGrip; static bool wasCarrying;
int hostSerialAvailable() { return incoming.size(); }
int hostSerialRead() { int b = incoming.front(); incoming.pop_front(); return b; }
static float tapeDark(float x, float y) {
  float best = 0;
  for (int i = 0; i < nLines; i++) {
    const Seg &s = LINES[i];
    const float qx = clampf(x, fminf(s.a.x, s.b.x), fmaxf(s.a.x, s.b.x)), qy = clampf(y, fminf(s.a.y, s.b.y), fmaxf(s.a.y, s.b.y));
    best = fmaxf(best, clampf((tapeHalf + 0.002f - hypotf(x - qx, y - qy)) / 0.004f, 0, 1));
  }
  return best;
}
size_t hostSerialWrite(const uint8_t *f, size_t n) {
  if (f[2] != PKT_COMMAND) return n;
  Command d; memcpy(&d, f + 4, sizeof(d));
  // claw rule (team, 9 Dec): grip 50 at most, and past 30 only with the lift at 11 or higher
  if (d.servoL > 50 || (d.servoL > 30 && d.servoR < 11)) clawBad++;
  if (wasCarrying && !carrying) releaseGrip = d.servoL;
  wasCarrying = carrying;
  Telemetry s{}; s.ms = hostMillis += 20;
  const double k = STEP_S / (0.12 + STEP_S);
  wl += (d.vL * 0.001 - wl) * k; wr += (d.vR * 0.001 - wr) * k;
  const double L = wl * gain, R = wr / gain, w = (R - L) / (2 * HALF_TRACK), v = (L + R) / 2;
  th += w * STEP_S / 2; tx += v * cos(th) * STEP_S; ty += v * sin(th) * STEP_S; th += w * STEP_S / 2;
  const double tick = 2 * PI_F * R_WHEEL / ENC_CPR;
  encL_ += wl * STEP_S / tick; encR_ += wr * STEP_S / tick;
  s.encL = lround(encL_); s.encR = lround(encR_); s.gz = w; gyro += (th - thLast) / (th > thLast ? GYRO_K_CCW : GYRO_K_CW); thLast = th; s.yaw = wrapA(gyro);  // same scale error as the real gyro
  s.us[0] = s.us[1] = 2500; for (int i = 0; i < 8; i++) s.tof[i] = 1200;
  bool sees = false;
  for (int i = 0; i < N_GS; i++) {
    const double x = tx + cos(th) * LINE_X - sin(th) * GS_Y[i], y = ty + sin(th) * LINE_X + cos(th) * GS_Y[i];
    const float dk = tapeDark(x, y); sees |= dk > 0.5f; s.line[i] = 80 + 2420 * dk;
  }
  if (lineFollowS3 && !carrying ? (wl > 0.03 && wr > 0.03) : (lineFollowS3 && wl > 0.03 && wr > 0.03)) {
    float b = 9;                                      // distance of the axle centre to the tape it drives along
    for (int i = 0; i < nLines; i++) {
      const Seg &g = LINES[i]; const bool vert = fabsf(g.a.x - g.b.x) < 1e-6f;
      if (fabs(vert ? cos(th) : sin(th)) > 0.30) continue;
      const double al = vert ? ty : tx, lo = vert ? fminf(g.a.y, g.b.y) : fminf(g.a.x, g.b.x), hi = vert ? fmaxf(g.a.y, g.b.y) : fmaxf(g.a.x, g.b.x);
      if (al > lo - 0.02 && al < hi + 0.02) b = fminf(b, fabs((vert ? tx - g.a.x : ty - g.a.y)));
    }
    if (b < 0.09f) { off.push_back(b * 1000); fwdSteps++; seenSteps += sees; }
  }
  static bool was = false;
  if (was && !carrying) releaseErr = hypotf(tx - (POS_CELL[8].x + POCKET_OFF), ty - POS_CELL[8].y) * 1000;
  was = carrying;
  const uint8_t *b = (const uint8_t *)&s; uint8_t sum = PKT_TELEMETRY + sizeof(s);
  incoming.insert(incoming.end(), {0xa5, 0x5a, PKT_TELEMETRY, sizeof(s)});
  for (size_t i = 0; i < sizeof(s); i++) { sum += b[i]; incoming.push_back(b[i]); }
  incoming.push_back(sum);
  return n;
}
int main(int argc, char **argv) {
  const bool check = argc < 2;                        // any argument = print only
  s3Init(); assert(saveClues(2, 3, 5, 4));
  bool ok = true;
  float worstMean = 0, worstEnd = 0, worstRel = 0, worstShare = 100;
  for (float half : {0.0075f, 0.010f, 0.0125f}) for (float dx : {-0.02f, 0.0f, 0.02f}) for (float dh : {-3.f, 0.f, 3.f}) for (double gn : {0.99, 1.01}) {
    tapeHalf = half; gain = gn;
    centre(END_C, END_R, px, py); yaw = yawOff = HP_F; firstStep = true; carrying = false; lineFollowS3 = false;
    tx = px + dx; ty = py; th = HP_F + dh * PI_F / 180; thLast = th; gyro = 0; encL_ = encR_ = wl = wr = 0; lastL = lastR = 0;
    off.clear(); seenSteps = fwdSteps = 0; releaseErr = -1; releaseGrip = clawBad = 0; GS_WHITE = 350; GS_BLACK = 0; const float t0 = tSim;
    runPhase3(true);
    std::sort(off.begin(), off.end()); float mean = 0; for (float v : off) mean += v; mean /= fmaxf(1, off.size());
    const float p95 = off.empty() ? -1 : off[off.size() * 95 / 100], end = hypotf(tx - END_PT.x, ty - END_PT.y) * 1000, share = lfAll ? 100.f * lfSteps / lfAll : 0;
    printf("RESULT tape %2.0f start %+3.0f mm %+2.0f deg wheels %.2f | off tape mean %4.1f p95 %4.1f mm | on tape %3.0f %% | release %4.0f mm | END %4.0f mm | grip %d claw rule broken %d | %.0f s\n",
           half * 2000, dx * 1000, dh, gn, mean, p95, share, releaseErr, end, releaseGrip, clawBad, tSim - t0);
    worstMean = fmaxf(worstMean, mean); worstEnd = fmaxf(worstEnd, end); worstRel = fmaxf(worstRel, releaseErr); worstShare = fminf(worstShare, share);
    ok = ok && releaseErr >= 0 && releaseErr < 30 && end < 50 && mean < 12 && share > 88 && releaseGrip == 50 && !clawBad;
  }
  printf("WORST mean off tape %.1f mm, on tape %.0f %%, release %.0f mm, END %.0f mm\n", worstMean, worstShare, worstRel, worstEnd);
  if (check && !ok) { puts("FAIL Section 3 line following"); return 1; }
  if (ok) puts("PASS Section 3 line following on the simulated tape");
  return 0;
}
