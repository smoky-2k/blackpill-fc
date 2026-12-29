# Guide: from wiring to first flight

Do these in order, and don't skip ahead if something fails. The [bench checklist](BENCH_CHECKLIST.md) has the exact values to expect, and [setup and tuning](SETUP_AND_TUNING.md) explains why.

> [!CAUTION]
> **Props stay OFF for parts 1 to 9.** This firmware has never flown. At 3 kg this drone is too heavy to fly safely with 1000 KV motors on 3S, so **part 10 is blocked** until the weight check passes.

**You need:** a multimeter, a kitchen or luggage scale, a USB data cable, INAV Configurator **7.1.2**, and a charged 3S battery.

> [!IMPORTANT]
> **Using USB and the battery together.** Some steps need both: battery voltage (part 4), motor test (part 7) and failsafe (part 8). Before those steps, unplug the **BEC 5 V wire** from the 5 V rail and keep **GND** connected. USB then powers the board, and the two supplies cannot fight each other. Reconnect the wire, with USB unplugged, before running on battery alone.

## Part 1: Wire it

1. Disconnect the battery and USB.
2. Wire the power using the [power diagram](../images/power-wiring.svg).
3. Wire the signals using the [signal diagram](../images/wiring-diagram.svg).
4. With a multimeter, check there is no short between 5 V and GND, 3.3 V and GND, or battery + and GND.
5. Disconnect the 5 V and PA1 wires from the Black Pill, connect the battery, and check the BEC gives **4.8 to 5.2 V**. Also check the wire going to PA1 is **below 3.3 V** (about 1.15 V with a full battery).
6. Disconnect the battery, reconnect the Black Pill, then connect the battery again. Check the 3V3 pin reads **3.2 to 3.4 V**.

**Before you move on:** check that every voltage is right and nothing gets hot.

## Part 2: Flash the firmware

1. Disconnect the battery. Use USB only.
2. If the board already runs INAV, open the **CLI** tab, run `diff all`, and save the text.
3. Hold **BOOT0**, plug in USB, then release it.
4. Open **Firmware Flasher → Load Firmware [Local]** and choose `FCF411QUAD_INAV_7.1.2_QMC5883P.hex`.
5. Turn on **Full chip erase** and flash.
6. Unplug USB, plug it back in, and connect.

**Before you move on:** check that Configurator shows `FCF411QUAD` and INAV 7.1.2.

## Part 3: Load the settings

1. In the default values window, choose **Keep current settings**.
2. Open the **CLI** tab, paste everything in [`cli_stage_a.txt`](../config/cli_stage_a.txt), and press Enter. The board saves and restarts.
3. Reconnect, open the **CLI** tab, and run `status`.

**Before you move on:** check that `status` shows the gyro, accelerometer, BMP280 and `MAG=OK`. Do **not** load `cli_stage_b.txt` yet.

## Part 4: Calibrate the sensors

Do these in this order.

**Board direction**

1. Open the **Setup** tab and tilt the drone nose down, nose up, left and right.
2. The 3D model must move the same way. If not, correct the board orientation in the **Alignment tool** tab and test again.

**Accelerometer**

1. Open the **Calibration** tab.
2. Put the drone in the first position shown and press **Calibrate Accelerometer**.
3. Hold it still, then repeat for all **6 positions**.
4. Place the drone on a level surface and run the **Level Calibration**.

**Gyro**

Nothing to press. Keep the drone completely still for a few seconds each time you power it on.

**Compass**

1. Set the compass orientation first, in the **Alignment tool** tab, to match how the module is mounted.
2. Go outdoors, away from cars, metal and phones.
3. In the **Calibration** tab, press **Calibrate Compass**.
4. You have **30 seconds**. Turn the drone so that each side points at the ground: front, back, left, right, top and bottom.
5. Point the nose north, east, south and west. The heading must read about 0°, 90°, 180° and 270°.

**Battery voltage**

1. Connect the battery and compare the voltage in Configurator with a multimeter.
2. If they differ by more than 0.1 V, run this in the CLI, with your own result in place of `1100`:

   ```
   set vbat_scale = 1100
   save
   ```

   New value = 1100 x multimeter voltage ÷ Configurator voltage.

**Before you move on:** check that the model moves correctly, the heading is right and the voltage matches.

## Part 5: Set up the transmitter

1. On the FS-i6, assign **channel 5** to a 2-position switch and **channel 6** to the 3-position switch (SwC).
2. In the **Receiver** tab, move each stick and switch.

| Control | Channel | Expected |
|---|---|---|
| Roll | 1 | 1000 to 2000, centre 1500 |
| Pitch | 2 | 1000 to 2000, centre 1500 |
| Throttle | 3 | 1000 low, 2000 high |
| Yaw | 4 | 1000 to 2000, centre 1500 |
| **Arm switch** | 5 | 1000 = off, 2000 = armed |
| Mode switch | 6 | 1000 / 1500 / 2000 |

**Before you move on:** check that every control moves the right bar in the right direction.

## Part 6: Calibrate the ESCs

**Check again that the props are off.** Do this for one ESC at a time.

1. Disconnect the battery.
2. Connect the ESC's signal wire to the receiver's **CH3** output. The receiver must have 5 V from a BEC.
3. Turn on the transmitter and hold the throttle **fully up**.
4. Connect the battery and wait for the ESC's beeps (usually two).
5. Move the throttle **fully down** and wait for the confirmation beeps.
6. Disconnect the battery, and repeat for the other three ESCs.
7. Reconnect the signal wires to the flight controller: M1 PB0, M2 PB1, M3 PB6, M4 PB7.

Beep patterns differ between ESC brands, so check your ESC's manual.

## Part 7: Test the motors

Props off, battery connected, nobody close.

1. In the **Outputs** tab, turn on **Enable PWM output**, then save and reboot.
2. Turn on motor control and raise each slider a little, one at a time.

| Slider | Position | Direction from above |
|---|---|---|
| M1 | Rear right | Clockwise |
| M2 | Front right | Counter-clockwise |
| M3 | Rear left | Counter-clockwise |
| M4 | Front left | Clockwise |

- **Wrong direction:** disconnect the battery and swap any two of that motor's three wires.
- **Wrong motor:** correct the signal wires. Do not change the mixer.

**Before you move on:** check that all four match the table.

## Part 8: Prove the failsafe

This decides what the drone does if it loses your signal. **If it fails, do not fly.**

1. Set the receiver failsafe values as described in [setup and tuning, section 3](SETUP_AND_TUNING.md).
2. With props off, arm and raise the throttle a little.
3. Switch the transmitter **off**.
4. FAILSAFE must activate within about 1 second, and the motors must then stop by themselves.
5. Repeat until it has passed **5 times out of 5**.

## Part 9: Check the GPS

1. Go outdoors with a clear view of the sky, and wait up to 5 minutes.
2. The **GPS** tab must show a 3D fix with **7 or more satellites** and the right position.

---

## Part 10: First flight

### Weight check

1. Weigh the complete drone **with its battery**.
2. Find the total maximum thrust of all 4 motors, from a thrust stand or the motor datasheet.
3. Thrust must be at least **2 x the weight**.

With typical 1000 KV motors on 3S, that means about **1.6 kg or less**. **If it is heavier, stop here.** Remove weight or fit a more powerful motor, prop and battery combination. Tuning cannot fix this.

### Before every flight

- [ ] Open area, nobody within 30 m, light wind, and flying is allowed there
- [ ] Battery fully charged (about 12.6 V) and strapped down
- [ ] Frame, motors and props tight, no cracks
- [ ] Clockwise props on M1 and M4, counter-clockwise props on M2 and M3
- [ ] Transmitter on **first**, arm switch **off**, throttle fully down

### Take off

1. Put the drone on level ground with its nose pointing away from you.
2. Connect the battery, keep the drone still, and walk back at least 5 m.
3. With the throttle fully down, turn on the **arm switch** (channel 5). The motors start to idle.
4. If anything shakes, sounds wrong or tips, turn the arm switch off at once.
5. Raise the throttle **slowly** until the drone lifts, and hold it at about **1 m**.
6. Make small stick movements only. The drone stays level by itself (ANGLE mode), but you must hold its height and position.
7. Keep the first hover under about 30 seconds.

### Land

1. Lower the throttle slowly until the drone is on the ground.
2. Put the throttle fully down, then turn the **arm switch off**.
3. Wait for the props to stop, then disconnect the battery. Turn the transmitter off **last**.
4. Touch each motor carefully. Warm is fine. Too hot to hold means stop and find the cause.

> [!WARNING]
> Turning the arm switch off in the air stops the motors, and the drone falls. Do it only on the ground, or in an emergency to protect people.

Land as soon as the battery reaches **10.5 V** (3.5 V per cell). Never fly it below 9.9 V.

## Part 11: After the first good hover

1. Set the failsafe throttle slightly below your hover throttle (`failsafe_throttle`), and set `nav_mc_hover_thr` to your hover throttle.
2. Repeat the failsafe test in part 8, with props off.
3. Tune one value at a time, using [setup and tuning, section 5](SETUP_AND_TUNING.md).
4. When the hover is stable and the GPS and compass are proven, paste [`cli_stage_b.txt`](../config/cli_stage_b.txt). The mode switch then works like this:

| Channel 6 | Mode |
|---|---|
| Low | ANGLE: stays level, you control height and position |
| Middle | ANGLE + ALTHOLD: also holds height |
| High | ANGLE + POSHOLD: also holds position with GPS |

Test ALTHOLD first, then POSHOLD, high enough to recover and ready to switch back to ANGLE.

## If it will not arm

Run `status` in the CLI and read the arming flags.

| Flag | Meaning | Fix |
|---|---|---|
| `CLI` | The CLI is open | Leave the CLI tab and reconnect |
| `ACC` | Accelerometer not calibrated | Part 4 |
| `CAL` | Sensors still calibrating | Keep the drone still and wait |
| `HWFAIL` | A sensor is missing | Check wiring and `MAG=OK` in `status` |
| `RX` | No receiver signal | Check the iBUS wire on PA3 and the transmitter |

Also check that the drone is level, the throttle is fully down, and the arm switch was off when you powered on. After loading stage B, it also needs a GPS fix.
