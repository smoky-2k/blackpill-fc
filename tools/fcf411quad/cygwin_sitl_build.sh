#!/usr/bin/env bash
# Build INAV SITL in Cygwin (cmake -GNinja -DSITL=ON), in a build folder used only by Cygwin.
set -euo pipefail
export PATH=/usr/bin
SRC=/cygdrive/c/drone/inav
BUILD=/cygdrive/c/drone/build-cygwin-sitl
mkdir -p "$BUILD"
cd "$BUILD"
if [ ! -f build.ninja ]; then
    cmake -GNinja -DSITL=ON "$SRC"
fi
# Build the executable target only. The default 'all' also runs INAV's SITL copy target, after
# which this CMake/Ninja combination invokes clean_SITL ('ninja clean', cmake/sitl.cmake:153-160)
# on a no-op rebuild and deletes bin/SITL.elf.exe.
ninja SITL.elf
ls -l "$BUILD"/bin/SITL.elf.exe
