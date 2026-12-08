#include "Arduino.h"
#include "Wire.h"
HardwareSerial Serial, Serial2;
TwoWire Wire;
volatile uint8_t PINB, PINE, PIND, PCMSK0, PCICR, PINA, PORTA, DDRA, TCCR3B, TCCR4B;
#include "SSD1306Ascii.h"
const DevType Adafruit128x32{};
const uint8_t System5x7[1] = {0};
WiFiClass WiFi; EspClass ESP;
volatile uint8_t TCCR3A, TCCR4A; volatile uint16_t ICR3, ICR4, OCR3A, OCR4A;
volatile uint8_t TCCR5A, TCCR5B; volatile uint16_t ICR5, OCR5A, OCR5B;
