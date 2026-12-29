# Source

These are readable copies of the files this project adds to INAV 7.1.2, in the same folders they use in the INAV source tree.

| Path | What it is |
|---|---|
| [`main/target/FCF411QUAD`](main/target/FCF411QUAD) | Board definition: pins, timers, sensors, serial ports and defaults |
| [`main/drivers/compass`](main/drivers/compass) | QMC5883P compass driver, copied unchanged from [iNavFlight/inav#10994](https://github.com/iNavFlight/inav/pull/10994) |

**They do not build on their own.** To build the firmware, apply [`patches/fcf411quad_qmc5883p.patch`](../patches/fcf411quad_qmc5883p.patch) to INAV 7.1.2. The patch also contains the small edits to existing INAV files that register the driver. If the two ever differ, the patch is correct.
