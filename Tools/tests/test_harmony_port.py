"""Compare Harmony's two pitch voices and mixer with each stock slot."""

import struct
import tempfile
import unittest
from pathlib import Path

from test_marshell50jump import HAVE_TOOLS, be, em


@unittest.skipUnless(HAVE_TOOLS and em is not None, 'LLVM and Unicorn are needed')
class HarmonyPortTests(unittest.TestCase):
    def test_live_pitch_and_mix(self):
        signals = em.test_signal(190)
        for group in ('FX1', 'FX2_DRV', 'FX3_MOD'):
            with self.subTest(group=group), tempfile.TemporaryDirectory() as work:
                meta = be.load_custom('harmony_' + group.lower())
                stock = em.EffectEmulator((be.STOCK / meta['rewrite_of']).read_bytes(), group)
                blob = be.compile_custom(meta, group, be.memory_map()[group], Path(work))
                port = em.EffectEmulator(blob, group)
                for effect in (stock, port):
                    effect.init([12, 12, 127, 127, 127])

                for index, block in enumerate(signals):
                    if 65 <= index < 140 and index % 3 == 2:
                        pitch = (index - 65) // 3
                        for effect in (stock, port):
                            effect.set_knobs([pitch, 24 - pitch, index * 7 % 256,
                                              255 - index, index])
                    if index == 140:
                        for effect in (stock, port):
                            effect.set_knobs([0, 0, 0, 255, 255])
                            effect._call(effect.init_fn, (em.KNOB_ADDR, em.TAP_ADDR))

                    on = index % 29 < 26
                    expected = struct.pack('<128f', *stock.process(block, on=on))
                    actual = struct.pack('<128f', *port.process(block, on=on))
                    self.assertEqual(expected, actual, f'{group} block {index}')
