"""Compare the stock modulation algorithms and C ports at the firmware ABI."""

import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'effects'))
import build_effects as be

try:
    import emulate as em
except ImportError:
    em = None


def have_llvm():
    try:
        for tool in ('clang', 'ld.lld', 'llvm-objcopy', 'llvm-objdump'):
            be.tool(tool)
    except be.BuildError:
        return False
    return True


@unittest.skipUnless(em is not None and have_llvm(), 'LLVM and Unicorn are needed')
class ModulationPortTests(unittest.TestCase):
    def test_audio_after_control_and_tap_changes(self):
        models = ('pathfilter', 'ringmod', 'jetter', 'jetterb', 'pulser',
                  'phaser90', 'greenphaser', 'revolver', 'helicopter', 'jettern', 'customtrem', 'bitkrusher', 'pitchshift')
        regions = be.memory_map()
        defaults = em.default_knobs()
        signal = em.test_signal(128)
        output_bytes = struct.Struct('<128f').pack

        with tempfile.TemporaryDirectory() as directory:
            for model in models:
                groups = {'jettern': ('FX3_MOD',), 'pitchshift': ('FX1', 'FX2_DRV')}.get(
                    model, ('FX1', 'FX2_DRV', 'FX3_MOD'))
                for group in groups:
                    with self.subTest(model=model, group=group):
                        port = be.load_custom(f'{model}_{group.lower()}')
                        stock = (be.STOCK / port['rewrite_of']).read_bytes()
                        slot = int(port['rewrite_of'].split('/')[1].split('_')[0])
                        custom = be.compile_custom(port, group, regions[group], Path(directory))
                        pair = [em.EffectEmulator(blob, group) for blob in (stock, custom)]
                        initial = defaults[group][slot]
                        settings = [initial, [0 for _ in port['params']],
                                    [0 if param['name'] == 'Sync' else 255 if param['max'] == 100 else param['max']
                                     for param in port['params']]]
                        if port['params'][-1]['name'] == 'Sync':
                            for rate in (0, 5, 10):
                                knobs = [rate if param['name'] == 'Rate' else initial[index]
                                         for index, param in enumerate(port['params'])]
                                knobs[-1] = 1
                                settings.append(knobs)
                        if model == 'customtrem':
                            settings.extend([initial[:4] + [shape] + initial[5:] for shape in (1, 2)])
                        for effect in pair:
                            effect.init(initial)

                        for i, samples in enumerate(signal):
                            if i % 16 == 0:
                                values = settings[(i // 16) % len(settings)]
                                for effect in pair:
                                    effect.set_knobs(values)
                                    effect.m.mem_write(em.TAP_ADDR, struct.pack('<H', (137, 473, 820)[i // 16 % 3]))
                            if i in (11, 49, 64):
                                samples = [0.0] * len(samples)
                            on = i % 19 != 0
                            a, b = (e.process(samples, on=on) for e in pair)
                            self.assertEqual(output_bytes(*a), output_bytes(*b), f'block {i}')
