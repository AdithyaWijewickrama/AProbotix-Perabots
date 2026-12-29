#!/bin/sh
# Build the ESP32-S3 brain (esp32s3_brain) as a PC program for software-in-the-loop tests in Webots
# (simulation/controllers/mega_sil plays the Arduino Mega). Webots runs at 16 ms steps.
# Linux: system g++ -> brain_sil. Windows (Git Bash): Webots' own MinGW g++ -> brain_sil.exe (static, no DLLs needed).
# Extra flags pass through, e.g.  sh build_sil.sh -DSIL_ASBUILT
cd "$(dirname "$0")"
OUT=${SIL_OUT:-brain_sil}
CXX=g++
case "$(uname -s)" in
  MINGW*|MSYS*|CYGWIN*)
    WEBOTS="$(cygpath -u "${WEBOTS_HOME:-C:/Program Files/Webots}")"
    PATH="$WEBOTS/msys64/mingw64/bin:$WEBOTS/msys64/mingw64/bin/cpp:$PATH"; export PATH
    OUT=$OUT.exe; EXTRA=-static ;;
esac
$CXX -O2 -std=gnu++17 -Wall -Wno-unused-parameter -Wno-unused-variable -DSIL -DSTEP_S=0.016f -DTCS_WHITE_DEFAULT=255.0f "$@" \
  -I. -I../esp32s3_brain -include Arduino.h -x c++ ../esp32s3_brain/esp32s3_brain.ino -x c++ main.cpp $EXTRA -o $OUT \
  && echo "built firmware/sil/$OUT"
