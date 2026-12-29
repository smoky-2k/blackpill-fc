#!/usr/bin/env python3
"""cppcheck on src/main/target/FCF411QUAD (with INAV headers on the include path).

Fails on any finding located in the target folder. Findings located in upstream INAV
headers pulled in by the includes are printed as out of scope (the target may not edit them).

Usage: run_cppcheck.py [cppcheck.exe] [target_dir] [extra source files...]
Extra files (e.g. the backported QMC5883P driver) are checked too and their findings count as ours.
"""
import subprocess
import sys
from pathlib import Path

repo = Path(__file__).resolve().parents[2]
exe = sys.argv[1] if len(sys.argv) > 1 else r"C:\Program Files\Cppcheck\cppcheck.exe"
tdir = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else repo / "src/main/target/FCF411QUAD"
extra = [Path(a).resolve() for a in sys.argv[3:]]

cmd = [exe, "--enable=warning,style,performance,portability", "--std=c11", "--inline-suppr",
       "--suppress=missingIncludeSystem", "-DSTM32F411xE", "-DSTM32F4",
       "-I", str(tdir), "-I", str(repo / "src/main"),
       "--template={file}|{line}|{severity}|{id}|{message}", str(tdir)] + [str(e) for e in extra]
print("$ " + " ".join('"%s"' % c if " " in c else c for c in cmd))
r = subprocess.run(cmd, capture_output=True, text=True)
print(r.stdout.strip())
ours, upstream = [], []
for line in r.stderr.splitlines():
    parts = line.split("|", 4)
    if len(parts) != 5:
        continue
    f = Path(parts[0]).resolve()
    (ours if (tdir in f.parents or f in extra) else upstream).append(line)

# Reviewed findings in the backported upstream QMC5883P driver, kept byte-identical to PR #10994.
# Style only (const-correctness hints); no behaviour change. Matched on file, severity and id.
ACCEPTED = {
    ("compass_qmc5883p.c", "style", "constParameterCallback"):
        "qmc5883pInit signature is fixed by sensorMagInitFuncPtr (drivers/sensor.h)",
    ("compass_qmc5883p.c", "style", "constParameterPointer"):
        "deviceDetect(magDev_t *) could take const; upstream code kept unchanged",
}
accepted = []
for l in list(ours):
    p = l.split("|", 4)
    why = ACCEPTED.get((Path(p[0]).name, p[2], p[3]))
    if why:
        ours.remove(l)
        accepted.append((l, why))

for l in upstream:
    print("out of scope (upstream INAV file): " + l)
for l, why in accepted:
    print("accepted (reviewed, style only): %s  -- %s" % (l, why))
for l in ours:
    print("FINDING: " + l)
if r.returncode not in (0, 1):
    print("cppcheck failed to run (exit %d)" % r.returncode)
    sys.exit(2)
print("cppcheck: %s (%d finding(s) in target, %d accepted, %d in upstream headers)" % (
    "FAILED" if ours else "PASSED", len(ours), len(accepted), len(upstream)))
sys.exit(1 if ours else 0)
