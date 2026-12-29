/*
 * Host test of INAV 7.1.2's iBUS receiver parser (src/main/rx/ibus.c), compiled unchanged.
 * ibus.c is #included so its static ISR callback and frame-status functions can be driven
 * byte by byte with a fake microsecond clock. Only serial-port plumbing is stubbed.
 *
 * Cases: port opened RX-only / 115200 / not inverted, valid frame, bad checksum, truncated frame,
 *        resynchronisation after noise, and the documented gap: no failsafe status exists in the parser.
 * Not covered: iBUS telemetry (USE_TELEMETRY_IBUS paths), which this aircraft does not use.
 */
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "platform.h"  /* src/test/unit/platform.h (host MCU stand-ins) */
typedef struct { void *test; } USART_TypeDef;  /* referenced by drivers/serial_uart.h, absent from the test platform.h */

#include "rx/ibus.c"   /* code under test, unmodified */

/* ---- stubs ------------------------------------------------------------- */
static timeUs_t fakeNow = 1000000;
timeUs_t micros(void) { return fakeNow; }

static serialPortConfig_t fakePortConfig;
static serialPort_t fakePort;
serialPortConfig_t *findSerialPortConfig(serialPortFunction_e function) { (void)function; return &fakePortConfig; }
bool isSerialPortShared(const serialPortConfig_t *portConfig, uint32_t functionMask, serialPortFunction_e sharedWithFunction)
{ (void)portConfig; (void)functionMask; (void)sharedWithFunction; return false; }
static uint32_t openedBaud;
static portMode_t openedMode;
static portOptions_t openedOptions;
static serialPortFunction_e openedFunction;
serialPort_t *openSerialPort(serialPortIdentifier_e identifier, serialPortFunction_e function,
                             serialReceiveCallbackPtr rxCallback, void *rxCallbackData, uint32_t baudrate,
                             portMode_t mode, portOptions_t options)
{
    (void)identifier; (void)rxCallback; (void)rxCallbackData;
    openedFunction = function; openedBaud = baudrate; openedMode = mode; openedOptions = options;
    return &fakePort;
}
/* Telemetry hooks: referenced only when USE_TELEMETRY(_IBUS) is defined. */
uint8_t respondToIbusRequest(uint8_t ibusPacket[static IBUS_RX_BUF_LEN]) { (void)ibusPacket; return 0; }
void initSharedIbusTelemetry(serialPort_t *port) { (void)port; }

/* ---- helpers ----------------------------------------------------------- */
static int failures;
#define CHECK(cond, ...) do { if (!(cond)) { failures++; printf("    FAIL line %d: ", __LINE__); printf(__VA_ARGS__); printf("\n"); } } while (0)

static rxRuntimeConfig_t rt;

static void sendByte(uint8_t b)          { fakeNow += 87; ibusDataReceive(b, NULL); }   /* ~1 byte @115200 */
static void sendBytes(const uint8_t *p, int n) { for (int i = 0; i < n; i++) sendByte(p[i]); }
static void frameGap(void)               { fakeNow += 4000; }                           /* iA6B sends every ~7 ms */

/* Build a 32-byte iA6B channel frame: 0x20 0x40, 14 x LE16 channels, LE16 checksum (0xFFFF - sum). */
static void buildFrame(uint8_t *f, const uint16_t *ch)
{
    f[0] = 0x20; f[1] = 0x40;
    for (int i = 0; i < 14; i++) { f[2 + 2 * i] = ch[i] & 0xFF; f[3 + 2 * i] = ch[i] >> 8; }
    uint16_t sum = 0xFFFF;
    for (int i = 0; i < 30; i++) sum -= f[i];
    f[30] = sum & 0xFF; f[31] = sum >> 8;
}

static void checkChannels(const uint16_t *ch, const char *what)
{
    for (int i = 0; i < 14; i++) {
        uint16_t got = rt.rcReadRawFn(&rt, i);
        CHECK(got == ch[i], "%s: channel %d = %u, expected %u", what, i + 1, got, ch[i]);
    }
}

static const uint16_t chA[14] = {1500, 1500, 1000, 1500, 1900, 1250, 1500, 1500, 1500, 1500, 1500, 1500, 1500, 1500};
static const uint16_t chB[14] = {1100, 1900, 1400, 1600, 1000, 2000, 1300, 1700, 1500, 1500, 1500, 1500, 1500, 1500};

static int runCase(const char *name, void (*fn)(void))
{
    int before = failures;
    fn();
    printf("  %-46s%s\n", name, failures == before ? "PASS" : "FAIL");
    return failures == before;
}

/* ---- cases ------------------------------------------------------------- */
static void caseValid(void)
{
    uint8_t f[32]; buildFrame(f, chA);
    frameGap(); sendBytes(f, 32);
    CHECK(rt.rcFrameStatusFn(&rt) == RX_FRAME_COMPLETE, "valid frame not reported complete");
    checkChannels(chA, "valid frame");
    CHECK(rt.rcFrameStatusFn(&rt) == RX_FRAME_PENDING, "same frame reported twice");
}

static void caseBadChecksum(void)
{
    uint8_t f[32]; buildFrame(f, chB);
    f[31] ^= 0x5A;                                     /* corrupt checksum high byte */
    frameGap(); sendBytes(f, 32);
    CHECK(rt.rcFrameStatusFn(&rt) == RX_FRAME_PENDING, "bad-checksum frame accepted");
    checkChannels(chA, "after bad checksum (must keep previous values)");

    buildFrame(f, chB); f[10] ^= 0x01;                 /* corrupt payload, checksum now wrong */
    frameGap(); sendBytes(f, 32);
    CHECK(rt.rcFrameStatusFn(&rt) == RX_FRAME_PENDING, "corrupted-payload frame accepted");
    checkChannels(chA, "after corrupted payload");
}

static void caseTruncated(void)
{
    uint8_t f[32]; buildFrame(f, chB);
    frameGap(); sendBytes(f, 20);                      /* frame cut off after 20 bytes */
    CHECK(rt.rcFrameStatusFn(&rt) == RX_FRAME_PENDING, "truncated frame reported");
    checkChannels(chA, "after truncated frame");
    frameGap(); sendBytes(f, 32);                      /* next full frame after the gap */
    CHECK(rt.rcFrameStatusFn(&rt) == RX_FRAME_COMPLETE, "frame after truncation not decoded");
    checkChannels(chB, "frame after truncation");
}

static void caseResync(void)
{
    /* Noise with no frame gap: bytes that are not a sync byte are dropped at position 0. */
    static const uint8_t noise[] = {0xFF, 0x13, 0x00, 0xA7, 0x99, 0x3C, 0xEE, 0x01};
    uint8_t f[32]; buildFrame(f, chA);
    frameGap(); sendBytes(noise, sizeof(noise)); sendBytes(f, 32);
    CHECK(rt.rcFrameStatusFn(&rt) == RX_FRAME_COMPLETE, "frame directly after noise not decoded");
    checkChannels(chA, "after leading noise");

    /* False sync: a burst starting with 0x20 fills a whole bogus frame (checksum fails),
       then the next real frame after the inter-frame gap must decode. */
    uint8_t junk[32]; for (int i = 0; i < 32; i++) junk[i] = (uint8_t)(0x20 + 37 * i);
    frameGap(); sendBytes(junk, 32);
    CHECK(rt.rcFrameStatusFn(&rt) == RX_FRAME_PENDING, "false-sync junk accepted");
    buildFrame(f, chB);
    frameGap(); sendBytes(f, 32);
    CHECK(rt.rcFrameStatusFn(&rt) == RX_FRAME_COMPLETE, "frame after false sync not decoded");
    checkChannels(chB, "after false sync");

    /* Noise inside a frame (byte dropped -> 31 bytes then gap): rejected, then recovery. */
    buildFrame(f, chA);
    frameGap(); sendBytes(f, 15); sendBytes(f + 16, 16);
    CHECK(rt.rcFrameStatusFn(&rt) == RX_FRAME_PENDING, "frame with dropped byte accepted");
    frameGap(); sendBytes(f, 32);
    CHECK(rt.rcFrameStatusFn(&rt) == RX_FRAME_COMPLETE, "frame after dropped byte not decoded");
    checkChannels(chA, "after dropped byte");
}

static void caseNoFailsafeFlag(void)
{
    /* Documents the known gap: with the link silent, the parser never reports RX_FRAME_FAILSAFE.
       Link-loss detection must come from the receiver failsafe (CH6 ~1250 us) or INAV's RX timeout. */
    fakeNow += 2000000;
    for (int i = 0; i < 100; i++) {
        uint8_t s = rt.rcFrameStatusFn(&rt);
        CHECK(!(s & RX_FRAME_FAILSAFE), "unexpected failsafe flag from iBUS parser");
    }
    checkChannels(chA, "silent link keeps last values");
}

int main(void)
{
    rxConfig_t cfg; memset(&cfg, 0, sizeof(cfg));
    memset(&rt, 0, sizeof(rt));
    if (!ibusInit(&cfg, &rt)) { printf("ibusInit failed\n"); return 1; }
    printf("iBUS parser tests (src/main/rx/ibus.c, unmodified), channels reported: %d\n", rt.channelCount);
    printf("  port opened: function 0x%x, %u baud, mode %d, options 0x%x\n",
           (unsigned)openedFunction, (unsigned)openedBaud, (int)openedMode, (unsigned)openedOptions);

    int passed = 0, total = 0;
    /* Default config (halfDuplex AUTO, port not shared): RX only, 115200, not inverted (ibus.c:236-243). */
    total++;
    {
        int before = failures;
        CHECK(openedFunction == FUNCTION_RX_SERIAL, "port function 0x%x, expected FUNCTION_RX_SERIAL", (unsigned)openedFunction);
        CHECK(openedBaud == 115200, "baud %u, expected 115200", (unsigned)openedBaud);
        CHECK(openedMode == MODE_RX, "mode %d, expected MODE_RX (receive only, PA2 unused)", (int)openedMode);
        CHECK(openedOptions == SERIAL_NOT_INVERTED, "options 0x%x, expected SERIAL_NOT_INVERTED", (unsigned)openedOptions);
        printf("  %-46s%s\n", "port: RX only, 115200, not inverted", failures == before ? "PASS" : "FAIL");
        passed += failures == before;
    }
    total++; passed += runCase("valid frame", caseValid);
    total++; passed += runCase("bad checksum", caseBadChecksum);
    total++; passed += runCase("truncated frame", caseTruncated);
    total++; passed += runCase("resynchronisation after noise", caseResync);
    total++; passed += runCase("no failsafe flag on silent link (documented)", caseNoFailsafeFlag);

    printf("iBUS tests: %d/%d passed%s\n", passed, total, failures ? " -- FAILED" : "");
    return failures ? 1 : 0;
}
