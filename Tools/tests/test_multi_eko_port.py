"""Verify MultiEko's heads, feedback and bypass against the stock DSP slot."""

from pathlib import Path
import struct
import tempfile
import unittest

from test_marshell50jump import HAVE_TOOLS, be, em


@unittest.skipUnless(HAVE_TOOLS and em is not None, 'LLVM and Unicorn are needed')
class MultiEkoPortTests(unittest.TestCase):
    def test_modes_live_controls_and_delay_wrap(self):
        meta = be.load_custom('multi_eko')
        stock = (be.STOCK / meta['rewrite_of']).read_bytes()
        with tempfile.TemporaryDirectory() as work:
            port = be.compile_custom(meta, 'DLY', be.memory_map()['DLY'], Path(work))
        pair = [em.EffectEmulator(blob, 'DLY') for blob in (stock, port)]
        knobs = em.default_knobs()['DLY'][8].copy()
        for index in (0, 1, 3):
            knobs[index] = knobs[index] * 255 // 100
        for effect in pair:
            effect.init(knobs)

        pack = struct.Struct('<128f').pack

        def compare(block, enabled, index):
            expected, actual = (pack(*effect.process(block, on=enabled)) for effect in pair)
            self.assertEqual(expected, actual, f'block {index}')
            return expected != pack(*block)

        signal = em.test_signal(128)
        silence = [0.0] * 128
        heard_tail = False
        # Keep both 176400-frame histories running through their first wrap.
        for index in range(2920):
            if index == 105:
                knobs[:] = [225, 180, 21, 220, 0, 0, 1]
            if 105 <= index < 105 + 12 * 40 and (index - 105) % 40 == 0:
                knobs[4] = (index - 105) // 40
            if index == 625:
                knobs[:] = [255, 255, 10, 255, 7, 1, 1]
            if index == 900:
                knobs[:] = [95, 225, 3, 0, 11, 1, 1]
            if index == 1400:
                knobs[:] = [165, 65, 3980, 108, 10, 0, 1]
            if index == 2500:
                knobs[:] = [211, 189, 0, 165, 8, 1, 1]
            if index == 2810:
                knobs[6] = 0
            for effect in pair:
                effect.set_knobs(knobs)
                if index in (625, 790, 2500):
                    tap = {625: 80, 790: 237, 2500: 2000}[index]
                    effect.m.mem_write(em.TAP_ADDR, struct.pack('<H', tap))

            trailing = 795 <= index < 830
            bypassed = 2810 <= index < 2835
            block = silence if trailing else signal[index % len(signal)]
            if 680 <= index < 685:
                block = [sample * 30.0 for sample in block]
            changed = compare(block, not (trailing or bypassed), index)
            heard_tail |= trailing and changed
            if bypassed:
                self.assertFalse(changed, f'bypass at block {index}')

        self.assertTrue(heard_tail)

        knobs[:] = [209, 128, 23, 127, 4, 0, 0]
        for effect in pair:
            effect.set_knobs(knobs)
            effect._call(effect.init_fn, (em.KNOB_ADDR, em.TAP_ADDR))
        for index, block in enumerate(signal[:80]):
            compare(block, True, f'after reinit {index}')
