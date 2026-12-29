/* This file is part of INAV. Licensed under GPLv3 or later. */
#include <stdint.h>
#include "platform.h"

#include "drivers/pwm_mapping.h"
#include "flight/mixer.h"
#include "io/serial.h"

void targetConfiguration(void)
{
    serialConfigMutable()->portConfigs[findSerialPortIndexByIdentifier(SERIAL_PORT_USART1)].functionMask = FUNCTION_GPS;

    // Bring-up protocol. Move to DSHOT300 only if the ESCs support it.
    motorConfigMutable()->motorPwmProtocol = PWM_TYPE_STANDARD;
    motorConfigMutable()->motorPwmRate = 400;
}
