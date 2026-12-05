/*
 * 自制效果的接口：描述符、回调签名和运行环境说明。
 * Interface for custom effects: descriptor, callback signatures and runtime rules.
 *
 * An effect is built by Tools/effects/build_effects.py for one module group
 * (FX1, DLY, ...) at a time and copied by the DSP to that group's fixed code
 * address. Rules that follow from this:
 *
 *  - No C library. Use the helpers in effect_math.h; memset, memcpy and
 *    memmove come from effect_runtime.c. Nothing may call into the firmware.
 *  - Code, constants and initialized globals live in the group's code slot
 *    (FX1 25 KB, DLY 15 KB, ...). Zero-initialized globals live in the group's
 *    state RAM (FX1 9 KB, DLY 4 KB, ...). The build fails if either is too big.
 *  - Globals are reset only when the DSP copies the effect in, not each time
 *    init runs: set every piece of state in init.
 *  - For longer buffers, groups FX1, FX2_DRV, AMP, DLY and REVB have an SDRAM
 *    block at AMPERO_SDRAM / AMPERO_SDRAM_SIZE. It is not cleared for you, and
 *    stock effects of the same group use it too.
 */

#ifndef AMPERO_EFFECT_H
#define AMPERO_EFFECT_H

#include <stdint.h>
#include <stddef.h>

#define AMPERO_SAMPLE_RATE      44100
#define AMPERO_PARAM_COUNT      15

/*
 * Called when a preset selects the effect.
 *   knob      parameter values as set on the device, 0..max from effect.json
 *   tapTempo  tap tempo, in milliseconds per beat
 */
typedef void (*ampero_init_t)(uint16_t *knob, uint16_t *tapTempo);

/*
 * Called for every audio block, also while the module is switched off.
 *   data          interleaved stereo float samples: L, R, L, R, ...
 *   frameSize     number of floats in data (stereo pairs x 2)
 *   knob          current parameter values, 0..max
 *   bypassType    the module's bypass mode
 *   moduleSwitch  *moduleSwitch is 0 when the module is off: leave data
 *                 untouched, or let tails ring out
 *   tapTempo      tap tempo, in milliseconds per beat
 *   extParam      extra parameter block from the firmware (usually unused)
 */
typedef void (*ampero_process_t)(float *data, uint16_t frameSize, volatile uint16_t *knob,
                                 uint8_t *bypassType, uint8_t *moduleSwitch,
                                 uint16_t *tapTempo, uint16_t *extParam);

/* Layout the DSP reads from the first 20 bytes of every effect (ALGOR_LIST_t). */
typedef struct {
    const char *name;
    ampero_init_t init;
    ampero_process_t process;
    uint32_t magic;
    const void *next;
} ampero_descriptor_t;

/*
 * Declare the effect once, in one source file:
 *   AMPERO_EFFECT(my_init, my_process);
 * The name shown on the device comes from "name" in effect.json.
 */
#define AMPERO_EFFECT(init_fn, process_fn)                                        \
    __attribute__((used, section(".ampero_descriptor")))                          \
    const ampero_descriptor_t ampero_descriptor = {                               \
        AMPERO_EFFECT_NAME, (init_fn), (process_fn), 0x5555AAAAu, 0 }

extern uint8_t ampero_sdram_start[];
extern uint8_t ampero_sdram_size[];
#define AMPERO_SDRAM        ((void *)ampero_sdram_start)
#define AMPERO_SDRAM_SIZE   ((size_t)ampero_sdram_size)

void *memset(void *dst, int value, size_t count);
void *memcpy(void *dst, const void *src, size_t count);
void *memmove(void *dst, const void *src, size_t count);

#endif
