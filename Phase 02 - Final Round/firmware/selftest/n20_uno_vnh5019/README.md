# N20 tester with Arduino Uno and VNH5019

Use a classic 5 V Arduino Uno R3 (ATmega328P), one Pololu #1451 single VNH5019 carrier and one N20 at a time. Use the pin labels on the boards. An Uno R4 or a dual VNH5019 shield needs a different setup. [Uno R3 pinout](https://docs.arduino.cc/hardware/uno-rev3/) · [Pololu #1451 pinout](https://www.pololu.com/product/1451)

## Encoder test wiring

Wire with USB and motor power disconnected. Verify the N20 encoder's actual A/B, VCC and GND pinout and its allowed supply voltage from the part or seller. Wire colours vary. This wiring is for a **5 V encoder with 5 V-compatible outputs**. The Uno enables internal pull-ups to 5 V on A and B. For an encoder that cannot tolerate 5 V, use its specified supply and suitable level shifting on both signals, with a common ground.

| N20 encoder lead | Arduino Uno |
| --- | --- |
| A | D2 |
| B | D3 |
| GND | GND |
| VCC, after confirming 5 V is supported | 5V |

Leave the **two motor power leads, VNH5019 and D10 arm jumper disconnected**. Power the Uno from USB.

![Four N20 encoder connections to the Uno R3](../../../docs/images/n20_uno_encoder_wiring.png)

## Run the encoder test after the Uno is flashed

1. Mark the gearbox **output shaft** or a fitted wheel and mark a fixed reference beside it.
2. Open a serial monitor on the Uno's COM port at **115200 baud**. Set the line ending to **Newline** or **Both NL & CR**.
3. With the shaft stopped at the reference, send `Z`. Confirm the count and error fields are zero. A telemetry line starts with `T`, followed by time in microseconds, signed count, signed PWM and encoder errors.
4. Turn the output shaft slowly by hand exactly **10 full revolutions in one direction**, ending at the reference. Stop if the gearbox resists.
5. Send `N`. The tester reports signed count, errors and **CPR = |count| / 10**. A valid run gives a nonzero count and zero errors. For example, `-6130` counts gives `613.0` CPR. Either sign is valid. Repeat from zero and record both results per motor. If the test gives zero counts or any errors, check the encoder pinout, supply, common ground and both signal wires before repeating.

![How to zero, turn and read the encoder in Serial Monitor](../../../docs/images/n20_uno_encoder_serial_test.png)

The spare Uno appeared on COM9 at its first flash. Check Device Manager if you reconnect to a different port.

For the graphical test, install pyserial and run the GUI from the project root. Close the serial monitor before connecting in the GUI. Select the Uno COM port, **VNH5019 (Uno)** and a unique motor name, then click **Connect**. In **Tests**, start **1 Encoder check (by hand)**. Wait for the prompt, make the 10 turns and click **Done (10 turns made)**. Valid results go to `firmware/selftest/n20_motor_test/results/<motor>.json`.

```powershell
python -m pip install pyserial
python firmware/selftest/n20_motor_test/n20_tester_gui.py
```

## VNH5019 wiring for later powered tests

Confirm the motor's rated voltage before connecting a fused, current-limited supply. Set it within both the motor rating and the carrier's **5.5–24 V** operating range. Keep the 3S pack disconnected while the motor rating is unknown. Secure the motor with the output or wheel free to turn. Keep the four encoder connections above.

| Pololu #1451 pin | Connect to |
| --- | --- |
| VDD | Uno 5V |
| Small GND by VDD | Uno GND |
| INA | Uno D4 |
| INB | Uno D5 |
| ENA/DIAGA | Uno D7 |
| ENB/DIAGB | Uno D8 |
| PWM | Uno D9 |
| CS | Uno A0 |
| VIN (large) | Positive from the fused motor supply |
| GND (large) | Motor supply negative, common with Uno GND |
| OUTA, OUTB | One motor power lead each |
| VOUT, CS_DIS | Leave open |

Keep motor current off the Uno and solderless breadboard. Bench drive requires the Uno GUI profile, a positive PWM cap, no driver fault, and **Uno D10 jumpered to Uno GND**. Removing the jumper disables drive. The tester uses approximately 18 kHz PWM. Current telemetry is an estimate from the carrier's current sense. [Pololu wiring and specifications](https://www.pololu.com/product/1451)

## Build and upload

From the project root, compile offline with PlatformIO.

```powershell
$pio = "$env:USERPROFILE\.platformio\penv\Scripts\pio.exe"
& $pio run -d firmware/selftest/n20_uno_vnh5019 -e n20_uno_vnh5019
```

When ready to flash, disconnect the carrier and motor wiring. Use only the spare Uno on USB, check its COM port in Device Manager, close the serial monitor and tester and substitute the Uno's port for `COMx`.

```powershell
& $pio run -d firmware/selftest/n20_uno_vnh5019 -e n20_uno_vnh5019 -t upload --upload-port COMx
```
