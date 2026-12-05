#ifndef AMPERO_STOCK_DELAY_H
#define AMPERO_STOCK_DELAY_H

#include <stdbool.h>
#include <stdint.h>

static const float delay_knob_scale = 0x1.010102p-8f;
static const float delay_smoothing_rate = 0x1.db8cdap-13f;
static const float delay_fade_step = 0x1.0624dep-11f;

typedef struct {
    float input[2];
    float output[2];
} DelayLowPass;

typedef struct {
    float end;
    float middle;
    float feedback1;
    float feedback2;
} DelayLowPassCoefficients;

static inline float stock_delay_low_pass(DelayLowPass *filter, float input,
                                         const DelayLowPassCoefficients *coefficients)
{
    float output = input * coefficients->end;
    output = output + filter->input[0] * coefficients->middle;
    output = output + filter->input[1] * coefficients->end;
    output = output - filter->output[0] * coefficients->feedback1;
    output = output - filter->output[1] * coefficients->feedback2;
    filter->input[1] = filter->input[0];
    filter->input[0] = input;
    filter->output[1] = filter->output[0];
    filter->output[0] = output;
    return output;
}

static inline float stock_delay_frames(uint16_t time, bool sync, uint16_t tap,
                                       float max_frames)
{
    static const float ratios[] = {
        4.0f, 2.0f, 3.0f, 0x1.555554p+0f, 1.0f, 1.5f,
        0x1.555556p-1f, 0.5f, 0.75f, 0x1.555554p-2f, 0.25f
    };
    const float samples_per_ms = 0x1.60ccccp+5f;
    float frames = (float)(sync ? tap : time) * samples_per_ms;
    if (sync)
        frames *= time < sizeof ratios / sizeof ratios[0] ? ratios[time] : 1.0f;
    if (frames > max_frames)
        return max_frames;
    return frames < 882.0f ? 882.0f : frames;
}

static inline float stock_delay_fade(float current, float target)
{
    if (current < target) {
        current += delay_fade_step;
        return current <= target ? current : target;
    }
    if (current > target) {
        current -= delay_fade_step;
        return current >= target ? current : target;
    }
    return target;
}

static inline float stock_delay_tick(float *history, unsigned length,
                                    unsigned *write, float frames, float input)
{
    history[*write] = input;
    if (++*write == length)
        *write = 0;
    unsigned whole = (unsigned)frames;
    float fraction = frames - (float)whole;
    unsigned read = *write + length - whole;
    if (read >= length)
        read -= length;
    unsigned earlier = read ? read - 1 : length - 1;
    float wet = history[earlier] * fraction;
    return wet + history[read] * (1.0f - fraction);
}

static inline float stock_delay_mix(float dry, float wet, float mix, bool enabled)
{
    if (mix < 0.5f)
        return dry + (wet * mix) * 2.0f;
    if (enabled)
        return wet + ((1.0f - mix) * dry) * 2.0f;
    return wet + dry;
}

#endif
