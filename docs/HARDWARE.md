# Hardware

![Power wiring](../images/power-wiring.svg)

![Signal wiring and motor layout](../images/wiring-diagram.svg)

## Pin map

| Function | Black Pill pin | Peripheral |
|---|---|---|
| Motor 1, rear right (CW) | PB0 | TIM3 CH3 |
| Motor 2, front right (CCW) | PB1 | TIM3 CH4 |
| Motor 3, rear left (CCW) | PB6 | TIM4 CH1 |
| Motor 4, front left (CW) | PB7 | TIM4 CH2 |
| Receiver iBUS | PA3 | UART2 RX |
| GPS TX / GPS RX | PA10 / PA9 | UART1 |
| Compass and barometer SCL / SDA | PB8 / PB9 | I2C1 |
| IMU CS / SCK / MISO / MOSI | PA4 / PA5 / PA6 / PA7 | SPI1 |
| Battery voltage | PA1 | ADC1 |
| Buzzer driver | PA15 | GPIO, active high |
| Status LED | PC13 | On the Black Pill, active low |

Leave PA0, PA2, PA8, PB3, PB4, PB5, PB10, PB13, PB14 and PB15 unconnected. PA13 and PA14 are free for SWD debugging.

## Power

| Part | Supply | Ground |
|---|---|---|
| Black Pill | 5 V rail, to its 5V pin | GND |
| FS-iA6B receiver | 5 V rail | GND |
| NEO-6M GPS | 5 V rail | GND |
| Buzzer | + to the 5 V rail | − through the NPN transistor |
| IMU, compass, barometer | Black Pill 3V3 pin | GND |
| ESCs | Battery + | Battery −, plus each signal ground wire |

These voltages suit common breakout modules. If the label on yours says something else, follow the label.

**Battery sensing:** battery + → 10 kΩ → PA1 → 1 kΩ → GND. Never connect the battery to PA1 without this divider.

**Buzzer:** PA15 → 1 kΩ → NPN base, with 10 kΩ from the signal to GND. The emitter goes to GND and the collector to the buzzer −.

## Parts list

### Flight controller

| Qty | Part | Check when buying |
|---|---|---|
| 1 | STM32F411CEU6 "Black Pill" | **25 MHz crystal.** An 8 MHz one will not work with this firmware |
| 1 | MPU-9250 or MPU-6500 module | Must have SPI pins (NCS) |
| 1 | QMC5883P compass module | Often printed "HMC5883L". Check the I2C address: 0x2C |
| 1 | BMP280 barometer module | I2C address 0x76 |
| 1 | NEO-6M GPS module with antenna | |
| 1 | Buzzer, 5 V active | |
| 1 | NPN transistor | Rated above the buzzer's current |
| 2 | 1 kΩ resistor | Battery divider and transistor base |
| 2 | 10 kΩ resistor | Battery divider and pull-down |
| 1 | Perfboard, pin headers and wire | |

### Aircraft

| Qty | Part | Model used |
|---|---|---|
| 1 | Frame | F450 |
| 4 | Brushless motor, 1000 KV | _to be added_ |
| 4 | ESC, standard PWM | _to be added_ |
| 4 | Propeller, 10 inch: 2 CW and 2 CCW | _to be added_ |
| 1 | 3S LiPo battery | _to be added_ |
| 1 | Power distribution board | _to be added_ |
| 1 | 5 V BEC | _to be added_ |
| 1 | Transmitter and receiver | FlySky FS-i6 and FS-iA6B |
