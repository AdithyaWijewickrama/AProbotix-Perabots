#pragma once

// These types are used in Arduino-generated function prototypes.
struct PQ { float f, d; int k; };
struct P2 { float x, y; };
struct Seg { P2 a, b; };
struct CamPose { float x, y, yaw; };

// Section 3 board decision (decideBoard): here so the .ino prototypes see the type (11 Dec 2026)
struct BoardDecision { int cell, line[3], nCand, nBest, nAgree, score, missing; bool tofUsed, camUsed; };
