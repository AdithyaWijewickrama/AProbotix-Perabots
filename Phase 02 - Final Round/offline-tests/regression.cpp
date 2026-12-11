#include <cassert>
#include <deque>
#include <fstream>
#include <sstream>
#include <string>
// These recorded fixtures include direct TCS samples from the legacy maze mode.
#ifndef MAZE_TCS_ON_DEMAND
#define MAZE_CAMERA_ONLY 0
#endif
#include "esp32s3_brain.ino"

uint32_t hostMillis = 0;
static std::deque<uint8_t> incoming;
static bool simulateTravel = false;
static float simYaw, simLeft, simRight;
int hostSerialAvailable() { return incoming.size(); }
int hostSerialRead() { int b = incoming.front(); incoming.pop_front(); return b; }
size_t hostSerialWrite(const uint8_t *frame, size_t length) {
  if (frame[2] != PKT_COMMAND) return length;
  Telemetry sim{};
  sim.ms = hostMillis += 20;
  sim.yaw = yaw - yawOff;
  if (simulateTravel) {
    Command drive;
    memcpy(&drive, frame + 4, sizeof(drive));
    const float distancePerTick = 2 * PI_F * R_WHEEL / ENC_CPR;
    simLeft += drive.vL * 0.001f * STEP_S / distancePerTick;
    simRight += drive.vR * 0.001f * STEP_S / distancePerTick;
    sim.gz = (drive.vR - drive.vL) * 0.001f / (2 * HALF_TRACK);
    simYaw += sim.gz * STEP_S;
    sim.yaw = simYaw;
    sim.encL = lroundf(simLeft);
    sim.encR = lroundf(simRight);
  }
  sim.us[0] = sim.us[1] = 2500;
  for (int i = 0; i < 8; ++i) sim.tof[i] = 1200;
  auto *bytes = reinterpret_cast<const uint8_t *>(&sim);
  uint8_t sum = PKT_TELEMETRY + sizeof(sim);
  incoming.insert(incoming.end(), {0xa5, 0x5a, PKT_TELEMETRY, sizeof(sim)});
  for (size_t i = 0; i < sizeof(sim); i++) { sum += bytes[i]; incoming.push_back(bytes[i]); }
  incoming.push_back(sum);
  return length;
}
void loadMap(const char *filename) {
  mazeInit();
  std::ifstream log(filename);
  assert(log);
  int rows = 0;
  for (std::string line; std::getline(log, line);) {
    size_t offset = line.find("] r");
    if (offset == std::string::npos) continue;
    int r = line[offset + 3] - '1';
    if (r < 0 || r >= ROWS) continue;
    std::istringstream values(line.substr(offset + 5));
    for (int c = 0; c < COLS; ++c) {
      std::string cell;
      values >> cell;
      assert(cell.size() == 5);
      if (cell[0] == 'B' || cell[0] == 'G') {
        for (int n = 0; n < 3; ++n) recordTile(c, r, cell[0] == 'B' ? BLUE : GREEN, true);
      }
      for (int h = 0; h < 4; ++h) {
        char edgeSymbol = cell[h + 1];
        if (edgeSymbol == 'o') edgeRef(c, r, h)[0] = 5;
        if (edgeSymbol == '#') edgeRef(c, r, h)[1] = 5;
      }
    }
    ++rows;
  }
  assert(rows == ROWS);
}
int main() {
#if MAZE_TCS_ON_DEMAND
  mazeInit();
  centre(1, 0, px, py);
  yaw = 0;
  mazeVisited[1][0] = true;
  edgeRef(0, 0, 1)[0] = 5;
  whiteF[0] = whiteF[1] = whiteF[2] = 100;
  tele.tcsFloor[0] = 10; tele.tcsFloor[1] = 15; tele.tcsFloor[2] = 65;
  tele.flags = FLAG_TCS_NEW;
  look();
  assert(!(out.out & OUT_TCS_FLOOR) && seen[1][0] == JUNK);
  assert(requestMazeFloorSample(0, 0, 1) && exploreGoal(1, 0, 1));
  look();
  assert((out.out & OUT_TCS_FLOOR) && !evidence[1][0].floorConfirmed);
  tSim += 0.2f;
  for (int i = 0; i < 3; ++i) look();
  look();
  assert(!(out.out & OUT_TCS_FLOOR) && tileCounts(1, 0) && seen[1][0] == BLUE);
  assert(!needed(1, 0));
  mazeVisited[2][0] = true;
  edgeRef(1, 0, 1)[0] = 5;
  for (int i = 0; i < 4; ++i) recordTile(2, 0, GREEN, false);
  assert(!requestMazeFloorSample(1, 0, 1) && tileCounts(2, 0));
  puts("PASS camera-first maze and on-demand TCS settling, confirmation and shutoff");
  return 0;
#endif
  auto startRange = [](int sensor, float heading, float x, float y) {
    const auto &s = SENS[sensor];
    float c = cosf(heading), sn = sinf(heading);
    return s1WallDist(x + c * s.x - sn * s.y, y + sn * s.x + c * s.y, heading + s.a);
  };
  for (float degrees : {-10.7f, 0.0f, 12.0f}) {
    const float theta = degrees * PI_F / 180.0f;
    const float heading = HP_F + theta;
    const float fr = startRange(TOF_RF, heading, START_X, START_Y);
    const float rr = startRange(TOF_RR, heading, START_X, START_Y);
    const float rear = startRange(TOF_BACK, heading, START_X, START_Y);
    float measured = 0;
    assert(s1StartYaw(fr, rr, rear, measured) && fabsf(measured - theta) < 1e-4f);
    assert(!s1StartYaw(fr, rr, rear + 0.10f, measured));
    assert(!s1StartYaw(fr, rr, 1.20f, measured));
  }
  puts("PASS Section 1 start heading with corroborated corner ranges");

  px = S1_GX; py = S1_GY; yaw = HP_F;
  assert(s1AtApproach());
  px += 0.035f;
  assert(!s1AtApproach());
  const float chamber = CELL - 0.012f;
  D[TOF_LF] = chamber * 0.5f - SENS[TOF_LF].y + 0.014f;
  D[TOF_RF] = chamber * 0.5f + SENS[TOF_RF].y - 0.014f;
  float openingOffset = 0;
  assert(s1OpeningOffset(openingOffset) && fabsf(openingOffset - 0.014f) < 1e-4f);
  yaw = PI_F;
  assert(!s1OpeningOffset(openingOffset));
  yaw = HP_F;
  D[TOF_RF] = rngMax(TOF_RF);
  assert(!s1OpeningOffset(openingOffset));
  puts("PASS Section 1 opening width, lateral offset, and +Y heading evidence");

  mazeInit();
  for (int i = 0; i < 4; ++i) recordTile(0, 1, FLOOR, false);
  assert(seen[0][1] < 0 && needed(0, 1));
  for (int i = 0; i < 4; ++i) recordTile(0, 1, GREEN, false);
  assert(seen[0][1] == GREEN && !tileCounts(0, 1));
  for (int i = 0; i < 3; ++i) recordTile(0, 1, BLUE, true);
  for (int i = 0; i < 8; ++i) recordTile(0, 1, GREEN, false);
  assert(seen[0][1] == BLUE && tileCounts(0, 1));
  puts("PASS camera ambiguity and floor sensor priority");

  mazeInit();
  cameraExploration = true;
  edgeRef(0, 0, 0)[0] = 5;
  assert(exploreGoal(0, 0, 0));
  requestFloorVisit(0, 0, 0);
  assert(seen[0][1] < 0 && exploreGoal(0, 1, 0));
  tSim = 2;
  look();
  assert(!cameraExploration && exploreGoal(0, 1, 0));
  puts("PASS missing and inconclusive camera fallback");

  mazeInit();
  px = 0.22f; py = 1.455f; yaw = 0;
  Telemetry sample{};
  sample.us[0] = 2500;
  sample.us[1] = RANGE_TAG | 1;
  sample.tof[0] = 1200;
  updateRanges(sample);
  mazeRay(TOF_FRONT, false);
  assert(edge(0, 0, 1) == UNK);
  sample.us[1] = RANGE_TAG;
  sample.tof[0] = 430;
  updateRanges(sample);
  mazeRay(TOF_FRONT, false);
  assert(edge(0, 0, 1) == UNK);
  sample.us[1] |= 1;
  for (int n = 0; n < 3; ++n) { updateRanges(sample); mazeRay(TOF_FRONT, false); }
  assert(sureOpen(0, 0, 1));
  puts("PASS invalid ranges and conversion freshness");

  // The sensor pipeline can call mazeSense more than once per telemetry packet.
  mazeInit();
  px = 0.22f; py = 1.455f; yaw = 0;
  tele = sample;
  tele.ms = 20;
  tele.flags = FLAG_TCS_NEW;
  updateRanges(tele);
  mazeSense();
  const int openBefore = edgeRef(0, 0, 1)[0];
  mazeSense();
  assert(openBefore > 0 && edgeRef(0, 0, 1)[0] == openBefore);
  assert(floorColour() == JUNK);
  tele.tcsFloor[0] = 170; tele.tcsFloor[1] = 25; tele.tcsFloor[2] = 20;
  assert(floorColour() == FLOOR);
  puts("PASS per-packet maze evidence and missing/red floor handling");

  mazeInit();
  for (int c = 0; c < COLS; ++c) for (int r = 0; r < ROWS; ++r) {
    evidence[c][r].floorConfirmed = c != 1 || r != 0;
    for (int h = 0; h < 4; ++h) edgeRef(c, r, h)[1] = 5;
  }
  // Make a two-cell pocket. The reachable side has to scan before leaving the maze.
  edgeRef(1, 0, 1)[0] = 8;
  edgeRef(1, 0, 1)[1] = 0;
  assert(nextPlan(0, 0, 1) && rechecking && pathN == 1);
  assert(!confirmOpening(0, 0, 1, 3, 1));
  assert(edge(0, 0, 1) == WALL);
  stalledEdges[0][0] = 1u << 1;
  stalledEdges[1][0] = 1u << 3;
  assert(confirmOpening(0, 0, 1, 3, 0));
  assert(edge(0, 0, 1) == OPEN && stalledEdges[0][0] == 0 && stalledEdges[1][0] == 0);
  puts("PASS stranded floor search and conditional boundary reopening");

  int nb, ng, right, left;
  loadMap("docs/runs/2026-12-10_v46x11_full_run11.log");
  assert(mazeClues(nb, ng, right, left));
  assert(nb == 3 && ng == 2 && right == 5 && left == 4);
  assert(saveClues(nb, ng, right, left));
  loadMap("docs/runs/2026-12-10_v46x18_cam_run16.log");
  assert(!mazeClues(nb, ng, right, left));
  assert(!saveClues(nb, ng, right, left));
  assert(!saveClues(4, 2, 5, 4));
  assert(loadClues(nb, ng, right, left) && nb == 3 && ng == 2 && right == 5 && left == 4);
  exploring = false;
  assert(!plan(5, 3, 0, endGoal, true, false));
  assert(nextPlan(5, 3, 0) && rechecking);
  assert(!confirmOpening(5, 0, 1, 6, 1));
  assert(edge(5, 0, 1) == WALL);
  assert(confirmOpening(5, 0, 1, 4, 0));
  assert(plan(5, 3, 0, endGoal, true, false));
  assert(!plan(-1, 0, 0, endGoal, true, false));
  puts("PASS two real map replays, bounded rescan and saved clue retention");

  gridAlloc();
  gridInit();
  static RunSnapshot snapshots[3];
  runSnapshots = snapshots;
  webRunning = true;
  px = 0.2;
  publishRunSnapshot();
  RunSnapshot &reader = takeRunSnapshot();
  std::string initial = reader.status;
  px = 1.4;
  publishRunSnapshot();
  publishRunSnapshot();
  assert(initial == reader.status);
  releaseRunSnapshot();
  assert(std::string(takeRunSnapshot().status).find("\"x\":1.4000") != std::string::npos);
  releaseRunSnapshot();
  webRunning = false;
  hostResetReason = ESP_RST_TASK_WDT;
  strcpy(rtcCrumbLog, "pre-reset maze event");
  rtcCrumbMagic = 0xC0DE4601;
  webLogLastStop();
  assert(strstr(wlog[(wlogHead - 1 + WLOG_N) % WLOG_N], "pre-reset maze event"));
  puts("PASS snapshot reader isolation and previous reset log");

  s3Init();
  {
    // Old test: clues place 5B 4B 2G; ToF finds 2 4 5 7 -> the missing GREEN is in 7, BLUE wins in 6.
    int clue[10] = {}, cam[10] = {}, occupied[10] = {2, 4, 5, 7};
    clue[5] = BLUE; clue[4] = BLUE; clue[2] = GREEN;
    BoardDecision d = decideBoard(BLUE, clue, cam, occupied, 4);
    assert(d.cell == 6 && d.nAgree == d.nBest && board[7] == GREEN);
    // Kept from chatgpt/offline-fixes: a partial camera result that contradicts a clue must not win.
    cam[4] = GREEN;
    d = decideBoard(BLUE, clue, cam, occupied, 4);
    assert(d.cell == 6 && board[4] == BLUE && board[7] == GREEN);
    cam[4] = 0;
    int line[3];
    assert(winningCell(BLUE, line) == 6);

    // Webots restart seed 0, clues 3,2,5,4 (complete): one board, cell 7, no look needed.
    // The camera there read 3:B 4:B 9:B; it must not change the clue piece in 4 (was "Board unresolved").
    int full[10] = {};
    full[3] = BLUE; full[2] = GREEN; full[5] = BLUE; full[4] = GREEN;
    d = decideBoard(BLUE, full, cam, occupied, 0);
    assert(d.missing == 0 && d.nCand == 1 && d.cell == 7);
    int camWebots[10] = {}; camWebots[3] = BLUE; camWebots[4] = BLUE; camWebots[9] = BLUE;
    int occWebots[10] = {2, 3, 4, 5};
    d = decideBoard(BLUE, full, camWebots, occWebots, 4);
    assert(d.cell == 7 && board[4] == GREEN && !d.camUsed);

    // Webots full run seed 0, clues 3,2,3,3: clues place 3B 2G only. Real board 3B 5B 2G 4G, winning cell 7.
    int part[10] = {}; part[3] = BLUE; part[2] = GREEN;
    // the same camera reading contradicts the ToF (piece in empty 9) -> ignored; 7 and 8 tie, the row win (7-5-3) is taken
    d = decideBoard(BLUE, part, camWebots, occWebots, 4);
    assert(!d.camUsed && d.nBest == 2 && d.cell == 7 && board[5] == BLUE && board[4] == GREEN);
    assert(!cameraDecides(part, camWebots, d));
    // a correct camera alone (both missing pieces, right colours) decides without the ToF inspection
    int camGood[10] = {}; camGood[5] = BLUE; camGood[4] = GREEN; camGood[3] = BLUE;
    d = decideBoard(BLUE, part, camGood, occWebots, 0);
    assert(d.cell == 7 && cameraDecides(part, camGood, d));
    // a camera that saw only one of the two missing pieces is not enough on its own
    int camHalf[10] = {}; camHalf[5] = BLUE;
    d = decideBoard(BLUE, part, camHalf, occWebots, 0);
    assert(!cameraDecides(part, camHalf, d));
    // a camera colour that contradicts a clue piece is ignored
    int camBad[10] = {}; camBad[2] = BLUE; camBad[4] = BLUE; camBad[5] = GREEN;
    d = decideBoard(BLUE, part, camBad, occWebots, 4);
    assert(!d.camUsed && d.cell == 7);
    // the ToF missed pieces (run 10 found 0): the exact rule is skipped and the camera still decides
    d = decideBoard(BLUE, part, camGood, occWebots, 0);
    assert(d.cell == 7 && board[5] == BLUE);
    // ToF with 4 cells that cannot fit the clues (clue cell 2 empty) is dropped, not trusted
    int occWrong[10] = {3, 4, 5, 9};
    d = decideBoard(BLUE, part, camGood, occWrong, 4);
    assert(!d.tofUsed && d.cell == 7);
    // every legal board (2 BLUE + 2 GREEN), both sides: complete clues, or 2 clue pieces + correct camera,
    // or 2 clue pieces + exact ToF only, always give a move that wins on the real board when one exists
    int boards = 0, guesses = 0;
    for (int b1 = 1; b1 <= 9; b1++) for (int b2 = b1 + 1; b2 <= 9; b2++)
      for (int g1 = 1; g1 <= 9; g1++) for (int g2 = g1 + 1; g2 <= 9; g2++) {
        if (g1 == b1 || g1 == b2 || g2 == b1 || g2 == b2) continue;
        int real[10] = {}; real[b1] = real[b2] = BLUE; real[g1] = real[g2] = GREEN;
        int occ[4] = {b1, b2, g1, g2};
        for (int clan = BLUE; clan == BLUE || clan == GREEN; clan = clan == BLUE ? GREEN : 99) {
          int realWins = winMask(real, clan);
          if (!realWins) continue;
          boards++;
          d = decideBoard(clan, real, cam, occ, 0);
          assert(realWins & (1 << d.cell));
          int clue2[10] = {}, camR[10] = {}; clue2[b1] = BLUE; clue2[g1] = GREEN; camR[b2] = BLUE; camR[g2] = GREEN;
          d = decideBoard(clan, clue2, camR, occ, 0);
          assert(cameraDecides(clue2, camR, d) && (realWins & (1 << d.cell)));
          d = decideBoard(clan, clue2, cam, occ, 4);
          assert(d.tofUsed && d.cell);
          if (!(realWins & (1 << d.cell))) guesses++;
        }
      }
    printf("  board sweep: %d boards with a winning move; ToF-only (no colour for 2 pieces) guessed wrong on %d\n", boards, guesses);
    // placement turn: the robot does not turn (mock without travel), so turnTo times out.
    // 1 deg from the target is accepted for the Section 3 pocket moves, 5 deg is not.
    px = 1.9f; py = 3.05f; yawOff = 0; firstStep = true;
    yaw = 0.0175f;
    assert(turnS3(0.0f, 0.008f));
    yaw = 0.0873f; firstStep = true;
    assert(!turnS3(0.0f, 0.008f));
    puts("PASS Section 3 board decision (clues first, camera only fills, Webots seed 0 cases)");
  }
  assert(!placePiece(0) && !placePiece(5));
  senseHook = mazeSense;
  assert(!saveClues(0, 0, 0, 0));
  prefs.bytes.clear();
  runPhase3(true);
  assert(senseHook == nullptr && !lineFollowS3);
  px = 1; py = 1.15; yaw = yawOff = 0;
  firstStep = true;
  assert(!driveLine(1.2f, 1.15f, 0.1f, false, false));
  assert(fabsf(lastL) <= 0.002f && fabsf(lastR) <= 0.002f);
  puts("PASS board evidence, winning placement and blocked movement timeout");

  assert(saveClues(3, 2, 5, 4));
  simulateTravel = true;
  for (int trial = 0; trial < 3; ++trial) {
    centre(END_C, END_R, px, py);
    yaw = HP_F;
    yawOff = HP_F;
    simYaw = simLeft = simRight = 0;
    firstStep = true;
    runPhase3(true);
    assert(hypotf(px - END_PT.x, py - END_PT.y) < 0.05f);
    assert(!lineFollowS3 && !carrying);
  }
  puts("PASS three complete Section 3 runs with mocked odometry and saved clues");
}
