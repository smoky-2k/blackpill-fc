/*
 * lto-make: shim for xPack arm-none-eabi-gcc 10.3.1 lto-wrapper on Windows.
 *
 * With -flto=auto, lto-wrapper fails to count CPUs under MinGW and runs "make -f x.mk -j0 all".
 * GNU make 4.4 (current MSYS2) rejects -j0; older make accepted it. This shim replaces -j0 with
 * -j<online CPUs> and runs MSYS2's /usr/bin/make with otherwise identical arguments.
 * Selected through the MAKE environment variable, which lto-wrapper honours.
 */
#include <stdio.h>
#include <string.h>
#include <unistd.h>

int main(int argc, char **argv)
{
    char jobs[32];
    long n = sysconf(_SC_NPROCESSORS_ONLN);
    snprintf(jobs, sizeof(jobs), "-j%ld", n > 0 ? n : 1);

    argv[0] = "/usr/bin/make";
    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "-j0") == 0) {
            argv[i] = jobs;
        }
    }
    execv(argv[0], argv);
    perror("lto-make: execv /usr/bin/make");
    return 127;
}
