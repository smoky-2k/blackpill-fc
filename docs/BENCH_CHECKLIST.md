# FCF411QUAD bench checklist (INAV 7.1.2)

Firmware: [`FCF411QUAD_INAV_7.1.2_QMC5883P.hex`](../firmware/FCF411QUAD_INAV_7.1.2_QMC5883P.hex) (check its SHA-256 against `FCF411QUAD_INAV_7.1.2_QMC5883P.hex.sha256`).
Everything in the test report was **compiled or simulated**. This build has not run on real hardware yet. That is what this checklist is for.

**Props stay OFF until step 11.** Tick each box only when you see the expected value yourself.

---

## Stop first: weight vs thrust (blocks flight)

Typical 1000 KV 2212 motors with 10x4.5 props on 3S give about 800-885 g of thrust each, so 3.2-3.5 kg in total.
At the planned 3 kg take-off weight, thrust-to-weight is only about 1.1-1.2. **No firmware or tuning can make that stable.**

| Check | Expected | Measured | Pass |
|---|---|---|---|
| Weigh the complete drone **with battery** | write it down | ______ g | ☐ |
| Total maximum thrust (motor datasheet or thrust stand, all 4 motors) | at least **2 x** the weight above | ______ g | ☐ |

**Do not fit props unless total maximum thrust ≥ 2 x measured weight.** With these motors that means about **1.6 kg or less**, battery included.
You can do steps 1-10 now. Step 11 stays blocked until this box is ticked.
Datasheet thrust is measured at full throttle. INAV limits armed output to `max_throttle` = 1850 µs by default (`settings.yaml:748-751`), about 85 % of the calibrated ESC range, so the thrust you actually get is lower. Use a thrust stand at the `max_throttle` you will fly, or keep a larger margin.

---

## 1. Wiring and power (battery and USB disconnected unless stated)

| # | Check | Expected | Pass |
|---|---|---|---|
| 1.1 | Continuity: every wire in the pin table goes to the right Black Pill pin | M1 PB0, M2 PB1, M3 PB6, M4 PB7, iBUS PA3, GPS TX→PA10 / RX←PA9, SCL PB8, SDA PB9, IMU CS PA4 / SCK PA5 / MISO PA6 / MOSI PA7, VBAT PA1, buzzer PA15 | ☐ |
| 1.2 | No short: 3.3 V to GND, 5 V to GND, VBAT to GND (multimeter, resistance) | not 0 Ω | ☐ |
| 1.3 | Reserved pins unconnected: PA0, PA2, PA8, PB3, PB4, PB5, PB10, PB13, PB14, PB15. PA13/PA14 free for SWD | nothing connected | ☐ |
| 1.4 | Battery divider at PA1: 10 kΩ top, 1 kΩ bottom | 3S full (12.6 V) → about 1.15 V at PA1 | ☐ |
| 1.5 | Power from BEC only (battery in, no USB): 5 V rail and 3.3 V rail | 4.8-5.2 V and 3.2-3.4 V | ☐ |
| 1.6 | **Never power from USB and BEC at the same time** unless you have confirmed the board's power-OR diode. Steps that need both (6.5, 8.2, 9): unplug the BEC 5 V wire from the 5 V rail first, keep GND joined, and let USB power the board | rule understood | ☐ |

## 2. Back up, then flash (DFU)

| # | Check | Expected | Pass |
|---|---|---|---|
| 2.1 | If the board has older INAV firmware: Configurator → CLI → `diff all` → save the text to a file | backup file saved | ☐ |
| 2.2 | USB only (no battery). Hold **BOOT0**, tap **NRST**, release BOOT0 | Windows shows "STM32 BOOTLOADER" | ☐ |
| 2.3 | If Configurator does not see the DFU device: run **Zadig** → Options → List All Devices → pick "STM32 BOOTLOADER" → driver **WinUSB** → Replace Driver, then reconnect | DFU listed in Configurator | ☐ |
| 2.4 | INAV Configurator **7.1.2** → Firmware Flasher → **Load Firmware [Local]** → `FCF411QUAD_INAV_7.1.2_QMC5883P.hex` → enable **Full chip erase** → Flash | "Programming: SUCCESSFUL" | ☐ |

## 3. USB and sensors

| # | Check | Expected | Pass |
|---|---|---|---|
| 3.1 | Unplug and replug USB (normal boot) | new COM port appears; Configurator connects | ☐ |
| 3.2 | If USB **never** appears: read the crystal marking | **25.000** (an 8 MHz crystal will not work with this firmware) | ☐ |
| 3.3 | CLI → `status` | Gyro and Acc listed (MPU9250 or MPU6500), Baro BMP280, `MAG=OK` (HMC5883, QMC5883 or QMC5883P), and no hardware failure | ☐ |
| 3.4 | Board identity in Configurator header | `FC4Q`, INAV 7.1.2, FCF411QUAD | ☐ |

## 4. Sensor identity

| # | Check | Expected | Pass |
|---|---|---|---|
| 4.1 | IMU detected | MPU9250/9255 (WHO_AM_I 0x71/0x73) or MPU6500 (0x70). Anything else: **stop and report it** | ☐ |
| 4.2 | Magnetometer detected | QMC5883P at 0x2C, HMC5883 at 0x1E or QMC5883 at 0x0D. Any other chip: stop and report it | ☐ |
| 4.3 | Barometer detected | BMP280 at 0x76 (if its SDO pin is high it is at 0x77 and will not be found) | ☐ |

## 5. Board alignment

| # | Check | Expected | Pass |
|---|---|---|---|
| 5.1 | Setup tab: tilt the drone nose down, nose up, roll left, roll right, rotate | the 3D model follows the real movement in every axis | ☐ |
| 5.2 | If any axis is wrong: Alignment tool tab → board orientation, fix it, save, recheck 5.1 | 3D model correct | ☐ |

The firmware assumes the IMU chip is mounted at `CW0_DEG` (`IMU_MPU9250_ALIGN` / `IMU_MPU6500_ALIGN` in `target.h`). The IMU breakout's orientation on your frame is untested. Step 5.1 is the check.

## 6. Calibration (Configurator)

| # | Check | Expected | Pass |
|---|---|---|---|
| 6.1 | Accelerometer: 6-position calibration (Calibration tab) | all 6 positions done | ☐ |
| 6.2 | Gyro: drone still at rest on power-up | no gyro calibration error in `status` | ☐ |
| 6.3 | **Set the magnetometer alignment first** (Alignment tool tab, matching how the GPS/compass module is mounted) | alignment set | ☐ |
| 6.4 | Compass: calibrate **outdoors, away from metal and cars**, rotating through all axes for 30 s | heading in Setup tab matches a phone compass within about 10° | ☐ |
| 6.4a | QMC5883P only (backported driver, never flown on this aircraft): point the nose N, E, S, W in turn | Setup tab heading reads about 0°, 90°, 180°, 270°. Off by a multiple of 90° or jumping randomly: fix `align_mag`, recalibrate, repeat. Do not use stage B until this passes | ☐ |
| 6.5 | Battery voltage: plug in the battery and compare the Configurator voltage with a multimeter | within 0.1 V. If not: `set vbat_scale = 1100 x real / shown`, `save` | ☐ |

## 7. Receiver

| # | Check | Expected | Pass |
|---|---|---|---|
| 7.1 | Receiver tab: move each stick | CH1 roll, CH2 pitch, CH3 throttle, CH4 yaw move the correct bars, in the correct direction | ☐ |
| 7.2 | Stick ends and centre | about 1000 / 1500 / 2000 µs | ☐ |
| 7.3 | CH5 2-position switch | off below 1700, on (ARM) at 1700-2100 | ☐ |
| 7.4 | CH6 3-position switch | about 1000 / 1500 / 2000 µs. The Modes tab shows ANGLE in all positions | ☐ |

## 8. Motors (props OFF, battery connected, nobody near)

| # | Check | Expected | Pass |
|---|---|---|---|
| 8.1 | ESC throttle calibration (see SETUP_AND_TUNING.md §4) | each ESC confirms with its beep sequence | ☐ |
| 8.2 | Outputs tab → switch on **Enable PWM output** (this clears the red "PWM output is disabled" banner; INAV sends no motor signal until `feature PWM_OUTPUT_ENABLE` is on, `drivers/pwm_mapping.c:398`) → save and reboot → enable motor test → raise each motor slider alone, a little | M1 rear right, M2 front right, M3 rear left, M4 front left | ☐ |
| 8.3 | Direction of each motor (from above) | M1 CW, M2 CCW, M3 CCW, M4 CW. Wrong direction: swap any two ESC-to-motor wires | ☐ |
| 8.4 | Wrong order: fix the **wiring**, not `mmix` | 8.2 passes | ☐ |

## 9. Failsafe proof (props OFF)

Set up the receiver failsafe first (SETUP_AND_TUNING.md §3).

| # | Check | Expected | Pass (5 of 5) |
|---|---|---|---|
| 9.1 | Transmitter on, Receiver tab open, switch the transmitter **off** | CH6 ≈ 1250 µs; CH1, CH2, CH4 ≈ 1500; CH5 stays in the armed range | ☐ |
| 9.2 | Modes tab with the transmitter off | **FAILSAFE** mode active | ☐ |
| 9.3 | Arm (props off), raise throttle a little, switch the transmitter **off** | FAILSAFE activates within about 1 s; motors go to the landing behaviour, then disarm | ☐ ☐ ☐ ☐ ☐ |
| 9.4 | Transmitter back on | re-arming is blocked until the signal is back and the arm switch is OFF | ☐ |

**Any single failure in 9.3 means NO FLIGHT.** Repeat it 5 times and pass all 5.

## 10. GPS (outdoors)

| # | Check | Expected | Pass |
|---|---|---|---|
| 10.1 | GPS tab, open sky, wait up to 5 min (cold start) | 3D fix with **7 or more satellites** | ☐ |
| 10.2 | Map position | matches where you are standing | ☐ |

## 11. Props on, first flight (only if the weight box at the top is ticked)

| # | Check | Expected | Pass |
|---|---|---|---|
| 11.1 | Weight/thrust box at the top ticked | T/W ≥ 2 | ☐ |
| 11.2 | Open area, nobody within 30 m, props on the right motors (CW props on M1/M4, CCW on M2/M3) | checked | ☐ |
| 11.3 | First hover in **ANGLE**, low (about 1 m), short | stable, no oscillation, motors not hot after landing | ☐ |
| 11.4 | Note the hover throttle (OSD/Blackbox or stick position), then `set failsafe_throttle = <slightly below hover>` and `save` | value set | ☐ |
| 11.5 | Tune one value at a time (SETUP_AND_TUNING.md §5) | stable hover, no hot motors | ☐ |
| 11.6 | Only after GPS and compass are proven: paste `cli_stage_b.txt`, test **ALTHOLD** (CH6 middle), then **POSHOLD** (CH6 high) | holds altitude, then position | ☐ |
| 11.7 | Last of all, only after POSHOLD is proven: `set failsafe_procedure = RTH`, `save`, and repeat step 9 | FAILSAFE → RTH on the bench | ☐ |
