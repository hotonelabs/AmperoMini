/* Range reduction and polynomials used by the stock modulation oscillators. */
#ifndef AMPERO_STOCK_LFO_H
#define AMPERO_STOCK_LFO_H
#include <stdbool.h>

/* Callers supply bounded phases from their LFO counters or filter controls. */
static inline float stock_lfo(float phase, bool cosine)
{
    const uint32_t bits = to_bits(phase);
    const uint32_t magnitude = bits & 0x7fffffffu;
    if (magnitude < 0x39800000u)
        return cosine ? 1.0f : phase;
    if (magnitude >= 0x46490e49u)
        return from_bits(0x7fc00000u);

    unsigned quadrant = 0;
    if (magnitude >= 0x3f490fdbu) {
        const float scaled = phase * from_bits(0x3f22f983u);
        const float round = bits >> 31 ? -8388608.0f : 8388608.0f;
        const float multiple = (scaled + round) - round;
        quadrant = (unsigned)(int32_t)multiple & 3u;
        phase = phase - multiple * from_bits(0x3fc90000u);
        phase = phase - multiple * from_bits(0x39fda000u);
        phase = phase - multiple * from_bits(0x33a22000u);
        phase = phase - multiple * from_bits(0x2c34611au);
    }

    const float squared = phase * phase;
    float value;
    if (((quadrant & 1u) == 0u) == cosine) {
        float p = from_bits(0x3d2a9fcau) + squared * from_bits(0xbab23ab9u);
        p = from_bits(0xbeffffddu) + squared * p;
        value = 1.0f + squared * p;
    } else {
        float p = from_bits(0x3c0882dau) - squared * from_bits(0x394c6d33u);
        p = from_bits(0xbe2aaaa0u) + squared * p;
        value = phase + phase * (p * squared);
    }

    const bool negate = cosine ? ((quadrant + 1u) & 2u) != 0u : (quadrant & 2u) != 0u;
    return negate ? -value : value;
}
/* Degree-five arcsine approximation used after the oscillator in sweep effects. */
static inline float stock_lfo_asin(float value)
{
    const uint32_t bits = to_bits(value);
    const uint32_t magnitude = bits & 0x7fffffffu;
    if (magnitude < 0x39000000u)
        return value;
    if (magnitude > 0x3f800000u)
        return from_bits(0x7fc00000u);

    float reduced = value;
    float squared = reduced * reduced;
    float high = 0.0f;
    float low = 0.0f;
    if (magnitude > 0x3f000000u) {
        squared = (1.0f - from_bits(magnitude)) * 0.5f;
        float root = __builtin_sqrtf(squared);
        const bool negative = (bits >> 31) != 0;
        if (negative)
            root = -root;
        reduced = root * -2.0f;
        high = from_bits(negative ? 0xbfc90000u : 0x3fc90000u);
        low = from_bits(negative ? 0xb9fdaa22u : 0x39fdaa22u);
    }

    float p = from_bits(0x3cd88ac7u) + squared * from_bits(0x3d1cfe24u);
    p = from_bits(0x3d38671eu) + squared * p;
    p = from_bits(0x3d99931bu) + squared * p;
    p = from_bits(0x3e2aaaafu) + squared * p;
    return ((low + reduced) + (reduced * squared) * p) + high;
}
#endif
