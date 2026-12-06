"""Compare VintageRack's modulation, filter, and trails against the stock DSP."""
import struct
import tempfile
import unittest
from pathlib import Path

from test_marshell50jump import HAVE_TOOLS, be, em


@unittest.skipUnless(HAVE_TOOLS and em is not None, 'LLVM and Unicorn are needed')
class VintageRackTests(unittest.TestCase):
    def test_modulation_tone_and_trails(self):
        group = 'DLY'
        meta = be.load_custom('vintage_rack')
        stock = em.EffectEmulator((be.STOCK / meta['rewrite_of']).read_bytes(), group)
        with tempfile.TemporaryDirectory() as work:
            blob = be.compile_custom(meta, group, be.memory_map()[group], Path(work))
        effects = (stock, em.EffectEmulator(blob, group))
        for effect in effects:
            effect.init([127, 100, 20, 200, 64, 0, 0])

        changes = {40: [255, 200, 28, 90, 255, 0, 1],
                   58: [180, 50, 8, 0, 140, 1, 1],
                   95: [5, 110, 22, 180, 32, 0, 0],
                   148: [74, 95, 20, 120, 90, 0, 1],
                   177: [254, 180, 3, 255, 110, 1, 1]}
        pack = struct.Struct('<128f').pack
        for index, block in enumerate(em.test_signal(210)):
            for effect in effects:
                if index in changes:
                    effect.set_knobs(changes[index])
                if index == 58:
                    effect.m.mem_write(em.TAP_ADDR, struct.pack('<H', 97))
                if index == 177:
                    effect._call(effect.init_fn, (em.KNOB_ADDR, em.TAP_ADDR))
            if index % 29 == 1:
                block[22:26] = [-3.0, 3.0, 2.5, -2.5]
            on = index % 24 < 18
            expected, actual = (pack(*effect.process(block, on=on)) for effect in effects)
            self.assertEqual(expected, actual, f'block {index}')
