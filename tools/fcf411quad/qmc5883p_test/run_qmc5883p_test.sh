#!/usr/bin/env bash
# Build and run the QMC5883P driver host test with Cygwin gcc.
# Usage: C:\cygwin64\bin\bash.exe -lc "bash /cygdrive/c/drone/inav/tools/fcf411quad/qmc5883p_test/run_qmc5883p_test.sh"
set -euo pipefail
export PATH=/usr/bin
SRC=/cygdrive/c/drone/inav
OUT=/cygdrive/c/drone/build-cygwin-qmc5883ptest
mkdir -p "$OUT"
gcc -std=gnu11 -Wall -Wextra -Werror -O1 \
    -I"$SRC/src/test/unit" -I"$SRC/src/main" \
    -o "$OUT/qmc5883p_test.exe" "$SRC/tools/fcf411quad/qmc5883p_test/qmc5883p_test.c"
"$OUT/qmc5883p_test.exe"
