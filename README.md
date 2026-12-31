[![BlackPill FC, a DIY quadcopter flight controller: STM32F411, running INAV 7.1.2](images/banner.jpg)](https://github.com/smoky-2k/blackpill-fc)

# BlackPill FC

A DIY quadcopter flight controller I built on perfboard around an STM32F411 Black Pill, running INAV 7.1.2 with my own board target.

[![STM32F411](https://img.shields.io/badge/MCU-STM32F411-blue)](https://www.st.com/en/microcontrollers-microprocessors/stm32f411ce.html)
[![INAV 7.1.2](https://img.shields.io/badge/firmware-INAV%207.1.2-blue)](https://github.com/iNavFlight/inav/releases/tag/7.1.2)
[![GPL v3](https://img.shields.io/badge/licence-GPLv3-green)](LICENSE)

**[Guide](docs/GUIDE.md)** · **[Hardware and wiring](docs/HARDWARE.md)** · **[Bench checklist](docs/BENCH_CHECKLIST.md)** · **[Setup and tuning](docs/SETUP_AND_TUNING.md)** · **[Test report](docs/TEST_REPORT.md)** · **[Firmware](firmware/)** · **[INAV Configurator 7.1.2](https://github.com/iNavFlight/inav-configurator/releases/tag/7.1.2)** · **[Report a problem](https://github.com/smoky-2k/blackpill-fc/issues)**

| Front | Back |
|---|---|
| ![Front of the DIY flight controller: Black Pill, compass, IMU, barometer and GPS on perfboard](images/board-front.jpg) | ![Back of the flight controller, showing the hand-soldered wiring](images/board-back.jpg) |

It has an IMU, compass, barometer, GPS, iBUS radio input, battery sensing and four motor outputs. The plan is to fly it on an F450 with 1000 KV motors and 10-inch props.

> [!CAUTION]
> It hasn't flown yet. If you build one, keep the props off until you've worked through the [bench checklist](docs/BENCH_CHECKLIST.md).

## Where it's at

The board is built. With an earlier firmware build, USB, the IMU, the barometer and the GPS all came up on the bench. The compass didn't, and that turned into a small project of its own (see below).

The firmware in this repo adds the compass driver. It builds cleanly and passes the PC tests, but I haven't tried it on the board yet. The receiver, motors and failsafe still need bench testing too.

The other problem is weight. At the 3 kg I planned, these motors only give about 1.1 to 1.2 times the weight in thrust. It needs at least 2, so the drone has to get lighter, or get bigger motors, before it flies.

Next up:

- [ ] Flash this build and check the compass
- [ ] Test the receiver, motors and failsafe, props off
- [ ] Fix the thrust-to-weight ratio
- [ ] First hover, then tuning
- [ ] Altitude hold and position hold

## The compass that wasn't an HMC5883L

My compass module says "HMC5883L" on the board, but INAV couldn't find it. An I2C scan showed a chip at `0x2C`, which is a **QMC5883P**. INAV 7.1.2 has no driver for that one.

A driver was added to INAV later, in [iNavFlight/inav#10994](https://github.com/iNavFlight/inav/pull/10994), so this project backports it to 7.1.2.

If INAV can't find your "HMC5883L" either, scan the bus and check the address:

| Address | Chip | In INAV 7.1.2? |
|---|---|---|
| `0x1E` | HMC5883L | Yes |
| `0x0D` | QMC5883L | Yes |
| `0x2C` | QMC5883P | No, you need the [patch](patches/fcf411quad_qmc5883p.patch) |

## Hardware

| | |
|---|---|
| MCU | STM32F411CEU6 Black Pill, 25 MHz crystal |
| IMU | MPU9250 / MPU6500 (SPI) |
| Compass | QMC5883P (I2C) |
| Barometer | BMP280 (I2C) |
| GPS | NEO-6M |
| Radio | FlySky FS-i6 and FS-iA6B, over iBUS |
| ESCs | Standard PWM. They don't support DShot, so leave it off |
| Battery | 3S |

![Signal wiring and motor layout](images/wiring-diagram.svg)

Power wiring, the full pin map and the parts list are in [docs/HARDWARE.md](docs/HARDWARE.md).

## Building your own

1. Wire it up from the [hardware page](docs/HARDWARE.md).
2. Flash [the hex](firmware/FCF411QUAD_INAV_7.1.2_QMC5883P.hex) with INAV Configurator 7.1.2. There's a [checksum](firmware/FCF411QUAD_INAV_7.1.2_QMC5883P.hex.sha256) next to it.
3. Follow the [guide](docs/GUIDE.md) for settings, calibration and testing.

The hex only suits this exact wiring. If yours is different, change the pins in [`target.h`](src/main/target/FCF411QUAD/target.h) and [`target.c`](src/main/target/FCF411QUAD/target.c) and build it yourself.

### Building the firmware

Clone INAV 7.1.2 next to this repo:

```bash
git clone --depth 1 --branch 7.1.2 https://github.com/iNavFlight/inav.git
```

Apply the patch:

```bash
cd inav && git apply ../blackpill-fc/patches/fcf411quad_qmc5883p.patch
```

Then build the `FCF411QUAD` target the usual INAV way.

## What's in here

- `docs/`: [guide](docs/GUIDE.md), [hardware](docs/HARDWARE.md), [bench checklist](docs/BENCH_CHECKLIST.md), [setup and tuning](docs/SETUP_AND_TUNING.md), [test report](docs/TEST_REPORT.md)
- `firmware/`: the hex
- `config/`: INAV CLI settings. Stage A is for first flights, stage B adds altitude and position hold
- `src/`: the board target and compass driver, for reading
- `patches/`: the same code as a patch, for building
- `tools/`: the PC tests

## Later: hexacopter and octocopter

Once the quad flies properly, I'd like to take the same design to 6 or 8 motors for more lift. INAV already supports both, and the Black Pill has spare timer pins (PB4, PB5, PA8 and PB10 look like the best candidates).

It won't work today, because the board and firmware only have four motor outputs. It needs new outputs in the target, more ESC headers or a proper PCB, a bigger frame and power setup, and all the bench tests again.

## Credits

Built on [INAV](https://github.com/iNavFlight/inav). Thanks to everyone who works on it, and to the authors of the QMC5883P driver. This isn't an official INAV target, so please don't send them bug reports about it. Open an issue here instead.

Licensed under [GPL v3](LICENSE), the same as INAV. No warranty: fly safely and follow your local rules.
