#!/usr/bin/env bash
# Unit tests in Cygwin: cmake -DTOOLCHAIN=none + ninja check, in a build folder used only by Cygwin.
# Usage (from Windows): C:\cygwin64\bin\bash.exe -lc "bash /cygdrive/c/drone/inav/tools/fcf411quad/cygwin_unit_tests.sh"
set -euo pipefail
export PATH=/usr/bin
SRC=/cygdrive/c/drone/inav
BUILD=/cygdrive/c/drone/build-cygwin-unittest
mkdir -p "$BUILD"
cd "$BUILD"
if [ ! -f build.ninja ]; then
    cmake -GNinja -DTOOLCHAIN=none "$SRC"
fi
ninja check
