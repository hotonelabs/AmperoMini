"""Compare the 2290Mod C port with its stock DSP image."""

import struct
import tempfile
import unittest
from pathlib import Path

from test_marshell50jump import HAVE_TOOLS, be, em


@unittest.skipUnless(HAVE_TOOLS and em is not None, 'LLVM and Unicorn are needed')
class Delay2290ModTests(unittest.TestCase):
    def test_live_controls_and_delay_wrap(self):
        meta = be.load_custom('delay_2290_mod')
        stock = (be.STOCK / meta['rewrite_of']).read_bytes()
        with tempfile.TemporaryDirectory() as work:
            port = be.compile_custom(meta, 'DLY', be.memory_map()['DLY'], Path(work))
        effects = [em.EffectEmulator(blob, 'DLY') for blob in (stock, port)]
        for effect in effects:
            effect.init([20, 20, 480, 9, 50, 2, 0, 0, 50, 0, 0])

        signal = em.test_signal(211)
        pack = struct.Struct('<128f').pack
        changes = {
            375: [255, 195, 20, 99, 255, 0, 1, 1, 180, 0, 1],
            710: [92, 127, 0, 0, 100, 1, 2, 2, 127, 0, 1],
            955: [183, 210, 9, 72, 150, 2, 3, 3, 200, 1, 0],
            1370: [165, 100, 0, 30, 200, 3, 0, 0, 127, 1, 1],
            2520: [140, 182, 3980, 60, 0, 1, 1, 0, 210, 0, 0],
        }

        def compare(block, enabled, index):
            expected, actual = (pack(*effect.process(block, on=enabled)) for effect in effects)
            self.assertEqual(expected, actual, f'block {index}')
            return actual

        # The delay counters wrap during block 2756.
        for index in range(2830):
            if index in changes:
                for effect in effects:
                    effect.set_knobs(changes[index])
            if index in (1100, 1370):
                tempo = 350 if index == 1100 else 1100
                for effect in effects:
                    effect.m.mem_write(em.TAP_ADDR, struct.pack('<H', tempo))
            enabled = not (550 <= index < 610 or 1190 <= index < 1300)
            block = signal[index % len(signal)]
            result = compare(block, enabled, index)
            if 1240 <= index < 1300:
                self.assertEqual(result, pack(*block), f'bypass at block {index}')

        for effect in effects:
            effect.set_knobs(changes[710])
            effect._call(effect.init_fn, (em.KNOB_ADDR, em.TAP_ADDR))
        for index, block in enumerate(signal[:110]):
            compare(block, True, f'after reinit {index}')
