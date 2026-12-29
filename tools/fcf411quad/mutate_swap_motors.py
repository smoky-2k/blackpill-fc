#!/usr/bin/env python3
"""Make deliberately broken copies of the target, to prove the audits catch real mistakes.

Mutants:
  build              M1/M2 pins swapped (PB0 <-> PB1) AND crystal set to 8 MHz. Compiles (DEF_TIM does
                     not validate pin vs channel on F4); pin audit and ELF audit must both report both.
  no_beeper_inverted BEEPER_INVERTED removed (buzzer would be on when it should be off)
  led_inverted       LED0_INVERTED added (PC13 is active low)
  spi2               USE_SPI_DEVICE_2 added (driver default pins PB12-PB15 are reserved)
  dshot              config.c selects PWM_TYPE_DSHOT300 (ESCs are standard PWM only)

Usage: mutate_swap_motors.py <mutant> <good target dir> <mutant target dir>
"""
import re
import shutil
import sys
from pathlib import Path

MUTANTS = ("build", "no_beeper_inverted", "led_inverted", "spi2", "dshot")


def sub_once(text, old, new, what):
    if text.count(old) != 1:
        sys.exit("mutation %s failed: %r found %d times" % (what, old, text.count(old)))
    return text.replace(old, new)


def main():
    mutant, src, dst = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
    if mutant not in MUTANTS:
        sys.exit("unknown mutant %s; choose from %s" % (mutant, ", ".join(MUTANTS)))
    dst.mkdir(parents=True, exist_ok=True)
    for name in ("CMakeLists.txt", "target.h", "target.c", "config.c"):
        shutil.copyfile(src / name, dst / name)
    th, tc, cc, cm = [(dst / n).read_text() for n in ("target.h", "target.c", "config.c", "CMakeLists.txt")]

    if mutant == "build":
        tc = sub_once(tc, "DEF_TIM(TIM3, CH3, PB0,", "DEF_TIM(TIM3, CH3, @PB1@,", mutant)
        tc = sub_once(tc, "DEF_TIM(TIM3, CH4, PB1,", "DEF_TIM(TIM3, CH4, PB0,", mutant).replace("@PB1@", "PB1")
        cm = sub_once(cm, "HSE_MHZ 25", "HSE_MHZ 8", mutant)
        desc = "M1 TIM3_CH3 -> PB1, M2 TIM3_CH4 -> PB0, HSE_MHZ 25 -> 8"
    elif mutant == "no_beeper_inverted":
        th = re.sub(r"^#define BEEPER_INVERTED.*\n", "", th, count=1, flags=re.M)
        desc = "BEEPER_INVERTED removed"
    elif mutant == "led_inverted":
        th = sub_once(th, "#define LED0 ", "#define LED0_INVERTED\n#define LED0 ", mutant)
        desc = "LED0_INVERTED added"
    elif mutant == "spi2":
        th = sub_once(th, "#define USE_SPI_DEVICE_1\n", "#define USE_SPI_DEVICE_1\n#define USE_SPI_DEVICE_2\n", mutant)
        desc = "USE_SPI_DEVICE_2 added"
    elif mutant == "dshot":
        cc = sub_once(cc, "PWM_TYPE_STANDARD", "PWM_TYPE_DSHOT300", mutant)
        desc = "config.c motorPwmProtocol = PWM_TYPE_DSHOT300"

    for n, t in (("target.h", th), ("target.c", tc), ("config.c", cc), ("CMakeLists.txt", cm)):
        (dst / n).write_text(t)
    if all((dst / n).read_bytes() == (src / n).read_bytes() for n in ("target.h", "target.c", "config.c", "CMakeLists.txt")):
        sys.exit("mutation %s failed: no change" % mutant)
    print("mutant '%s' written to %s: %s" % (mutant, dst, desc))


if __name__ == "__main__":
    main()
