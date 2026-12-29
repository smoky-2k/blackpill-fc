#!/usr/bin/env python3
"""Pin audit for the FCF411QUAD target sources.

Fails if a pin is used twice, a reserved pin is used (except the PA2 declaration),
any pin/value differs from the hardware table in expected.py, target.h contains any
#define (with or without a value) that is not on the exact whitelist, or config.c does
not select GPS on USART1 and standard PWM.

Usage: pin_audit.py [target_dir]   (default: src/main/target/FCF411QUAD next to this repo)
"""
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import expected as E  # noqa: E402

PIN_RE = r"P[A-H](?:1[0-5]|[0-9])"


def strip_comments(text):
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return re.sub(r"//[^\n]*", "", text)


def main():
    repo = Path(__file__).resolve().parents[2]
    tdir = Path(sys.argv[1]) if len(sys.argv) > 1 else repo / "src/main/target/FCF411QUAD"
    errors = []

    th = strip_comments((tdir / "target.h").read_text())
    tc = strip_comments((tdir / "target.c").read_text())
    cm = (tdir / "CMakeLists.txt").read_text()

    cc = strip_comments((tdir / "config.c").read_text())

    # every #define, with or without a value
    defines = {}
    for name, value in re.findall(r"^[ \t]*#[ \t]*define[ \t]+(\w+)[ \t]*(.*?)[ \t]*$", th, flags=re.M):
        if name in defines:
            errors.append("%s defined twice" % name)
        defines[name] = " ".join(value.split())
    for name in re.findall(r"^[ \t]*#[ \t]*undef[ \t]+(\w+)", th, flags=re.M):
        errors.append("#undef %s not allowed" % name)

    # --- exact whitelist of target.h ------------------------------------------
    for name, val in E.TARGET_H_DEFINES.items():
        if name not in defines:
            errors.append("target.h missing #define %s %s" % (name, val))
        elif defines[name] != val:
            errors.append("target.h %s = '%s', expected '%s'" % (name, defines[name], val))
    for name in sorted(set(defines) - set(E.TARGET_H_DEFINES) - {"#pragma"}):
        why = E.FORBIDDEN_DEFINES.get(name, "not in the hardware table")
        errors.append("target.h unexpected #define %s (%s)" % (name, why))

    # --- config.c -------------------------------------------------------------
    flat = re.sub(r"\s+", "", cc)
    for stmt in E.CONFIG_C_REQUIRED:
        if stmt not in flat:
            errors.append("config.c missing statement: %s" % stmt)
    for bad in ("PWM_TYPE_DSHOT", "PWM_TYPE_MULTISHOT", "PWM_TYPE_ONESHOT", "PWM_TYPE_BRUSHED"):
        if bad in flat:
            errors.append("config.c selects %s; ESCs are standard PWM only" % bad)
    for pin in re.findall(r"\b(%s)\b" % PIN_RE, cc):
        errors.append("config.c uses pin %s" % pin)

    # --- every pin use, by function -----------------------------------------
    uses = []  # (pin, function)
    for name, value in defines.items():
        for pin in re.findall(r"\b(%s)\b" % PIN_RE, value):
            uses.append((pin, name))

    dt = re.findall(r"DEF_TIM\(\s*(\w+)\s*,\s*(\w+)\s*,\s*(\w+)\s*,\s*(\w+)\s*,\s*(\w+)\s*,\s*(\w+)\s*\)", tc)
    for i, (tim, ch, pin, usage, flags, dmavar) in enumerate(dt):
        uses.append((pin, "timerHardware[%d] %s_%s" % (i, tim, ch)))
    for pin in re.findall(r"\b(%s)\b" % PIN_RE, re.sub(r"DEF_TIM\([^)]*\)", "", tc)):
        uses.append((pin, "target.c (outside DEF_TIM)"))

    # --- target.h pins match the table ---------------------------------------
    for name, pin in E.TARGET_H_PINS.items():
        got = defines.get(name)
        if got != pin:
            errors.append("%s = %s, expected %s" % (name, got, pin))
    for pin, name in uses:
        if not name.startswith("timerHardware") and name not in E.TARGET_H_PINS:
            errors.append("unexpected pin define %s = %s" % (name, pin))

    # --- motors ---------------------------------------------------------------
    if len(dt) != len(E.MOTORS):
        errors.append("timerHardware has %d entries, expected %d" % (len(dt), len(E.MOTORS)))
    for i, exp in enumerate(E.MOTORS):
        if i >= len(dt):
            break
        name, tim, ch, pin, _af, _dma = exp
        g_tim, g_ch, g_pin, g_usage, g_flags, g_dmavar = dt[i]
        if (g_tim, g_ch, g_pin) != (tim, ch, pin):
            errors.append("%s is %s %s %s, expected %s %s %s" % (name, g_tim, g_ch, g_pin, tim, ch, pin))
        if g_usage != "TIM_USE_OUTPUT_AUTO":
            errors.append("%s usage %s, expected TIM_USE_OUTPUT_AUTO" % (name, g_usage))
        if g_dmavar != "0":
            errors.append("%s dmavar %s, expected 0 (first DMA option)" % (name, g_dmavar))

    # --- duplicates -----------------------------------------------------------
    by_pin = defaultdict(set)
    for pin, name in uses:
        by_pin[pin].add(name)
    for pin, names in sorted(by_pin.items()):
        if len(names) > 1 and not any(names <= grp for grp in E.SHARED_PIN_GROUPS):
            errors.append("pin %s used more than once: %s" % (pin, ", ".join(sorted(names))))

    # --- reserved / not assignable -------------------------------------------
    for pin, names in sorted(by_pin.items()):
        if pin in E.RESERVED:
            allowed = E.RESERVED_EXCEPTIONS.get(pin)
            bad = sorted(n for n in names if n != allowed)
            if bad:
                errors.append("reserved pin %s used by %s" % (pin, ", ".join(bad)))
        if pin in E.NOT_ASSIGNABLE:
            errors.append("pin %s (%s) assigned to %s" % (pin, E.NOT_ASSIGNABLE[pin], ", ".join(sorted(names))))

    # --- clock ----------------------------------------------------------------
    m = re.search(r"target_stm32f411xe\(\s*FCF411QUAD\s+HSE_MHZ\s+(\d+)", cm)
    if not m or int(m.group(1)) != E.HSE_MHZ:
        errors.append("CMakeLists.txt HSE_MHZ is %s, expected %d" % (m.group(1) if m else "missing", E.HSE_MHZ))

    print("pin audit: %s" % tdir)
    for pin, names in sorted(by_pin.items(), key=lambda kv: (kv[0][1], int(kv[0][2:]))):
        print("  %-5s %s" % (pin, ", ".join(sorted(names))))
    if errors:
        for e in errors:
            print("FAIL: " + e)
        print("pin audit: FAILED (%d problem(s))" % len(errors))
        return 1
    print("pin audit: PASSED (%d pin uses, %d motors)" % (len(uses), len(dt)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
