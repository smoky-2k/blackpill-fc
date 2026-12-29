# FCF411QUAD setup and tuning (INAV 7.1.2, Configurator 7.1.2)

Frame F450, 10-inch props, 1000 KV motors, 3S, standard-PWM ESCs, FlySky FS-i6 + FS-iA6B (iBUS).
Values quoted from INAV are from the 7.1.2 source (`src/main/fc/settings.yaml`).

---

## 1. After flashing: defaults window and stage A

1. Connect with Configurator 7.1.2. A **defaults** window appears. The multirotor presets only cover 3, 5 and 7 inch props, so none fits 10 inch. Choose **Keep current settings**. The "Not recommended" label is expected here.
   That keeps INAV's own firmware defaults: `gyro_main_lpf_hz = 60`, roll/pitch P 40 / I 30 / D 23, yaw P 85 / I 45. Treat them as a **first-hover starting point**, not a final tune.
2. CLI tab → paste all of `cli_stage_a.txt` → press Enter. The board saves and reboots.
   **Compass (QMC5883P module).** Flash `FCF411QUAD_INAV_7.1.2_QMC5883P.hex` and keep `mag_hardware = AUTO` (as `cli_stage_a.txt` sets it). `status` should then show `MAG=OK`, and the `mag_hardware` table lists `QMC5883P`. The driver turns the chip's axes to match a QMC5883L (CW270FLIP at readout), so check the compass alignment in the checklist (6.3-6.4) like any other compass.
   **No compass at all?** `cli_stage_a.txt` sets `mag_hardware = AUTO`, which gives MAG=UNAVAILABLE and HWFAIL, and arming is blocked. After pasting, run `set mag_hardware = NONE` and `save`, and use stage A only: never stage B.
3. Check: `mmix`, `aux`, `serial`, `map` show what the file set. In the Ports tab, UART1 shows GPS and UART2 shows Serial RX.

Stage A gives you: Quad X mixer, iBUS on UART2, GPS on UART1, AETR, standard PWM (fixed 400 Hz), LAND on failsafe, and these switches:

| Channel | Switch | Function |
|---|---|---|
| CH5 | 2-position | ARM at 1700-2100 µs |
| CH6 | 3-position | ANGLE in all positions (900-2100) |
| CH6 at 1200-1300 | sent only by the receiver on link loss | FAILSAFE mode |

Stage B (`cli_stage_b.txt`, **only after stage A flies well and GPS + compass are proven**) adds CH6 middle (1400-1600) = ANGLE + NAV ALTHOLD and CH6 high (1700-2100) = ANGLE + NAV POSHOLD. There is no RTH switch and no beeper switch: the FS-i6 has no spare channel. The buzzer still gives its automatic warnings (low battery, arming, failsafe).

## 2. FS-i6 switch assignment

On the transmitter: hold **OK** → *Functions setup* → *Aux. channels*:
- **Channel 5** → a 2-position switch (SwA or SwD).
- **Channel 6** → **SwC** (the 3-position switch).

Hold **CANCEL** to save. Then check in the Configurator Receiver tab: CH5 about 1000/2000, CH6 about 1000/1500/2000. Reverse a channel in *Functions setup → Reverse* if it moves the wrong way.

## 3. Receiver failsafe (mandatory, prove it with props off)

**Why:** INAV's iBUS driver (`src/main/rx/ibus.c:180-206`) decodes channels but has no link-loss flag, and FlySky receivers can keep sending valid frames after the transmitter is switched off. So INAV may never notice the loss by itself. The receiver must signal it.

**Target on link loss:** CH6 ≈ **1250 µs** (inside the FAILSAFE range 1200-1300), CH1/CH2/CH4 **centred**, CH5 **still in the armed position**, CH3 low.

The FS-i6 stores failsafe as a percentage per channel, and CH6 needs about **−50 %**. A 3-position switch only gives −100 / 0 / +100, so use a knob temporarily. **I have not tried this on my transmitter yet, so test it carefully.**

1. Props off. Transmitter on, receiver bound, Configurator Receiver tab open.
2. *Aux. channels* → set **Channel 6 = VrA** (knob). Save.
3. Turn VrA until the Receiver tab shows **CH6 ≈ 1250 µs** (1230-1270). Leave the knob there.
4. Centre the roll/pitch/yaw sticks, put the throttle **low**, and set the CH5 switch to **ARM** (props off, battery unplugged or motors disabled).
5. *Functions setup* → *Failsafe*. For **each** of channels 1, 2, 3, 4, 5, 6: select the channel, set it to **On**. The current position is stored when you hold **CANCEL**.
6. *Aux. channels* → set **Channel 6 = SwC** again. Save. Put CH5 back to disarmed.
7. Test: switch the transmitter off. The Receiver tab must show CH6 ≈ 1250, CH1/2/4 ≈ 1500, CH5 in the arm range, and the Modes tab must show **FAILSAFE**. Then do the full test in BENCH_CHECKLIST step 9, 5 out of 5.

**If the FS-i6 cannot store 1250 µs on CH6:** INAV's other documented method (`docs/Failsafe.md:34-38`) is to send a value **below `rx_min_usec`** (default 885 µs) on any channel. The FS-i6 failsafe range normally only reaches about 1000 µs, so you would need extended end points on the throttle channel. Check in the Receiver tab that the throttle really reads below 885 µs with the transmitter off. If neither method works, **do not fly**.

## 4. ESC throttle calibration (props OFF)

Do this once per ESC, before the Outputs-tab tests. The method is the same for every standard-PWM ESC.

1. Props off. Unplug the battery.
2. Connect one ESC's signal wire to **CH3 (throttle)** on the FS-iA6B's PWM pins. The receiver needs 5 V from that ESC's BEC or another BEC.
3. Transmitter on, throttle stick **full up**.
4. Plug in the battery. Wait for the ESC's "max throttle learned" beeps (usually two short beeps).
5. Throttle stick **full down**. Wait for the confirmation beeps (cell count, then a long beep).
6. Unplug the battery and repeat for the other three ESCs. Then reconnect all ESC signal wires to the flight controller (M1 PB0, M2 PB1, M3 PB6, M4 PB7).

The firmware drives the ESCs with standard PWM (`motor_pwm_protocol = STANDARD`, the default set in the target's `config.c`). STANDARD always runs at a fixed 400 Hz (`src/main/drivers/pwm_output.c:570-571`). `motor_pwm_rate` is only used for brushed motors (`pwm_output.c:567-568`), so the `motor_pwm_rate = 400` in `config.c` has no effect and you should not change it. **Do not enable DShot, Multishot or Oneshot:** DShot is compiled into the firmware because the target definition asks for it, but these ESCs do not support it.

**Throttle range after calibration.** You calibrated the ESCs to the receiver's full range (about 1000-2000 µs). When armed, INAV sends at most `max_throttle`, which defaults to **1850 µs** (`src/main/fc/settings.yaml:748-751`). Not-armed output is `min_command` = 1000 µs (`settings.yaml:754-756`). So by default the ESCs never reach full power: about 85 % of the calibrated range. That costs thrust, and your thrust margin is already small (see the weight blocker in the checklist). Do the checklist thrust test with the value you will fly. Raising `max_throttle` to 2000 is a choice you make after that test, not before.

**Receiver wiring: one wire only.** Only PA3 (UART2 RX) is wired to the FS-iA6B's iBUS servo port. PA2 (UART2 TX) is declared in the firmware but not connected. Keep `serialrx_halfduplex` at its default, `AUTO` (`settings.yaml:702-706`). For iBUS, AUTO counts as off (`common/tristate.h:45-48`), so UART2 opens receive-only on PA3 (`rx/ibus.c:236-243`; the host iBUS test checks this). Setting it to `ON`, or turning on iBUS telemetry on UART2, switches the port to bidirectional mode on the TX pin (PA2), which is not connected. The receiver would then go silent. The FS-iA6B's sensor port is not wired either.

## 5. Tuning guide (450 mm, 10 inch, 3S)

Start from the INAV defaults above. Do not paste "best" PID numbers from the internet. Every frame is different.

**Before touching any PID:**
1. **Vibration.** Props balanced, motors tight, flight controller soft-mounted, frame arms not cracked. In Blackbox (if logging) or the Configurator gyro graph, at hover the raw gyro noise should be small. Fix the mechanical cause first: no filter setting fixes a bent prop.
2. **Motor temperature.** After a 1-minute hover, touch each motor. Warm is fine. Too hot to hold means a problem: oscillation, too much D, or overload. Hot motors with these numbers usually mean the weight is too high (see the checklist).

**Then change one value at a time**, in steps of about **10 %**, with a short hover after each:

| Term | Too high | Too low |
|---|---|---|
| **P** (roll/pitch) | fast, fine oscillation; buzzing when you punch the throttle | slow, mushy response; drifts off level; overshoots slowly |
| **I** | slow wobble after a move; feels stiff | drifts in wind; won't hold an angle after a stick move |
| **D** | hot motors, harsh noise, high-frequency vibration | bounce-back / overshoot when you stop a flip or a fast stick move |
| **Yaw P** | yaw twitches or oscillates | yaw drifts or responds lazily |

Order: P first (raise until it just oscillates, then back off about 20 %), then D (raise until the bounce-back stops, while watching motor temperature), then I. Large 10-inch props usually want **lower** P and D than these defaults, so move down first if anything oscillates.

**After the first good hover:**
- Note the hover throttle and `set failsafe_throttle = <slightly below hover>`, then `save`. The default 1000 means "motors off" if altitude sensing fails during a failsafe landing.
- `nav_mc_hover_thr` (default 1300) should be set to your measured hover throttle before you try ALTHOLD.

**Stage order:** ANGLE hover → tune → paste `cli_stage_b.txt` → ALTHOLD (CH6 middle) → POSHOLD (CH6 high). Change `failsafe_procedure` from LAND to RTH only after POSHOLD is proven, then repeat the failsafe bench test.
