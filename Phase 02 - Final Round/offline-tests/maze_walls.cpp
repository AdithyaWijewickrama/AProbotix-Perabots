// Section 2 wall mapping in a simulated copy of the team's practice maze (30 Dec 2026). The real maze code (runMaze)
// drives a virtual robot; the range sensors are ray-cast against the walls of the 30 Dec map with the corrections the
// team / the run confirmed: c6 r3 - c7 r3 is a wall, and so are the edges the robot was stopped at ('!').
// Expected on this maze (team, 30 Dec): right 5, left 4, 17 steps. Assumed, not measured: how much the sensors read long.
#include <cassert>
#include <deque>
#include <fstream>
#include <random>
#include <sstream>
#include <string>
#include "esp32s3_brain.ino"
uint32_t hostMillis = 0;
static std::deque<uint8_t> incoming;
static double tx, ty, th, wl, wr, encL_, encR_, longK, longMm, noiseMm;
static bool wallAt[COLS][ROWS][4], allLong;
static int crossed;
static std::mt19937 rng;
int hostSerialAvailable() { return incoming.size(); }
int hostSerialRead() { int b = incoming.front(); incoming.pop_front(); return b; }
static double cast(double x, double y, double a) {        // distance to the first wall face, 12 mm thick walls
  const double ux = cos(a), uy = sin(a);
  for (double d = 0; d < 2.5; d += 0.002) {
    const double X = (x + d * ux - MX0) / CELL, Y = (y + d * uy - MY0) / CELL, e = 0.006 / CELL;
    const int c = floor(X), r = floor(Y);
    if (!inGrid(c, r)) return d;
    const double fx = X - c, fy = Y - r;
    if ((wallAt[c][r][0] && fy > 1 - e) || (wallAt[c][r][2] && fy < e) || (wallAt[c][r][1] && fx > 1 - e) || (wallAt[c][r][3] && fx < e)) return d;
  }
  return 2.5;
}
size_t hostSerialWrite(const uint8_t *f, size_t n) {
  if (f[2] != PKT_COMMAND) return n;
  Command d; memcpy(&d, f + 4, sizeof(d));
  Telemetry s{}; s.ms = hostMillis += 20;
  const double k = STEP_S / (0.12 + STEP_S);
  wl += (d.vL * 0.001 - wl) * k; wr += (d.vR * 0.001 - wr) * k;
  const double w = (wr - wl) / (2 * HALF_TRACK), v = (wl + wr) / 2;
  int c0, r0, c1, r1; cellOf(tx, ty, c0, r0);
  th += w * STEP_S; tx += v * cos(th) * STEP_S; ty += v * sin(th) * STEP_S;
  cellOf(tx, ty, c1, r1);
  for (int h = 0; h < 4; h++) if (inGrid(c0, r0) && c1 == c0 + DC[h] && r1 == r0 + DR[h] && wallAt[c0][r0][h]) crossed++;
  const double tick = 2 * PI_F * R_WHEEL / ENC_CPR;
  encL_ += wl * STEP_S / tick; encR_ += wr * STEP_S / tick;
  s.encL = lround(encL_); s.encR = lround(encR_); s.gz = w; s.yaw = wrapA(th - HP_F);
  std::normal_distribution<double> g(0, noiseMm);
  s.us[1] = 2500; s.us[0] = 2500;
  static int turn = 0; turn++;
  const bool tof = turn % 2 == 0, us = turn % 3 == 0;      // new conversions, not every 20 ms packet
  uint16_t tag = RANGE_TAG;
  for (int i = 0; i < N_SENS; i++) {
    if (i == US_BACK) continue;
    double m = cast(tx + cos(th) * SENS[i].x - sin(th) * SENS[i].y, ty + sin(th) * SENS[i].x + cos(th) * SENS[i].y, th + SENS[i].a);
    if (i == US_FRONT) { s.us[0] = m >= 2.5 ? 2500 : m * 1000; if (us) tag |= RANGE_SONAR; continue; }
    double mm = m * 1000 * (1 + longK) + longMm + g(rng) - TOF_OFF_MM[i - TOF_FRONT];
    s.tof[i - TOF_FRONT] = mm >= 1200 ? 1200 : fmax(20, mm);
    if (tof) tag |= 1u << (i - TOF_FRONT);
  }
  s.us[1] = tag;
  s.flags = FLAG_TCS_NEW; s.tcsFloor[0] = 170; s.tcsFloor[1] = 25; s.tcsFloor[2] = 20;
  const uint8_t *b = (const uint8_t *)&s; uint8_t sum = PKT_TELEMETRY + sizeof(s);
  incoming.insert(incoming.end(), {0xa5, 0x5a, PKT_TELEMETRY, sizeof(s)});
  for (size_t i = 0; i < sizeof(s); i++) { sum += b[i]; incoming.push_back(b[i]); }
  incoming.push_back(sum);
  return n;
}
static void loadWalls(const char *file) {
  std::ifstream log(file); assert(log); int rows = 0;
  for (std::string line; std::getline(log, line);) {
    const size_t o = line.find("] r");
    if (o == std::string::npos || line[o + 3] < '1' || line[o + 3] > '4' || line[o + 4] != ' ') continue;
    const int r = line[o + 3] - '1'; std::istringstream v(line.substr(o + 5));
    for (int c = 0; c < COLS; c++) { std::string e; v >> e; assert(e.size() == 5); for (int h = 0; h < 4; h++) wallAt[c][r][h] |= e[h + 1] != 'o'; }
    rows++;
  }
  assert(rows == ROWS);
  wallAt[5][2][1] = true;
  for (int c = 0; c < COLS; c++) for (int r = 0; r < ROWS; r++) for (int h = 0; h < 4; h++)
    if (inGrid(c + DC[h], r + DR[h])) wallAt[c + DC[h]][r + DR[h]][(h + 2) % 4] |= wallAt[c][r][h];
}
int main(int argc, char **) {
  loadWalls("docs/runs/2026-12-30-g9r3-maze1/maze1.log");
  const double K[4][3] = {{0, 0, 4}, {0.05, 5, 6}, {0.08, 10, 8}, {0.0, 28, 8}};   // reads long: share, mm, noise mm
  int bad = 0, falseSum = 0;
  for (int k = 0; k < 4; k++) for (int seed = 1; seed <= 3; seed++) {
    rng.seed(seed); longK = K[k][0]; longMm = K[k][1]; noiseMm = K[k][2];
    mazeInit(); centre(0, 0, px, py); tx = px; ty = py; th = HP_F; yaw = yawOff = HP_F; firstStep = true;
    encL_ = encR_ = wl = wr = lastL = lastR = 0; crossed = 0; tSim = 0; incoming.clear();
    const bool ok = runMaze();
    int nb, ng, R, L, steps, falseOpen = 0, falseWall = 0; mazeClues(nb, ng, R, L, &steps);
    for (int c = 0; c < COLS; c++) for (int r = 0; r < ROWS; r++) for (int h = 0; h < 2; h++) if (inGrid(c + DC[h], r + DR[h])) {
      falseOpen += edge(c, r, h) == OPEN && wallAt[c][r][h]; falseWall += edge(c, r, h) == WALL && !wallAt[c][r][h];
    }
    const bool good = ok && R == 5 && L == 4 && steps == 17 && !crossed;
    bad += !good; falseSum += falseOpen;
    printf("RESULT long %2.0f %% + %2.0f mm noise %.0f seed %d | exit %d right %d left %d steps %d | false open %d false wall %d | %.0f s | %s\n",
           longK * 100, longMm, noiseMm, seed, ok, R, L, steps, falseOpen, falseWall, tSim, good ? "ok" : "WRONG");
  }
  printf("SUMMARY %d of 12 wrong, false openings %d\n", bad, falseSum);
  if (argc > 1) return 0;
  if (bad) { puts("FAIL maze walls"); return 1; }
  puts("PASS maze walls and route check on the simulated practice maze");
}
