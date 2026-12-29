#!/usr/bin/env python3
"""Binary audit of the built FCF411QUAD firmware ELF (pyelftools).

Reads the initialised values of SystemCoreClock and timerHardware[] straight from the ELF
and checks them against the hardware table: 96 MHz, four outputs in M1-M4 order with the
expected timers, channels, pins, AF2 and DMA streams, and four distinct motor streams.

Usage: elf_audit.py <FCF411QUAD.elf>
"""
import re
import struct
import sys
from pathlib import Path

from elftools.elf.elffile import ELFFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import expected as E  # noqa: E402

# drivers/timer.h:97-106 (STM32F4 branch). Fallback only; offsets are normally read from DWARF.
FALLBACK_LAYOUT = {"size": 20, "tim": 0, "tag": 4, "channelIndex": 5, "output": 6,
                   "ioMode": 7, "alternateFunction": 8, "usageFlags": 12, "dmaTag": 16}
MEMBER_SIZES = {"tim": 4, "tag": 1, "channelIndex": 1, "output": 1, "ioMode": 1,
                "alternateFunction": 1, "usageFlags": 4, "dmaTag": 4}


def find_symbol(elf, name):
    symtab = elf.get_section_by_name(".symtab")
    hits = [s for s in symtab.iter_symbols()
            if s.name == name or s.name.startswith(name + ".lto_priv")]
    hits = [s for s in hits if s["st_size"] > 0]
    if len(hits) != 1:
        raise SystemExit("FAIL: expected exactly one symbol %r, found %s" % (name, [h.name for h in hits]))
    return hits[0]


def read_init_bytes(elf, addr, size):
    """Bytes the image holds for [addr, addr+size): from the section whose VMA covers it."""
    for sec in elf.iter_sections():
        a, n = sec["sh_addr"], sec["sh_size"]
        if sec["sh_type"] == "SHT_PROGBITS" and a <= addr and addr + size <= a + n:
            return sec.name, sec.data()[addr - a: addr - a + size]
    raise SystemExit("FAIL: no PROGBITS section holds 0x%08x (+%d)" % (addr, size))


def dwarf_layout(elf):
    if not elf.has_dwarf_info():
        return None
    dwarf = elf.get_dwarf_info()
    for cu in dwarf.iter_CUs():
        for die in cu.iter_DIEs():
            if die.tag != "DW_TAG_structure_type":
                continue
            name = die.attributes.get("DW_AT_name")
            if not name or name.value != b"timerHardware_s":
                continue
            layout = {"size": die.attributes["DW_AT_byte_size"].value}
            for child in die.iter_children():
                if child.tag == "DW_TAG_member":
                    loc = child.attributes.get("DW_AT_data_member_location")
                    layout[child.attributes["DW_AT_name"].value.decode()] = loc.value if loc else 0
            return layout
    return None


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    errors = []
    with open(sys.argv[1], "rb") as f:
        elf = ELFFile(f)
        if elf["e_machine"] != "EM_ARM" or elf.little_endian is not True:
            raise SystemExit("FAIL: not a little-endian ARM ELF")

        # --- SystemCoreClock ------------------------------------------------
        sym = find_symbol(elf, "SystemCoreClock")
        sec, raw = read_init_bytes(elf, sym["st_value"], 4)
        clock = struct.unpack("<I", raw)[0]
        print("SystemCoreClock @0x%08x (%s) = %d Hz" % (sym["st_value"], sec, clock))
        if clock != E.SYSCLK_HZ:
            errors.append("SystemCoreClock %d, expected %d" % (clock, E.SYSCLK_HZ))

        # SystemCoreClock is a fixed initialiser (N/P only) and cannot reveal a wrong crystal setting.
        # The PLLCFGR word holds M (= HSE MHz), N, P, Q and the HSE source; find it in the clock code.
        want = E.pllcfgr(E.HSE_MHZ)
        others = {E.pllcfgr(h): h for h in (8, 16, 24) if h != E.HSE_MHZ}
        code = []
        symtab = elf.get_section_by_name(".symtab")
        for s in symtab.iter_symbols():
            if s["st_info"]["type"] == "STT_FUNC" and s["st_size"] and \
                    re.match(r"(SystemInit|SetSysClock|systemInit)(\.|$)", s.name):
                # with LTO, SetSysClock() is inlined into INAV's systemInit()
                code.append((s.name, s["st_value"] & ~1, s["st_size"]))
        if not code:
            errors.append("clock functions SystemInit/SetSysClock/systemInit not found in .symtab")
        found, wrong = [], []
        for name, addr, size in code:
            _, blob = read_init_bytes(elf, addr, size)
            for off in range(0, size - 3, 2):
                v = struct.unpack_from("<I", blob, off)[0]
                if v == want:
                    found.append(name)
                elif v in others:
                    wrong.append("%s HSE %d MHz" % (name, others[v]))
        m_div = want & 0x3F
        usb = E.HSE_MHZ * 1_000_000 // m_div * E.PLL_N // E.PLL_Q
        print("PLLCFGR 0x%08x (M=%d N=%d P=%d Q=%d, HSE): found in %s; USB clock %d Hz" % (
            want, m_div, E.PLL_N, E.PLL_P, E.PLL_Q, sorted(set(found)) or "NONE", usb))
        if not found:
            errors.append("PLLCFGR 0x%08x for HSE %d MHz not found in clock code" % (want, E.HSE_MHZ))
        if wrong:
            errors.append("PLLCFGR for another crystal present: %s" % ", ".join(sorted(set(wrong))))
        if usb != 48_000_000:
            errors.append("USB clock %d Hz, expected 48 MHz" % usb)

        # --- timerHardware ----------------------------------------------------
        layout = dwarf_layout(elf)
        source = "DWARF"
        if layout is None:
            layout, source = FALLBACK_LAYOUT, "fallback (drivers/timer.h)"
        missing = [m for m in MEMBER_SIZES if m not in layout]
        if missing:
            raise SystemExit("FAIL: timerHardware_s layout lacks %s" % missing)
        print("timerHardware_s layout from %s: size %d, %s" % (
            source, layout["size"], {k: layout[k] for k in MEMBER_SIZES}))

        sym = find_symbol(elf, "timerHardware")
        count, rem = divmod(sym["st_size"], layout["size"])
        sec, raw = read_init_bytes(elf, sym["st_value"], sym["st_size"])
        print("timerHardware @0x%08x (%s), %d bytes = %d entries" % (sym["st_value"], sec, sym["st_size"], count))
        if rem:
            errors.append("timerHardware size %d is not a multiple of %d" % (sym["st_size"], layout["size"]))
        if count != len(E.MOTORS):
            errors.append("timerHardware has %d entries, expected %d" % (count, len(E.MOTORS)))

        fmt = {1: "<B", 4: "<I"}
        streams = []
        for i in range(min(count, len(E.MOTORS))):
            ent = raw[i * layout["size"]:(i + 1) * layout["size"]]
            v = {m: struct.unpack_from(fmt[sz], ent, layout[m])[0] for m, sz in MEMBER_SIZES.items()}
            name, tim, ch, pin, af, dma = E.MOTORS[i]
            got_dma = ((v["dmaTag"] >> 12) & 0x3, (v["dmaTag"] >> 8) & 0xF, v["dmaTag"] & 0xFF)
            got_tim = {b: t for t, b in E.TIMER_BASE.items()}.get(v["tim"], "0x%08x" % v["tim"])
            print("  [%d] %s: %s CH%d %s AF%d DMA%d S%d Ch%d usage=0x%x" % (
                i, name, got_tim, v["channelIndex"] + 1, E.tag_to_pin(v["tag"]),
                v["alternateFunction"], got_dma[0], got_dma[1], got_dma[2], v["usageFlags"]))
            checks = [
                ("timer", v["tim"], E.TIMER_BASE[tim]),
                ("channel index", v["channelIndex"], E.CHANNEL_INDEX[ch]),
                ("pin", E.tag_to_pin(v["tag"]), pin),
                ("alternate function", v["alternateFunction"], af),
                ("DMA (dma, stream, channel)", got_dma, dma),
                ("motor usage flag", bool(v["usageFlags"] & E.TIM_USE_MOTOR), True),
            ]
            for what, got, exp in checks:
                if got != exp:
                    errors.append("%s %s is %s, expected %s" % (name, what, got, exp))
            streams.append(got_dma[:2])
        if len(set(streams)) != len(streams):
            errors.append("motor DMA streams not all different: %s" % streams)

        # --- I2C device registry (baro + compasses on I2C1) ----------------------
        for name, addr in sorted(E.I2C_DEVICES.items()):
            try:
                sym = find_symbol(elf, name)
            except SystemExit:
                errors.append("%s missing from the ELF (driver not compiled in)" % name)
                continue
            if sym["st_size"] != 12:
                errors.append("%s size %d, expected 12 (busDeviceDescriptor_t)" % (name, sym["st_size"]))
                continue
            _, ent = read_init_bytes(elf, sym["st_value"], 12)
            bus_type, bus, got = ent[4], ent[9], ent[10]
            print("  %-26s busType %d, I2C bus index %d, address 0x%02X" % (name, bus_type, bus, got))
            if (bus_type, bus, got) != (E.BUSTYPE_I2C, E.I2CDEV_1, addr):
                errors.append("%s is busType %d bus %d addr 0x%02X, expected I2C1 addr 0x%02X" % (
                    name, bus_type, bus, got, addr))

    if errors:
        for e in errors:
            print("FAIL: " + e)
        print("ELF audit: FAILED (%d problem(s))" % len(errors))
        return 1
    print("ELF audit: PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
