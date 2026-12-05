"""Check the Marshell 45/50 family C transcriptions against the stock DSP."""

import math
from pathlib import Path
import struct
import tempfile
import unittest

from test_marshell50jump import HAVE_TOOLS, be, em


@unittest.skipUnless(HAVE_TOOLS and em is not None, 'LLVM and Unicorn are needed')
class MarshellFamilyTests(unittest.TestCase):
    def test_audio_matches_stock(self):
        slots = ('marshell45', 'marshell45plus', 'marshell45jump', 'marshell50', 'marshell50plus')
        region = be.memory_map()['AMP']
        defaults = em.default_knobs()['AMP']
        pack = struct.Struct('<128f').pack
        signal = em.test_signal(35)
        with tempfile.TemporaryDirectory() as work:
            for slot, name in enumerate(slots, 14):
                with self.subTest(slot=slot):
                    meta = be.load_custom(f'{name}_amp')
                    original = (be.STOCK / meta['rewrite_of']).read_bytes()
                    rewrite = be.compile_custom(meta, 'AMP', region, Path(work))
                    self.assertLessEqual(len(rewrite), region['rom'][1])
                    stock = em.EffectEmulator(original, 'AMP')
                    c_port = em.EffectEmulator(rewrite, 'AMP')
                    controls = [defaults[slot], [0] * 6, [100] * 6,
                                [17, 33, 90, 18, 97, 65], [0, 100, 0, 100, 0, 100]]
                    for knob_start in (controls[0], controls[2]):
                        stock.init(knob_start)
                        c_port.init(knob_start)
                        for i, block in enumerate(signal):
                            knobs = controls[(i // 7) % len(controls)]
                            stock.set_knobs(knobs)
                            c_port.set_knobs(knobs)
                            if i % 9 == 0:
                                block = [0.0] * len(block)
                            on = i % 11 != 0
                            reference = stock.process(block, on=on)
                            actual = c_port.process(block, on=on)
                            self.assertTrue(all(math.isfinite(x) for x in reference + actual))
                            self.assertEqual(pack(*reference), pack(*actual),
                                             f'start={knob_start}, block={i}, knobs={knobs}')


if __name__ == '__main__':
    unittest.main()
