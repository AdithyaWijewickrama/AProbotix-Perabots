#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p offline-build
export TMPDIR="$PWD/offline-build"
export TMP="$(cygpath -w "$TMPDIR" 2>/dev/null || echo "$TMPDIR")"
export TEMP="$TMP"
firmware/hostcheck/check.sh
g++ -std=gnu++17 -O2 -DGUARDIAN_OFFLINE_TEST -DWEB_DEBUG \
    -Ifirmware/hostcheck -Ifirmware/esp32s3_brain \
    offline-tests/regression.cpp firmware/hostcheck/stubs.cpp -static -o offline-build/regression.exe
./offline-build/regression.exe
g++ -std=gnu++17 -O2 -DGUARDIAN_OFFLINE_TEST -DWEB_DEBUG -DMAZE_TCS_ON_DEMAND=1 \
    -Ifirmware/hostcheck -Ifirmware/esp32s3_brain \
    offline-tests/regression.cpp firmware/hostcheck/stubs.cpp -static -o offline-build/maze-fallback-check.exe
./offline-build/maze-fallback-check.exe
g++ -std=gnu++17 -O2 -DGUARDIAN_OFFLINE_TEST -DWEB_DEBUG -DCAM_TILES=0 -DMAZE_CAMERA_ONLY=0 \
    -Ifirmware/hostcheck -Ifirmware/esp32s3_brain \
    offline-tests/line_follow.cpp firmware/hostcheck/stubs.cpp -static -o offline-build/line-follow.exe
./offline-build/line-follow.exe
g++ -std=gnu++17 -O2 -DGUARDIAN_OFFLINE_TEST -DWEB_DEBUG -DCAM_TILES=0 -DMAZE_CAMERA_ONLY=0 -DS1_STUCK_CHECK=0 -DMAZE_UNREAD_RESCAN=0 \
    -Ifirmware/hostcheck -Ifirmware/esp32s3_brain \
    offline-tests/maze_walls.cpp firmware/hostcheck/stubs.cpp -static -o offline-build/maze-walls.exe
./offline-build/maze-walls.exe
