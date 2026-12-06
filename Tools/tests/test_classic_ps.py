"""Exercise the stock Classic PS tracker across range and expression changes."""
import struct
import tempfile
import unittest
from pathlib import Path

from test_marshell50jump import HAVE_TOOLS, be, em


@unittest.skipUnless(HAVE_TOOLS and em is not None, 'LLVM and Unicorn are needed')
class ClassicPSTests(unittest.TestCase):
    def test_live_ranges(self):
        for group in ('FX1', 'FX2_DRV', 'FX3_MOD'):
            with self.subTest(group=group), tempfile.TemporaryDirectory() as work:
                meta = be.load_custom('classicps_' + group.lower())
                stock = em.EffectEmulator((be.STOCK / meta['rewrite_of']).read_bytes(), group)
                blob = be.compile_custom(meta, group, be.memory_map()[group], Path(work))
                port = em.EffectEmulator(blob, group)
                for effect in (stock, port):
                    effect.init([2, 0, 255, 255])
                for index, block in enumerate(em.test_signal(180)):
                    if index % 5 == 0:
                        for effect in (stock, port):
                            effect.set_knobs([index // 30, index * 37 % 256,
                                              255 - (index * 7 % 127), 255 - index % 61])
                    if index == 105:
                        for effect in (stock, port):
                            effect._call(effect.init_fn, (em.KNOB_ADDR, em.TAP_ADDR))
                    on = index % 29 < 26
                    expected = struct.pack('<128f', *stock.process(block, on=on))
                    actual = struct.pack('<128f', *port.process(block, on=on))
                    self.assertEqual(expected, actual, f'{group} block {index}')
