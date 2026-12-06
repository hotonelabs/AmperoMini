"""Compare Ekoverb's live controls, stereo histories and tails against stock."""

from pathlib import Path
import struct
import tempfile
import unittest

from test_marshell50jump import HAVE_TOOLS, be, em


@unittest.skipUnless(HAVE_TOOLS and em is not None, 'LLVM and Unicorn are needed')
class EkoverbPortTests(unittest.TestCase):
    def test_audio_matches_stock_through_clear_and_wrap(self):
        info = be.load_custom('ekoverb_dly')
        stock = (be.STOCK / info['rewrite_of']).read_bytes()
        with tempfile.TemporaryDirectory() as work:
            custom = be.compile_custom(info, 'DLY', be.memory_map()['DLY'], Path(work))
        pair = [em.EffectEmulator(blob, 'DLY') for blob in (stock, custom)]
        defaults = em.default_knobs()['DLY'][15].copy()
        for control in (0, 1, 3, 4, 5):
            defaults[control] = defaults[control] * 255 // 100
        for effect in pair:
            effect.init(defaults)

        pack = struct.Struct('<128f').pack

        def compare(block, on, index):
            expected, actual = (pack(*effect.process(block, on=on)) for effect in pair)
            self.assertEqual(expected, actual, f'block {index}')
            return expected != pack(*block)

        settings = {
            220: [255, 230, 21, 255, 255, 255, 0, 1],
            580: [147, 255, 10, 215, 0, 0, 1, 1],
            1080: [55, 91, 3, 67, 165, 203, 1, 1],
            1510: [153, 225, 3980, 165, 220, 12, 0, 1],
            2430: [202, 66, 0, 235, 15, 248, 1, 1],
            2830: [202, 66, 0, 235, 15, 248, 1, 0],
        }
        tap_times = {580: 80, 835: 237, 2430: 2000}
        signal = em.test_signal(128)
        silence = [0.0] * 128
        heard_tail = False
        # Run past the 176400-frame echo wrap before testing Trail-off clearing.
        for index in range(2910):
            for effect in pair:
                if index in settings:
                    effect.set_knobs(settings[index])
                if index in tap_times:
                    effect.m.mem_write(em.TAP_ADDR, struct.pack('<H', tap_times[index]))
            trailing = 840 <= index < 890
            bypassed = 2830 <= index < 2860
            block = silence if trailing else signal[index % len(signal)]
            if 690 <= index < 694:
                block = [sample * 40.0 for sample in block]
            if index == 740:
                block = [1.0, 0.0] + silence[2:]
            changed = compare(block, not (trailing or bypassed), index)
            heard_tail |= trailing and changed
            if bypassed:
                self.assertFalse(changed, f'bypass at block {index}')
        self.assertTrue(heard_tail)

        for effect in pair:
            effect.set_knobs(settings[220])
            effect._call(effect.init_fn, (em.KNOB_ADDR, em.TAP_ADDR))
        for index, block in enumerate(signal[:90]):
            compare(block, True, f'after reinit {index}')
