/*
 * Host test of the backported QMC5883P compass driver (src/main/drivers/compass/compass_qmc5883p.c,
 * copied unchanged from upstream INAV PR #10994). The driver is #included so its static init/read
 * functions can be driven against a register-level model of the chip. Only the bus layer is stubbed.
 *
 * Cases: detect on ID 0x80; no detect on wrong ID (0xFF, QMC5883L-like) or on NACK; reset is written
 *        before the ID read; init register values; read rejected when DRDY=0 (axes zeroed);
 *        read with DRDY=1 applies the documented CW270FLIP mapping (X=-y, Y=-x, Z=-z);
 *        int16 extremes do not overflow incorrectly.
 * Not covered: real I2C timing, the chip's analogue behaviour, heading on the aircraft (bench test).
 */
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "platform.h"   /* src/test/unit/platform.h (host MCU stand-ins) */
#define USE_MAG_QMC5883P
/* MCU types referenced by drivers/dma.h and bus headers, absent from the test platform.h */
typedef struct { void *test; } DMA_TypeDef;

#include "drivers/compass/compass_qmc5883p.c"   /* code under test, unmodified */

/* ---- register-level chip model ------------------------------------------ */
static uint8_t regs[0x30];
static bool chipPresent;
static int writeLog[16][2];
static int writeCount;
static bool resetBeforeIdRead;
static bool sawReset;

static void chipPowerOn(uint8_t id)
{
    memset(regs, 0, sizeof(regs));
    regs[0x00] = id;
    chipPresent = true;
    writeCount = 0;
    sawReset = false;
    resetBeforeIdRead = false;
}

static busDevice_t fakeBus;
busDevice_t *busDeviceInit(busType_e bus, devHardwareType_e hw, uint8_t tag, resourceOwner_e owner)
{
    (void)bus; (void)tag; (void)owner;
    return hw == DEVHW_QMC5883P ? &fakeBus : NULL;
}
void busDeviceDeInit(busDevice_t *dev) { (void)dev; }
void delay(timeMs_t ms) { (void)ms; }

bool busWrite(const busDevice_t *dev, uint8_t reg, uint8_t data)
{
    (void)dev;
    if (!chipPresent) return false;
    if (writeCount < 16) { writeLog[writeCount][0] = reg; writeLog[writeCount][1] = data; writeCount++; }
    if (reg == 0x0B && (data & 0x80)) {           /* soft reset: registers back to default, ID kept */
        uint8_t id = regs[0x00];
        memset(regs, 0, sizeof(regs));
        regs[0x00] = id;
        sawReset = true;
        return true;
    }
    if (reg < sizeof(regs)) regs[reg] = data;
    return true;
}
bool busRead(const busDevice_t *dev, uint8_t reg, uint8_t *data)
{
    (void)dev;
    if (!chipPresent) return false;
    if (reg == 0x00 && sawReset) resetBeforeIdRead = true;
    *data = regs[reg];
    return true;
}
bool busReadBuf(const busDevice_t *dev, uint8_t reg, uint8_t *data, uint8_t length)
{
    (void)dev;
    if (!chipPresent) return false;
    memcpy(data, &regs[reg], length);
    return true;
}

static void setSample(int16_t x, int16_t y, int16_t z, bool drdy)
{
    regs[0x01] = (uint8_t)x; regs[0x02] = (uint8_t)((uint16_t)x >> 8);
    regs[0x03] = (uint8_t)y; regs[0x04] = (uint8_t)((uint16_t)y >> 8);
    regs[0x05] = (uint8_t)z; regs[0x06] = (uint8_t)((uint16_t)z >> 8);
    regs[0x09] = drdy ? 0x01 : 0x00;
}

/* ---- test helpers -------------------------------------------------------- */
static int failures;
#define CHECK(cond, ...) do { if (!(cond)) { failures++; printf("    FAIL: " __VA_ARGS__); printf("\n"); } } while (0)

static int runCase(const char *name, void (*fn)(void))
{
    int before = failures;
    fn();
    printf("  %-56s%s\n", name, failures == before ? "PASS" : "FAIL");
    return failures == before;
}

/* ---- cases ---------------------------------------------------------------- */
static void caseDetect(void)
{
    magDev_t mag; memset(&mag, 0, sizeof(mag));
    chipPowerOn(0x80);
    CHECK(qmc5883pDetect(&mag), "chip with ID 0x80 not detected");
    CHECK(resetBeforeIdRead, "soft reset (0x0B=0x80) not written before the ID read");
    CHECK(mag.init == qmc5883pInit && mag.read == qmc5883pRead, "init/read hooks not installed");
}

static void caseWrongId(void)
{
    magDev_t mag; memset(&mag, 0, sizeof(mag));
    chipPowerOn(0xFF);
    CHECK(!qmc5883pDetect(&mag), "chip with ID 0xFF detected as QMC5883P");
}

static void caseAbsent(void)
{
    magDev_t mag; memset(&mag, 0, sizeof(mag));
    chipPowerOn(0x80);
    chipPresent = false;
    CHECK(!qmc5883pDetect(&mag), "absent chip (NACK) detected");
}

static void caseInit(void)
{
    magDev_t mag; memset(&mag, 0, sizeof(mag));
    chipPowerOn(0x80);
    CHECK(qmc5883pDetect(&mag), "detect failed");
    writeCount = 0;
    CHECK(mag.init(&mag), "init returned false");
    /* reset, sign magic, range 8 G, continuous 200 Hz OSR1=8 OSR2=8 */
    const int expect[4][2] = { {0x0B, 0x80}, {0x29, 0x06}, {0x0B, 0x08}, {0x0A, 0xCF} };
    CHECK(writeCount == 4, "init wrote %d registers, expected 4", writeCount);
    for (int i = 0; i < 4 && i < writeCount; i++) {
        CHECK(writeLog[i][0] == expect[i][0] && writeLog[i][1] == expect[i][1],
              "write %d: reg 0x%02X=0x%02X, expected 0x%02X=0x%02X",
              i, writeLog[i][0], writeLog[i][1], expect[i][0], expect[i][1]);
    }
}

static void caseNoDataReady(void)
{
    magDev_t mag; memset(&mag, 0, sizeof(mag));
    chipPowerOn(0x80);
    CHECK(qmc5883pDetect(&mag) && mag.init(&mag), "detect/init failed");
    mag.magADCRaw[0] = mag.magADCRaw[1] = mag.magADCRaw[2] = 1234;
    setSample(100, -200, 300, false);
    CHECK(!mag.read(&mag), "read returned true with DRDY=0");
    CHECK(mag.magADCRaw[0] == 0 && mag.magADCRaw[1] == 0 && mag.magADCRaw[2] == 0,
          "axes not zeroed on rejected read: %d %d %d", mag.magADCRaw[0], mag.magADCRaw[1], mag.magADCRaw[2]);
}

static void caseAxisMapping(void)
{
    magDev_t mag; memset(&mag, 0, sizeof(mag));
    chipPowerOn(0x80);
    CHECK(qmc5883pDetect(&mag) && mag.init(&mag), "detect/init failed");
    setSample(100, -200, 300, true);
    CHECK(mag.read(&mag), "read returned false with DRDY=1");
    /* CW270FLIP at readout: X = -y, Y = -x, Z = -z */
    CHECK(mag.magADCRaw[0] == 200 && mag.magADCRaw[1] == -100 && mag.magADCRaw[2] == -300,
          "raw %d %d %d, expected 200 -100 -300", mag.magADCRaw[0], mag.magADCRaw[1], mag.magADCRaw[2]);
}

static void caseExtremes(void)
{
    magDev_t mag; memset(&mag, 0, sizeof(mag));
    chipPowerOn(0x80);
    CHECK(qmc5883pDetect(&mag) && mag.init(&mag), "detect/init failed");
    setSample(32767, -32767, 0, true);
    CHECK(mag.read(&mag), "read failed");
    CHECK(mag.magADCRaw[0] == 32767 && mag.magADCRaw[1] == -32767 && mag.magADCRaw[2] == 0,
          "raw %d %d %d, expected 32767 -32767 0", mag.magADCRaw[0], mag.magADCRaw[1], mag.magADCRaw[2]);
}

int main(void)
{
    printf("QMC5883P driver tests (drivers/compass/compass_qmc5883p.c, unmodified backport of PR #10994)\n");
    int passed = 0, total = 0;
    total++; passed += runCase("detect: ID 0x80, reset written before ID read", caseDetect);
    total++; passed += runCase("no detect: wrong ID 0xFF", caseWrongId);
    total++; passed += runCase("no detect: chip absent (NACK)", caseAbsent);
    total++; passed += runCase("init: reset, 0x29=0x06, 8 G range, 200 Hz continuous", caseInit);
    total++; passed += runCase("read rejected when DRDY=0, axes zeroed", caseNoDataReady);
    total++; passed += runCase("read: CW270FLIP mapping X=-y Y=-x Z=-z", caseAxisMapping);
    total++; passed += runCase("read: int16 extremes", caseExtremes);
    printf("QMC5883P tests: %d/%d passed%s\n", passed, total, failures ? " -- FAILED" : "");
    return failures ? 1 : 0;
}
