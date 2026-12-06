/* DSP arithmetic and coefficients from DLY 11, SweepEko. */
#include "ampero_effect.h"
#include "../stock_thumb_math.h"
#pragma clang fp contract(off)
#include "../stock_delay.h"
#include "../stock_lfo.h"

enum { CHANNELS = 2, DELAY_LENGTH = 176400 };

/* Unsynchronized sweep-rate curve from 0x462BC in the stock effect. */
static const float rate_curve[] = {
    0.00000f, 0.00000f, 0.00000f, 0.00000f, 0.00000f, 0.00000f, 0.00000f, 0.00001f,
    0.00001f, 0.00002f, 0.00003f, 0.00005f, 0.00006f, 0.00008f, 0.00011f, 0.00014f,
    0.00017f, 0.00021f, 0.00026f, 0.00031f, 0.00037f, 0.00043f, 0.00051f, 0.00059f,
    0.00067f, 0.00077f, 0.00087f, 0.00099f, 0.00111f, 0.00124f, 0.00139f, 0.00154f,
    0.00171f, 0.00188f, 0.00207f, 0.00227f, 0.00249f, 0.00271f, 0.00295f, 0.00320f,
    0.00347f, 0.00375f, 0.00405f, 0.00436f, 0.00469f, 0.00503f, 0.00539f, 0.00576f,
    0.00616f, 0.00657f, 0.00699f, 0.00744f, 0.00790f, 0.00839f, 0.00889f, 0.00941f,
    0.00996f, 0.01052f, 0.01111f, 0.01171f, 0.01234f, 0.01299f, 0.01366f, 0.01435f,
    0.01507f, 0.01581f, 0.01658f, 0.01737f, 0.01818f, 0.01902f, 0.01988f, 0.02077f,
    0.02169f, 0.02263f, 0.02360f, 0.02460f, 0.02563f, 0.02668f, 0.02776f, 0.02887f,
    0.03001f, 0.03118f, 0.03238f, 0.03361f, 0.03487f, 0.03616f, 0.03748f, 0.03884f,
    0.04022f, 0.04164f, 0.04309f, 0.04458f, 0.04610f, 0.04765f, 0.04924f, 0.05087f,
    0.05252f, 0.05422f, 0.05595f, 0.05772f, 0.05952f, 0.06136f, 0.06324f, 0.06515f,
    0.06711f, 0.06910f, 0.07113f, 0.07321f, 0.07532f, 0.07747f, 0.07966f, 0.08190f,
    0.08417f, 0.08649f, 0.08884f, 0.09125f, 0.09369f, 0.09618f, 0.09871f, 0.10128f,
    0.10390f, 0.10657f, 0.10928f, 0.11203f, 0.11483f, 0.11768f, 0.12057f, 0.12351f,
    0.12650f, 0.12954f, 0.13262f, 0.13575f, 0.13893f, 0.14217f, 0.14545f, 0.14878f,
    0.15216f, 0.15559f, 0.15907f, 0.16261f, 0.16619f, 0.16983f, 0.17353f, 0.17727f,
    0.18107f, 0.18492f, 0.18883f, 0.19279f, 0.19681f, 0.20088f, 0.20500f, 0.20919f,
    0.21343f, 0.21773f, 0.22208f, 0.22649f, 0.23096f, 0.23549f, 0.24008f, 0.24472f,
    0.24943f, 0.25420f, 0.25902f, 0.26391f, 0.26886f, 0.27387f, 0.27894f, 0.28407f,
    0.28927f, 0.29453f, 0.29985f, 0.30524f, 0.31069f, 0.31620f, 0.32178f, 0.32743f,
    0.33314f, 0.33892f, 0.34476f, 0.35067f, 0.35665f, 0.36269f, 0.36880f, 0.37499f,
    0.38124f, 0.38755f, 0.39394f, 0.40040f, 0.40693f, 0.41353f, 0.42020f, 0.42694f,
    0.43375f, 0.44063f, 0.44759f, 0.45462f, 0.46173f, 0.46890f, 0.47615f, 0.48348f,
    0.49088f, 0.49835f, 0.50590f, 0.51353f, 0.52123f, 0.52901f, 0.53687f, 0.54480f,
    0.55282f, 0.56091f, 0.56907f, 0.57732f, 0.58565f, 0.59405f, 0.60254f, 0.61111f,
    0.61976f, 0.62848f, 0.63729f, 0.64619f, 0.65516f, 0.66422f, 0.67336f, 0.68258f,
    0.69189f, 0.70128f, 0.71076f, 0.72032f, 0.72997f, 0.73970f, 0.74952f, 0.75943f,
    0.76942f, 0.77950f, 0.78966f, 0.79992f, 0.81026f, 0.82070f, 0.83122f, 0.84183f,
    0.85253f, 0.86332f, 0.87420f, 0.88518f, 0.89624f, 0.90740f, 0.91865f, 0.92999f,
    0.94142f, 0.95295f, 0.96457f, 0.97629f, 0.98810f, 1.00000f, 1.00000f, 1.00000f,
};

typedef struct {
    unsigned write;
    float delayed;
    float phase;
    float direction;
    DelayLowPass filter;
} Channel;

static struct {
    float mix;
    float feedback;
    float delay_frames;
    float sweep_depth;
    float sweep_rate;
    float fade;
    bool cleared;
    Channel channel[CHANNELS];
} state;

static float sweep_rate(uint16_t knob, bool sync, uint16_t tap)
{
    if (sync) {
        float period = (float)tap * 0x1.60ccccp+5f;
        period = period * stock_delay_sync_ratio(knob);
        return 1.0f / period;
    }

    const unsigned last_rate = sizeof rate_curve / sizeof rate_curve[0] - 1;
    const unsigned index = knob <= last_rate ? knob : last_rate;
    return 0x1.305a24p-19f + rate_curve[index] * 0x1.d6cb72p-13f;
}

static void clear_delay(void)
{
    memset(AMPERO_SDRAM, 0, CHANNELS * DELAY_LENGTH * sizeof(float));
    state.channel[0].write = 0;
    state.channel[0].delayed = 0.0f;
    state.channel[1].delayed = 0.0f;
    state.fade = 0.0f;
    state.cleared = true;
}

static void init(uint16_t *knob, uint16_t *tap)
{
    memset(state.channel, 0, sizeof state.channel);
    state.channel[0].direction = 1.0f;
    state.channel[1].direction = -1.0f;
    state.channel[1].phase = 1.0f;
    state.mix = (float)knob[0] * delay_knob_scale;
    state.feedback = (float)knob[1] * delay_knob_scale;
    state.delay_frames = stock_delay_frames(knob[2], knob[6] == 1, *tap, DELAY_LENGTH);
    state.sweep_depth = (float)knob[3] * delay_knob_scale;
    state.sweep_rate = sweep_rate(knob[4], knob[5] == 1, *tap);
    clear_delay();
}

static float sweep_output(Channel *channel, float *history, float input)
{
    const float limit = 0x1.b33334p+0f;
    input = input * state.fade;
    if (input > limit)
        input = limit;
    else if (input < -limit)
        input = -limit;
    channel->delayed = stock_delay_tick(history, DELAY_LENGTH, &channel->write,
                                       state.delay_frames, input * state.fade);

    channel->phase = channel->phase + channel->direction * state.sweep_rate;
    if (channel->phase >= 1.0f) {
        channel->phase = 1.0f;
        channel->direction = -1.0f;
    } else if (channel->phase < 0.0f) {
        channel->phase = 0.0f;
        channel->direction = 1.0f;
    }

    float frequency = 100.0f + (channel->phase * 2900.0f) * state.sweep_depth;
    float tangent = stock_lfo_tan((frequency * 0x1.921fb6p+1f) / 44100.0f);
    float squared = tangent * tangent;
    float denominator = (tangent + 5.0f * squared) + 5.0f;
    float gain = tangent / denominator;
    BiquadCoefficients filter = {
        .b = {gain, 0.0f, -gain},
        .a = {
            (10.0f * (squared - 1.0f)) / denominator,
            ((5.0f * squared - tangent) + 5.0f) / denominator,
        },
    };
    return stock_delay_biquad(channel->delayed, &channel->filter, &filter) * 4.0f;
}

static void process(float *data, uint16_t count, volatile uint16_t *knob,
                    uint8_t *bypass, uint8_t *on, uint16_t *tap, uint16_t *extra)
{
    (void)bypass;
    (void)extra;
    const bool sweep_sync = knob[5] == 1;
    const bool time_sync = knob[6] == 1;
    const uint16_t trail = knob[7];
    const float delay_target = stock_delay_frames(knob[2], time_sync, *tap, DELAY_LENGTH);
    const float rate_target = sweep_rate(knob[4], sweep_sync, *tap);
    const float mix_speed = ((float)knob[0] * delay_knob_scale - state.mix) * delay_smoothing_rate;
    const float feedback_speed = ((float)knob[1] * delay_knob_scale - state.feedback)
        * delay_smoothing_rate;
    const float depth_speed = ((float)knob[3] * delay_knob_scale - state.sweep_depth)
        * delay_smoothing_rate;
    const float delay_speed = (delay_target - state.delay_frames) * delay_smoothing_rate;
    const float rate_speed = (rate_target - state.sweep_rate) * delay_smoothing_rate;
    float *history = AMPERO_SDRAM;

    for (unsigned i = 0; i + 1 < count; i += CHANNELS) {
        state.mix = state.mix + mix_speed;
        state.feedback = state.feedback + feedback_speed;
        state.sweep_depth = state.sweep_depth + depth_speed;
        state.delay_frames = time_sync ? delay_target : state.delay_frames + delay_speed;
        state.sweep_rate = sweep_sync ? rate_target : state.sweep_rate + rate_speed;
        const bool enabled = *on != 0;
        if (!enabled && trail != 1) {
            if (trail == 0 && !state.cleared)
                clear_delay();
            continue;
        }

        for (unsigned ch = 0; ch < CHANNELS; ++ch) {
            Channel *channel = &state.channel[ch];
            float dry = data[i + ch];
            float input = channel->delayed * state.feedback;
            if (enabled)
                input = dry + input;
            float wet = sweep_output(channel, history + ch * DELAY_LENGTH, input);
            data[i + ch] = dry + wet * state.mix;
        }
        state.fade = stock_delay_fade(state.fade, 1.0f);
        if (enabled)
            state.cleared = false;
    }
}

AMPERO_EFFECT(init, process);
