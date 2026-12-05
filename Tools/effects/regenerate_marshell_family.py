"""Transcribe Marshell 45 and 50 variants using their stock floating-point order."""

import struct

import build_effects as be
from emulate import EffectEmulator, default_knobs
from regenerate_fuzz import float_rows, generate
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_S0, UC_ARM_REG_S1

# Stock process boundaries, filter helpers, table range, and real local stack.
MODELS = (
    ('Marshell45', 0x31DDE, 0x31DEC, 0x32038, 0, 0x32130, 0x329D4, 0x5C,
     '12690df5cc7680146fc6fdd8716ec640dab0eb0e821c7c123b578ad33cd04c9e'),
    ('Marshell45Plus', 0x31F0C, 0x32020, 0x3226C, 0x31F18, 0x32364, 0x32C08, 0x44,
     '7ec703b49e10204a822c7f3c38e9054b2b20579ce2ab8880f8d055ed2f3e8cf8'),
    ('Marshell45Jump', 0x320F4, 0x32218, 0x32464, 0x32110, 0x3255C, 0x32E00, 0x5C,
     '09519df2c8c5196609300d3693fd3f021a76f895748a87c2dd32ce982b243b3f'),
    ('Marshell50', 0x31ED0, 0x31EE8, 0x32134, 0, 0x3222C, 0x32AD0, 0x5C,
     '89a6a5f8413a62b3403f58219b1f3d88e95fa7b054643a3b49267fd2c1b3fd22'),
    ('Marshell50Plus', 0x31FBA, 0x31FD0, 0x3221C, 0, 0x32314, 0x32BB8, 0x44,
     '309fa548aa0732d999e56fe8d2a4075fd97287bff1e07d479d91a3746fdc6acd'),
)
ROM = 0x30000


def extract_presence_values(blob):
    """Capture the exact stock powf outputs for all firmware Presence positions."""
    stock = EffectEmulator(blob, 'AMP')
    exponent = 0
    results = {}
    comparing_live_knobs = False

    def on_start(uc, address, size, data):
        nonlocal exponent
        exponent = uc.reg_read(UC_ARM_REG_S1)
        assert uc.reg_read(UC_ARM_REG_S0) == 0x41200000
        resume = uc.reg_read(UC_ARM_REG_LR) & ~1
        if resume not in return_hooks:
            return_hooks[resume] = uc.hook_add(UC_HOOK_CODE, on_end, begin=resume, end=resume)

    def on_end(uc, address, size, data):
        result = uc.reg_read(UC_ARM_REG_S0)
        if comparing_live_knobs:
            assert results[exponent] == result
        else:
            assert results.setdefault(exponent, result) == result

    return_hooks = {}
    stock.m.hook_add(UC_HOOK_CODE, on_start, begin=0x30600, end=0x30600)
    for value in range(256):
        stock.init([50, value, 50, 50, 50, 50])
    comparing_live_knobs = True
    for value in range(256):
        stock.set_knobs([50, value, 50, 50, 50, 50])
        stock.process([0.0, 0.0])
    return results


def gen_math(blob):
    offsets = [0x304B2 + struct.unpack_from('<I', blob, 0x5EC)[0],
               0x30496 + struct.unpack_from('<I', blob, 0x5E4)[0],
               0x304A2 + struct.unpack_from('<I', blob, 0x5E8)[0]]
    coeffs = tuple(
        x for addr in offsets for x in struct.unpack_from('<4f', blob, addr - ROM)
    )
    pairs = extract_presence_values(blob)
    lookup = '\n'.join(f'    {{{key:#010x}u, {result:#010x}u}},' for key, result in sorted(pairs.items()))
    return f'''/* Coefficients and control values extracted from the stock amplifier. */
#include "../stock_lfo.h"

{float_rows("exp_coefficients", coeffs)}
#include "../stock_marshell_math.h"

static const struct {{ uint32_t exponent, result; }} presence_values[] = {{
{lookup}
}};

static float presence_power(float exponent)
{{
    const uint32_t key = to_bits(exponent);
    unsigned first = 0;
    unsigned last = sizeof presence_values / sizeof presence_values[0];
    while (first + 1 < last) {{
        const unsigned middle = (first + last) / 2;
        if (presence_values[middle].exponent <= key)
            first = middle;
        else
            last = middle;
    }}
    return from_bits(presence_values[first].result);
}}
'''


def main():
    defaults = default_knobs()['AMP']
    for slot, (name, end, tone, presence, filter_helper, table, table_end, stack, digest) in enumerate(MODELS, 14):
        helpers = {
            tone: ('update_tone', presence),
            presence: ('update_presence', table),
        }
        if filter_helper:
            helpers[filter_helper] = ('update_fixed_filters', tone)
        stack_args = {
            f'r{8 if slot <= 16 else 11}, [sp, #{stack + 0x74:#x}]': 'r8 = (uintptr_t)on;' if slot <= 16 else 'r11 = (uintptr_t)on;',
            f'r0, [sp, #{stack + 0x40:#x}]': 'r0 = (uintptr_t)data;',
        }
        labels = ('Gain' if slot == 16 else 'Volume', 'Presence', 'Output', 'Bass', 'Middle', 'Treble')
        generate(name, slot, None, table, end, digest, group='AMP', filename='amp.c',
                 params=[(label, 100, initial) for label, initial in zip(labels, defaults[slot])],
                 state_words=384, stack_words=stack // 4, stack_args=stack_args,
                 lut_words=(table_end - table) // 4, helpers=helpers, header='coefficients.h',
                 calls={0x300B2: 'memmove((void *)r0, (const void *)r1, r2);',
                        0x3012C: 'memset((void *)r0, 0, r1);',
                        0x302C8: 's0 = stock_lfo(s0, true);',
                        0x30418: 's0 = marshell_exp(s0);',
                        0x30600: 's0 = presence_power(s1);',
                        0x30C64: 's0 = stock_lfo(s0, false);'})
        blob = (be.STOCK / 'AMP' / f'{slot}_{name}.bin').read_bytes()
        folder = be.CUSTOM / f'{name.lower()}_amp'
        (folder / 'coefficients.h').write_text(gen_math(blob), encoding='utf-8')


if __name__ == '__main__':
    main()
