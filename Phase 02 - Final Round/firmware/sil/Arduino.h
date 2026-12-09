// Software-in-the-loop Arduino layer: the ESP32-S3 brain runs as a PC program.
// Link (UART2) = stdin/stdout binary pipe to the Webots "mega_sil" controller, Serial = stderr log.
#pragma once
#include <stdint.h>
#include <stdio.h>
#include <stdarg.h>
#include <string.h>
#include <math.h>
#include <stdlib.h>
#include <unistd.h>
#ifdef _WIN32
// Windows (Webots' MinGW g++): no poll() on pipes; PeekNamedPipe says how many bytes wait.
// The camera pipe arrives as an inherited Windows HANDLE number in $SIL_CAM_FD (mega_sil.py).
// (windows.h is not included: its near / far macros break the brain code)
#include <io.h>
#include <fcntl.h>
extern "C" __declspec(dllimport) int __stdcall PeekNamedPipe(void *, void *, unsigned long, unsigned long *, unsigned long *, unsigned long *);
extern "C" __declspec(dllimport) void __stdcall Sleep(unsigned long);
inline int silPipeBytes(int fd) {
  unsigned long n = 0;
  if (!PeekNamedPipe((void *)_get_osfhandle(fd), NULL, 0, NULL, &n, NULL)) return -1;   // -1 = closed
  return (int)n;
}
inline int silCamFd(const char *s) { return _open_osfhandle((intptr_t)_strtoui64(s, NULL, 10), _O_RDONLY | _O_BINARY); }
#else
#include <poll.h>
inline int silCamFd(const char *s) { return atoi(s); }
#endif
#include <chrono>
#include <algorithm>
using std::min; using std::max;
#define SERIAL_8N1 0
inline uint32_t millis() {
  using namespace std::chrono;
  static auto t0 = steady_clock::now();
  return (uint32_t)duration_cast<milliseconds>(steady_clock::now() - t0).count();
}
inline void delay(uint32_t ms) { usleep(ms * 1000); }
void silOnLinkWrite();   // main.cpp: sends the brain's pose to mega_sil.py (a 'P' frame), every control step
struct HardwareSerial {
  int in = -1, outFd = 2;
  uint8_t buf[4096]; int n = 0, p = 0;
  // port 2 = Mega link (stdin/stdout), port 3 = camera frames (fd $SIL_CAM_FD, writes dropped), port 0 = log (stderr)
  HardwareSerial(int port = 0) { if (port == 2) { in = 0; outFd = 1; } else if (port == 3) { in = getenv("SIL_CAM_FD") ? silCamFd(getenv("SIL_CAM_FD")) : -1; outFd = -1; } }
  void begin(unsigned long) {}
  void begin(unsigned long, int, int, int) {}
  void setRxBufferSize(int) {}
  int available() {
    if (p < n) return n - p;
    if (in < 0) return 0;
#ifdef _WIN32
    int w = silPipeBytes(in);
    if (w == 0) { Sleep(0); return 0; }
    if (w < 0 && in != 0) { in = -1; return 0; }
    {                                            // bytes waiting, or the link closed (read() returns 0)
#else
    struct pollfd f = {in, POLLIN, 0};
    if (poll(&f, 1, 1) > 0) {
#endif
      n = ::read(in, buf, sizeof(buf)); p = 0; if (n <= 0) { if (in == 0) { fprintf(stderr, "link closed\n"); exit(0); } n = 0; in = -1; } }
    return n - p;
  }
  int read() { return available() ? buf[p++] : -1; }
  size_t write(const uint8_t *b, size_t k) { if (outFd < 0) return k; if (outFd == 1) silOnLinkWrite(); size_t w = ::write(outFd, b, k); return w; }
  void printf(const char *f, ...) { va_list a; va_start(a, f); vfprintf(stderr, f, a); va_end(a); fflush(stderr); }
};
extern HardwareSerial Serial;
// v4.6f start-up log (esp_system.h on the S3)
enum esp_reset_reason_t { ESP_RST_UNKNOWN, ESP_RST_POWERON, ESP_RST_EXT, ESP_RST_SW, ESP_RST_PANIC, ESP_RST_INT_WDT,
                          ESP_RST_TASK_WDT, ESP_RST_WDT, ESP_RST_DEEPSLEEP, ESP_RST_BROWNOUT };
inline esp_reset_reason_t esp_reset_reason() { return ESP_RST_POWERON; }
