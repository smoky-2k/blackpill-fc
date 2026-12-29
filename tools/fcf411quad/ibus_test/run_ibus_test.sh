#!/usr/bin/env bash
# Build and run the iBUS parser host test with Cygwin gcc.
# Usage: C:\cygwin64\bin\bash.exe -lc "bash /cygdrive/c/drone/inav/tools/fcf411quad/ibus_test/run_ibus_test.sh"
set -euo pipefail
export PATH=/usr/bin
SRC=/cygdrive/c/drone/inav
OUT=/cygdrive/c/drone/build-cygwin-ibustest
mkdir -p "$OUT"
gcc -std=gnu11 -Wall -Wextra -Werror -O1 \
    -DUSE_SERIALRX_IBUS \
    -I"$SRC/src/test/unit" -I"$SRC/src/main" \
    -o "$OUT/ibus_test.exe" "$SRC/tools/fcf411quad/ibus_test/ibus_test.c"
"$OUT/ibus_test.exe"
