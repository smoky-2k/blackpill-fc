"""FCF411QUAD hardware table (prompt section 2, source of truth). Shared by the audits."""

# target.h define -> pin
TARGET_H_PINS = {
    "LED0": "PC13",
    "BEEPER": "PA15",
    "SPI1_SCK_PIN": "PA5",
    "SPI1_MISO_PIN": "PA6",
    "SPI1_MOSI_PIN": "PA7",
    "MPU9250_CS_PIN": "PA4",
    "MPU6500_CS_PIN": "PA4",
    "I2C1_SCL": "PB8",
    "I2C1_SDA": "PB9",
    "UART1_TX_PIN": "PA9",
    "UART1_RX_PIN": "PA10",
    "UART2_TX_PIN": "PA2",
    "UART2_RX_PIN": "PA3",
    "ADC_CHANNEL_1_PIN": "PA1",
}

# Defines allowed to share one pin because they describe the same physical device.
SHARED_PIN_GROUPS = [
    {"MPU9250_CS_PIN", "MPU6500_CS_PIN"},  # one IMU, two possible WHO_AM_I drivers
]

# Motor outputs in mixer order: (name, timer, channel, pin, AF, (dma, stream, channel))
MOTORS = [
    ("M1", "TIM3", "CH3", "PB0", 2, (1, 7, 5)),
    ("M2", "TIM3", "CH4", "PB1", 2, (1, 2, 5)),
    ("M3", "TIM4", "CH1", "PB6", 2, (1, 0, 2)),
    ("M4", "TIM4", "CH2", "PB7", 2, (1, 3, 2)),
]

# Pins that must stay unused by the target.
RESERVED = {"PA0", "PA2", "PA8", "PB3", "PB4", "PB5", "PB10", "PB13", "PB14", "PB15"}
# PA2 may appear only as this define (UART driver needs a TX pin; nothing is wired).
RESERVED_EXCEPTIONS = {"PA2": "UART2_TX_PIN"}
# Wired to fixed functions outside target.h; must not be assigned to anything.
NOT_ASSIGNABLE = {"PB12": "IMU INT (unused by INAV 7.1.2)",
                  "PA11": "USB DM", "PA12": "USB DP",
                  "PA13": "SWDIO", "PA14": "SWCLK"}

# Every #define allowed in target.h, exactly (value "" = flag). Anything missing, extra or different
# fails the pin audit: an extra USE_SPI_DEVICE_2 / USE_I2C_DEVICE_2 / USE_UARTn would make INAV use
# its default pins (drivers/bus_spi.c:38-50, drivers/bus_i2c_stm32f40x.c:69-83), all reserved here.
TARGET_H_DEFINES = {
    "TARGET_BOARD_IDENTIFIER": '"FC4Q"', "USBD_PRODUCT_STRING": '"FCF411QUAD"',
    "LED0": "PC13", "BEEPER": "PA15", "BEEPER_INVERTED": "",
    "USE_SPI": "", "USE_SPI_DEVICE_1": "",
    "SPI1_SCK_PIN": "PA5", "SPI1_MISO_PIN": "PA6", "SPI1_MOSI_PIN": "PA7",
    "USE_IMU_MPU9250": "", "IMU_MPU9250_ALIGN": "CW0_DEG", "MPU9250_CS_PIN": "PA4", "MPU9250_SPI_BUS": "BUS_SPI1",
    "USE_IMU_MPU6500": "", "IMU_MPU6500_ALIGN": "CW0_DEG", "MPU6500_CS_PIN": "PA4", "MPU6500_SPI_BUS": "BUS_SPI1",
    "USE_I2C": "", "USE_I2C_DEVICE_1": "", "I2C1_SCL": "PB8", "I2C1_SDA": "PB9", "DEFAULT_I2C_BUS": "BUS_I2C1",
    "USE_BARO": "", "BARO_I2C_BUS": "BUS_I2C1", "USE_BARO_BMP280": "",
    "USE_MAG": "", "MAG_I2C_BUS": "BUS_I2C1", "USE_MAG_HMC5883": "", "USE_MAG_QMC5883": "",
    "USE_MAG_QMC5883P": "",  # backported QMC5883P driver (upstream PR #10994), branch fcf411quad-qmc5883p
    "TEMPERATURE_I2C_BUS": "BUS_I2C1", "PITOT_I2C_BUS": "BUS_I2C1", "RANGEFINDER_I2C_BUS": "BUS_I2C1",
    "USE_VCP": "",
    "USE_UART1": "", "UART1_TX_PIN": "PA9", "UART1_RX_PIN": "PA10",
    "USE_UART2": "", "UART2_TX_PIN": "PA2", "UART2_RX_PIN": "PA3",
    "SERIAL_PORT_COUNT": "3",
    "DEFAULT_RX_TYPE": "RX_TYPE_SERIAL", "SERIALRX_PROVIDER": "SERIALRX_IBUS", "SERIALRX_UART": "SERIAL_PORT_USART2",
    "USE_ADC": "", "ADC_INSTANCE": "ADC1", "ADC1_DMA_STREAM": "DMA2_Stream4", "ADC_CHANNEL_1_PIN": "PA1",
    "VBAT_ADC_CHANNEL": "ADC_CHN_1", "VBAT_SCALE_DEFAULT": "1100",
    "DEFAULT_FEATURES": "(FEATURE_TX_PROF_SEL | FEATURE_VBAT | FEATURE_GPS)",
    # Compiled in as specified; the runtime default is PWM_TYPE_STANDARD (config.c, checked below).
    "USE_DSHOT": "", "USE_SERIAL_4WAY_BLHELI_INTERFACE": "",
    "TARGET_IO_PORTA": "0xffff", "TARGET_IO_PORTB": "0xffff", "TARGET_IO_PORTC": "0xffff",
    "TARGET_IO_PORTD": "(BIT(2))",
    "MAX_PWM_OUTPUT_PORTS": "4",
}
# Defines that must never appear (polarity / port mistakes that the whitelist also catches,
# listed so the failure message names the hazard).
FORBIDDEN_DEFINES = {"LED0_INVERTED": "PC13 LED is active low",
                     "MPU9250_EXTI_PIN": "PB12 must stay unassigned", "MPU6500_EXTI_PIN": "PB12 must stay unassigned",
                     "USE_SPI_DEVICE_2": "default pins PB12-PB15 are reserved",
                     "USE_SPI_DEVICE_3": "default pins PA15/PB3-PB5 clash",
                     "USE_I2C_DEVICE_2": "default pins PB10/PB11 are reserved",
                     "USE_I2C_DEVICE_3": "default pins PA8/PB4 are reserved"}

# config.c must contain these statements (whitespace-insensitive) and no pin names.
CONFIG_C_REQUIRED = [
    "portConfigs[findSerialPortIndexByIdentifier(SERIAL_PORT_USART1)].functionMask=FUNCTION_GPS;",
    "motorPwmProtocol=PWM_TYPE_STANDARD;",
]

HSE_MHZ = 25
SYSCLK_HZ = 96_000_000
# PLL for F411 (target/system_stm32f4xx.c:375-376, 419-425): M = HSE MHz, N 192, P 2, Q 4
PLL_N, PLL_P, PLL_Q = 192, 2, 4
RCC_PLLCFGR_PLLSRC_HSE = 1 << 22


def pllcfgr(hse_mhz):
    """Value written to RCC->PLLCFGR (target/system_stm32f4xx.c:702-703)."""
    return hse_mhz | (PLL_N << 6) | (((PLL_P >> 1) - 1) << 16) | RCC_PLLCFGR_PLLSRC_HSE | (PLL_Q << 24)

# CMSIS stm32f4xx.h:1988-1989
TIMER_BASE = {"TIM3": 0x40000400, "TIM4": 0x40000800}
# drivers/timer_def.h:45-52
CHANNEL_INDEX = {"CH1": 0, "CH2": 1, "CH3": 2, "CH4": 3}
# drivers/timer.h:113
TIM_USE_MOTOR = 1 << 2


def io_tag(pin):
    """drivers/io_def.h:26 DEFIO_TAG_MAKE(gpioid, pin) = ((gpioid + 1) << 4) | pin."""
    return ((ord(pin[1]) - ord("A") + 1) << 4) | int(pin[2:])


def tag_to_pin(tag):
    return "P%s%d" % (chr(ord("A") + (tag >> 4) - 1), tag & 0x0F) if tag else "NONE"


# I2C device registry entries (target/common_hardware.c BUSDEV_REGISTER_I2C), all on I2C1.
# busDeviceDescriptor_t (drivers/bus.h:159-181): devicePtr u32, busType u8 @4, devHwType u8 @5,
# flags u8 @6, tag u8 @7, param u8 @8, i2cBus u8 @9, address u8 @10, irqPin u8 @11 -> 12 bytes.
BUSTYPE_I2C = 1           # drivers/bus.h:61
I2CDEV_1 = 0              # drivers/bus_i2c.h I2CDevice enum, first entry
I2C_DEVICES = {
    "busdev_bmp280_registry": 0x76,   # common_hardware.c:104-107
    "busdev_hmc5883_registry": 0x1E,  # common_hardware.c:185
    "busdev_qmc5883_registry": 0x0D,  # common_hardware.c:192
}
if "USE_MAG_QMC5883P" in TARGET_H_DEFINES:
    I2C_DEVICES["busdev_qmc5883p_registry"] = 0x2C  # backported PR #10994
