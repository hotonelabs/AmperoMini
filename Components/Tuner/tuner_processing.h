/*
 * 声明调音器处理入口、音高检测与显示数据查询函数。
 * Declares the tuner processing entry point and the pitch detection and display query functions.
 */

#ifndef __TUNERPROC_H
#define __TUNERPROC_H

#include "stdint.h"
#include "config.h"
#include "adc_sampling.h"

extern void init(void);
extern int16_t Display(uint32_t freq, uint16_t standardFreq);
extern uint8_t GetPitchName(void);
extern uint8_t GetSharp(void);
extern float GetCentOffsetTarget(void);
extern uint8_t GetIndexOfPitchName(void);
uint16_t Tuner(void);

#endif
