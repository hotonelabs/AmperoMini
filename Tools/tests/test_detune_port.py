"""Compare Detune's two delay heads and live controls with stock."""
import struct
import tempfile
import unittest
from pathlib import Path

from test_marshell50jump import HAVE_TOOLS, be, em


@unittest.skipUnless(HAVE_TOOLS and em is not None, 'LLVM and Unicorn are needed')
class DetuneTests(unittest.TestCase):
    def test_delay_history_controls_and_reset(self):
        for group in ('FX1', 'FX2_DRV', 'FX3_MOD'):
            with self.subTest(group=group), tempfile.TemporaryDirectory() as work:
                meta = be.load_custom('detune_' + group.lower())
                stock = em.EffectEmulator((be.STOCK / meta['rewrite_of']).read_bytes(), group)
                blob = be.compile_custom(meta, group, be.memory_map()[group], Path(work))
                port = em.EffectEmulator(blob, group)
                effects = (stock, port)

                # Nonzero data ahead of the delay history exposes incorrect wrapping.
                sdram, _ = be.memory_map()[group]['sdram']
                preceding_samples = struct.pack('<4096f', *(i / 4096 for i in range(4096)))
                for effect in effects:
                    effect.m.mem_write(sdram - len(preceding_samples), preceding_samples)
                    effect.init(em.default_knobs()[group][4 if group == 'FX3_MOD' else 41])

                for index, block in enumerate(em.test_signal(144)):
                    for effect in effects:
                        if index == 13:
                            effect.set_knobs([0, 255, 0])
                        if index == 48:
                            effect.set_knobs([127, 0, 255])
                        if index == 72:
                            effect.set_knobs([255, 255, 0])
                            effect._call(effect.init_fn, (em.KNOB_ADDR, em.TAP_ADDR))
                        if index == 128:
                            effect.set_knobs([128, 50, 50])
                    if index == 39:
                        block = []
                    elif index % 11 == 3:
                        block = block[:34]
                    on = index % 31 < 27
                    fmt = f'<{len(block)}f'
                    expected = struct.pack(fmt, *stock.process(block, on=on))
                    actual = struct.pack(fmt, *port.process(block, on=on))
                    self.assertEqual(expected, actual, f'{group} block {index}')
