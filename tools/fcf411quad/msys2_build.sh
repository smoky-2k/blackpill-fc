#!/usr/bin/env bash
# Firmware build in the MSYS2 MSYS shell (not Git Bash, not Cygwin).
# Usage: msys2_build.sh <ninja target...>
#   SRC_DIR   INAV source tree   (default /drone/inav)
#   BUILD_DIR build folder       (default $SRC_DIR/build)
#
# Environment-only workarounds (no INAV source change):
# - The firmware link line is ~39 KB, over the 32 KB Windows CreateProcess limit, so CMake uses
#   response files. Native arm-none-eabi-gcc does not get MSYS path conversion inside response
#   files, so the tree is reached through the fstab mount "C:/drone /drone" (C:\msys64\etc\fstab):
#   "/drone/inav/..." is the same folder for MSYS2 tools and for native Windows tools on drive C.
# - MAKE=lto-make: xPack's MinGW lto-wrapper detects 0 CPUs under -flto=auto and runs 'make -j0',
#   which MSYS2's make 4.4 rejects. The shim swaps -j0 for -j<cpus>; only LTRANS parallelism
#   changes, not the generated code.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
export PATH=/drone/xpack/xpack-arm-none-eabi-gcc-10.3.1-2.3/bin:/usr/bin
SRC_DIR=${SRC_DIR:-/drone/inav}
BUILD_DIR=${BUILD_DIR:-$SRC_DIR/build}
case "$SRC_DIR$BUILD_DIR" in
    /drone/*/drone/*) ;;
    *) echo "SRC_DIR and BUILD_DIR must be under the /drone mount" >&2; exit 2 ;;
esac
mount | grep -q '^C:/drone on /drone ' || { echo "missing fstab mount: C:/drone /drone" >&2; exit 2; }

mkdir -p "$BUILD_DIR"
cd "$BUILD_DIR"
if [ ! -f build.ninja ]; then
    cmake -GNinja -DCMAKE_NINJA_FORCE_RESPONSE_FILE=ON "$SRC_DIR" > cmake_configure.log 2>&1 \
        || { tail -40 cmake_configure.log; exit 1; }
fi
SHIM="$BUILD_DIR/lto-make.exe"
if [ ! -x "$SHIM" ] || [ "$HERE/lto-make.c" -nt "$SHIM" ]; then
    gcc -O2 -Wall -o "$SHIM" "$HERE/lto-make.c"
fi
MAKE="$(cygpath -m "$SHIM")" ninja "$@"
