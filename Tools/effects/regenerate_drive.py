"""Regenerate C transcriptions of the stock drive and boost effects."""

from regenerate_fuzz import generate

CLEAR = 'memset((void*)r0, 0, r1);'
MOVE = 'memmove((void*)r0, (const void*)r1, r2);'
RUNTIME = {0x2392C: CLEAR, 0x238B2: MOVE}
EXPONENTIAL_HEADER = '../stock_drive_exp.h'
WAVESHAPER = {**RUNTIME, 0x23AC8: 's0 = stock_drive_exp(s0);'}


def stack_controls(register, offset, save_data=False):
    args = {f'{register}, [sp, #{offset:#x}]': f'{register} = (uintptr_t)on;'}
    if save_data:
        args['r0, [sp, #0x40]'] = 'r0 = (uintptr_t)data;'
    return args


def regenerate():
    generate('FETBooster', 3, 19, 0x24614, 0x240F4,
             '6b2b8a8695396e25103d8f447f1d6bf773cc38364aeea5427e3b88e063a0ed8a',
             state_words=192, stack_words=35, init_end=0x243F6,
             stack_args={'r10, [sp, #0xf0]': 'r10 = (uintptr_t)on;'},
             calls=RUNTIME, helpers={0x240F4: ('update_tone', 0x243F6)},
             extra_tables=[('fir_coefficients', 0x24574, 40),
                           ('volume_curve', 0x24A20, 256), ('bass_curve', 0x24E20, 256)],
             filename='fet_booster.c',
             params=[('Bass', 100, 50), ('Treble', 100, 50), ('Volume', 100, 40),
                     ('Low Cut', 1, 0)])

    generate('Governor', 30, 9, 0x24970, 0x24414,
             'cd75cf293740e846757a51c9bc4f60f090922c4882dca7eff7e213bafef82e29',
             state_words=224, stack_words=9,
             stack_args={'r8, [sp, #0x98]': 'r8 = (uintptr_t)on;',
                         'r1, [sp, #0x64]': 'r1 = (uintptr_t)data;'},
             calls=RUNTIME, helpers={0x24444: ('update_tone', 0x247EA)},
             extra_tables=[('volume_scale_and_fir', 0x24D70, 41), ('gain_curve', 0x24E20, 256)],
             filename='governor.c',
             params=[(name, 100, 50) for name in ('Gain', 'Volume', 'Bass', 'Middle', 'Treble')])

    generate('BassCrusher', 32, 11, 0x24B04, 0x245AE,
             'fe7b2ac1edafef556384b4ba744c86085bd701557469c9e1714816da9d7bdf8e',
             state_words=256, init_end=0x248EE,
             stack_args={'r11, [sp, #0x78]': 'r11 = (uintptr_t)on;',
                         'r0, [sp, #0x40]': 'r0 = (uintptr_t)data;'},
             calls=RUNTIME,
             helpers={0x245DC: ('update_tone', 0x248EE)},
             extra_tables=[('fir_coefficients', 0x24A64, 40), ('blend_curve', 0x24F04, 256)],
             filename='bass_crusher.c',
             params=[(name, 100, 50) for name in ('Gain', 'Blend', 'Volume', 'Bass', 'Treble')])

    generate('AffinityBoost', 2, 18, 0x24E40, 0x24784,
             'e9e051428f5967330f5c6a9f3c61d77e2d99090bd98c700ae71b9af20041bbf8',
             state_words=256,
             stack_args=stack_controls('r10', 0x78, save_data=True),
             calls=WAVESHAPER, helpers={0x2479C: ('update_tone', 0x24DDA, 3)},
             extra_tables=[('volume_scale_and_fir', 0x25240, 41)],
             filename='affinity_boost.c', header=EXPONENTIAL_HEADER,
             params=[(name, 100, 50) for name in ('Gain', 'Volume', 'Bass', 'Treble')])

    generate('SuperDrive', 22, 1, 0x247EC, 0x24648,
             'e1311cf1fbb361ea8c46363d1b2dd71d2843cc2ee5ccfafbbce2dcfb718fdf3c',
             state_words=192, stack_args=stack_controls('r11', 0x68),
             calls=WAVESHAPER, helpers={0x24660: ('init_tone', 0x2474A)},
             extra_tables=[('tone_curve', 0x24BEC, 256), ('volume_scale_and_fir', 0x24FEC, 41)],
             filename='super_drive.c', header=EXPONENTIAL_HEADER,
             params=[('Gain', 100, 50), ('Tone', 100, 70), ('Volume', 100, 50)])

    generate('ZenGarden', 24, 3, 0x24440, 0x24286,
             'db3008e515d375276d5d3da25a318c7d026a7b24123557baa50f3fcbc152cda6',
             state_words=128, stack_args=stack_controls('r11', 0x68),
             calls=WAVESHAPER, helpers={0x24288: ('init_tone', 0x2439E)},
             extra_tables=[('gain_scale_and_fir', 0x24840, 41)],
             filename='zen_garden.c', header=EXPONENTIAL_HEADER,
             params=[('Gain', 100, 50), ('Tone', 100, 25), ('Volume', 100, 50), ('Voice', 100, 75)])

    generate('MagicT', 34, 13, 0x248B8, 0x24562,
             '7566ea12c7f55c97d68b51c51d2e4d3afcfe5b198c7b3585e495594f2a70e35f',
             state_words=192, stack_args=stack_controls('r9', 0x78, save_data=True),
             calls=WAVESHAPER, helpers={0x24564: ('update_tone', 0x247AE)},
             extra_tables=[('treble_curve', 0x24CB8, 256), ('gain_curve', 0x250B8, 256),
                           ('volume_scale_and_fir', 0x254B8, 41)],
             filename='magic_t.c', header=EXPONENTIAL_HEADER,
             params=[('Gain', 100, 40), ('Volume', 100, 50), ('Bass', 100, 50),
                     ('Treble', 100, 50), ('Mode', 2, 1)])

    generate('BluesButter', 35, 14, 0x246F8, 0x2469C,
             '4baf1c9ee8e416f1e7ab5f8ccb1e5995844c6629ef00b1722337289caec61cab',
             state_words=192, stack_args=stack_controls('r8', 0x78, save_data=True),
             calls=WAVESHAPER, tail_calls={0x2392C: CLEAR},
             extra_tables=[('gain_scale_and_fir', 0x24AF8, 41)],
             filename='blues_butter.c', header=EXPONENTIAL_HEADER,
             params=[('Gain', 100, 60), ('Tone', 100, 50), ('Volume', 100, 50)])


if __name__ == '__main__':
    regenerate()
