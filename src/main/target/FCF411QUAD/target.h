/* This file is part of INAV. Licensed under GPLv3 or later. */
#pragma once

#define TARGET_BOARD_IDENTIFIER "FC4Q"
#define USBD_PRODUCT_STRING     "FCF411QUAD"

// *************** Indicators ***********************
#define LED0                    PC13    // on-board LED, active low
#define BEEPER                  PA15    // 1k -> NPN base, 10k pull-down
#define BEEPER_INVERTED                 // output HIGH = buzzer on

// *************** SPI1: IMU only *******************
#define USE_SPI
#define USE_SPI_DEVICE_1
#define SPI1_SCK_PIN            PA5
#define SPI1_MISO_PIN           PA6
#define SPI1_MOSI_PIN           PA7

#define USE_IMU_MPU9250                 // WHO_AM_I 0x71 or 0x73
#define IMU_MPU9250_ALIGN       CW0_DEG
#define MPU9250_CS_PIN          PA4
#define MPU9250_SPI_BUS         BUS_SPI1

#define USE_IMU_MPU6500                 // WHO_AM_I 0x70 (common clone)
#define IMU_MPU6500_ALIGN       CW0_DEG
#define MPU6500_CS_PIN          PA4
#define MPU6500_SPI_BUS         BUS_SPI1

// *************** I2C1: mag + baro *****************
#define USE_I2C
#define USE_I2C_DEVICE_1
#define I2C1_SCL                PB8
#define I2C1_SDA                PB9
#define DEFAULT_I2C_BUS         BUS_I2C1

#define USE_BARO
#define BARO_I2C_BUS            BUS_I2C1
#define USE_BARO_BMP280

#define USE_MAG
#define MAG_I2C_BUS             BUS_I2C1
#define USE_MAG_HMC5883                 // 0x1E
#define USE_MAG_QMC5883                 // 0x0D (common clone)
#define USE_MAG_QMC5883P                // 0x2C (QMC5883P, backported driver)

#define TEMPERATURE_I2C_BUS     BUS_I2C1
#define PITOT_I2C_BUS           BUS_I2C1
#define RANGEFINDER_I2C_BUS     BUS_I2C1

// *************** Serial ports *********************
#define USE_VCP                         // no VBUS sensing: PA9 is GPS TX

#define USE_UART1                       // NEO-6M GPS
#define UART1_TX_PIN            PA9
#define UART1_RX_PIN            PA10

#define USE_UART2                       // FlySky iBUS, receive only
#define UART2_TX_PIN            PA2     // reserved, leave unconnected
#define UART2_RX_PIN            PA3

#define SERIAL_PORT_COUNT       3       // VCP, UART1, UART2

#define DEFAULT_RX_TYPE         RX_TYPE_SERIAL
#define SERIALRX_PROVIDER       SERIALRX_IBUS
#define SERIALRX_UART           SERIAL_PORT_USART2

// *************** ADC ******************************
#define USE_ADC
#define ADC_INSTANCE            ADC1
#define ADC1_DMA_STREAM         DMA2_Stream4
#define ADC_CHANNEL_1_PIN       PA1
#define VBAT_ADC_CHANNEL        ADC_CHN_1
#define VBAT_SCALE_DEFAULT      1100    // 10k / 1k divider = 11:1

// *************** Features / outputs ***************
#define DEFAULT_FEATURES        (FEATURE_TX_PROF_SEL | FEATURE_VBAT | FEATURE_GPS)

#define USE_DSHOT
#define USE_SERIAL_4WAY_BLHELI_INTERFACE

#define TARGET_IO_PORTA         0xffff
#define TARGET_IO_PORTB         0xffff
#define TARGET_IO_PORTC         0xffff
#define TARGET_IO_PORTD         (BIT(2))

#define MAX_PWM_OUTPUT_PORTS    4
