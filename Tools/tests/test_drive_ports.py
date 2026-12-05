"""Check the stock drive transcriptions with live controls and FIR history."""

from pathlib import Path
import struct
import tempfile
import unittest

from test_marshell50jump import HAVE_TOOLS, be, em


@unittest.skipUnless(HAVE_TOOLS and em is not None, 'LLVM and Unicorn are needed')
class DrivePortsTests(unittest.TestCase):
    def test_drive_slots_are_bit_exact(self):
        slots = (
            ('fetbooster', 3, 19),
            ('governor', 30, 9),
            ('basscrusher', 32, 11),
            ('affinityboost', 2, 18),
            ('superdrive', 22, 1),
            ('zengarden', 24, 3),
            ('magict', 34, 13),
            ('bluesbutter', 35, 14),
            ('greendrive', 21, 0),
            ('screamood', 23, 2),
            ('teleline', 15, 31, 23),
            ('satisfaction', 16, 32, 24),
            ('gatedboost', 52, 52),
        )
        defaults = em.default_knobs()
        regions = be.memory_map()
        signals = em.test_signal(80)
        packed = struct.Struct('<128f')
        with tempfile.TemporaryDirectory() as work:
            for name, *group_slots in slots:
                for group, slot in zip(('FX1', 'FX2_DRV', 'FX3_MOD'), group_slots):
                    with self.subTest(group=group, slot=slot):
                        info = be.load_custom(f'{name}_{group.lower()}')
                        original = (be.STOCK / info['rewrite_of']).read_bytes()
                        rewrite = be.compile_custom(info, group, regions[group], Path(work))
                        stock, custom = (em.EffectEmulator(blob, group) for blob in (original, rewrite))
                        knobs = defaults[group][slot]
                        maxima = [255 if param['max'] == 100 else param['max'] for param in info['params']]
                        cases = (knobs, maxima, [0] * len(knobs),
                                 [high if i % 2 else high // 3 for i, high in enumerate(maxima)])
                        stock.init(knobs)
                        custom.init(knobs)
                        for i, block in enumerate(signals):
                            values = cases[(i // 14) % len(cases)]
                            stock.set_knobs(values)
                            custom.set_knobs(values)
                            if 40 <= i < 44:
                                block = [0.0] * len(block)
                            elif i >= 59:
                                block = [sample * 3.5 for sample in block]
                            on = i % 11 != 0
                            self.assertEqual(packed.pack(*stock.process(block, on=on)),
                                             packed.pack(*custom.process(block, on=on)),
                                             f'block {i}')
                        stock.init(knobs)
                        custom.init(knobs)
                        for block in signals[:3]:
                            self.assertEqual(packed.pack(*stock.process(block)),
                                             packed.pack(*custom.process(block)))


if __name__ == '__main__':
    unittest.main()
