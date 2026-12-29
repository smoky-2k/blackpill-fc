# FCF411QUAD test report (INAV 7.1.2)

> This repository ships only the QMC5883P build. The base build (section B) is not included; its results are kept because section A refers to them. The bench results in section C were made with the **base** build.

Two firmware files were tested:
- **`FCF411QUAD_INAV_7.1.2_QMC5883P.hex`** (recommended for this aircraft): target + backported QMC5883P compass driver. Branch `fcf411quad-qmc5883p` (commits 3793130, bdff0cd). Section A.
- `FCF411QUAD_INAV_7.1.2.hex`: target only, no INAV source changes. Branch `fcf411quad` (e8131a6, 3e7ffc2). Section B.

## A. QMC5883P build (`FCF411QUAD_INAV_7.1.2_QMC5883P.hex`)

Why: the compass module carries a QMC5883P (I2C scan on the aircraft: 0x2C, ID 0x80). INAV 7.1.2 has no driver for it. This is the only driver change in the project.

What changed (`fcf411quad_qmc5883p.patch`):
- `drivers/compass/compass_qmc5883p.c/.h` copied **byte-identical** from upstream INAV PR #10994 (iNavFlight/inav, merged into master for 9.0, upstream commit a8b05542a). Upstream reviewers and testers bench-checked it (heading 0/90/180/270°).
- Integration as in the PR: `DEVHW_QMC5883P` (bus.h), I2C registration at 0x2C (common_hardware.c), detect case after QMC5883 (compass.c), CMakeLists.
- **Different from upstream on purpose:** `MAG_QMC5883P` / `"QMC5883P"` is **appended at the end** of `magSensor_e` and the `mag_hardware` table (upstream inserts it mid-list). Every existing 7.1.2 `mag_hardware` value keeps its number. The driver is enabled only for FCF411QUAD (`#define USE_MAG_QMC5883P` in target.h), not in common_post.h.

Suite: `run_all.ps1`, full clean build. Log: `C:\drone\test-logs\20261224-131905`. **All 9 steps PASS:**

| # | Test | Result | Label |
|---|---|---|---|
| 1 | Firmware build, clean | 0 errors, 0 warnings. FLASH1 413,739 B / 480 KB (84.18 %), RAM 75,020 B / 128 KB (57.24 %). hex 1,167,024 B | compiled |
| 2 | Pin audit | PASS (whitelist now includes `USE_MAG_QMC5883P`) | static check |
| 3 | ELF audit | PASS: clocks and motors as in section B, plus the I2C registry decoded from the ELF: BMP280 0x76, HMC5883 0x1E, QMC5883 0x0D, **QMC5883P 0x2C**, all on I2C1. (The same audit FAILS on the section-B hex: "busdev_qmc5883p_registry missing".) | compiled |
| 4 | Unit tests | 35 / 35 | simulated (host) |
| 5 | SITL CLI test | 40 lines, 25 settings read back | simulated (SITL) |
| 6 | iBUS parser | 6 / 6 | simulated (host) |
| 6b | QMC5883P driver (`tools/fcf411quad/qmc5883p_test`) | 7 / 7 against a register-level chip model: detect on ID 0x80 with reset before the ID read; no detect on ID 0xFF or NACK; init writes reset, 0x29=0x06, 8 G range, 200 Hz continuous (0x0A=0xCF); read rejected and axes zeroed when DRDY=0; CW270FLIP mapping X=-y, Y=-x, Z=-z; int16 extremes. A copy with the X axis mapping broken FAILS the mapping case | simulated (host) |
| 7 | cppcheck (target + driver) | PASS. 2 style findings in the unchanged upstream driver reviewed and accepted, printed every run: `constParameterCallback` line 106 (signature fixed by `sensorMagInitFuncPtr`, drivers/sensor.h:51) and `constParameterPointer` line 168 | static check |
| 8 | Mutation proof | PASS (same mutants as section B) | compiled + static check |

Not tested for the QMC5883P build: real I2C timing, heading on the aircraft, compass alignment on your frame. Checklist 4.2 and 6.3-6.4a cover these.

Test harness fix during this run: step 8 first failed because the scratch worktree still held the previous run's mutants and `git checkout` refused to switch commits. Fixed with `checkout -f` (commit bdff0cd), then the whole suite was rerun from a clean build.

## B. Base build (`FCF411QUAD_INAV_7.1.2.hex`)

Target: `FCF411QUAD`, STM32F411CEU6 Black Pill, 25 MHz HSE, INAV tag 7.1.2 (commit ed7fb3b).
Host: Windows 11, MSYS2 + xPack arm-none-eabi-gcc 10.3.1-2.3 (firmware), Cygwin (SITL, unit tests), Python 3 + pyelftools, cppcheck 2.23.0. No WSL, no VM.
Suite: `tools/fcf411quad/run_all.ps1` (full clean build). Log: `C:\drone\test-logs\20261224-015831`.

**Label for every result in this section: compiled or simulated on the PC.** Bench results are in section C.

## Results

| # | Test | Command | Result | Label |
|---|---|---|---|---|
| 1 | Firmware build, clean | `tools/fcf411quad/msys2_build.sh FCF411QUAD` (MSYS2, Ninja, LTO) | **PASS**: 0 errors, 0 warnings. FLASH1 413,443 B / 480 KB (84.12 %), FLASH 1,120 B / 16 KB, RAM 74,988 B / 128 KB (57.21 %). `inav_7.1.2_FCF411QUAD.hex` 1,166,148 B | compiled |
| 2 | Pin audit | `py -3 tools/fcf411quad/pin_audit.py` | **PASS**: 18 pin uses, 4 motors. target.h matches a full whitelist of every #define and value; no reserved pin used; no duplicate pins outside allowed shared groups; config.c sets GPS on UART1 and `PWM_TYPE_STANDARD`; CMakeLists HSE_MHZ = 25 | static check |
| 3 | ELF audit | `py -3 tools/fcf411quad/elf_audit.py <elf>` | **PASS**: SystemCoreClock = 96,000,000 Hz; PLLCFGR literal 0x04403019 (M=25 N=192 P=2 Q=4, HSE) found in `systemInit`, no PLLCFGR for another crystal; USB clock 48 MHz. timerHardware: M1 TIM3 CH3 PB0 AF2 DMA1 S7 Ch5, M2 TIM3 CH4 PB1 AF2 DMA1 S2 Ch5, M3 TIM4 CH1 PB6 AF2 DMA1 S0 Ch2, M4 TIM4 CH2 PB7 AF2 DMA1 S3 Ch2, all motor-flagged, DMA streams distinct | compiled (read from the built ELF) |
| 4 | INAV unit tests | `tools/fcf411quad/cygwin_unit_tests.sh` (`-DTOOLCHAIN=none`, `ninja check`) | **PASS**: 35 / 35 | simulated (host) |
| 5 | SITL CLI test | `tools/fcf411quad/sitl_cli_test.py` | **PASS**: 40 CLI lines of `cli_stage_a.txt` + `cli_stage_b.txt` sent (`save` skipped), no error replies; mmix, aux, map, feature GPS, serial (via MSP2) and 25 `get` values read back equal to the files | simulated (SITL) |
| 6 | iBUS parser | `tools/fcf411quad/ibus_test/run_ibus_test.sh` (unmodified `rx/ibus.c`) | **PASS**: 6 / 6. Port opens RX-only, 115200, not inverted; valid frame; bad checksum rejected; truncated frame rejected; resync after noise; confirms iBUS has **no** failsafe flag | simulated (host) |
| 7 | cppcheck | `py -3 tools/fcf411quad/run_cppcheck.py` | **PASS**: 0 findings in the target folder. 2 upstream findings (mixer.h, mixer_profile.h: no newline at EOF) are out of scope | static check |
| 8 | Mutation proof | `run_all.ps1` step 8, scratch git worktree | **PASS**: all 4 text mutants rejected with the expected message; build mutant: pin audit reported M1 PB1, M2 PB0 and HSE_MHZ 8; ELF audit reported "PLLCFGR 0x04403019 for HSE 25 MHz not found", "another crystal present: systemInit HSE 8 MHz", "M1 pin is PB1", "M2 pin is PB0" | compiled + static check |

### Step 8 detail: the tests can fail
Each mutant is applied to a scratch copy, never to the real target:
- `no_beeper_inverted`, `led_inverted`, `spi2`, `dshot`: pin audit must fail with the specific message.
- `build` (M1/M2 pins swapped and HSE_MHZ 25 → 8): the mutant firmware is built. The pin audit must report both motors and HSE 8. The ELF audit must report the M1/M2 pins, "PLLCFGR 0x04403019 for HSE 25 MHz not found" and "another crystal present ... HSE 8 MHz".

## Target definition provenance
`target.h`, `target.c`, `config.c` and `CMakeLists.txt` were checked line by line against the INAV 7.1.2 source:
- Clock: PLL_M = HSE_VALUE/1 MHz = 25 (`target/system_stm32f4xx.c:376`), N = 192, P = 2, Q = 4 (`:419-425`) → 96 MHz SYSCLK, 48 MHz USB.
- Beeper active high via `BEEPER_INVERTED` (`fc/fc_init.c:339-341`, `drivers/sound_beeper.c:61`). LED PC13 active low without `LED0_INVERTED` (`drivers/light_led.c:118`).
- ADC1 on DMA2 S4 (`drivers/adc_stm32f4xx.c:35-40`, `drivers/adc.c:146-150`). Timer DMA mapping (`drivers/timer_def_stm32f4xx.h:45-49`).
- I2C default 400 kHz (`fc/settings.yaml:3693`). Standard PWM is a fixed 400 Hz (`drivers/pwm_output.c:570-571`).

## Not tested (hardware or out of reach)
- **Motor output, RC input, failsafe, flight:** not tested. All of that is in `BENCH_CHECKLIST.md`.
- **SITL is not FCF411QUAD.** Test 5 proves the CLI lines are valid INAV 7.1.2 settings and are stored as written. It does not prove pins, timers or UART numbers on the real board (tests 2-3 cover those statically).
- **Receiver failsafe.** iBUS has no failsafe flag (`rx/ibus.c:180-206`). Failsafe depends on the FS-iA6B sending a programmed value (CH6 1250 µs) on signal loss, or on the receiver stopping output. That is untested and must be proven on the bench (SETUP section 3, checklist step 9).
- **Flash wait states (upstream risk).** INAV 7.1.2 sets 2 flash wait states for the F411 at 96 MHz (`target/system_stm32f4xx.c:731-733`). ST RM0383 Table 5 asks for 3 WS at 90-100 MHz and 2.7-3.6 V. This is in INAV's shared code, which this project leaves alone. All F411 INAV boards share it. Watch for unexplained lockups and report them upstream if seen.
- **DShot is compiled in** (`USE_DSHOT` in target.h) but not selected: config.c and the CLI set `STANDARD`. Never enable it; the ESCs do not support it.
- **IMU orientation** `CW0_DEG` is assumed. Checklist step 5 checks it.
- **ESC throttle range.** INAV defaults `max_throttle` to 1850 µs. Thrust is measured on the bench, not here.
- **Weight vs thrust** (3 kg vs about 3.2-3.5 kg total thrust) blocks flight. See the top of `BENCH_CHECKLIST.md`.

## Upstream SITL issue found (not a firmware change)
In SITL on 64-bit hosts, the CLI `serial` command overflows `char bf[12]` in `common/printf.c:112` (`%ld` with 64-bit long), and the connection drops. This affects SITL only (on the 32-bit MCU `long` is 32-bit). The test reads the serial config over MSP2 instead.

## Windows build workarounds (environment only, no INAV source edits)
- `C:/drone /drone` mount in `C:\msys64\etc\fstab`, so native gcc resolves paths inside response files.
- `CMAKE_NINJA_FORCE_RESPONSE_FILE=ON` (the link line is 39 KB, over the 32 KB Windows limit).
- `lto-make.c` shim, because lto-wrapper calls `make -j0` and make 4.4 rejects it.

## C. Bench results (section-B hex, 2026-12-24)
Label: **bench-tested**, from Configurator and the CLI `status` output. Not flown, no motors run.
- Flashed and connected: Configurator 7.1.2 shows `7.1.2 [FCF411QUAD]`; 0 packet errors, 0 I2C errors.
- Clocks: SYSCLK 96, HCLK 96, PCLK1 48, PCLK2 96 MHz. CPU load 8 %, cycle time 1022-1038 µs.
- IMU detected as **MPU6500** (gyro + acc OK). BMP280 OK. GPS UBLOX6 at 115200 OK.
- MAG=UNAVAILABLE: the module's chip is a QMC5883P (I2C scan: 0x2C ID 0x80, BMP280 0x76 ID 0x58). This led to the section-A build. The QMC5883P hex has **not** been bench-tested yet.
- Battery reading 9.02 V on 3S, flagged CRITICAL by the firmware: not yet checked with a multimeter.
- Arming blocked by CAL, ACC (accelerometer not calibrated), HWFAIL (mag), RX (receiver not yet set up) and CLI.
