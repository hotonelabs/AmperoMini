/*
 * 声明箱体脉冲响应效果的初始化与音频帧处理接口。
 * Declares the initialization and audio processing interfaces for the cabinet impulse response effect.
 */

#ifndef __IR_CAB_IR_H
#define __IR_CAB_IR_H

#include "memory_layout.h"
#include "arm_const_structs.h"
#include "arm_math.h"
#include "config.h"
#include "fsl_device_registers.h"
#include "math.h"
#include "global.h"

void IR_CAB_IR_process(
    float *data,
    uint16_t
        frameSize,
    __IO uint16_t *knob,
    uint8_t *bypassType,
    uint8_t *moduleSwitch,
    uint16_t *
        tapTempo,
    uint16_t *extParam);
void IR_CAB_IR_init(__IO uint16_t *knob,
                    uint16_t *tapTempo);

#endif
