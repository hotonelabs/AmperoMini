"""Compare stock wah callbacks with the C ports on Cortex-M7."""

from pathlib import Path
import struct
import tempfile
import unittest

from test_marshell50jump import HAVE_TOOLS, be, em


@unittest.skipUnless(HAVE_TOOLS and em is not None, 'LLVM and Unicorn are needed')
class WahPortTests(unittest.TestCase):
    def test_crier_in_every_stock_slot(self):
        signal = list(em.test_signal(160))
        regions = be.memory_map()
        with tempfile.TemporaryDirectory() as directory:
            for group, slot in [('FX1', 9), ('FX2_DRV', 25), ('FX3_MOD', 20)]:
                with self.subTest(group=group):
                    meta = be.load_custom(f'crier_{group.lower()}')
                    blob = be.compile_custom(meta, group, regions[group], Path(directory))
                    stock = (be.STOCK / meta['rewrite_of']).read_bytes()
                    pair = (em.EffectEmulator(stock, group), em.EffectEmulator(blob, group))
                    self.compare_crier(pair, em.default_knobs()[group][slot], signal)

    def compare_crier(self, pair, defaults, signal):
        cases = [
            defaults, [0] * 7, [255] * 6 + [0], [0, 255, 255, 0, 255, 255, 0],
            *([213, division, 181, 73, 249, 251, 1] for division in range(11)),
        ]
        for effect in pair:
            effect.init(defaults)
        pack = struct.Struct('<128f').pack
        for index, block in enumerate(signal):
            if index % 10 == 0:
                for effect in pair:
                    effect.set_knobs(cases[(index // 10) % len(cases)])
                    effect.m.mem_write(em.TAP_ADDR, struct.pack('<H', 25 + index))
            if index % 17 == 5:
                block = [0.0] * len(block)
            on = index % 13 != 8
            expected, actual = (pack(*effect.process(block, on=on)) for effect in pair)
            self.assertEqual(expected, actual, f'block {index}')
        for effect in pair:
            effect.set_knobs(defaults)
            effect._call(effect.init_fn, (em.KNOB_ADDR, em.TAP_ADDR))
        for index, block in enumerate(signal[:10]):
            expected, actual = (pack(*effect.process(block)) for effect in pair)
            self.assertEqual(expected, actual, f'reset block {index}')
