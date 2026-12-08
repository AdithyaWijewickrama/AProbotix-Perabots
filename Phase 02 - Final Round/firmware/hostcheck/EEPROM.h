#pragma once
#include <stdint.h>
struct EEPROMClass { uint8_t m[4096] = {0xFF}; uint8_t read(int a) { return m[a]; } void update(int a, uint8_t v) { m[a] = v; } void write(int a, uint8_t v) { m[a] = v; } };
static EEPROMClass EEPROM;
