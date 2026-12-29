#!/usr/bin/env python3
"""CLI test in INAV 7.1.2 SITL (Cygwin build).

Starts SITL with a fresh EEPROM, connects to TCP 5760 (UART1), enters the CLI with '#',
sends every line of cli_stage_a.txt then cli_stage_b.txt except 'save', and fails on any
error/invalid reply. Then reads back mmix, serial, aux and map (and 'get' for every 'set')
and compares them with the files.

Limitation: SITL is INAV's simulator target, not FCF411QUAD. It proves that every CLI line is
accepted by INAV 7.1.2's settings/CLI code and stored as written. It does NOT prove anything about
FCF411QUAD's pins, timers or UART numbering on the real board. Steps 2-3 (pin and ELF audits) and
the bench checklist cover those.

Usage: sitl_cli_test.py <SITL.elf.exe> <cygwin bin dir> <work dir>
"""
import os
import re
import socket
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CLI_FILES = [HERE / "cli_stage_a.txt", HERE / "cli_stage_b.txt"]
PORT = 5760        # UART1: CLI session
MSP_PORT = 5761    # UART2: MSP read-back of the serial config

# io/serial.c:104 baudRates[], indexed by baudRate_e
BAUD_RATES = [0, 1200, 2400, 4800, 9600, 19200, 38400, 57600, 115200, 230400, 250000,
              460800, 921600, 1000000, 1500000, 2000000, 2470000]
MSP2_COMMON_SERIAL_CONFIG = 0x1009  # msp/msp_protocol_v2_common.h:29


def crc8_dvb_s2(data):
    crc = 0
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = ((crc << 1) ^ 0xD5) & 0xFF if crc & 0x80 else (crc << 1) & 0xFF
    return crc


def msp2_request(sock, cmd, timeout=5.0):
    body = bytes([0]) + cmd.to_bytes(2, "little") + (0).to_bytes(2, "little")
    sock.sendall(b"$X<" + body + bytes([crc8_dvb_s2(body)]))
    buf, end = b"", time.time() + timeout
    sock.settimeout(0.2)
    while time.time() < end:
        try:
            chunk = sock.recv(4096)
        except socket.timeout:
            continue
        if not chunk:
            raise ConnectionError("MSP port closed")
        buf += chunk
        i = buf.find(b"$X")
        if i >= 0 and len(buf) >= i + 8:
            size = int.from_bytes(buf[i + 6:i + 8], "little")
            if len(buf) >= i + 9 + size:
                if buf[i + 2:i + 3] != b">":
                    raise ValueError("MSP error reply %r" % buf[i:i + 9 + size])
                frame = buf[i + 3:i + 8 + size]
                if crc8_dvb_s2(frame) != buf[i + 8 + size]:
                    raise ValueError("MSP CRC mismatch")
                if int.from_bytes(frame[1:3], "little") != cmd:
                    raise ValueError("MSP reply for wrong command")
                return frame[5:]
    raise TimeoutError("no MSP reply to 0x%04x" % cmd)


def msp_serial_config(port):
    """{id: [functionMask, msp, gps, telemetry, peripheral baud]} from fc/fc_msp.c:1055-1066."""
    with socket.create_connection(("127.0.0.1", port), timeout=2) as s:
        payload = msp2_request(s, MSP2_COMMON_SERIAL_CONFIG)
    out = {}
    for k in range(0, len(payload) - len(payload) % 9, 9):
        ident = payload[k]
        mask = int.from_bytes(payload[k + 1:k + 5], "little")
        bauds = [BAUD_RATES[b] for b in payload[k + 5:k + 9]]
        out[str(ident)] = [str(mask)] + [str(b) for b in bauds]
    return out
BAD_REPLY = re.compile(r"error|invalid|unknown|not found|out of range|bad|unsupported", re.I)


class Cli:
    def __init__(self, sock):
        self.s = sock
        self.s.settimeout(0.2)
        self.t0 = time.time()

    def read_until_prompt(self, timeout=10.0):
        buf = b""
        end = time.time() + timeout
        while time.time() < end:
            try:
                chunk = self.s.recv(65536)
            except socket.timeout:
                continue
            if not chunk:
                raise ConnectionError("SITL closed the TCP connection %.2f s after connect; got %r"
                                      % (time.time() - self.t0, buf[-400:]))
            buf += chunk
            if buf.endswith(b"\r\n# ") or buf.endswith(b"\n# ") or buf == b"# ":
                if os.environ.get("SITL_CLI_DEBUG"):
                    print("    [raw %.3f] %r" % (time.time() - self.t0, buf[-70:]))
                return buf.decode("ascii", "replace")
        raise TimeoutError("no CLI prompt; got %r" % buf[-400:])

    def cmd(self, line):
        self.s.sendall(line.encode("ascii") + b"\n")
        out = self.read_until_prompt()
        lines = [l.rstrip() for l in out.replace("\r", "").split("\n")]
        # drop echo of the command and the trailing prompt
        lines = [l for l in lines if l and l != "#" and l != "# " and l.strip() != line.strip()]
        return lines


def norm(line):
    return " ".join(line.split())


def fnorm(tokens):
    out = []
    for t in tokens:
        try:
            out.append("%.3f" % float(t))
        except ValueError:
            out.append(t)
    return out


def main():
    if len(sys.argv) != 4:
        print(__doc__)
        return 2
    sitl, cygbin, work = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
    work.mkdir(parents=True, exist_ok=True)
    eeprom = work / "eeprom.bin"
    if eeprom.exists():
        eeprom.unlink()

    env = dict(os.environ)
    env["PATH"] = cygbin + os.pathsep + env["PATH"]   # cygwin1.dll must be reachable
    log = open(work / "sitl_stdout.log", "w")
    proc = subprocess.Popen([str(sitl), "--path=eeprom.bin"], cwd=str(work), env=env,
                            stdout=log, stderr=subprocess.STDOUT)
    errors = []
    try:
        sock = None
        for _ in range(100):
            if proc.poll() is not None:
                raise SystemExit("FAIL: SITL exited early with code %s" % proc.returncode)
            try:
                sock = socket.create_connection(("127.0.0.1", PORT), timeout=1)
                break
            except OSError:
                time.sleep(0.3)
        if sock is None:
            raise SystemExit("FAIL: could not connect to SITL TCP %d" % PORT)
        print("connected to SITL on TCP %d (pid %d)" % (PORT, proc.pid))
        time.sleep(1.0)

        cli = Cli(sock)
        sock.sendall(b"#")
        banner = cli.read_until_prompt(15)
        if "CLI" not in banner:
            errors.append("no CLI banner after '#': %r" % banner[-200:])
        print("entered CLI: %s" % " ".join(banner.split())[:80])

        sent, sets, expected = 0, {}, {"mmix": {}, "serial": {}, "aux": {}, "map": None}
        for f in CLI_FILES:
            print("--- %s" % f.name)
            for raw in f.read_text().splitlines():
                line = raw.strip()
                if not line or line.startswith("#"):
                    continue
                if line == "save":
                    print("  (skipped) save")
                    continue
                reply = cli.cmd(line)
                sent += 1
                bad = [r for r in reply if BAD_REPLY.search(r)]
                status = "ERROR" if bad else "ok"
                print("  %-44s -> %s%s" % (line, status, (" | " + " / ".join(reply))[:110] if reply else ""))
                if bad:
                    errors.append("'%s' replied: %s" % (line, " / ".join(bad)))
                tok = line.split()
                if tok[0] == "set":
                    m = re.match(r"set\s+(\w+)\s*=\s*(.+)$", line)
                    sets[m.group(1)] = m.group(2).strip()
                elif tok[0] == "mmix" and tok[1] != "reset":
                    expected["mmix"][tok[1]] = fnorm(tok[2:])
                elif tok[0] == "serial":
                    expected["serial"][tok[1]] = tok[2:]
                elif tok[0] == "aux":
                    expected["aux"][tok[1]] = tok[2:]
                elif tok[0] == "map":
                    expected["map"] = tok[1]

        print("--- read back")
        got = {}
        for what in ("mmix", "aux"):
            got[what] = {}
            for l in cli.cmd(what):
                t = norm(l).split()
                if t and t[0] == what and len(t) > 2:
                    got[what][t[1]] = fnorm(t[2:]) if what == "mmix" else t[2:]
        # The CLI 'serial' listing is NOT used in SITL: printSerial() (fc/cli.c:751) prints uint32 baud
        # rates with %ld, and common/printf.c:112 formats into char bf[12]. With 64-bit 'long' (Cygwin
        # SITL) garbage upper bits overflow bf and SITL drops the connection. On the 32-bit STM32 the
        # same code is safe. The same live serialConfig() is read over MSP on UART2 instead.
        got["serial"] = msp_serial_config(MSP_PORT)
        print("  serial (via MSP2_COMMON_SERIAL_CONFIG on TCP %d): %s" % (MSP_PORT, got["serial"]))
        for idx, exp in expected["mmix"].items():
            g = got["mmix"].get(idx)
            print("  mmix %s: %s" % (idx, " ".join(g) if g else None))
            if g != exp:
                errors.append("mmix %s read back %s, expected %s" % (idx, g, exp))
        extra = sorted(set(got["mmix"]) - set(expected["mmix"]))
        if extra:
            errors.append("unexpected extra mmix rows %s" % extra)
        for what in ("serial", "aux"):
            for idx, exp in expected[what].items():
                g = got[what].get(idx)
                print("  %s %s: %s" % (what, idx, " ".join(g) if g else None))
                if g != exp:
                    errors.append("%s %s read back %s, expected %s" % (what, idx, g, exp))
        mp = [norm(l) for l in cli.cmd("map") if l.lower().startswith("map")]
        print("  %s" % (mp[0] if mp else "map: no reply"))
        if not mp or not mp[0].split()[1].startswith(expected["map"]):
            errors.append("map read back %s, expected %s" % (mp, expected["map"]))
        feat = " ".join(cli.cmd("feature"))
        print("  feature: %s" % feat[:120])
        if not re.search(r"\bGPS\b", feat) or re.search(r"-GPS\b", feat):
            errors.append("feature GPS not enabled after 'feature GPS'")

        for name, val in sets.items():
            reply = " ".join(cli.cmd("get " + name))
            m = re.search(r"\b%s\s*=\s*(\S+)" % re.escape(name), reply)
            g = m.group(1) if m else None
            if g is None or g.upper() != val.upper():
                errors.append("get %s = %s, expected %s" % (name, g, val))
        print("  get: %d settings compared" % len(sets))
        sock.close()
    finally:
        if proc.poll() is not None:
            print("SITL had exited with code %s (see %s)" % (proc.returncode, work / "sitl_stdout.log"))
        proc.terminate()
        try:
            proc.wait(5)
        except subprocess.TimeoutExpired:
            proc.kill()
        log.close()

    print("sent %d CLI lines (save skipped)" % sent)
    if errors:
        for e in errors:
            print("FAIL: " + e)
        print("SITL CLI test: FAILED (%d problem(s))" % len(errors))
        return 1
    print("SITL CLI test: PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
