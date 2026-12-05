/* Grand Choruium's last mixing stage uses double intermediates. */
#ifndef AMPERO_GRAND_CHORUIUM_MIX_H
#define AMPERO_GRAND_CHORUIUM_MIX_H

#include "../stock_lfo.h"

static inline double promote_sample(float sample)
{
    const uint32_t bits = to_bits(sample);
    if ((bits & 0x7f800000u) == 0)
        sample = from_bits(bits & 0x80000000u);
    return (double)sample;
}

static inline float mix_chorus(float modulation, float filtered, float wet_level, float dry_level)
{
    double wet = promote_sample(modulation) * 0x1.3333333333333p-3;
    wet += 0x1.b333340000000p-1;
    wet *= promote_sample(filtered);
    wet *= 0x1.5c28f60000000p-1;
    wet *= promote_sample(wet_level);
    const double mixed = wet + promote_sample(dry_level);

    /* The stock double-to-float conversion flushes values below FLT_MIN. */
    if (__builtin_fabs(mixed) < 0x1p-126)
        return (float)__builtin_copysign(0.0, mixed);
    return (float)mixed;
}

#endif
