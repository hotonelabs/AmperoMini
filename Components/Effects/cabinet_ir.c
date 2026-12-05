/*
 * 载入箱体脉冲响应，并对音频帧执行卷积与滤波。
 * Loads cabinet impulse responses and applies convolution and filtering to audio frames.
 */

#include "cabinet_ir.h"
#include <math.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <stdlib.h>
#include <signal.h>
#include "global.h"

#define CABINET_IR_FRAME_SAMPLES (64)
#define CABINET_IR_IMPULSE_SAMPLES (1024)
#define CABINET_IR_FFT_POINTS (CABINET_IR_FRAME_SAMPLES * 2)
#define CABINET_IR_PARTITION_COUNT (CABINET_IR_IMPULSE_SAMPLES / CABINET_IR_FRAME_SAMPLES)

#define CABINET_IR_Q23_SCALE 0.00000011920928955078125f
#define CABINET_IR_Q15_SCALE 0.000030517578125f

#define CABINET_IR_MIC_FILTER_STAGES 4

/*
 * 频域延迟线只保存实数 FFT 的半谱（CMSIS 打包格式：[DC, Nyquist, Re1, Im1, ... Re63, Im63]），
 * 并以环形缓冲区代替逐帧整体搬移。
 * The frequency-domain delay line stores only the half spectrum of the real FFT (CMSIS packed
 * format: [DC, Nyquist, Re1, Im1, ... Re63, Im63]) and uses a ring buffer instead of moving
 * every partition each frame.
 */
static float input_spectrum_ring[CABINET_IR_PARTITION_COUNT][CABINET_IR_FFT_POINTS];
static float ir_spectrum[CABINET_IR_PARTITION_COUNT][CABINET_IR_FFT_POINTS];
static float spectrum_accumulator[CABINET_IR_FFT_POINTS];
static float time_frame[CABINET_IR_FFT_POINTS];
static float time_output[CABINET_IR_FFT_POINTS];
/* IR 载入专用，避免被音频处理抢占时改写。 / Used only while loading the IR, so audio processing cannot overwrite it. */
static float ir_load_frame[CABINET_IR_FFT_POINTS];
static uint32_t ring_head;

static arm_rfft_fast_instance_f32 real_fft;
static uint8_t real_fft_ready;

float ref_old[CABINET_IR_FRAME_SAMPLES];
float tmp_value;
const float fs_1 = 2.267573696e-5f;

static float knobGain, knobGainOld;

extern int32_t IR_wav_data[1024];
extern void init_timer1(void);

static float MIC_output[CABINET_IR_FRAME_SAMPLES];

/*
 * 双二阶滤波器以整帧方式交给 CMSIS-DSP 的 DF1 级联实现处理。
 * 系数格式 {b0, b1, b2, -a1, -a2}（a 已按 a0 归一化并取负），状态格式 {x1, x2, y1, y2}。
 * The biquads are processed a whole frame at a time by the CMSIS-DSP DF1 cascade.
 * Coefficient layout {b0, b1, b2, -a1, -a2} (a normalized by a0 and negated), state layout {x1, x2, y1, y2}.
 */
#define CABINET_IR_EQ_STAGES 3
#define CABINET_IR_BIQUAD_COEFFS 5
#define CABINET_IR_BIQUAD_STATES 4
#define CABINET_IR_MIC_TYPE_NONE 0xFFFFU

static float micCoeffs[CABINET_IR_MIC_FILTER_STAGES * CABINET_IR_BIQUAD_COEFFS];
static float micState[CABINET_IR_MIC_FILTER_STAGES * CABINET_IR_BIQUAD_STATES];
static arm_biquad_casd_df1_inst_f32 micBiquad = {CABINET_IR_MIC_FILTER_STAGES, micState, micCoeffs};
static uint16_t micCoeffType = CABINET_IR_MIC_TYPE_NONE;

static float eqCoeffs[CABINET_IR_EQ_STAGES * CABINET_IR_BIQUAD_COEFFS];
static float eqState[CABINET_IR_EQ_STAGES * CABINET_IR_BIQUAD_STATES];
static arm_biquad_casd_df1_inst_f32 eqBiquad = {CABINET_IR_EQ_STAGES, eqState, eqCoeffs};

static float lpCoeffs[CABINET_IR_BIQUAD_COEFFS], lpState[CABINET_IR_BIQUAD_STATES];
static float hpCoeffs[CABINET_IR_BIQUAD_COEFFS], hpState[CABINET_IR_BIQUAD_STATES];
static arm_biquad_casd_df1_inst_f32 lpBiquad = {1, lpState, lpCoeffs};
static arm_biquad_casd_df1_inst_f32 hpBiquad = {1, hpState, hpCoeffs};

static float numBass[3];
static float denBass[3];

static float numMiddle[3];
static float denMiddle[3];

static float numTreble[3];
static float denTreble[3];

static  float knobLowCut, knobLowCutOld;
static  float knobHiCut, knobHiCutOld;

static  float numLP[3], denLP[3];
static  float numHP[3], denHP[3];

const float numMicro_Cond67[4][3] = {
    1.0210062f, -1.2008714f, 0.1892380f,
    0.7374714f, -1.2008714f, 0.5984975f,
    1.0935224f, -1.2008714f, 0.5408020f,
    1.2008714f, -0.8212288f, 0.0262158f};
const float denMicro_Cond67[4][2] = {
    -1.2243946f, 0.2381389f,
    -1.5829013f, 0.7543795f,
    -1.3367280f, 0.5983306f,
    -0.5166118f, 0.0614591f};

const float numMicro_Cond87A[4][3] = {
    0.8146218f, -1.5721631f, 0.7582519f,
    1.0890852f, -1.5721631f, 0.7533941f,
    1.2461899f, -1.5721631f, 1.1153248f,
    1.5233570f, -1.5721631f, 0.0705011f};
const float denMicro_Cond87A[4][2] = {
    -1.9615849f, 0.9624643f,
    -1.4080650f, 0.6931924f,
    -1.2662317f, 0.9021364f,
    -0.8873898f, 0.0039114f};

const float numMicro_CondU87[4][3] = {
    0.6552625f, -1.2098854f, 0.5562642f,
    1.0770683f, -1.2098854f, 0.4202884f,
    1.2037525f, -1.2098854f, 0.5913925f,
    1.2098854f, -0.4995773f, 0.2764980f};
const float denMicro_CondU87[4][2] = {
    -1.8906077f, 0.8935994f,
    -1.1368523f, 0.4784928f,
    -1.0194253f, 0.4330779f,
    -0.3396001f, 0.2646976f};

const float numMicro_DynD112[4][3] = {
    0.6518847f, -0.8266906f, 0.2199069f,
    0.9839069f, -1.2451600f, 0.8856720f,
    0.6955836f, -0.8623112f, 0.1705619f,
    1.7613033f, -2.7116642f, 1.0201847f};
const float denMicro_DynD112[4][2] = {
    -1.4197773f, 0.6274217f,
    -1.2873446f, 0.8285174f,
    -1.0309382f, 0.0534718f,
    -1.7681070f, 0.7730353f};

const float numMicro_DynE609[4][3] = {
    0.8745776f, -1.3704029f, 0.7133904f,
    0.9831335f, -1.3704029f, 0.3971186f,
    1.1526248f, -1.3704029f, 0.9407673f,
    1.3672851f, -1.3704029f, 0.0258896f};
const float denMicro_DynE609[4][2] = {
    -1.9507365f, 0.9517362f,
    -1.2451080f, 0.8785122f,
    -1.4944218f, 0.7516922f,
    -0.3225491f, 0.0081177f};

const float numMicro_DynRe16[4][3] = {
    0.7504036f, -1.3386754f, 0.5896810f,
    0.9143059f, -1.3386754f, 0.8389351f,
    1.3386754f, -0.4272082f, 0.0538723f,
    1.3386754f, -0.0088404f, 0.0013820f};
const float denMicro_DynRe16[4][2] = {
    -1.7961911f, 0.8022595f,
    -1.4817965f, 0.9336634f,
    -0.7492433f, 0.2927190f,
    0.4685370f, 0.0898413f};

const float numMicro_DynDy57[4][3] = {
    0.8501609f, -1.3375209f, 0.4904164f,
    1.3375209f, -1.2596841f, 0.1660726f,
    1.1866300f, -1.3375209f, 0.5462669f,
    1.3375209f, -1.0826195f, 0.0066019f};
const float denMicro_DynDy57[4][2] = {
    -1.0045494f, 0.0572098f,
    -1.4168210f, 0.5701812f,
    -0.8511673f, 0.4180015f,
    -0.9509484f, 0.0067893f};

const float numMicro_DynDy58[4][3] = {
    0.1400387f, -0.1418982f, 0.0709289f,
    1.8485992f, -3.0782320f, 1.2387264f,
    2.5030704f, -3.0782320f, 2.3180212f,
    3.0782320f, -0.5276564f, 0.2220059f};
const float denMicro_DynDy58[4][2] = {
    -1.0978272f, 0.5851146f,
    -1.4683982f, 0.4950085f,
    -1.2314162f, 0.9292728f,
    -0.0983326f, 0.1055451f};

const float numMicro_DynDy421[4][3] = {
    0.8439389f, -1.4475458f, 0.6055236f,
    1.0682695f, -1.4475458f, 0.9350647f,
    1.4475458f, -1.4311754f, 0.9163232f,
    1.4475458f, 0.6203235f, 0.1093613f};
const float denMicro_DynDy421[4][2] = {
    -1.2232547f, 0.2346106f,
    -1.3190231f, 0.8229315f,
    -1.1685681f, 0.7255945f,
    0.2103892f, 0.0115391f};

const float numMicro_Invert[4][3] = {
    0.7955776f, -1.5839753f, 0.7888849f,
    0.8465730f, -1.5839753f, 0.7739854f,
    1.1818860f, -1.5839753f, 1.1805396f,
    1.2448861f, -1.5839753f, 1.1800475f};
const float denMicro_Invert[4][2] = {
    -1.9920678f, 0.9926665f,
    -1.8641524f, 0.9082836f,
    -1.3405739f, 0.9994546f,
    -1.2697567f, 0.9447368f};

const float numMicro_RibR121[4][3] = {
    0.7130110f, -1.2698513f, 0.5584054f,
    0.9756324f, -1.2698513f, 0.3707913f,
    1.2698513f, -1.2219998f, 0.8039985f,
    1.2698513f, 0.0004752f, 0.0052809f};
const float denMicro_RibR121[4][2] = {
    -1.8852193f, 0.8872563f,
    -1.3845202f, 0.5284825f,
    -0.8821101f, 0.6175422f,
    0.0562901f, 0.0088558f};

void calcPeakFilterCoeff(float dbGain, uint16_t f0, float *num, float *den)
{
    float A, w0, a;
    float aDivA;
    float aMultA;

    A = powf(10, (dbGain / 40.f));

    w0 = (float)1.308996938995746e-4 * f0;

    a = sinf(w0) * 0.25f;
    aDivA = a / A;
    aMultA = a * A;

    num[0] = 1 + aMultA;
    num[1] = -2.f * cosf(w0);
    num[2] = 1 - aMultA;

    den[0] = 1 + aDivA;
    den[1] = num[1];
    den[2] = 1 - aDivA;
}

void highpass(float f0, float Q, float *num, float *den) {
  float w0 = 2 * PI * (f0 * fs_1);
  float a = sinf(w0) / (2 * Q);

  num[0] = (1 + cosf(w0)) * 0.5f;
  num[1] = -(1 + cosf(w0));
  num[2] = num[0];
  den[0] = 1 + a;
  den[1] = -2 * cosf(w0);
  den[2] = 1 - a;
}

void lowpass(float f0, float Q, float *num, float *den) {
  float w0 = 2 * PI * (f0 * fs_1);
  float a = sinf(w0) / (2 * Q);

  num[0] = (1 - cosf(w0)) * 0.5f;
  num[1] = 1 - cosf(w0);
  num[2] = num[0];
  den[0] = 1 + a;
  den[1] = -2 * cosf(w0);
  den[2] = 1 - a;
}

/*
 * 将 {num[3], den[3]}（den[0] 为 a0）归一化为 CMSIS DF1 系数，去掉逐样本的除法。
 * Normalizes {num[3], den[3]} (den[0] is a0) into CMSIS DF1 coefficients, removing the per-sample division.
 */
static void PackNormalizedBiquad(float *coeffs, const float *num, const float *den)
{
    float inv_a0 = 1.0f / den[0];

    coeffs[0] = num[0] * inv_a0;
    coeffs[1] = num[1] * inv_a0;
    coeffs[2] = num[2] * inv_a0;
    coeffs[3] = -den[1] * inv_a0;
    coeffs[4] = -den[2] * inv_a0;
}

void calcLowCutFilterCoeff(void) 
{
  float fc = knobLowCutOld;
  highpass(fc, 0.707f, numHP, denHP);
  PackNormalizedBiquad(hpCoeffs, numHP, denHP);
}

void calcHiCutFilterCoeff(void) 
{
  float fc = knobHiCutOld;
  lowpass(fc, 0.707f, numLP, denLP);
  PackNormalizedBiquad(lpCoeffs, numLP, denLP);
}

/*
 * 根据话筒类型取得系数表；类型 0 或未知类型不做话筒滤波。
 * Looks up the coefficient tables for a microphone type; type 0 or an unknown type applies no filter.
 */
static int MicPhoneCoeffLookup(uint16_t type,
                               const float (**num)[3],
                               const float (**den)[2])
{
    switch (type)
    {
    case 1:
        *num = numMicro_DynDy57;
        *den = denMicro_DynDy57;
        return 1;
    case 2:
        *num = numMicro_DynDy58;
        *den = denMicro_DynDy58;
        return 1;
    case 3:
        *num = numMicro_DynDy421;
        *den = denMicro_DynDy421;
        return 1;
    case 4:
        *num = numMicro_DynRe16;
        *den = denMicro_DynRe16;
        return 1;
    case 5:
        *num = numMicro_DynD112;
        *den = denMicro_DynD112;
        return 1;
    case 6:
        *num = numMicro_DynE609;
        *den = denMicro_DynE609;
        return 1;
    case 7:
        *num = numMicro_DynE609;
        *den = denMicro_DynE609;
        return 1;
    case 8:
        *num = numMicro_Cond87A;
        *den = denMicro_Cond87A;
        return 1;
    case 9:
        *num = numMicro_CondU87;
        *den = denMicro_CondU87;
        return 1;
    case 10:
        *num = numMicro_RibR121;
        *den = denMicro_RibR121;
        return 1;
    case 11:
        *num = numMicro_Cond67;
        *den = denMicro_Cond67;
        return 1;
    case 12:
        *num = numMicro_Invert;
        *den = denMicro_Invert;
        return 1;
    default:
        return 0;
    }
}

static void MicPhoneTypeSelect(float *inOutData, __IO uint16_t *knob)
{
    uint16_t type = knob[0];
    const float (*num)[3];
    const float (*den)[2];

    if (!MicPhoneCoeffLookup(type, &num, &den))
    {
        return;
    }

    if (type != micCoeffType)
    {
        /* 话筒系数已归一化（a0 = 1）。 / The microphone coefficients are already normalized (a0 = 1). */
        for (int stage = 0; stage < CABINET_IR_MIC_FILTER_STAGES; stage++)
        {
            float *c = &micCoeffs[stage * CABINET_IR_BIQUAD_COEFFS];
            c[0] = num[stage][0];
            c[1] = num[stage][1];
            c[2] = num[stage][2];
            c[3] = -den[stage][0];
            c[4] = -den[stage][1];
        }
        micCoeffType = type;
    }

    arm_biquad_cascade_df1_f32(&micBiquad, inOutData, inOutData, CABINET_IR_FRAME_SAMPLES);
}

void AllFiterInit(__IO uint16_t *knob, int flag)
{
    static float gainBass;
    static float gainBassOld;

    static float gainMiddle;
    static float gainMiddleOld;

    static float gainTreble;
    static float gainTrebleOld;

    gainBass = (float)12.f * knob[2] / 255.f;
    if ((gainBass != gainBassOld) || flag)
    {
        calcPeakFilterCoeff(gainBass, 80.f, numBass, denBass);
        PackNormalizedBiquad(&eqCoeffs[0 * CABINET_IR_BIQUAD_COEFFS], numBass, denBass);

        gainBassOld = gainBass;
    }

    gainMiddle = (float)(-8.f * knob[4] / 255.f);
    if (gainMiddle != gainMiddleOld || flag)
    {
        calcPeakFilterCoeff(gainMiddle, 500.f, numMiddle, denMiddle);
        PackNormalizedBiquad(&eqCoeffs[1 * CABINET_IR_BIQUAD_COEFFS], numMiddle, denMiddle);

        gainMiddleOld = gainMiddle;
    }

    gainTreble = (float)12.f * knob[3] / 255.f;
    if (gainTreble != gainTrebleOld || flag)
    {
        calcPeakFilterCoeff(gainTreble, 2000.f, numTreble, denTreble);
        PackNormalizedBiquad(&eqCoeffs[2 * CABINET_IR_BIQUAD_COEFFS], numTreble, denTreble);

        gainTrebleOld = gainTreble;
    }

    /*
     * 低切/高切系数只依赖 knobLowCutOld/knobHiCutOld，旋钮变化时已在处理函数中重算，
     * 因此仅在完整初始化时计算，避免每帧重复的三角函数运算。
     * The low/high cut coefficients depend only on knobLowCutOld/knobHiCutOld and are
     * recalculated in the process function when those knobs change, so compute them here
     * only on full initialization to avoid repeating trigonometry every frame.
     */
    if (flag)
    {
        calcLowCutFilterCoeff();
        calcHiCutFilterCoeff();
    }
}

void XYZ_Filter(float *inOutData, __IO uint16_t *knob)
{
    if (knob[0] != 0)
    {
        const float trebleOutputGain = 1.f - (knob[4] / 2550.f);

        arm_biquad_cascade_df1_f32(&eqBiquad, inOutData, inOutData, CABINET_IR_FRAME_SAMPLES);
        for (uint16_t cnt = 0; cnt < CABINET_IR_FRAME_SAMPLES; cnt++)
        {
            inOutData[cnt] *= trebleOutputGain;
        }
    }
}

static float Limit(float x, float Line)
{
    if (x < -Line)
    {
        x = -Line;
    }
    else if (x > Line)
    {
        x = Line;
    }
    return x;
}

static void EnsureRealFftReady(void)
{
    if (!real_fft_ready)
    {
        arm_rfft_fast_init_f32(&real_fft, CABINET_IR_FFT_POINTS);
        real_fft_ready = 1;
    }
}

/*
 * acc += x * h，x 与 h 均为 CMSIS 打包半谱；DC 与 Nyquist 为实数。
 * acc += x * h for CMSIS packed half spectra; the DC and Nyquist bins are real.
 */
static void PackedSpectrumMultiplyAccumulate(float *acc, const float *x, const float *h)
{
    int bin;

    acc[0] += x[0] * h[0];
    acc[1] += x[1] * h[1];

    for (bin = 2; bin < CABINET_IR_FFT_POINTS; bin += 2)
    {
        float xr = x[bin], xi = x[bin + 1];
        float hr = h[bin], hi = h[bin + 1];

        acc[bin]     += xr * hr - xi * hi;
        acc[bin + 1] += xr * hi + xi * hr;
    }
}

void LoadIR_File(__IO uint16_t *knob)
{
    knobLowCutOld = knob[5];
    knobHiCutOld = knob[6];

    knobGainOld = knob[1]*d255;

    memset(MIC_output, 0, sizeof(MIC_output));
    memset(micState, 0, sizeof(micState));
    memset(eqState, 0, sizeof(eqState));
    memset(input_spectrum_ring, 0, sizeof(input_spectrum_ring));
    memset(ref_old, 0, sizeof(ref_old));
    ring_head = 0;

    EnsureRealFftReady();
    for (int i = 0; i < CABINET_IR_PARTITION_COUNT; i++)
    {
        memset(ir_load_frame, 0, sizeof(ir_load_frame));
        for (int j = 0; j < CABINET_IR_FRAME_SAMPLES; j++)
        {
            ir_load_frame[j] = IR_wav_data[i * CABINET_IR_FRAME_SAMPLES + j] * CABINET_IR_Q23_SCALE;
        }
        /* arm_rfft_fast_f32 会改写输入缓冲区。 / arm_rfft_fast_f32 overwrites its input buffer. */
        arm_rfft_fast_f32(&real_fft, ir_load_frame, ir_spectrum[i], 0);
    }

  AllFiterInit(knob, 1);
}

void IR_CAB_IR_init(__IO uint16_t *knob, uint16_t *tapTempo)
{
    LoadIR_File(knob);
}

void IR_CAB_IR_process(float *data, 
	uint16_t frameSize, 
__IO uint16_t *knob, 
uchar *bypassType, 
uchar *moduleSwitch, 
uint16_t *tapTempo, 
uint16_t *extParam)
{
	knobGain = knob[1]*d255;
	float gain_smoothing_factor = 2.2676e-04;
    float gain_delta = (knobGain - knobGainOld) * gain_smoothing_factor;
    knobGainOld += gain_delta;
    knobGainOld = knobRotateDelta(knobGainOld, knobGain, 0.002f);

    if (*moduleSwitch)
    {
        knobLowCut = knob[5];
        knobHiCut = knob[6];

        for (int i = 0; i < frameSize; i += 2)
        {
            tmp_value = data[i];
            time_frame[i/2 + CABINET_IR_FRAME_SAMPLES] = tmp_value;
            time_frame[i/2] = ref_old[i/2];
            ref_old[i/2] = tmp_value;
        }

        EnsureRealFftReady();
        ring_head = (ring_head + 1U) % CABINET_IR_PARTITION_COUNT;
        arm_rfft_fast_f32(&real_fft, time_frame, input_spectrum_ring[ring_head], 0);

        memset(spectrum_accumulator, 0, sizeof(spectrum_accumulator));
        {
            uint32_t slot = ring_head;
            for (int k = 0; k < CABINET_IR_PARTITION_COUNT; k++)
            {
                PackedSpectrumMultiplyAccumulate(spectrum_accumulator, input_spectrum_ring[slot], ir_spectrum[k]);
                slot = (slot == 0U) ? (CABINET_IR_PARTITION_COUNT - 1U) : (slot - 1U);
            }
        }

        arm_rfft_fast_f32(&real_fft, spectrum_accumulator, time_output, 1);

        for (size_t i = 0; i < CABINET_IR_FRAME_SAMPLES; i++)
        {
            MIC_output[i] = time_output[CABINET_IR_FRAME_SAMPLES + i];
        }

        MicPhoneTypeSelect(MIC_output, knob);

        AllFiterInit(knob, 0);

        XYZ_Filter(MIC_output, knob);

        if (knobLowCutOld != knobLowCut)
        {
            knobLowCutOld = knobLowCut;
            calcLowCutFilterCoeff();
        }
        if (knobHiCutOld != knobHiCut)
        {
            knobHiCutOld = knobHiCut;
            calcHiCutFilterCoeff();
        }

        for (size_t i = 0; i < CABINET_IR_FRAME_SAMPLES; i++)
        {
            MIC_output[i] = Limit(MIC_output[i]*knobGainOld*0.27f, 2.7549f);
        }

        /* 高切 > 20 kHz、低切 < 20 Hz 时旁路，且不更新其状态。 / Bypassed above 20 kHz / below 20 Hz without updating their state. */
        if (!(knobHiCutOld > 20000))
        {
            arm_biquad_cascade_df1_f32(&lpBiquad, MIC_output, MIC_output, CABINET_IR_FRAME_SAMPLES);
        }
        if (!(knobLowCutOld < 20))
        {
            arm_biquad_cascade_df1_f32(&hpBiquad, MIC_output, MIC_output, CABINET_IR_FRAME_SAMPLES);
        }

        for (size_t i = 0; i < CABINET_IR_FRAME_SAMPLES; i++)
        {
            data[2*i + 1] = data[2*i] = MIC_output[i];
        }
    }
    else
    {
        for (size_t i = 0; i < frameSize; i++ )
        {
            data[2*i] = data[2*i];
            data[2*i + 1] = data[2*i + 1];
        }
    }
}
