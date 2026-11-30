/*
 * 处理调音器输入信号，更新音名和音分偏差等显示数据。
 * Processes the tuner input and updates display data including the note name and pitch deviation in cents.
 */

#include "tuner_processing.h"

extern uint32_t PEAKTIME[];
extern uint32_t TEMP_PEAK[];
extern int16_t ENV[];
extern int8_t tuningOff;

extern void init(void);
extern int16_t Display(uint32_t freq, uint16_t standardFreq);
extern uint8_t GetPitchName(void);
extern uint8_t GetSharp(void);
extern float GetCentOffsetTarget(void);
extern uint8_t GetIndexOfPitchName(void);

long envCountOff = 0;
long envCountOn = 0;
uint16_t initialized = 0;

#define TUNER_ENVELOPE_WINDOW_SAMPLES 1000
long envAmpIndex = 0;
long envAmpPeak = 0;
long envCmpEnvData = 0;
long envCurEnvData = 0;

long volEnvelope(long indata)
{
    if(indata < 0){
        indata = -indata;
    }

    if(indata > envAmpPeak){
        envAmpPeak = indata;
    }

    envAmpIndex++;
    if(envAmpIndex >= TUNER_ENVELOPE_WINDOW_SAMPLES)
    {
        envAmpIndex = 0;
        envCmpEnvData = envCurEnvData;
        envCurEnvData = envAmpPeak;
        envAmpPeak= 0;
    }

    return envCurEnvData;
}

int32_t EnvNum=1074;
int32_t EnvDen1=-2145336164;
int32_t EnvDen2=1071595414;
int32_t EnvBuf1=0;
int32_t EnvBuf2=0;

int32_t Envlope(int16_t env)
{
  int32_t scaled_input;
  long long filtered_envelope;
  if(env<0)
    env = -env;
  scaled_input = ((long)env)<<2;
  filtered_envelope = (long long)scaled_input*EnvNum 
      - (long long)EnvBuf1*EnvDen1
      - (long long)EnvBuf2*EnvDen2;
  filtered_envelope>>=30;
  if(filtered_envelope<0)
    filtered_envelope = -filtered_envelope;
  EnvBuf1 = scaled_input;
  EnvBuf2 = filtered_envelope;

  return filtered_envelope;
}

uint8_t GetIdx(uint8_t ascii_val)
{
	uint8_t note_index;
	switch(ascii_val)
	{
		case 'A':
			note_index = 6;
			break;
		case 'B':
			note_index = 5;
			break;
		case 'C':
			note_index = 4;
			break;
		case 'D':
			note_index = 3;
			break;
		case 'E':
			note_index = 2;
			break;
		case 'F':
			note_index = 1;
			break;
		case 'G':
			note_index = 0;
			break;
		default:
			note_index = 0;
			break;
	}
	return note_index;
}

volatile float fCentOffset = 0.f;
extern float fCentOffsetTarget;
float rate = 0.1f;
static float Offsettemp[128];
static uint8_t offsetcnt = 0;

void Line_Change(void)
{
		uint8_t history_index;
	if(offsetcnt<128)
	{
		Offsettemp[offsetcnt]= fCentOffsetTarget;
		offsetcnt++;
	}
	else
	{
		for(history_index = 127;history_index > 0 ; history_index--)
		{
			Offsettemp[history_index] = Offsettemp[history_index-1];
			fCentOffset = fCentOffset+Offsettemp[history_index];
		}
		Offsettemp[0] = fCentOffsetTarget;
		fCentOffset =fCentOffset+Offsettemp[0];
		HardwareParamter.Tuner.OffsetTarget = fCentOffset/128.0f;
		fCentOffset = 0;
	}
}

uint16_t Tuner(void)
{
    if(initialized <= 0)
    {
         init();
         initialized = 1;
    }

	if(HardwareParamter.Tuner.Flag == 1)
	{
		if(Display(PEAKTIME[0], HardwareParamter.GlobalPara.TunerPitchVal) != -2)
		{
			HardwareParamter.Tuner.PitchName  = GetPitchName();
			HardwareParamter.Tuner.Sharp= GetSharp();
			fCentOffsetTarget = GetCentOffsetTarget();
			HardwareParamter.Tuner.pitch =  GetIndexOfPitchName();
		}
		Line_Change();
	}
	else 
	{
		offsetcnt = 0;
		fCentOffset = 0;
		fCentOffsetTarget = 0;

		HardwareParamter.Tuner.PitchName = 0xff;
	}

    return 0; 
}
