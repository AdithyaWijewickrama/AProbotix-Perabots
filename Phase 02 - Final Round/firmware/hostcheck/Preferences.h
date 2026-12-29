#pragma once
#include <stddef.h>
#ifdef GUARDIAN_OFFLINE_TEST
#include <map>
#include <string>
#include <vector>
#endif
struct Preferences { bool begin(const char *, bool = false) { return true; } void end() {}
  int getInt(const char *, int d = 0) { return d; } void putInt(const char *, int) {}
#ifdef GUARDIAN_OFFLINE_TEST
  std::map<std::string, std::vector<uint8_t>> bytes;
  size_t getBytes(const char *key, void *out, size_t n) {
    auto item = bytes.find(key);
    if (item == bytes.end() || item->second.size() != n) return 0;
    memcpy(out, item->second.data(), n);
    return n;
  }
  size_t putBytes(const char *key, const void *src, size_t n) {
    const auto *data = static_cast<const uint8_t *>(src);
    bytes[key] = {data, data + n};
    return n;
  }
#else
  size_t getBytes(const char *, void *, size_t) { return 0; }
  size_t putBytes(const char *, const void *, size_t n) { return n; }
#endif
  float getFloat(const char *, float d = 0) { return d; } size_t putFloat(const char *, float) { return 4; } };
